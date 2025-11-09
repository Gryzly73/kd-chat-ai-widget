#!/usr/bin/env python3
"""
Скрипт для генерации эмбеддингов через YandexGPT Embeddings API
Использование: python generate_embeddings_yandex.py [--limit N] [--batch-size N] [--dry-run] [--qdrant-url URL]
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
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()

# Добавить путь к backend для импорта AI сервиса
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

# Добавить путь к scripts для импорта универсального сервиса
scripts_path = os.path.join(os.path.dirname(__file__), '..')
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

# Импорты
import pymysql
from pymysql.cursors import DictCursor
from backend.app.services.ai_service import AIService
from backend.app.schemas.prompt import Prompt

class QdrantClient:
    """Простой клиент для работы с Qdrant"""
    
    def __init__(self, url: str = "http://localhost:6333"):
        self.url = url.rstrip('/')
        self.collection_name = "product_embeddings_yandex"
    
    def test_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        try:
            response = requests.get(f"{self.url}/collections", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def create_collection(self, vector_size: int = 256) -> bool:
        """Создать коллекцию"""
        try:
            # Удаляем существующую коллекцию если есть
            try:
                requests.delete(f"{self.url}/collections/{self.collection_name}")
            except:
                pass
            
            collection_config = {
                "vectors": {
                    "size": vector_size,
                    "distance": "Cosine"
                }
            }
            
            response = requests.put(
                f"{self.url}/collections/{self.collection_name}",
                json=collection_config,
                timeout=10
            )
            
            return response.status_code == 200
        except:
            return False
    
    def insert_points(self, points: List[Dict]) -> bool:
        """Вставить точки"""
        try:
            payload = {"points": points}
            response = requests.put(
                f"{self.url}/collections/{self.collection_name}/points",
                json=payload,
                timeout=30
            )
            return response.status_code == 200
        except:
            return False

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('embeddings_yandex_generation.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class YandexGPTEmbeddingGenerator:
    """Генератор эмбеддингов через YandexGPT API"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.ai_service = AIService()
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
        self.chunk_size = 1000
        self.chunk_overlap = 200
        
        # Статистика
        self.stats = {
            'total_products': 0,
            'processed_products': 0,
            'total_chunks': 0,
            'successful_chunks': 0,
            'failed_chunks': 0,
            'qdrant_inserted': 0,
            'yandex_embeddings': 0,
            'duplicates_found': 0,
            'unique_products': 0,
            'start_time': None,
            'end_time': None
        }
    
    def remove_duplicates_by_name(self, products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Удалить дубликаты по полю name, оставляя товар с минимальным ID"""
        seen_names = {}
        duplicates = []
        products_without_name = []
        
        logger.info(f"[FILTER] Начинаем фильтрацию {len(products)} товаров по полю 'name'...")
        
        for product in products:
            name = product.get('name', '').strip().lower()
            product_id = product.get('id')
            
            if not name:
                # Товары без названия пропускаем
                products_without_name.append(product)
                logger.warning(f"[SKIP] Товар ID {product_id} без названия - пропущен")
                continue
            
            if name not in seen_names:
                # Первое вхождение - сохраняем
                seen_names[name] = product
            else:
                # Дубликат найден
                existing_product = seen_names[name]
                existing_id = existing_product.get('id')
                existing_name = existing_product.get('name')
                
                # Оставляем товар с минимальным ID
                if product_id < existing_id:
                    # Новый товар имеет меньший ID - заменяем
                    logger.info(f"[DUPLICATE] ID {product_id} заменяет ID {existing_id} (минимальный ID)")
                    seen_names[name] = product
                    # Замененный товар добавляем в дубликаты
                    duplicates.append({
                        'duplicate_id': existing_id,
                        'duplicate_name': existing_name,
                        'original_id': product_id,
                        'original_name': product.get('name')
                    })
                else:
                    # Текущий товар сохраняется, новый удаляется как дубликат
                    logger.info(f"[DUPLICATE] ID {product_id} дублирует ID {existing_id} - удален")
                    duplicates.append({
                        'duplicate_id': product_id,
                        'duplicate_name': product.get('name'),
                        'original_id': existing_id,
                        'original_name': existing_name
                    })
        
        # Сохраняем статистику
        self.stats['duplicates_found'] = len(duplicates)
        self.stats['unique_products'] = len(seen_names)
        self.stats['products_without_name'] = len(products_without_name)
        self.stats['duplicates_list'] = duplicates
        
        unique_products = list(seen_names.values())
        
        # Улучшенное логирование
        logger.info(f"\n{'='*60}")
        logger.info(f"[STATS] Результаты фильтрации дубликатов:")
        logger.info(f"   Всего товаров загружено: {len(products)}")
        logger.info(f"   Товаров без названия: {len(products_without_name)}")
        logger.info(f"   Дубликатов найдено: {len(duplicates)}")
        logger.info(f"   Уникальных товаров: {len(unique_products)}")
        logger.info(f"{'='*60}\n")
        
        if duplicates:
            logger.info(f"[DUPLICATES] Примеры дубликатов (первые 10):")
            for dup in duplicates[:10]:
                logger.info(f"   ❌ ID {dup['duplicate_id']:>6} '{dup['duplicate_name']}' → сохранен ID {dup['original_id']:>6}")
        
        if len(duplicates) > 10:
            logger.info(f"[DUPLICATES] ... и еще {len(duplicates) - 10} дубликатов")
        
        # Дополнительная информация: показываем что попадет в базу
        logger.info(f"[INFO] В векторную базу попадет: {len(unique_products)} уникальных товаров")
        if unique_products:
            logger.info(f"[INFO] Примеры товаров, которые попадут в базу:")
            for product in unique_products[:5]:
                logger.info(f"   ✅ ID {product['id']:>6}: '{product.get('name', 'Без названия')}'")
        
        return unique_products
    
    async def connect_to_database(self) -> bool:
        """Подключиться к базе данных MySQL"""
        try:
            self.connection = pymysql.connect(**self.db_config)
            logger.info("[SUCCESS] Подключение к базе данных MySQL установлено")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к MySQL: {e}")
            return False
    
    def close_database_connection(self):
        """Закрыть подключение к базе данных"""
        if self.connection:
            self.connection.close()
            logger.info("[INFO] Подключение к базе данных закрыто")
    
    def create_chunks_for_product(self, product: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Создать чанки для товара с комбинированным полем (name + short + text)"""
        chunks = []
        
        # Получаем все поля
        product_name = product.get('name', '')
        product_short = product.get('short', '')
        product_text = product.get('text', '')
        
        if not product_name:
            logger.warning(f"[WARN] Товар {product['id']} не имеет названия")
            return chunks
        
        # Создаем комбинированный текст для гибридного поиска
        combined_text = f"Наименование товара: {product_name}"
        
        if product_short:
            combined_text += f"\nКраткое описание: {product_short}"
        
        if product_text:
            # Ограничиваем длину полного описания
            text_preview = product_text[:500] if len(product_text) > 500 else product_text
            combined_text += f"\nПолное описание: {text_preview}"
        
        # Создаем один чанк с комбинированным текстом
        chunk = {
            'chunk_text': combined_text,
            'chunk_index': 0,
            'product_id': product['id'],
            'metadata': {
                'product_id': product['id'],
                'field_name': 'combined',
                'chunk_index': 0,
                'total_chunks': 1,
                'product_name': product_name,
                'product_short': product_short,
                'product_text': product_text,
                'original_text_length': len(combined_text),
                'hybrid_search_ready': True  # Флаг для гибридного поиска
            }
        }
        chunks.append(chunk)
        
        return chunks
    
    async def generate_yandex_embedding(self, chunk_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Сгенерировать эмбединг через YandexGPT API"""
        try:
            chunk_text = chunk_data['chunk_text']
            logger.info(f"[CHUNK] Текст для товара {chunk_data['product_id']}: '{chunk_text[:100]}...'")
            logger.info(f"[CHUNK] Длина текста: {len(chunk_text)} символов")
            
            # Пробуем использовать YandexGPT напрямую
            logger.info(f"[EMBEDDING] Генерируем эмбединг через YandexGPT API...")
            
            try:
                # Используем YandexGPT API напрямую
                api_key = os.getenv("YANDEX_GPT_API_KEY")
                folder_id = os.getenv("YANDEX_GPT_FOLDER_ID")
                
                if not api_key or not folder_id:
                    raise Exception("YANDEX_GPT_API_KEY или YANDEX_GPT_FOLDER_ID не настроены")
                
                # Вызов YandexGPT Embeddings API (правильный формат)
                model_uri = f"emb://{folder_id}/text-search-doc/latest"
                response = requests.post(
                    "https://llm.api.cloud.yandex.net/foundationModels/v1/textEmbedding",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "modelUri": model_uri,
                        "text": chunk_text
                    },
                    timeout=30,
                    proxies={"http": None, "https": None}  # Отключаем прокси
                )
                
                if response.status_code == 200:
                    data = response.json()
                    embedding_vector = data.get("embedding", [])
                    embedding_type = 'yandex_gpt'
                    self.stats['yandex_embeddings'] += 1
                    
                    logger.info(f"[EMBEDDING] Успешно сгенерирован YandexGPT эмбединг:")
                    logger.info(f"   Размер: {len(embedding_vector)} измерений")
                    logger.info(f"   Первые 5 значений: {embedding_vector[:5]}")
                    
                else:
                    raise Exception(f"YandexGPT API error: {response.status_code} - {response.text}")
                    
            except Exception as yandex_error:
                logger.error(f"[ERROR] Ошибка YandexGPT API: {yandex_error}")
                raise Exception(f"YandexGPT API недоступен: {yandex_error}")
            
            # Создаем числовой ID для совместимости с Qdrant
            numeric_id = int(f"{chunk_data['product_id']}{chunk_data['chunk_index']:03d}")
            
            result = {
                'chunk_id': numeric_id,
                'embedding': embedding_vector,
                'metadata': {
                    **chunk_data['metadata'],
                    'chunk_text': chunk_text
                },
                'generated_at': datetime.now().isoformat(),
                'embedding_type': embedding_type,
                'raw_response': f"{embedding_type} embedding for text: {chunk_text[:100]}..."
            }
            
            logger.info(f"[SUCCESS] Эмбединг сгенерирован для чанка {result['chunk_id']}")
            return result
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации эмбединга для чанка {chunk_data.get('product_id', 'unknown')}: {e}")
            return None
    
    async def process_product(self, product: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Обработать один товар и создать эмбединги для всех его чанков"""
        logger.info(f"[PRODUCT] Обработка товара ID: {product['id']} - {product.get('name', 'Без названия')[:50]}...")
        
        # Создаем чанки для товара
        chunks = self.create_chunks_for_product(product)
        logger.info(f"[CHUNKS] Создано {len(chunks)} чанков для товара {product['id']}")
        
        embeddings = []
        for chunk in chunks:
            self.stats['total_chunks'] += 1
            
            embedding_result = await self.generate_yandex_embedding(chunk)
            if embedding_result:
                embeddings.append(embedding_result)
                self.stats['successful_chunks'] += 1
            else:
                self.stats['failed_chunks'] += 1
        
        logger.info(f"[SUCCESS] Обработано {len(embeddings)} эмбеддингов для товара {product['id']}")
        return embeddings
    
    async def insert_to_qdrant(self, embeddings: List[Dict[str, Any]]) -> int:
        """Вставить эмбединги в Qdrant"""
        if not embeddings:
            return 0
        
        try:
            points = []
            for embedding in embeddings:
                point = {
                    "id": embedding['chunk_id'],
                    "vector": embedding['embedding'],
                    "payload": {
                        **embedding['metadata'],
                        'embedding_type': embedding['embedding_type'],
                        'generated_at': embedding['generated_at'],
                        'raw_response': embedding['raw_response']
                    }
                }
                points.append(point)
            
            response = requests.put(
                f"{self.qdrant.url}/collections/{self.qdrant.collection_name}/points",
                json={"points": points},
                timeout=30
            )
            
            if response.status_code == 200:
                inserted_count = len(points)
                logger.info(f"[QDRANT] Вставлено {inserted_count} точек в Qdrant")
                return inserted_count
            else:
                logger.error(f"[ERROR] Ошибка вставки в Qdrant: {response.status_code} - {response.text}")
                return 0
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка вставки в Qdrant: {e}")
            return 0
    
    async def run_generation(self, limit: Optional[int] = None, dry_run: bool = False):
        """Запустить генерацию эмбеддингов"""
        self.stats['start_time'] = datetime.now()
        
        try:
            # Подключаемся к базе данных
            if not await self.connect_to_database():
                return
            
            # Получаем товары из базы
            cursor = self.connection.cursor()
            query = "SELECT id, name, short, text FROM catalog"
            if limit:
                query += f" LIMIT {limit}"
            
            cursor.execute(query)
            all_products = cursor.fetchall()
            self.stats['total_products'] = len(all_products)
            
            logger.info(f"[INFO] Загружено {len(all_products)} товаров из базы данных")
            
            # Удаляем дубликаты по полю name
            logger.info(f"[INFO] Фильтрация дубликатов по полю name...")
            products = self.remove_duplicates_by_name(all_products)
            
            logger.info(f"[INFO] После фильтрации: {len(products)} уникальных товаров")
            logger.info(f"[INFO] Отфильтровано дубликатов: {self.stats['duplicates_found']}")
            
            if dry_run:
                logger.info(f"[DRY RUN] Анализ без генерации эмбеддингов")
                for product in products:
                    chunks = self.create_chunks_for_product(product)
                    logger.info(f"Товар {product['id']}: {len(chunks)} чанков")
                logger.info(f"[DRY RUN] Всего будет создано {sum(len(self.create_chunks_for_product(p)) for p in products)} чанков для {len(products)} товаров")
                return
            
            # Обрабатываем товары
            all_embeddings = []
            for i, product in enumerate(products, 1):
                logger.info(f"[PROGRESS] Обрабатываем товар {i}/{len(products)}")
                
                embeddings = await self.process_product(product)
                all_embeddings.extend(embeddings)
                self.stats['processed_products'] += 1
                
                # Вставляем в Qdrant каждые 10 товаров
                if len(all_embeddings) >= 10:
                    inserted = await self.insert_to_qdrant(all_embeddings)
                    self.stats['qdrant_inserted'] += inserted
                    all_embeddings = []
            
            # Вставляем оставшиеся эмбединги
            if all_embeddings:
                inserted = await self.insert_to_qdrant(all_embeddings)
                self.stats['qdrant_inserted'] += inserted
            
            # Сохраняем результаты в файл
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"database/embeddings_yandex_{timestamp}.json"
            
            # Создаем директорию если не существует
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'metadata': {
                        'generated_at': datetime.now().isoformat(),
                        'embedding_method': 'yandex_gpt',
                        'total_products': self.stats['total_products'],
                        'total_chunks': self.stats['total_chunks'],
                        'successful_chunks': self.stats['successful_chunks'],
                        'failed_chunks': self.stats['failed_chunks'],
                        'qdrant_inserted': self.stats['qdrant_inserted']
                    },
                    'embeddings': all_embeddings
                }, f, ensure_ascii=False, indent=2)
            
            logger.info(f"[SAVE] Результаты сохранены в файл: {output_file}")
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации: {e}")
        finally:
            self.close_database_connection()
        
        self.stats['end_time'] = datetime.now()
        self.print_final_stats()
    
    def save_duplicates_to_file(self):
        """Сохранить список дубликатов в файл"""
        if not self.stats.get('duplicates_list'):
            return
        
        try:
            os.makedirs(str(RESULTS_DIR), exist_ok=True)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"results/duplicates_{timestamp}.json"
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump({
                    'generated_at': datetime.now().isoformat(),
                    'total_duplicates': len(self.stats['duplicates_list']),
                    'duplicates': self.stats['duplicates_list']
                }, f, ensure_ascii=False, indent=2)
            
            logger.info(f"[FILE] Список дубликатов сохранен: {filename}")
            return filename
        except Exception as e:
            logger.error(f"[ERROR] Ошибка сохранения дубликатов: {e}")
    
    def print_final_stats(self):
        """Вывести финальную статистику"""
        duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        
        logger.info("\n" + "="*80)
        logger.info("ФИНАЛЬНАЯ СТАТИСТИКА YANDEXGPT")
        logger.info("="*80)
        logger.info(f"✅ Загружено из БД: {self.stats['total_products']} товаров")
        
        # Детальная информация о дубликатах
        logger.info(f"📊 Детализация по товарам:")
        logger.info(f"   Всего загружено из БД: {self.stats['total_products']}")
        
        if self.stats.get('products_without_name', 0) > 0:
            logger.info(f"   ⚠️  Без названия (пропущено): {self.stats['products_without_name']}")
        
        if self.stats['duplicates_found'] > 0:
            logger.info(f"   🔄 Дубликатов найдено: {self.stats['duplicates_found']}")
        
        logger.info(f"   ✅ Уникальных товаров: {self.stats['unique_products']} (ПОПАДУТ В БАЗУ)")
        logger.info(f"   📦 Обработано товаров: {self.stats['processed_products']}")
        logger.info(f"📄 Всего чанков: {self.stats['total_chunks']}")
        logger.info(f"✅ Успешных эмбеддингов: {self.stats['successful_chunks']}")
        logger.info(f"❌ Неудачных эмбеддингов: {self.stats['failed_chunks']}")
        logger.info(f"💾 Вставлено в Qdrant: {self.stats['qdrant_inserted']}")
        logger.info(f"⏱️  Время выполнения: {duration:.2f} секунд")
        
        # Информация о методах эмбеддингов
        logger.info(f"\n📊 YandexGPT эмбединги: {self.stats['yandex_embeddings']}")
        
        if self.stats['total_chunks'] > 0:
            success_rate = (self.stats['successful_chunks'] / self.stats['total_chunks']) * 100
            logger.info(f"📈 Процент успеха: {success_rate:.1f}%")
        
        # Сохраняем дубликаты в файл
        if self.stats.get('duplicates_list'):
            self.save_duplicates_to_file()
        
        logger.info("="*80 + "\n")

class QdrantClient:
    """Клиент для работы с Qdrant векторной базой данных"""
    
    def __init__(self, url: str = "http://localhost:6333"):
        self.url = url.rstrip('/')
        self.collection_name = "product_embeddings_yandex"
        
    def test_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        try:
            response = requests.get(f"{self.url}/collections", timeout=5)
            if response.status_code == 200:
                logger.info(f"[SUCCESS] Подключение к Qdrant установлено: {self.url}")
                return True
            else:
                logger.error(f"[ERROR] Ошибка подключения к Qdrant: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к Qdrant: {e}")
            return False
    
    def create_collection(self, force_delete: bool = True) -> bool:
        """Создать коллекцию в Qdrant (с удалением старой по умолчанию)"""
        try:
            # Удаляем существующую коллекцию для предотвращения дубликатов
            if force_delete:
                logger.info(f"[INFO] Удаляем старую коллекцию '{self.collection_name}' если существует...")
                try:
                    delete_response = requests.delete(f"{self.url}/collections/{self.collection_name}", timeout=5)
                    if delete_response.status_code == 200:
                        logger.info(f"[SUCCESS] Старая коллекция удалена")
                    else:
                        logger.info(f"[INFO] Коллекции не было или уже удалена")
                except Exception as e:
                    logger.warning(f"[WARN] Ошибка удаления коллекции: {e}")
            
            # Конфигурация для YandexGPT (предполагаемый размер вектора)
            collection_config = {
                "vectors": {
                    "size": 256,  # YandexGPT использует 256 измерений
                    "distance": "Cosine"
                }
            }
            
            response = requests.put(
                f"{self.url}/collections/{self.collection_name}",
                json=collection_config,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"[SUCCESS] Коллекция '{self.collection_name}' создана с размером вектора 256")
                return True
            elif response.status_code == 409:
                logger.warning(f"[WARN] Коллекция '{self.collection_name}' уже существует. Используется существующая коллекция.")
                logger.warning(f"[WARN] Чтобы избежать дубликатов, рекомендуется удалить коллекцию вручную перед генерацией.")
                return True
            else:
                logger.error(f"[ERROR] Ошибка создания коллекции: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка создания коллекции: {e}")
            return False

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Генерация эмбеддингов через YandexGPT для товаров каталога')
    parser.add_argument('--limit', type=int, help='Ограничить количество товаров для обработки')
    parser.add_argument('--batch-size', type=int, default=10, help='Размер батча для обработки')
    parser.add_argument('--dry-run', action='store_true', help='Только анализ без генерации эмбеддингов')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--no-qdrant', action='store_true', help='Не использовать Qdrant, только файлы')
    
    args = parser.parse_args()
    
    # Проверяем настройки YandexGPT
    api_key = os.getenv("YANDEX_GPT_API_KEY")
    folder_id = os.getenv("YANDEX_GPT_FOLDER_ID")
    
    if not api_key or not folder_id:
        logger.warning("[WARN] YANDEX_GPT_API_KEY или YANDEX_GPT_FOLDER_ID не настроены")
        logger.warning("[WARN] Будет использован fallback на универсальный сервис")
    
    # Инициализируем генератор
    generator = YandexGPTEmbeddingGenerator(qdrant_url=args.qdrant_url)
    
    # Проверяем подключение к Qdrant
    if not args.no_qdrant:
        if not generator.qdrant.test_connection():
            logger.warning("[WARN] Qdrant недоступен, продолжаем только с файлами")
            args.no_qdrant = True
        else:
            generator.qdrant.create_collection()
    
    # Запускаем генерацию
    await generator.run_generation(limit=args.limit, dry_run=args.dry_run)

if __name__ == "__main__":
    asyncio.run(main())
