#!/usr/bin/env python3
"""
Скрипт для генерации эмбеддингов на основе базовых характеристик товаров (name + category)
Использует JSON файл, созданный extract_product_characteristics.py
Коллекция: product_embeddings_name_category

Использование: 
  python -m scripts.yandexgpt.generate_embeddings_name_category [--input-file FILE] [--limit N] [--batch-size N] [--dry-run] [--qdrant-url URL]
"""

import os
import sys
import asyncio
import argparse
import json
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
import requests
import time
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()

# Добавить путь к scripts для импорта
scripts_path = os.path.join(os.path.dirname(__file__), '..')
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

# Импортируем функцию структурирования для базовой коллекции
try:
    from scripts.core.product_text_structure import structure_product_text_basic
except ImportError:
    # Fallback для прямого импорта
    import sys
    import os
    sys.path.insert(0, os.path.dirname(__file__))
    from scripts.core.product_text_structure import structure_product_text_basic

from pathlib import Path

# Создаем папку results если её нет
RESULTS_DIR = Path(__file__).parent.parent.parent / 'results'
RESULTS_DIR.mkdir(exist_ok=True)

class QdrantClient:
    """Простой клиент для работы с Qdrant"""
    
    def __init__(self, url: str = "http://localhost:6333"):
        self.url = url.rstrip('/')
        self.collection_name = "product_embeddings_name_category"
    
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
                logging.info(f"[COLLECTION] Существующая коллекция {self.collection_name} удалена")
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
            
            if response.status_code == 200:
                logging.info(f"[COLLECTION] Коллекция {self.collection_name} успешно создана")
                return True
            else:
                logging.error(f"[COLLECTION] Ошибка создания коллекции: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logging.error(f"[COLLECTION] Ошибка создания коллекции: {e}")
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
        logging.FileHandler('embeddings_name_category_generation.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class NameCategoryEmbeddingGenerator:
    """Генератор эмбеддингов на основе базовых характеристик (name + category)"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", batch_size: int = 10):
        self.qdrant_client = QdrantClient(qdrant_url)
        self.batch_size = batch_size
        
        # Настройки YandexGPT
        self.yandex_api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.yandex_folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        
        if not self.yandex_api_key or not self.yandex_folder_id:
            raise ValueError("YANDEX_GPT_API_KEY и YANDEX_GPT_FOLDER_ID должны быть установлены в .env файле")
        
        # Статистика
        self.stats = {
            'total_products': 0,
            'processed_products': 0,
            'successful_chunks': 0,
            'failed_chunks': 0,
            'total_chunks': 0,
            'duplicates_found': 0,
            'start_time': None,
            'yandex_embeddings': 0
        }
    
    def create_chunks_for_product(self, product_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Создать чанки для товара на основе базовых характеристик (category + name)"""
        chunks = []
        
        product_id = product_data.get('product_id')
        product_name = product_data.get('product_name', '')
        
        if not product_id or not product_name:
            logger.warning(f"[WARN] Товар {product_id} не имеет ID или названия")
            return chunks
        
        # Формируем структурированный текст для базовой коллекции
        structured_text = structure_product_text_basic(product_data)
        
        if not structured_text.strip():
            logger.warning(f"[WARN] Товар {product_id} не имеет структурированного текста")
            return chunks
        
        # Создаем один чанк
        chunk = {
            'chunk_text': structured_text,
            'chunk_index': 0,
            'product_id': product_id,
            'metadata': {
                'product_id': product_id,
                'field_name': 'name_category',
                'chunk_index': 0,
                'total_chunks': 1,
                'product_name': product_name,
                'category_name': product_data.get('category', ''),
                'original_text_length': len(structured_text),
                'hybrid_search_ready': True
            }
        }
        chunks.append(chunk)
        
        return chunks
    
    async def generate_yandex_embedding(self, chunk_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Сгенерировать эмбединг через YandexGPT API"""
        try:
            chunk_text = chunk_data['chunk_text']
            logger.info(f"[CHUNK] Текст для товара {chunk_data['product_id']}: '{chunk_text[:100]}...'")
            
            start_time = time.time()
            
            # Используем YandexGPT API напрямую
            api_key = self.yandex_api_key
            folder_id = self.yandex_folder_id
            
            # Вызов YandexGPT Embeddings API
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
                proxies={"http": None, "https": None}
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
    
    async def process_product(self, product_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Обработать один товар и создать эмбединги для всех его чанков"""
        product_id = product_data.get('product_id', 'unknown')
        product_name = product_data.get('product_name', 'Без названия')[:50]
        logger.info(f"[PRODUCT] Обработка товара ID: {product_id} - {product_name}...")
        
        # Создаем чанки для товара
        chunks = self.create_chunks_for_product(product_data)
        logger.info(f"[CHUNKS] Создано {len(chunks)} чанков для товара {product_id}")
        
        if not chunks:
            logger.warning(f"[WARN] Нет чанков для товара {product_id}")
            return []
        
        embeddings = []
        for chunk in chunks:
            self.stats['total_chunks'] += 1
            
            try:
                embedding_result = await self.generate_yandex_embedding(chunk)
                if embedding_result:
                    embeddings.append(embedding_result)
                    self.stats['successful_chunks'] += 1
                else:
                    self.stats['failed_chunks'] += 1
            except Exception as e:
                logger.error(f"[ERROR] Ошибка генерации эмбеддинга для товара {product_id}: {e}")
                self.stats['failed_chunks'] += 1
        
        logger.info(f"[SUCCESS] Обработано {len(embeddings)} эмбеддингов для товара {product_id}")
        return embeddings
    
    def remove_duplicates_by_name(self, products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Удалить дубликаты по полю product_name, оставляя товар с минимальным product_id"""
        seen_names = {}
        duplicates = []
        
        for product in products:
            name = product.get('product_name', '').strip()
            if not name:
                continue
            
            # Нормализуем имя (приводим к нижнему регистру для сравнения)
            name_normalized = name.lower()
            
            if name_normalized in seen_names:
                # Дубликат найден
                existing_product = seen_names[name_normalized]
                duplicates.append(product)
                
                # Оставляем товар с минимальным ID
                if product.get('product_id', 0) < existing_product.get('product_id', 0):
                    seen_names[name_normalized] = product
                    duplicates.append(existing_product)
                else:
                    continue
            else:
                # Новое имя - сохраняем
                seen_names[name_normalized] = product
        
        # Формируем список уникальных товаров
        unique_products = list(seen_names.values())
        self.stats['duplicates_found'] = len(duplicates)
        
        logger.info(f"[DEDUPLICATION] Найдено дубликатов: {len(duplicates)}")
        logger.info(f"[DEDUPLICATION] Уникальных товаров: {len(unique_products)}")
        
        return unique_products
    
    def load_extracted_data(self, input_file: str) -> Dict[str, Any]:
        """Загрузить извлеченные данные из JSON файла"""
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                logger.info(f"[INPUT] Загружено данных из файла: {input_file}")
                
                products = data.get('products', {})
                logger.info(f"[INPUT] Найдено {len(products)} товаров в файле")
                
                return data
        except Exception as e:
            logger.error(f"[ERROR] Ошибка загрузки файла {input_file}: {e}")
            raise
    
    async def generate_embeddings(self, input_file: Optional[str] = None, limit: Optional[int] = None, dry_run: bool = False):
        """Основная функция генерации эмбеддингов"""
        logger.info("=" * 80)
        logger.info("ГЕНЕРАЦИЯ ЭМБЕДДИНГОВ: Категория + Название товара")
        logger.info("=" * 80)
        
        self.stats['start_time'] = datetime.now()
        
        try:
            # Определяем входной файл
            if not input_file:
                # Ищем последний файл с извлеченными данными
                cache_file = RESULTS_DIR / 'extracted_characteristics_cache.json'
                if cache_file.exists():
                    input_file = str(cache_file)
                    logger.info(f"[INPUT] Используется кэш-файл: {input_file}")
                else:
                    # Ищем последний файл с извлеченными данными
                    extracted_files = list(RESULTS_DIR.glob('extracted_characteristics_*.json'))
                    if extracted_files:
                        # Сортируем по времени создания (имя файла содержит дату/время)
                        extracted_files.sort(reverse=True)
                        input_file = str(extracted_files[0])
                        logger.info(f"[INPUT] Используется файл: {input_file}")
                    else:
                        raise FileNotFoundError("Не найден файл с извлеченными характеристиками. Сначала запустите extract_product_characteristics.py")
            
            # Загружаем данные
            data = self.load_extracted_data(input_file)
            products_dict = data.get('products', {})
            
            # Преобразуем словарь в список
            all_products = list(products_dict.values())
            self.stats['total_products'] = len(all_products)
            
            logger.info(f"[INFO] Загружено {len(all_products)} товаров из файла")
            
            # Удаляем дубликаты по полю product_name
            logger.info(f"[INFO] Фильтрация дубликатов по полю product_name...")
            products = self.remove_duplicates_by_name(all_products)
            
            logger.info(f"[INFO] После фильтрации: {len(products)} уникальных товаров")
            logger.info(f"[INFO] Отфильтровано дубликатов: {self.stats['duplicates_found']}")
            
            # Статистика по категориям
            products_with_category = sum(1 for p in products if p.get('category'))
            products_without_category = len(products) - products_with_category
            logger.info(f"[INFO] Товаров с категорией: {products_with_category}")
            logger.info(f"[INFO] Товаров без категории: {products_without_category}")
            
            # Применяем лимит если указан
            if limit:
                products = products[:limit]
                logger.info(f"[INFO] Применен лимит: обрабатывается {len(products)} товаров")
            
            if dry_run:
                logger.info(f"[DRY RUN] Анализ без генерации эмбеддингов")
                for product in products[:10]:
                    chunks = self.create_chunks_for_product(product)
                    logger.info(f"[DRY RUN] Товар {product.get('product_id')}: создано {len(chunks)} чанков")
                    for chunk in chunks:
                        logger.info(f"[DRY RUN] Чанк: {chunk['chunk_text']}")
                return
            
            # Проверяем подключение к Qdrant
            if not self.qdrant_client.test_connection():
                logger.error("[ERROR] Не удалось подключиться к Qdrant")
                return
            
            # Создаем коллекцию
            if not self.qdrant_client.create_collection(vector_size=256):
                logger.error("[ERROR] Не удалось создать коллекцию в Qdrant")
                return
            
            # Обрабатываем товары батчами
            all_embeddings = []
            total_batches = (len(products) + self.batch_size - 1) // self.batch_size
            
            for batch_num in range(0, len(products), self.batch_size):
                batch = products[batch_num:batch_num + self.batch_size]
                batch_number = (batch_num // self.batch_size) + 1
                
                logger.info(f"[BATCH] Обработка батча {batch_number}/{total_batches} ({len(batch)} товаров)")
                
                # Обрабатываем товары в батче
                batch_embeddings = []
                for product in batch:
                    self.stats['processed_products'] += 1
                    embeddings = await self.process_product(product)
                    batch_embeddings.extend(embeddings)
                
                all_embeddings.extend(batch_embeddings)
                
                # Вставляем батч в Qdrant
                if batch_embeddings:
                    points = []
                    for emb in batch_embeddings:
                        points.append({
                            "id": emb['chunk_id'],
                            "vector": emb['embedding'],
                            "payload": emb['metadata']
                        })
                    
                    if self.qdrant_client.insert_points(points):
                        logger.info(f"[QDRANT] Вставлено {len(points)} точек в коллекцию")
                    else:
                        logger.error(f"[ERROR] Ошибка вставки точек в Qdrant")
                
                # Небольшая задержка между батчами
                await asyncio.sleep(0.5)
            
            # Финальная статистика
            self.print_final_stats()
            
        except Exception as e:
            logger.error(f"[ERROR] Критическая ошибка: {e}", exc_info=True)
    
    def print_final_stats(self):
        """Вывести финальную статистику"""
        end_time = datetime.now()
        duration = end_time - self.stats['start_time']
        
        logger.info("=" * 80)
        logger.info("ФИНАЛЬНАЯ СТАТИСТИКА")
        logger.info("=" * 80)
        logger.info(f"Всего товаров в файле: {self.stats['total_products']}")
        logger.info(f"Уникальных товаров (после дедупликации): {self.stats['total_products'] - self.stats['duplicates_found']}")
        logger.info(f"Обработано товаров: {self.stats['processed_products']}")
        logger.info(f"Всего чанков: {self.stats['total_chunks']}")
        logger.info(f"Успешных эмбеддингов: {self.stats['successful_chunks']}")
        logger.info(f"Неудачных эмбеддингов: {self.stats['failed_chunks']}")
        logger.info(f"YandexGPT эмбеддингов: {self.stats['yandex_embeddings']}")
        logger.info(f"Время выполнения: {duration}")
        logger.info(f"Коллекция: {self.qdrant_client.collection_name}")
        logger.info("=" * 80)

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Генерация эмбеддингов на основе базовых характеристик')
    parser.add_argument('--input-file', type=str, help='Файл с извлеченными характеристиками (JSON)')
    parser.add_argument('--limit', type=int, help='Ограничить количество товаров')
    parser.add_argument('--batch-size', type=int, default=10, help='Размер батча для обработки')
    parser.add_argument('--dry-run', action='store_true', help='Тестовый запуск без генерации')
    parser.add_argument('--qdrant-url', type=str, default='http://localhost:6333', help='URL Qdrant')
    
    args = parser.parse_args()
    
    generator = NameCategoryEmbeddingGenerator(
        qdrant_url=args.qdrant_url,
        batch_size=args.batch_size
    )
    
    await generator.generate_embeddings(
        input_file=args.input_file,
        limit=args.limit,
        dry_run=args.dry_run
    )

if __name__ == "__main__":
    asyncio.run(main())

