#!/usr/bin/env python3
"""
Скрипт для генерации эмбеддингов товаров через OpenAI text-embedding-ada-002
и загрузки их в Qdrant векторную базу данных.
"""

import asyncio
import argparse
import json
import logging
import os
import sys
from datetime import datetime
from typing import Dict, List, Any, Optional
import requests
from dotenv import load_dotenv

# Добавляем путь к модулям проекта
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from scripts.core.universal_embedding_service import UniversalEmbeddingService

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class QdrantClient:
    """Клиент для работы с Qdrant"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", collection_name: str = "product_embeddings_openai"):
        self.qdrant_url = qdrant_url
        self.collection_name = collection_name
    
    def test_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        try:
            response = requests.get(f"{self.qdrant_url}/collections", timeout=5)
            if response.status_code == 200:
                logger.info(f"[SUCCESS] Подключение к Qdrant установлено: {self.qdrant_url}")
                return True
            else:
                logger.error(f"[ERROR] Ошибка подключения к Qdrant: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к Qdrant: {e}")
            return False
    
    def create_collection(self, vector_size: int = 1536) -> bool:
        """Создать коллекцию в Qdrant"""
        try:
            # Проверяем, существует ли коллекция
            response = requests.get(f"{self.qdrant_url}/collections/{self.collection_name}", timeout=5)
            if response.status_code == 200:
                # Получаем информацию о существующей коллекции
                collection_info = response.json()
                existing_size = collection_info.get("result", {}).get("config", {}).get("params", {}).get("vectors", {}).get("size", 0)
                logger.info(f"[INFO] Коллекция '{self.collection_name}' уже существует (размер вектора: {existing_size})")
                return True
            
            # Создаем коллекцию
            collection_config = {
                "vectors": {
                    "size": vector_size,  # Размер вектора будет определен динамически
                    "distance": "Cosine"
                }
            }
            
            response = requests.put(
                f"{self.qdrant_url}/collections/{self.collection_name}",
                json=collection_config,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"[SUCCESS] Коллекция '{self.collection_name}' создана с размером вектора {vector_size}")
                return True
            else:
                logger.error(f"[ERROR] Ошибка создания коллекции: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка создания коллекции: {e}")
            return False
    
    def insert_points(self, points: List[Dict[str, Any]]) -> bool:
        """Вставить точки в Qdrant"""
        try:
            if not points:
                return True
            
            payload = {
                "points": points
            }
            
            response = requests.put(
                f"{self.qdrant_url}/collections/{self.collection_name}/points",
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"[QDRANT] Вставлено {len(points)} точек в Qdrant")
                return True
            else:
                logger.error(f"[ERROR] Ошибка вставки точек: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка вставки точек: {e}")
            return False

class OpenAIEmbeddingGenerator:
    """Генератор эмбеддингов через OpenAI API"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", collection_name: str = "product_embeddings_openai"):
        self.qdrant_client = QdrantClient(qdrant_url, collection_name)
        self.universal_embedding_service = UniversalEmbeddingService()
        self.chunk_size = 1000
        self.chunk_overlap = 100
        self.stats = {
            'total_products': 0,
            'processed_products': 0,
            'total_chunks': 0,
            'successful_embeddings': 0,
            'failed_embeddings': 0,
            'qdrant_insertions': 0,
            'openai_embeddings': 0,
            'fallback_embeddings': 0
        }
        self.connection = None
        self.start_time = datetime.now()  # Инициализация для предотвращения ошибки
    
    async def connect_to_database(self) -> bool:
        """Подключиться к базе данных MySQL"""
        try:
            try:
                import mysql.connector
            except ImportError:
                logger.error("[ERROR] Модуль mysql.connector не найден. Установите: pip install mysql-connector-python")
                return False
            
            self.connection = mysql.connector.connect(
                host=os.getenv('DB_HOST', 'localhost'),
                port=int(os.getenv('DB_PORT', 3306)),
                user=os.getenv('DB_USER', 'root'),
                password=os.getenv('DB_PASSWORD', 'kultura_password'),
                database=os.getenv('DB_NAME', 'kultura'),
                charset='utf8mb4'
            )
            
            logger.info("[SUCCESS] Подключение к базе данных MySQL установлено")
            return True
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к базе данных: {e}")
            return False
    
    def close_database_connection(self):
        """Закрыть подключение к базе данных"""
        if self.connection:
            self.connection.close()
            logger.info("[INFO] Подключение к базе данных закрыто")
    
    def create_chunks_for_product(self, product: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Создать чанки для товара"""
        chunks = []
        
        # Используем только поле name
        product_name = product.get('name', '')
        
        if not product_name:
            logger.warning(f"[WARN] Товар {product['id']} не имеет названия")
            return chunks
        
        # Создаем один чанк с названием товара
        chunk = {
            'chunk_text': product_name,
            'chunk_index': 0,
            'product_id': product['id'],
            'metadata': {
                'product_id': product['id'],
                'field_name': 'name',
                'chunk_index': 0,
                'total_chunks': 1,
                'product_name': product_name,
                'original_text_length': len(product_name)
            }
        }
        chunks.append(chunk)
        
        return chunks
    
    async def generate_openai_embedding(self, chunk_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Сгенерировать эмбединг через OpenAI API"""
        try:
            chunk_text = chunk_data['chunk_text']
            logger.info(f"[CHUNK] Текст для товара {chunk_data['product_id']}: '{chunk_text[:100]}...'")
            logger.info(f"[CHUNK] Длина текста: {len(chunk_text)} символов")
            
            logger.info(f"[EMBEDDING] Генерируем эмбединг через OpenAI API...")
            
            # Проверяем наличие API ключа
            api_key = os.getenv("OPENAI_API_KEY")
            
            if not api_key:
                raise Exception("OPENAI_API_KEY не настроен")
            
            # Вызов OpenAI Embeddings API
            response = requests.post(
                "https://api.openai.com/v1/embeddings",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "text-embedding-ada-002",
                    "input": chunk_text
                },
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                embedding_vector = data["data"][0]["embedding"]
                embedding_type = 'openai_ada002'
                self.stats['openai_embeddings'] += 1
                
                logger.info(f"[EMBEDDING] Успешно сгенерирован OpenAI эмбединг:")
                logger.info(f"   Размер: {len(embedding_vector)} измерений")
                logger.info(f"   Первые 5 значений: {embedding_vector[:5]}")
                
            else:
                raise Exception(f"OpenAI API error: {response.status_code} - {response.text}")
                
        except Exception as openai_error:
            logger.error(f"[ERROR] Ошибка OpenAI API: {openai_error}")
            logger.info(f"[FALLBACK] Используем универсальный сервис...")
            
            # Fallback на универсальный сервис
            embedding_result = await self.universal_embedding_service.generate_embedding(chunk_text)
            
            logger.info(f"[EMBEDDING] Fallback эмбединг сгенерирован:")
            logger.info(f"   Метод: {embedding_result.method.value}")
            logger.info(f"   Размер: {embedding_result.dimensions} измерений")
            
            embedding_vector = embedding_result.embedding
            embedding_type = embedding_result.method.value
            self.stats['fallback_embeddings'] += 1
        
        # Создаем точку для Qdrant
        point_id = f"{chunk_data['product_id']}{chunk_data['chunk_index']:03d}"
        
        point = {
            "id": int(point_id),
            "vector": embedding_vector,
            "payload": {
                **chunk_data['metadata'],
                "chunk_text": chunk_text,
                "embedding_type": embedding_type,
                "generated_at": datetime.now().isoformat()
            }
        }
        
        logger.info(f"[SUCCESS] Эмбединг сгенерирован для чанка {point_id}")
        return point
    
    async def _determine_vector_size(self) -> int:
        """Определить размер вектора динамически"""
        try:
            # Проверяем наличие API ключа OpenAI
            api_key = os.getenv("OPENAI_API_KEY")
            
            if api_key:
                # Пробуем сгенерировать тестовый эмбединг через OpenAI
                test_response = requests.post(
                    "https://api.openai.com/v1/embeddings",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "text-embedding-ada-002",
                        "input": "тест"
                    },
                    timeout=10
                )
                
                if test_response.status_code == 200:
                    data = test_response.json()
                    vector_size = len(data["data"][0]["embedding"])
                    logger.info(f"[INFO] Определен размер вектора OpenAI: {vector_size}")
                    return vector_size
                else:
                    logger.warning(f"[WARNING] OpenAI API недоступен: {test_response.status_code}")
            
            # Fallback на универсальный сервис
            test_embedding = await self.universal_embedding_service.generate_embedding("тест")
            vector_size = test_embedding.dimensions
            logger.info(f"[INFO] Определен размер вектора fallback: {vector_size}")
            return vector_size
            
        except Exception as e:
            logger.warning(f"[WARNING] Ошибка определения размера вектора: {e}")
            # Возвращаем размер по умолчанию для fallback
            return 312
    
    async def process_products(self, limit: Optional[int] = None, dry_run: bool = False) -> List[Dict[str, Any]]:
        """Обработать товары и сгенерировать эмбеддинги"""
        try:
            if not await self.connect_to_database():
                return []
            
            # Получаем товары из базы
            cursor = self.connection.cursor()
            query = "SELECT id, name FROM catalog"
            if limit:
                query += f" LIMIT {limit}"
            
            cursor.execute(query)
            products = cursor.fetchall()
            
            # Преобразуем в словари
            products_list = []
            for product in products:
                products_list.append({
                    'id': product[0],
                    'name': product[1]
                })
            
            self.stats['total_products'] = len(products_list)
            logger.info(f"[INFO] Найдено {len(products_list)} товаров в базе данных")
            
            # Определяем размер вектора динамически
            vector_size = await self._determine_vector_size()
            
            # Создаем коллекцию с правильным размером вектора
            if not self.qdrant_client.create_collection(vector_size=vector_size):
                logger.error("[ERROR] Не удалось создать коллекцию")
                return []
            
            if dry_run:
                logger.info(f"[DRY RUN] Анализ без генерации эмбеддингов")
                total_chunks = 0
                for product in products_list:
                    chunks = self.create_chunks_for_product(product)
                    total_chunks += len(chunks)
                    logger.info(f"Товар {product['id']}: {len(chunks)} чанков")
                
                logger.info(f"[DRY RUN] Всего будет создано {total_chunks} чанков для {len(products_list)} товаров")
                return []
            
            # Обрабатываем товары
            all_points = []
            
            for i, product in enumerate(products_list, 1):
                logger.info(f"[PROGRESS] Обрабатываем товар {i}/{len(products_list)}")
                logger.info(f"[PRODUCT] Обработка товара ID: {product['id']} - {product['name'][:50]}...")
                
                # Создаем чанки
                chunks = self.create_chunks_for_product(product)
                logger.info(f"[CHUNKS] Создано {len(chunks)} чанков для товара {product['id']}")
                
                # Генерируем эмбеддинги для каждого чанка
                for chunk in chunks:
                    point = await self.generate_openai_embedding(chunk)
                    if point:
                        all_points.append(point)
                        self.stats['successful_embeddings'] += 1
                    else:
                        self.stats['failed_embeddings'] += 1
                
                self.stats['processed_products'] += 1
                self.stats['total_chunks'] += len(chunks)
                logger.info(f"[SUCCESS] Обработано {len(chunks)} эмбеддингов для товара {product['id']}")
            
            # Вставляем все точки в Qdrant
            if all_points:
                success = self.qdrant_client.insert_points(all_points)
                if success:
                    self.stats['qdrant_insertions'] = len(all_points)
            
            return all_points
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка обработки товаров: {e}")
            return []
        finally:
            self.close_database_connection()
    
    def save_results_to_file(self, points: List[Dict[str, Any]], filename: str = None) -> str:
        """Сохранить результаты в файл"""
        try:
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"database/embeddings_openai_{timestamp}.json"
            
            # Создаем директорию если не существует
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            
            export_data = {
                "metadata": {
                    "exported_at": datetime.now().isoformat(),
                    "total_points": len(points),
                    "collection_name": self.qdrant_client.collection_name,
                    "method": "openai_text_embedding_ada_002",
                    "stats": self.stats
                },
                "points": points
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"[SAVE] Результаты сохранены в файл: {filename}")
            return filename
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка сохранения результатов: {e}")
            return ""
    
    def print_final_stats(self):
        """Вывести финальную статистику"""
        print("\n" + "="*80)
        print("ФИНАЛЬНАЯ СТАТИСТИКА OPENAI")
        print("="*80)
        
        print(f"Всего товаров: {self.stats['total_products']}")
        print(f"Обработано товаров: {self.stats['processed_products']}")
        print(f"Всего чанков: {self.stats['total_chunks']}")
        print(f"Успешных эмбеддингов: {self.stats['successful_embeddings']}")
        print(f"Неудачных эмбеддингов: {self.stats['failed_embeddings']}")
        print(f"Вставлено в Qdrant: {self.stats['qdrant_insertions']}")
        
        total_time = datetime.now() - self.start_time
        print(f"Время выполнения: {total_time.total_seconds():.2f} секунд")
        print()
        
        print(f"OpenAI эмбеддинги: {self.stats['openai_embeddings']}")
        print(f"Fallback эмбеддинги: {self.stats['fallback_embeddings']}")
        
        success_rate = (self.stats['successful_embeddings'] / max(self.stats['total_chunks'], 1)) * 100
        print(f"Процент успеха: {success_rate:.1f}%")
        print("="*80)

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Генерация эмбеддингов товаров через OpenAI text-embedding-ada-002')
    parser.add_argument('--limit', type=int, help='Ограничить количество товаров для обработки')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--collection-name', default='product_embeddings_openai', help='Название коллекции в Qdrant')
    parser.add_argument('--dry-run', action='store_true', help='Только анализ без генерации эмбеддингов')
    parser.add_argument('--output-file', help='Файл для сохранения результатов')
    
    args = parser.parse_args()
    
    generator = OpenAIEmbeddingGenerator(
        qdrant_url=args.qdrant_url,
        collection_name=args.collection_name
    )
    
    # Проверяем подключение к Qdrant
    if not generator.qdrant_client.test_connection():
        print("[ERROR] Не удалось подключиться к Qdrant")
        return
    
    # Коллекция будет создана динамически в process_products
    
    # Засекаем время
    generator.start_time = datetime.now()
    
    # Обрабатываем товары
    points = await generator.process_products(limit=args.limit, dry_run=args.dry_run)
    
    if not args.dry_run and points:
        # Сохраняем результаты
        output_file = generator.save_results_to_file(points, args.output_file)
        
        # Выводим статистику
        generator.print_final_stats()
        
        print(f"\n✅ Генерация завершена!")
        print(f"📁 Результаты сохранены в: {output_file}")
        print(f"🗄️ Коллекция Qdrant: {args.collection_name}")
    elif args.dry_run:
        print(f"\n✅ Анализ завершен!")
    else:
        print(f"\n❌ Генерация не выполнена")

if __name__ == "__main__":
    asyncio.run(main())
