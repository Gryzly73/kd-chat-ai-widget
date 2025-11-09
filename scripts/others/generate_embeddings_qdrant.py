#!/usr/bin/env python3
"""
Скрипт для формирования эмбедингов с интеграцией Qdrant векторной базы данных
Использование: python generate_embeddings_qdrant.py [--limit N] [--batch-size N] [--dry-run] [--qdrant-url URL]
"""

import os
import sys
import asyncio
import argparse
import json
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
import re
import requests
import time

# Добавить путь к backend для импорта AI сервиса
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

# Добавить путь к scripts для импорта универсального сервиса
scripts_path = os.path.dirname(__file__)
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

# Импорты
import pymysql
from pymysql.cursors import DictCursor
from backend.app.services.ai_service import AIService
from backend.app.schemas.prompt import Prompt
from scripts.core.universal_embedding_service import UniversalEmbeddingService, EmbeddingMethod

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('embeddings_qdrant_generation.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class QdrantClient:
    """Клиент для работы с Qdrant векторной базой данных"""
    
    def __init__(self, url: str = "http://localhost:6333"):
        self.url = url.rstrip('/')
        self.collection_name = "product_embeddings"
        
    def test_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        try:
            response = requests.get(f"{self.url}/collections", timeout=5)
            if response.status_code == 200:
                logger.info(f"✅ Подключение к Qdrant установлено: {self.url}")
                return True
            else:
                logger.error(f"❌ Qdrant недоступен: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к Qdrant: {e}")
            return False
    
    def create_collection(self) -> bool:
        """Создать коллекцию в Qdrant"""
        try:
            # Получаем конфигурацию от универсального сервиса эмбеддингов
            embedding_service = UniversalEmbeddingService()
            qdrant_config = embedding_service.get_qdrant_config()
            
            collection_config = {
                "vectors": {
                    "size": qdrant_config["vector_size"],
                    "distance": qdrant_config["distance"]
                }
            }
            
            response = requests.put(
                f"{self.url}/collections/{self.collection_name}",
                json=collection_config,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"[SUCCESS] Коллекция '{self.collection_name}' создана с размером вектора {qdrant_config['vector_size']}")
                return True
            elif response.status_code == 409:
                logger.info(f"[INFO] Коллекция '{self.collection_name}' уже существует (размер вектора: {qdrant_config['vector_size']})")
                return True
            else:
                logger.error(f"[ERROR] Ошибка создания коллекции: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Ошибка создания коллекции: {e}")
            return False
    
    def insert_embeddings(self, embeddings: List[Dict[str, Any]]) -> bool:
        """Вставить эмбединги в Qdrant"""
        try:
            points = []
            for emb in embeddings:
                point = {
                    "id": emb['chunk_id'],
                    "vector": emb['embedding'],
                    "payload": {
                        "product_id": emb['metadata']['product_id'],
                        "field_name": emb['metadata']['field_name'],
                        "chunk_index": emb['metadata']['chunk_index'],
                        "chunk_text": emb['metadata'].get('chunk_text', ''),
                        "generated_at": emb['generated_at'],
                        "embedding_type": emb.get('embedding_type', 'hash_based')
                    }
                }
                points.append(point)
            
            data = {
                "points": points
            }
            
            response = requests.put(
                f"{self.url}/collections/{self.collection_name}/points",
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"✅ Вставлено {len(points)} эмбедингов в Qdrant")
                return True
            else:
                logger.error(f"❌ Ошибка вставки в Qdrant: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Ошибка вставки в Qdrant: {e}")
            return False
    
    def search_similar(self, query_vector: List[float], limit: int = 10) -> List[Dict[str, Any]]:
        """Поиск похожих эмбедингов"""
        try:
            search_data = {
                "vector": query_vector,
                "limit": limit,
                "with_payload": True
            }
            
            response = requests.post(
                f"{self.url}/collections/{self.collection_name}/points/search",
                json=search_data,
                timeout=10
            )
            
            if response.status_code == 200:
                results = response.json()
                logger.info(f"🔍 Найдено {len(results)} похожих товаров")
                return results
            else:
                logger.error(f"❌ Ошибка поиска в Qdrant: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"❌ Ошибка поиска в Qdrant: {e}")
            return []
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Получить информацию о коллекции"""
        try:
            response = requests.get(
                f"{self.url}/collections/{self.collection_name}",
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"❌ Ошибка получения информации о коллекции: {response.status_code}")
                return {}
                
        except Exception as e:
            logger.error(f"❌ Ошибка получения информации о коллекции: {e}")
            return {}

class EmbeddingGeneratorQdrant:
    """Генератор эмбедингов с интеграцией Qdrant"""
    
    def __init__(self, qdrant_url: str = "http://localhost:8000"):
        self.ai_service = AIService()
        self.universal_embedding_service = UniversalEmbeddingService()
        self.qdrant = QdrantClient(qdrant_url)
        
        self.db_config = {
            'host': 'localhost',
            'port': 3306,
            'user': 'root',
            'password': 'kultura_password',
            'database': 'kultura',
            'charset': 'utf8mb4',
            'cursorclass': DictCursor
        }
        self.connection = None
        
        # Настройки чанкинга
        self.chunk_size = 1000  # Максимальный размер чанка в символах
        self.chunk_overlap = 200  # Перекрытие между чанками
        
        # Статистика
        self.stats = {
            'total_products': 0,
            'processed_products': 0,
            'total_chunks': 0,
            'successful_chunks': 0,
            'failed_chunks': 0,
            'qdrant_inserted': 0,
            'ai_embeddings': 0,
            'hash_fallbacks': 0,
            'start_time': None,
            'end_time': None
        }
    
    async def connect_to_database(self) -> bool:
        """Подключиться к базе данных MySQL"""
        try:
            self.connection = pymysql.connect(**self.db_config)
            logger.info("✅ Подключение к базе данных MySQL установлено")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к базе данных: {e}")
            return False
    
    def close_database_connection(self):
        """Закрыть соединение с базой данных"""
        if self.connection:
            self.connection.close()
            logger.info("🔌 Соединение с базой данных закрыто")
    
    def get_products(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Получить список товаров из таблицы catalog"""
        try:
            with self.connection.cursor() as cursor:
                query = """
                SELECT id, name, short 
                FROM catalog 
                WHERE name IS NOT NULL 
                ORDER BY id
                """
                if limit:
                    query += f" LIMIT {limit}"
                
                cursor.execute(query)
                products = cursor.fetchall()
                
                logger.info(f"📦 Получено {len(products)} товаров из базы данных")
                return products
                
        except Exception as e:
            logger.error(f"❌ Ошибка получения товаров: {e}")
            return []
    
    def clean_text(self, text: str) -> str:
        """Очистить текст от лишних символов и нормализовать"""
        if not text:
            return ""
        
        # Удаляем HTML теги
        text = re.sub(r'<[^>]+>', '', text)
        
        # Удаляем лишние пробелы и переносы строк
        text = re.sub(r'\s+', ' ', text)
        
        # Удаляем специальные символы, оставляем только буквы, цифры, пробелы и пунктуацию
        text = re.sub(r'[^\w\s\.,!?;:\-\(\)]', '', text)
        
        return text.strip()
    
    def split_text_into_chunks(self, text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
        """Разделить текст на чанки с перекрытием"""
        if not text:
            return []
        
        chunk_size = chunk_size or self.chunk_size
        overlap = overlap or self.chunk_overlap
        
        # Если текст меньше размера чанка, возвращаем как есть
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Если это не последний чанк, ищем место для разрыва
            if end < len(text):
                # Ищем ближайший пробел или знак препинания
                break_point = text.rfind(' ', start, end)
                if break_point == -1:
                    break_point = text.rfind('.', start, end)
                if break_point == -1:
                    break_point = text.rfind(',', start, end)
                if break_point == -1:
                    break_point = end
                
                end = break_point
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Переходим к следующему чанку с учетом перекрытия
            start = max(start + chunk_size - overlap, end)
        
        return chunks
    
    def create_chunks_for_product(self, product: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Создать чанки для товара из объединенных полей name и short"""
        chunks = []
        product_id = product['id']
        
        # Объединяем name и short в одно поле
        name = (product.get('name') or '').strip()
        short = (product.get('short') or '').strip()
        
        # Создаем объединенный текст
        combined_text = ""
        if name and short:
            combined_text = f"Наименование товара - {name}, описание товара - {short}"
        elif name:
            combined_text = f"Наименование товара - {name}"
        elif short:
            combined_text = f"Описание товара - {short}"
        
        if not combined_text:
            return chunks
        
        # Очищаем текст
        cleaned_text = self.clean_text(combined_text)
        if not cleaned_text:
            return chunks
        
        # Разделяем на чанки
        text_chunks = self.split_text_into_chunks(cleaned_text)
        
        for i, chunk_text in enumerate(text_chunks):
            chunk_data = {
                'product_id': product_id,
                'field_name': 'combined',  # Объединенное поле
                'chunk_index': i,
                'chunk_text': chunk_text,
                'chunk_length': len(chunk_text),
                'metadata': {
                    'product_id': product_id,
                    'field_name': 'combined',
                    'chunk_index': i,
                    'total_chunks': len(text_chunks),
                    'original_name_length': len(name),
                    'original_short_length': len(short),
                    'combined_text_length': len(combined_text),
                    'chunk_text': chunk_text,
                    'chunk_length': len(chunk_text)
                }
            }
            chunks.append(chunk_data)
        
        return chunks
    
    def generate_hash_based_embedding(self, text: str, size: int = 1536) -> List[float]:
        """Генерирует псевдо-эмбединг на основе хеша текста"""
        import hashlib
        import struct
        
        # Создаем хеш текста
        text_hash = hashlib.sha256(text.encode('utf-8')).digest()
        
        # Генерируем вектор на основе хеша
        embedding = []
        for i in range(size):
            # Берем байты из хеша циклически
            byte_index = i % len(text_hash)
            hash_bytes = text_hash[byte_index:byte_index + 4]
            if len(hash_bytes) < 4:
                hash_bytes = hash_bytes + text_hash[:4-len(hash_bytes)]
            
            # Конвертируем в float
            hash_int = struct.unpack('>I', hash_bytes)[0]
            # Нормализуем к диапазону [-1, 1]
            normalized = (hash_int / 0xFFFFFFFF) * 2 - 1
            embedding.append(normalized)
        
        return embedding
    
    async def generate_embedding_for_chunk(self, chunk_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Сгенерировать эмбединг для чанка через универсальный сервис"""
        try:
            chunk_text = chunk_data['chunk_text']
            logger.info(f"[CHUNK] Текст для товара {chunk_data['product_id']}: '{chunk_text[:100]}...'")
            logger.info(f"[CHUNK] Длина текста: {len(chunk_text)} символов")
            
            # Используем универсальный сервис эмбеддингов
            logger.info(f"[EMBEDDING] Генерируем эмбединг через {self.universal_embedding_service.primary_method.value}...")
            
            embedding_result = await self.universal_embedding_service.generate_embedding(chunk_text)
            
            logger.info(f"[EMBEDDING] Успешно сгенерирован эмбединг:")
            logger.info(f"   Метод: {embedding_result.method.value}")
            logger.info(f"   Размер: {embedding_result.dimensions} измерений")
            logger.info(f"   Время: {embedding_result.generation_time:.3f}s")
            logger.info(f"   Первые 5 значений: {embedding_result.embedding[:5]}")
            
            # Обновляем статистику
            if embedding_result.method == EmbeddingMethod.SENTENCE_TRANSFORMERS:
                self.stats['ai_embeddings'] += 1
            elif embedding_result.method == EmbeddingMethod.HASH_FALLBACK:
                self.stats['hash_fallbacks'] += 1
            
            # Создаем числовой ID для совместимости с Qdrant
            numeric_id = int(f"{chunk_data['product_id']}{chunk_data['chunk_index']:03d}")
            
            result = {
                'chunk_id': numeric_id,
                'embedding': embedding_result.embedding,
                'metadata': chunk_data['metadata'],
                'generated_at': datetime.now().isoformat(),
                'embedding_type': embedding_result.method.value,
                'model_name': embedding_result.model_name,
                'dimensions': embedding_result.dimensions,
                'generation_time': embedding_result.generation_time,
                'raw_response': f"{embedding_result.method.value} embedding for text: {chunk_text[:100]}..."
            }
            
            logger.info(f"[SUCCESS] Эмбединг сгенерирован для чанка {result['chunk_id']}")
            return result
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации эмбединга для чанка {chunk_data.get('product_id', 'unknown')}: {e}")
            return None
    
    async def process_product(self, product: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Обработать один товар и создать эмбединги для всех его чанков"""
        logger.info(f"🔄 Обработка товара ID: {product['id']} - {product.get('name', 'Без названия')[:50]}...")
        
        # Создаем чанки для товара
        chunks = self.create_chunks_for_product(product)
        logger.info(f"📝 Создано {len(chunks)} чанков для товара {product['id']}")
        
        embeddings = []
        
        # Генерируем эмбединги для каждого чанка
        for chunk in chunks:
            embedding = await self.generate_embedding_for_chunk(chunk)
            if embedding:
                embeddings.append(embedding)
                self.stats['successful_chunks'] += 1
            else:
                self.stats['failed_chunks'] += 1
            
            self.stats['total_chunks'] += 1
        
        logger.info(f"✅ Обработано {len(embeddings)} эмбедингов для товара {product['id']}")
        return embeddings
    
    def save_embeddings_to_file(self, embeddings: List[Dict[str, Any]], filename: str):
        """Сохранить эмбединги в JSON файл"""
        try:
            # Создаем копию статистики и конвертируем datetime в строки
            stats_copy = self.stats.copy()
            if stats_copy.get('start_time'):
                stats_copy['start_time'] = stats_copy['start_time'].isoformat()
            if stats_copy.get('end_time'):
                stats_copy['end_time'] = stats_copy['end_time'].isoformat()
            
            data = {
                'metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'total_embeddings': len(embeddings),
                    'stats': stats_copy
                },
                'embeddings': embeddings
            }
            
            # Создаем каталог database если его нет
            import os
            os.makedirs('database', exist_ok=True)
            
            # Полный путь к файлу в каталоге database
            full_path = os.path.join('database', filename)
            
            with open(full_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"💾 Эмбединги сохранены в файл: {full_path}")
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения эмбедингов: {e}")
    
    async def run(self, limit: Optional[int] = None, batch_size: int = 10, dry_run: bool = False, use_qdrant: bool = True):
        """Основная функция запуска генерации эмбедингов"""
        logger.info("🚀 Запуск генерации эмбедингов с Qdrant")
        self.stats['start_time'] = datetime.now()
        
        # Проверяем подключение к Qdrant
        if use_qdrant:
            if not self.qdrant.test_connection():
                logger.warning("⚠️ Qdrant недоступен, работаем только с файлами")
                use_qdrant = False
            else:
                # Создаем коллекцию
                if not self.qdrant.create_collection():
                    logger.warning("⚠️ Не удалось создать коллекцию в Qdrant")
                    use_qdrant = False
        
        # Подключаемся к базе данных
        if not await self.connect_to_database():
            return
        
        try:
            # Получаем товары
            products = self.get_products(limit)
            if not products:
                logger.warning("⚠️ Товары не найдены")
                return
            
            self.stats['total_products'] = len(products)
            
            if dry_run:
                logger.info("🔍 DRY RUN - анализ без генерации эмбедингов")
                total_chunks = 0
                for product in products:
                    chunks = self.create_chunks_for_product(product)
                    total_chunks += len(chunks)
                    logger.info(f"Товар {product['id']}: {len(chunks)} чанков")
                
                logger.info(f"📊 Всего будет создано {total_chunks} чанков для {len(products)} товаров")
                return
            
            # Обрабатываем товары батчами
            all_embeddings = []
            
            for i in range(0, len(products), batch_size):
                batch = products[i:i + batch_size]
                logger.info(f"📦 Обработка батча {i//batch_size + 1}/{(len(products)-1)//batch_size + 1}")
                
                batch_embeddings = []
                for product in batch:
                    embeddings = await self.process_product(product)
                    batch_embeddings.extend(embeddings)
                    all_embeddings.extend(embeddings)
                    self.stats['processed_products'] += 1
                
                # Сохраняем в Qdrant
                if use_qdrant and batch_embeddings:
                    if self.qdrant.insert_embeddings(batch_embeddings):
                        self.stats['qdrant_inserted'] += len(batch_embeddings)
                
                # Небольшая пауза между батчами
                await asyncio.sleep(0.1)
            
            # Сохраняем результаты в файл
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"embeddings_qdrant_{timestamp}.json"
            self.save_embeddings_to_file(all_embeddings, filename)
            
            # Показываем статистику Qdrant
            if use_qdrant:
                collection_info = self.qdrant.get_collection_info()
                if collection_info:
                    logger.info(f"📊 Статистика коллекции Qdrant: {collection_info.get('points_count', 'N/A')} точек")
            
        finally:
            self.close_database_connection()
        
        self.stats['end_time'] = datetime.now()
        self.print_final_stats()
    
    def print_final_stats(self):
        """Вывести финальную статистику"""
        duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        
        logger.info("="*80)
        logger.info("ФИНАЛЬНАЯ СТАТИСТИКА")
        logger.info("="*80)
        logger.info(f"Всего товаров: {self.stats['total_products']}")
        logger.info(f"Обработано товаров: {self.stats['processed_products']}")
        logger.info(f"Всего чанков: {self.stats['total_chunks']}")
        logger.info(f"Успешных эмбедингов: {self.stats['successful_chunks']}")
        logger.info(f"Неудачных эмбедингов: {self.stats['failed_chunks']}")
        logger.info(f"Вставлено в Qdrant: {self.stats['qdrant_inserted']}")
        logger.info(f"Время выполнения: {duration:.2f} секунд")
        
        # Информация о методе эмбеддингов
        logger.info(f"\nМетод эмбеддингов: {self.universal_embedding_service.primary_method.value}")
        logger.info(f"AI эмбединги: {self.stats['ai_embeddings']}")
        logger.info(f"Hash fallback: {self.stats['hash_fallbacks']}")
        
        if self.stats['total_chunks'] > 0:
            success_rate = (self.stats['successful_chunks'] / self.stats['total_chunks']) * 100
            logger.info(f"Процент успеха: {success_rate:.1f}%")
        
        logger.info("="*80)

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Генерация эмбедингов для товаров каталога с Qdrant')
    parser.add_argument('--limit', type=int, help='Ограничить количество товаров для обработки')
    parser.add_argument('--batch-size', type=int, default=10, help='Размер батча для обработки')
    parser.add_argument('--dry-run', action='store_true', help='Только анализ без генерации эмбедингов')
    parser.add_argument('--qdrant-url', default='http://localhost:8000', help='URL Qdrant сервера')
    parser.add_argument('--no-qdrant', action='store_true', help='Не использовать Qdrant, только файлы')
    
    args = parser.parse_args()
    
    generator = EmbeddingGeneratorQdrant(qdrant_url=args.qdrant_url)
    await generator.run(
        limit=args.limit,
        batch_size=args.batch_size,
        dry_run=args.dry_run,
        use_qdrant=not args.no_qdrant
    )

if __name__ == "__main__":
    asyncio.run(main())
