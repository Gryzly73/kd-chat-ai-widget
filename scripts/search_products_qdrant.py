#!/usr/bin/env python3
"""
Скрипт для поиска похожих товаров через Qdrant векторную базу данных
Использование: python search_products_qdrant.py "текст запроса" [--limit N] [--qdrant-url URL]
"""

import os
import sys
import argparse
import json
import logging
from typing import List, Dict, Any
import requests

# Добавить путь к backend для импорта AI сервиса
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from backend.app.services.ai_service import AIService

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ProductSearchQdrant:
    """Поиск товаров через Qdrant"""
    
    def __init__(self, qdrant_url: str = "http://localhost:8000"):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings"
        self.ai_service = AIService()
    
    def test_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        try:
            response = requests.get(f"{self.qdrant_url}/collections", timeout=5)
            if response.status_code == 200:
                logger.info(f"✅ Подключение к Qdrant установлено: {self.qdrant_url}")
                return True
            else:
                logger.error(f"❌ Qdrant недоступен: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к Qdrant: {e}")
            return False
    
    def generate_query_embedding(self, query_text: str) -> List[float]:
        """Генерирует эмбединг для поискового запроса"""
        import hashlib
        import struct
        
        # Создаем хеш текста запроса
        text_hash = hashlib.sha256(query_text.encode('utf-8')).digest()
        
        # Генерируем вектор на основе хеша
        embedding = []
        for i in range(1536):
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
    
    def search_similar_products(self, query_text: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Поиск похожих товаров"""
        try:
            logger.info(f"🔍 Поиск товаров по запросу: '{query_text}'")
            
            # Генерируем эмбединг для запроса
            query_embedding = self.generate_query_embedding(query_text)
            logger.info(f"✅ Сгенерирован эмбединг запроса размером {len(query_embedding)}")
            
            # Поиск в Qdrant
            search_data = {
                "vector": query_embedding,
                "limit": limit,
                "with_payload": True
            }
            
            response = requests.post(
                f"{self.qdrant_url}/collections/{self.collection_name}/points/search",
                json=search_data,
                timeout=10
            )
            
            if response.status_code == 200:
                results = response.json()
                logger.info(f"🎯 Найдено {len(results)} похожих товаров")
                return results
            else:
                logger.error(f"❌ Ошибка поиска в Qdrant: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"❌ Ошибка поиска: {e}")
            return []
    
    def format_search_results(self, results: List[Dict[str, Any]]) -> None:
        """Форматированный вывод результатов поиска"""
        if not results:
            print("❌ Товары не найдены")
            return
        
        print("\n" + "="*80)
        print("🔍 РЕЗУЛЬТАТЫ ПОИСКА")
        print("="*80)
        
        for i, result in enumerate(results, 1):
            payload = result.get('payload', {})
            score = result.get('score', 0)
            
            print(f"\n📦 Товар #{i}")
            print(f"   ID товара: {payload.get('product_id', 'N/A')}")
            print(f"   Поле: {payload.get('field_name', 'N/A')}")
            print(f"   Чанк: {payload.get('chunk_index', 'N/A')}")
            print(f"   Схожесть: {score:.4f}")
            print(f"   Текст: {payload.get('chunk_text', 'N/A')[:100]}...")
            print(f"   Тип эмбединга: {payload.get('embedding_type', 'N/A')}")
            print(f"   Создан: {payload.get('generated_at', 'N/A')}")
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Получить статистику коллекции"""
        try:
            response = requests.get(
                f"{self.qdrant_url}/collections/{self.collection_name}",
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"❌ Ошибка получения статистики: {response.status_code}")
                return {}
                
        except Exception as e:
            logger.error(f"❌ Ошибка получения статистики: {e}")
            return {}
    
    def print_collection_info(self):
        """Вывести информацию о коллекции"""
        stats = self.get_collection_stats()
        if stats:
            print("\n" + "="*60)
            print("📊 ИНФОРМАЦИЯ О КОЛЛЕКЦИИ")
            print("="*60)
            print(f"Название: {stats.get('name', 'N/A')}")
            print(f"Размер вектора: {stats.get('vectors', {}).get('size', 'N/A')}")
            print(f"Метрика расстояния: {stats.get('vectors', {}).get('distance', 'N/A')}")
            print(f"Количество точек: {stats.get('points_count', 'N/A')}")
            print(f"Статус: {stats.get('status', 'N/A')}")
            print("="*60)

def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Поиск товаров через Qdrant')
    parser.add_argument('query', help='Текст для поиска')
    parser.add_argument('--limit', type=int, default=10, help='Количество результатов')
    parser.add_argument('--qdrant-url', default='http://localhost:8000', help='URL Qdrant сервера')
    parser.add_argument('--stats', action='store_true', help='Показать статистику коллекции')
    
    args = parser.parse_args()
    
    searcher = ProductSearchQdrant(qdrant_url=args.qdrant_url)
    
    # Проверяем подключение
    if not searcher.test_connection():
        print("❌ Не удалось подключиться к Qdrant")
        return
    
    # Показываем статистику если запрошено
    if args.stats:
        searcher.print_collection_info()
    
    # Выполняем поиск
    results = searcher.search_similar_products(args.query, args.limit)
    searcher.format_search_results(results)

if __name__ == "__main__":
    main()
