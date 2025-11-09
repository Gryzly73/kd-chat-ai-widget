#!/usr/bin/env python3
"""
Улучшенный генератор эмбеддингов с поддержкой русского языка
Использует Sentence Transformers для качественных эмбеддингов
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

# Добавить путь к backend для импорта AI сервиса
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

# Импорты
import pymysql
from pymysql.cursors import DictCursor

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('embeddings_russian_generation.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RussianEmbeddingService:
    """Сервис для генерации эмбеддингов на русском языке"""
    
    def __init__(self):
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Загрузить модель для русского языка"""
        try:
            # Пытаемся загрузить Sentence Transformers
            from sentence_transformers import SentenceTransformer
            
            # Модели для русского языка (по убыванию качества):
            models_to_try = [
                'cointegrated/rubert-tiny2',  # Быстрая, хорошая для русского
                'DeepPavlov/rubert-base-cased',  # Качественная для русского
                'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',  # Многоязычная
                'sentence-transformers/all-MiniLM-L6-v2'  # Универсальная
            ]
            
            for model_name in models_to_try:
                try:
                    logger.info(f"🔄 Загружаем модель: {model_name}")
                    self.model = SentenceTransformer(model_name)
                    logger.info(f"✅ Модель загружена: {model_name}")
                    return
                except Exception as e:
                    logger.warning(f"⚠️ Не удалось загрузить {model_name}: {e}")
                    continue
            
            logger.error("❌ Не удалось загрузить ни одну модель Sentence Transformers")
            self.model = None
            
        except ImportError:
            logger.error("❌ Sentence Transformers не установлен. Установите: pip install sentence-transformers")
            self.model = None
    
    def generate_embedding(self, text: str) -> List[float]:
        """Генерировать эмбеддинг для текста"""
        try:
            if self.model:
                # Используем Sentence Transformers
                embedding = self.model.encode(text, convert_to_tensor=False)
                logger.info(f"✅ Sentence Transformers эмбеддинг сгенерирован (размер: {len(embedding)})")
                return embedding.tolist()
            else:
                # Fallback на хеш-метод
                logger.warning("⚠️ Используем хеш-метод как fallback")
                return self._generate_hash_embedding(text)
                
        except Exception as e:
            logger.error(f"❌ Ошибка генерации эмбеддинга: {e}")
            return self._generate_hash_embedding(text)
    
    def get_embedding_type(self, embedding_vector: List[float]) -> str:
        """Определить тип эмбеддинга по размеру вектора и состоянию модели"""
        if self.model and len(embedding_vector) == 312:  # rubert-tiny2
            return 'sentence_transformer'
        elif len(embedding_vector) == 1536:  # Hash fallback
            return 'hash_fallback'
        else:
            return 'unknown'
    
    def _generate_hash_embedding(self, text: str) -> List[float]:
        """Хеш-основанный эмбеддинг (fallback)"""
        import hashlib
        import struct
        
        text_hash = hashlib.sha256(text.encode('utf-8')).digest()
        embedding = []
        
        for i in range(1536):
            byte_index = i % len(text_hash)
            hash_bytes = text_hash[byte_index:byte_index + 4]
            if len(hash_bytes) < 4:
                hash_bytes = hash_bytes + text_hash[:4-len(hash_bytes)]
            
            hash_int = struct.unpack('>I', hash_bytes)[0]
            normalized = (hash_int / 0xFFFFFFFF) * 2 - 1
            embedding.append(normalized)
        
        return embedding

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
            # Определяем размер вектора в зависимости от модели
            vector_size = 312  # Для rubert-tiny2
            # vector_size = 768  # Для rubert-base-cased
            # vector_size = 384  # Для multilingual-MiniLM
            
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
                logger.info(f"✅ Коллекция '{self.collection_name}' создана (размер вектора: {vector_size})")
                return True
            elif response.status_code == 409:
                logger.info(f"ℹ️ Коллекция '{self.collection_name}' уже существует")
                return True
            else:
                logger.error(f"❌ Ошибка создания коллекции: {response.status_code} - {response.text}")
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
                        "title": emb['metadata'].get('title', ''),
                        "description": emb['metadata'].get('description', ''),
                        "category": emb['metadata'].get('category', ''),
                        "product_id": emb['metadata'].get('product_id', 0),
                        "chunk_index": emb['metadata'].get('chunk_index', 0),
                        "embedding_type": emb.get('embedding_type', 'unknown')
                    }
                }
                points.append(point)
            
            response = requests.put(
                f"{self.url}/collections/{self.collection_name}/points",
                json={"points": points},
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"✅ Вставлено {len(points)} точек в Qdrant")
                return True
            else:
                logger.error(f"❌ Ошибка вставки в Qdrant: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Ошибка вставки в Qdrant: {e}")
            return False

class RussianEmbeddingGenerator:
    """Генератор эмбедингов с поддержкой русского языка"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.embedding_service = RussianEmbeddingService()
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
        
        # Статистика
        self.stats = {
            'total_products': 0,
            'processed_products': 0,
            'total_chunks': 0,
            'successful_chunks': 0,
            'failed_chunks': 0,
            'qdrant_inserted': 0,
            'sentence_transformer_embeddings': 0,
            'hash_fallbacks': 0,
            'start_time': None,
            'end_time': None
        }
    
    def connect_to_database(self) -> bool:
        """Подключиться к базе данных"""
        try:
            self.connection = pymysql.connect(**self.db_config)
            logger.info("✅ Подключение к MySQL установлено")
            return True
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к MySQL: {e}")
            return False
    
    def get_products(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Получить товары из базы данных"""
        try:
            with self.connection.cursor() as cursor:
                query = "SELECT id, name, short FROM catalog"
                if limit:
                    query += f" LIMIT {limit}"
                
                cursor.execute(query)
                products = cursor.fetchall()
                
                logger.info(f"✅ Получено {len(products)} товаров из базы данных")
                return products
                
        except Exception as e:
            logger.error(f"❌ Ошибка получения товаров: {e}")
            return []
    
    def create_chunks_for_product(self, product: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Создать чанки для товара"""
        chunks = []
        product_id = product['id']
        
        # Объединяем name и short
        name = (product.get('name') or '').strip()
        short = (product.get('short') or '').strip()
        
        # Создаем объединенный текст
        combined_text = ""
       # if name and short:
       #     combined_text = f"{name}. {short}"
       # elif name:
        if name:
            combined_text = name
       # elif short:
       #     combined_text = short
        
        if not combined_text:
            return chunks
        
        # Очищаем текст
        cleaned_text = self.clean_text(combined_text)
        if not cleaned_text:
            return chunks
        
        # Создаем один чанк (для простоты)
        chunk_data = {
            'product_id': product_id,
            'chunk_index': 0,
            'chunk_text': cleaned_text,
            'metadata': {
                'title': name,
                'description': short,
                'category': 'товар',
                'product_id': product_id,
                'chunk_index': 0
            }
        }
        chunks.append(chunk_data)
        
        return chunks
    
    def clean_text(self, text: str) -> str:
        """Очистить текст"""
        if not text:
            return ""
        
        # Убираем лишние пробелы и переносы строк
        text = ' '.join(text.split())
        
        # Убираем HTML теги (если есть)
        import re
        text = re.sub(r'<[^>]+>', '', text)
        
        return text.strip()
    
    def generate_embedding_for_chunk(self, chunk_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Сгенерировать эмбединг для чанка"""
        try:
            chunk_text = chunk_data['chunk_text']
            logger.info(f"📝 Обработка товара {chunk_data['product_id']}: '{chunk_text[:100]}...'")
            
            # Генерируем эмбеддинг
            embedding_start = time.time()
            embedding_vector = self.embedding_service.generate_embedding(chunk_text)
            embedding_time = time.time() - embedding_start
            
            # Определяем тип эмбеддинга
            embedding_type = self.embedding_service.get_embedding_type(embedding_vector)
            
            # Обновляем статистику
            if embedding_type == 'sentence_transformer':
                self.stats['sentence_transformer_embeddings'] += 1
            else:
                self.stats['hash_fallbacks'] += 1
            
            logger.info(f"✅ Эмбеддинг сгенерирован (тип: {embedding_type}, время: {embedding_time:.3f}s)")
            
            # Создаем числовой ID
            numeric_id = int(f"{chunk_data['product_id']}{chunk_data['chunk_index']:03d}")
            
            embedding_result = {
                'chunk_id': numeric_id,
                'embedding': embedding_vector,
                'metadata': chunk_data['metadata'],
                'generated_at': datetime.now().isoformat(),
                'embedding_type': embedding_type,
                'embedding_time': embedding_time
            }
            
            return embedding_result
            
        except Exception as e:
            logger.error(f"❌ Ошибка генерации эмбеддинга: {e}")
            return None
    
    async def process_product(self, product: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Обработать один товар"""
        logger.info(f"🔄 Обработка товара ID: {product['id']} - {product.get('name', 'Без названия')[:50]}...")
        
        # Создаем чанки
        chunks = self.create_chunks_for_product(product)
        if not chunks:
            logger.warning(f"⚠️ Нет чанков для товара {product['id']}")
            return []
        
        embeddings = []
        
        # Генерируем эмбеддинги
        for chunk in chunks:
            embedding = self.generate_embedding_for_chunk(chunk)
            if embedding:
                embeddings.append(embedding)
                self.stats['successful_chunks'] += 1
            else:
                self.stats['failed_chunks'] += 1
            
            self.stats['total_chunks'] += 1
        
        logger.info(f"✅ Обработано {len(embeddings)} эмбеддингов для товара {product['id']}")
        return embeddings
    
    async def generate_embeddings(self, limit: Optional[int] = None, use_qdrant: bool = True):
        """Генерировать эмбеддинги для всех товаров"""
        logger.info("🚀 Начинаем генерацию эмбеддингов с поддержкой русского языка")
        
        # Подключаемся к базе данных
        if not self.connect_to_database():
            return
        
        # Получаем товары
        products = self.get_products(limit)
        if not products:
            logger.error("❌ Нет товаров для обработки")
            return
        
        self.stats['total_products'] = len(products)
        self.stats['start_time'] = datetime.now()
        
        # Подключаемся к Qdrant
        if use_qdrant:
            if not self.qdrant.test_connection():
                logger.error("❌ Не удалось подключиться к Qdrant")
                return
            
            if not self.qdrant.create_collection():
                logger.error("❌ Не удалось создать коллекцию в Qdrant")
                return
        
        # Обрабатываем товары
        all_embeddings = []
        
        for product in products:
            embeddings = await self.process_product(product)
            all_embeddings.extend(embeddings)
            self.stats['processed_products'] += 1
            
            # Вставляем в Qdrant
            if use_qdrant and embeddings:
                if self.qdrant.insert_embeddings(embeddings):
                    self.stats['qdrant_inserted'] += len(embeddings)
        
        self.stats['end_time'] = datetime.now()
        
        # Сохраняем результаты
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"embeddings_russian_{timestamp}.json"
        
        self.save_embeddings_to_file(all_embeddings, filename)
        
        # Выводим статистику
        self.print_final_stats()
    
    def save_embeddings_to_file(self, embeddings: List[Dict[str, Any]], filename: str):
        """Сохранить эмбеддинги в файл"""
        try:
            stats_copy = self.stats.copy()
            if stats_copy.get('start_time'):
                stats_copy['start_time'] = stats_copy['start_time'].isoformat()
            if stats_copy.get('end_time'):
                stats_copy['end_time'] = stats_copy['end_time'].isoformat()
            
            data = {
                'metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'total_embeddings': len(embeddings),
                    'embedding_method': 'sentence_transformers_russian',
                    'stats': stats_copy
                },
                'embeddings': embeddings
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
            
            logger.info(f"💾 Эмбеддинги сохранены в файл: {filename}")
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения файла: {e}")
    
    def print_final_stats(self):
        """Вывести финальную статистику"""
        print("\n" + "="*60)
        print("📊 ФИНАЛЬНАЯ СТАТИСТИКА ГЕНЕРАЦИИ ЭМБЕДДИНГОВ")
        print("="*60)
        print(f"📈 Общие показатели:")
        print(f"   Всего товаров: {self.stats['total_products']}")
        print(f"   Обработано товаров: {self.stats['processed_products']}")
        print(f"   Всего чанков: {self.stats['total_chunks']}")
        print(f"   Успешных чанков: {self.stats['successful_chunks']}")
        print(f"   Неудачных чанков: {self.stats['failed_chunks']}")
        print(f"   Вставлено в Qdrant: {self.stats['qdrant_inserted']}")
        
        print(f"\n🧠 Типы эмбеддингов:")
        print(f"   Sentence Transformers: {self.stats['sentence_transformer_embeddings']}")
        print(f"   Хеш fallback: {self.stats['hash_fallbacks']}")
        
        if self.stats['start_time'] and self.stats['end_time']:
            duration = self.stats['end_time'] - self.stats['start_time']
            print(f"\n⏱️  Время выполнения: {duration}")
        
        print(f"\n💡 Особенности:")
        print(f"   ✅ Поддержка русского языка")
        print(f"   🧠 Sentence Transformers для качественных эмбеддингов")
        print(f"   🔄 Fallback на хеш-метод при ошибках")
        print("="*60)

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Генератор эмбеддингов с поддержкой русского языка')
    parser.add_argument('--limit', type=int, help='Лимит товаров для обработки')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--no-qdrant', action='store_true', help='Не сохранять в Qdrant')
    
    args = parser.parse_args()
    
    # Создаем генератор
    generator = RussianEmbeddingGenerator(args.qdrant_url)
    
    # Запускаем генерацию
    await generator.generate_embeddings(
        limit=args.limit,
        use_qdrant=not args.no_qdrant
    )

if __name__ == "__main__":
    asyncio.run(main())
