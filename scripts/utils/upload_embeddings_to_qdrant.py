#!/usr/bin/env python3
"""
Скрипт для загрузки эмбеддингов в векторную базу Qdrant из JSON файлов.

Автор: AI Assistant
Дата: 2025-10-22
"""

import os
import sys
import json
import time
import logging
import argparse
from datetime import datetime
from typing import List, Dict, Any, Optional
import requests
from pathlib import Path

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('upload_embeddings.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

class QdrantUploader:
    """Класс для загрузки эмбеддингов в Qdrant"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings"
        self.session = requests.Session()
        
        # Статистика
        self.stats = {
            'total_points': 0,
            'successful_uploads': 0,
            'failed_uploads': 0,
            'upload_time': 0,
            'collection_recreated': False
        }
    
    def test_qdrant_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        try:
            response = self.session.get(f"{self.qdrant_url}/collections", timeout=10)
            if response.status_code == 200:
                logger.info(f"✅ Подключение к Qdrant установлено: {self.qdrant_url}")
                return True
            else:
                logger.error(f"❌ Ошибка подключения к Qdrant: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к Qdrant: {e}")
            return False
    
    def get_collection_info(self) -> Optional[Dict]:
        """Получить информацию о коллекции"""
        try:
            response = self.session.get(f"{self.qdrant_url}/collections/{self.collection_name}")
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"⚠️ Коллекция {self.collection_name} не найдена")
                return None
        except Exception as e:
            logger.error(f"❌ Ошибка получения информации о коллекции: {e}")
            return None
    
    def delete_collection(self) -> bool:
        """Удалить существующую коллекцию"""
        try:
            response = self.session.delete(f"{self.qdrant_url}/collections/{self.collection_name}")
            if response.status_code == 200:
                logger.info(f"🗑️ Коллекция {self.collection_name} удалена")
                self.stats['collection_recreated'] = True
                return True
            else:
                logger.warning(f"⚠️ Не удалось удалить коллекцию: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка удаления коллекции: {e}")
            return False
    
    def create_collection(self, vector_size: int = 312, distance: str = "Cosine") -> bool:
        """Создать новую коллекцию"""
        try:
            collection_config = {
                "vectors": {
                    "size": vector_size,
                    "distance": distance
                }
            }
            
            response = self.session.put(
                f"{self.qdrant_url}/collections/{self.collection_name}",
                json=collection_config,
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"✅ Коллекция {self.collection_name} создана (размер вектора: {vector_size}, расстояние: {distance})")
                return True
            else:
                logger.error(f"❌ Ошибка создания коллекции: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Ошибка создания коллекции: {e}")
            return False
    
    def find_latest_json_file(self, upload_dir: str = "scripts/upload") -> Optional[str]:
        """Найти последний JSON файл в папке upload"""
        try:
            upload_path = Path(upload_dir)
            if not upload_path.exists():
                logger.error(f"❌ Папка {upload_dir} не существует")
                return None
            
            # Найти все JSON файлы
            json_files = list(upload_path.glob("*.json"))
            if not json_files:
                logger.error(f"❌ JSON файлы не найдены в папке {upload_dir}")
                return None
            
            # Сортировать по времени модификации (последний первый)
            latest_file = max(json_files, key=lambda f: f.stat().st_mtime)
            
            logger.info(f"📁 Найден последний JSON файл: {latest_file.name}")
            logger.info(f"📅 Время модификации: {datetime.fromtimestamp(latest_file.stat().st_mtime)}")
            logger.info(f"📊 Размер файла: {latest_file.stat().st_size / 1024 / 1024:.2f} MB")
            
            return str(latest_file)
            
        except Exception as e:
            logger.error(f"❌ Ошибка поиска JSON файла: {e}")
            return None
    
    def load_embeddings_from_file(self, file_path: str) -> Optional[List[Dict]]:
        """Загрузить эмбеддинги из JSON файла"""
        try:
            logger.info(f"📖 Загружаем эмбеддинги из файла: {file_path}")
            
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Проверяем разные форматы JSON файлов
            embeddings = None
            
            if isinstance(data, list):
                # Простой список эмбеддингов
                embeddings = data
                logger.info(f"✅ Загружено {len(embeddings)} эмбеддингов (простой список)")
                
            elif isinstance(data, dict):
                # Структурированный файл с метаданными
                if 'embeddings' in data:
                    embeddings = data['embeddings']
                    logger.info(f"✅ Загружено {len(embeddings)} эмбеддингов (из поля 'embeddings')")
                elif 'data' in data:
                    embeddings = data['data']
                    logger.info(f"✅ Загружено {len(embeddings)} эмбеддингов (из поля 'data')")
                elif 'results' in data:
                    embeddings = data['results']
                    logger.info(f"✅ Загружено {len(embeddings)} эмбеддингов (из поля 'results')")
                else:
                    # Ищем первый список в структуре
                    for key, value in data.items():
                        if isinstance(value, list) and len(value) > 0:
                            # Проверяем, что это список эмбеддингов
                            first_item = value[0]
                            if isinstance(first_item, dict) and ('vector' in first_item or 'embedding' in first_item):
                                embeddings = value
                                logger.info(f"✅ Загружено {len(embeddings)} эмбеддингов (из поля '{key}')")
                                break
            
            if embeddings is None:
                logger.error("❌ Неверный формат JSON файла: не найден список эмбеддингов")
                return None
            
            self.stats['total_points'] = len(embeddings)
            return embeddings
                
        except json.JSONDecodeError as e:
            logger.error(f"❌ Ошибка парсинга JSON: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки файла: {e}")
            return None
    
    def upload_embeddings_batch(self, embeddings: List[Dict], batch_size: int = 100) -> bool:
        """Загрузить эмбеддинги батчами"""
        try:
            total_batches = (len(embeddings) + batch_size - 1) // batch_size
            logger.info(f"📤 Начинаем загрузку {len(embeddings)} эмбеддингов батчами по {batch_size}")
            
            for i in range(0, len(embeddings), batch_size):
                batch = embeddings[i:i + batch_size]
                batch_num = i // batch_size + 1
                
                logger.info(f"📦 Загружаем батч {batch_num}/{total_batches} ({len(batch)} эмбеддингов)")
                
                # Подготавливаем данные для Qdrant
                points = []
                for embedding in batch:
                    # Извлекаем данные из разных возможных полей
                    point_id = embedding.get("id", embedding.get("chunk_id", 0))
                    vector = embedding.get("vector", embedding.get("embedding", []))
                    
                    # Формируем payload из доступных данных
                    payload = {}
                    
                    # Если есть готовый payload, используем его
                    if "payload" in embedding:
                        payload = embedding["payload"]
                    else:
                        # Формируем payload из метаданных
                        metadata = embedding.get("metadata", {})
                        payload = {
                            "product_id": metadata.get("product_id", 0),
                            "chunk_text": metadata.get("chunk_text", ""),
                            "embedding_type": embedding.get("embedding_type", "unknown"),
                            "generated_at": embedding.get("generated_at", ""),
                            "model_name": embedding.get("model_name", ""),
                            "dimensions": embedding.get("dimensions", len(vector))
                        }
                    
                    point = {
                        "id": point_id,
                        "vector": vector,
                        "payload": payload
                    }
                    points.append(point)
                
                # Загружаем батч в Qdrant
                response = self.session.put(
                    f"{self.qdrant_url}/collections/{self.collection_name}/points",
                    json={"points": points},
                    timeout=60
                )
                
                if response.status_code == 200:
                    self.stats['successful_uploads'] += len(batch)
                    logger.info(f"✅ Батч {batch_num} загружен успешно")
                else:
                    self.stats['failed_uploads'] += len(batch)
                    logger.error(f"❌ Ошибка загрузки батча {batch_num}: {response.status_code} - {response.text}")
                    return False
                
                # Небольшая пауза между батчами
                time.sleep(0.1)
            
            logger.info(f"🎉 Все эмбеддинги загружены успешно!")
            return True
            
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки эмбеддингов: {e}")
            return False
    
    def verify_upload(self) -> bool:
        """Проверить успешность загрузки"""
        try:
            response = self.session.get(f"{self.qdrant_url}/collections/{self.collection_name}")
            if response.status_code == 200:
                collection_info = response.json()
                points_count = collection_info.get("result", {}).get("points_count", 0)
                
                logger.info(f"📊 Коллекция {self.collection_name}: {points_count} точек")
                
                if points_count == self.stats['total_points']:
                    logger.info("✅ Загрузка прошла успешно - количество точек совпадает")
                    return True
                else:
                    logger.warning(f"⚠️ Несоответствие: ожидалось {self.stats['total_points']}, загружено {points_count}")
                    return False
            else:
                logger.error(f"❌ Ошибка проверки коллекции: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Ошибка проверки загрузки: {e}")
            return False
    
    def print_stats(self):
        """Вывести статистику загрузки"""
        print("\n" + "="*60)
        print("📊 СТАТИСТИКА ЗАГРУЗКИ")
        print("="*60)
        print(f"📁 Всего точек в файле: {self.stats['total_points']}")
        print(f"✅ Успешно загружено: {self.stats['successful_uploads']}")
        print(f"❌ Ошибок загрузки: {self.stats['failed_uploads']}")
        print(f"⏱️  Время загрузки: {self.stats['upload_time']:.2f}s")
        print(f"🔄 Коллекция пересоздана: {'Да' if self.stats['collection_recreated'] else 'Нет'}")
        
        if self.stats['total_points'] > 0:
            success_rate = (self.stats['successful_uploads'] / self.stats['total_points']) * 100
            print(f"📈 Процент успеха: {success_rate:.1f}%")
        
        print("="*60)

def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Загрузка эмбеддингов в Qdrant из JSON файлов')
    parser.add_argument('--upload-dir', default='scripts/upload', help='Папка с JSON файлами')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--collection-name', default='product_embeddings', help='Имя коллекции')
    parser.add_argument('--batch-size', type=int, default=100, help='Размер батча для загрузки')
    parser.add_argument('--vector-size', type=int, default=312, help='Размер вектора')
    parser.add_argument('--distance', default='Cosine', help='Метрика расстояния')
    parser.add_argument('--recreate-collection', action='store_true', help='Пересоздать коллекцию')
    parser.add_argument('--verify-only', action='store_true', help='Только проверить существующую коллекцию')
    
    args = parser.parse_args()
    
    # Создаем загрузчик
    uploader = QdrantUploader(args.qdrant_url)
    uploader.collection_name = args.collection_name
    
    print("🚀 ЗАГРУЗКА ЭМБЕДДИНГОВ В QDRANT")
    print("="*60)
    
    # Проверяем подключение к Qdrant
    if not uploader.test_qdrant_connection():
        logger.error("❌ Не удалось подключиться к Qdrant")
        return
    
    # Если только проверка
    if args.verify_only:
        collection_info = uploader.get_collection_info()
        if collection_info:
            points_count = collection_info.get("result", {}).get("points_count", 0)
            print(f"📊 Коллекция {args.collection_name}: {points_count} точек")
        return
    
    # Находим последний JSON файл
    json_file = uploader.find_latest_json_file(args.upload_dir)
    if not json_file:
        logger.error("❌ JSON файл не найден")
        return
    
    # Загружаем эмбеддинги из файла
    embeddings = uploader.load_embeddings_from_file(json_file)
    if not embeddings:
        logger.error("❌ Не удалось загрузить эмбеддинги")
        return
    
    # Проверяем существующую коллекцию
    collection_info = uploader.get_collection_info()
    if collection_info and args.recreate_collection:
        logger.info("🔄 Пересоздаем коллекцию...")
        uploader.delete_collection()
        uploader.create_collection(args.vector_size, args.distance)
    elif not collection_info:
        logger.info("🆕 Создаем новую коллекцию...")
        uploader.create_collection(args.vector_size, args.distance)
    else:
        logger.info("📝 Используем существующую коллекцию")
    
    # Загружаем эмбеддинги
    start_time = time.time()
    success = uploader.upload_embeddings_batch(embeddings, args.batch_size)
    uploader.stats['upload_time'] = time.time() - start_time
    
    if success:
        # Проверяем загрузку
        uploader.verify_upload()
        logger.info("🎉 Загрузка завершена успешно!")
    else:
        logger.error("❌ Загрузка завершена с ошибками")
    
    # Выводим статистику
    uploader.print_stats()

if __name__ == "__main__":
    main()
