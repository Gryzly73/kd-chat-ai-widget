#!/usr/bin/env python3
"""
Скрипт для поиска похожих товаров через Qdrant векторную базу данных
Использование: 
  python search_products_qdrant.py "текст запроса" [--limit N] [--qdrant-url URL]
  python search_products_qdrant.py --batch [--queries-file FILE] [--output-file FILE]
"""

import os
import sys
import argparse
import json
import logging
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional
import requests

# Добавить путь к backend для импорта AI сервиса
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

# Добавить путь к scripts для импорта универсального сервиса
scripts_path = os.path.dirname(__file__)
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

from backend.app.services.ai_service import AIService
from scripts.core.universal_embedding_service import UniversalEmbeddingService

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
        self.universal_embedding_service = UniversalEmbeddingService()
    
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
    
    async def generate_query_embedding(self, query_text: str) -> List[float]:
        """Генерирует эмбединг для поискового запроса через универсальный сервис"""
        try:
            logger.info(f"[EMBEDDING] Генерируем эмбединг для запроса: '{query_text}'")
            
            # Используем универсальный сервис эмбеддингов
            embedding_result = await self.universal_embedding_service.generate_embedding(query_text)
            
            logger.info(f"[EMBEDDING] Эмбединг сгенерирован:")
            logger.info(f"   Метод: {embedding_result.method.value}")
            logger.info(f"   Размер: {embedding_result.dimensions} измерений")
            logger.info(f"   Время: {embedding_result.generation_time:.3f}s")
            
            return embedding_result.embedding
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации эмбединга: {e}")
            # Fallback на хеш-метод
            return self._generate_hash_fallback(query_text)
    
    def _generate_hash_fallback(self, query_text: str) -> List[float]:
        """Fallback метод генерации хеш-эмбединга"""
        import hashlib
        import struct
        
        text_hash = hashlib.sha256(query_text.encode('utf-8')).digest()
        embedding = []
        
        # Используем размер вектора от универсального сервиса
        vector_size = self.universal_embedding_service.get_qdrant_config()["vector_size"]
        
        for i in range(vector_size):
            byte_index = i % len(text_hash)
            hash_bytes = text_hash[byte_index:byte_index + 4]
            if len(hash_bytes) < 4:
                hash_bytes = hash_bytes + text_hash[:4-len(hash_bytes)]
            
            hash_int = struct.unpack('>I', hash_bytes)[0]
            normalized = (hash_int / 0xFFFFFFFF) * 2 - 1
            embedding.append(normalized)
        
        logger.warning(f"[FALLBACK] Использован хеш-эмбединг размером {len(embedding)}")
        return embedding
    
    async def search_similar_products(self, query_text: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Поиск похожих товаров"""
        try:
            logger.info(f"[SEARCH] Поиск товаров по запросу: '{query_text}'")
            
            # Генерируем эмбединг для запроса
            query_embedding = await self.generate_query_embedding(query_text)
            logger.info(f"[SEARCH] Эмбединг запроса размером {len(query_embedding)}")
            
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
                response_data = response.json()
                # Проверяем, это ответ от настоящего Qdrant или от mock сервера
                if 'result' in response_data:
                    # Настоящий Qdrant
                    results = response_data.get('result', [])
                else:
                    # Mock сервер возвращает массив напрямую
                    results = response_data if isinstance(response_data, list) else []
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
            print("[ERROR] Товары не найдены")
            return
        
        print("\n" + "="*80)
        print("РЕЗУЛЬТАТЫ ПОИСКА")
        print("="*80)

        for i, result in enumerate(results, 1):
            payload = result.get('payload', {})
            score = result.get('score', 0)
            
            print(f"\n[PRODUCT] Товар #{i}")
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
            # Проверяем, это ответ от настоящего Qdrant или от mock сервера
            if 'result' in stats:
                # Настоящий Qdrant
                result = stats.get('result', {})
                print("\n" + "="*60)
                print("📊 ИНФОРМАЦИЯ О КОЛЛЕКЦИИ")
                print("="*60)
                print(f"Название: {self.collection_name}")
                print(f"Размер вектора: {result.get('config', {}).get('params', {}).get('vectors', {}).get('size', 'N/A')}")
                print(f"Метрика расстояния: {result.get('config', {}).get('params', {}).get('vectors', {}).get('distance', 'N/A')}")
                print(f"Количество точек (чанков): {result.get('points_count', 'N/A')}")
                print(f"Статус: {result.get('status', 'N/A')}")
                print(f"Количество сегментов: {result.get('segments_count', 'N/A')}")
                print(f"Проиндексированных векторов: {result.get('indexed_vectors_count', 'N/A')}")
                print("="*60)
            else:
                # Mock сервер
                print("\n" + "="*60)
                print("📊 ИНФОРМАЦИЯ О КОЛЛЕКЦИИ")
                print("="*60)
                print(f"Название: {stats.get('name', self.collection_name)}")
                print(f"Размер вектора: {stats.get('vectors', {}).get('size', 'N/A')}")
                print(f"Метрика расстояния: {stats.get('vectors', {}).get('distance', 'N/A')}")
                print(f"Количество точек (чанков): {stats.get('points_count', 'N/A')}")
                print(f"Статус: {stats.get('status', 'N/A')}")
                print("="*60)
        else:
            print("❌ Не удалось получить информацию о коллекции")

    def load_queries_from_file(self, file_path: str) -> List[str]:
        """Загрузить запросы из файла"""
        try:
            if not os.path.exists(file_path):
                logger.error(f"Файл не найден: {file_path}")
                return []
            
            with open(file_path, 'r', encoding='utf-8') as f:
                if file_path.endswith('.json'):
                    queries = json.load(f)
                    if isinstance(queries, list):
                        return queries
                    else:
                        logger.error("JSON файл должен содержать массив строк")
                        return []
                else:
                    # TXT или CSV файл
                    queries = []
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            queries.append(line)
                    return queries
        except Exception as e:
            logger.error(f"Ошибка загрузки файла {file_path}: {e}")
            return []

    def save_results_to_file(self, results: List[Dict[str, Any]], output_file: str, queries: List[str] = None):
        """Сохранить результаты в файл"""
        try:
            # Создаем папку results если её нет
            results_dir = str(RESULTS_DIR)
            if not os.path.exists(results_dir):
                os.makedirs(results_dir)
            
            output_path = os.path.join(results_dir, output_file)
            
            # Подготавливаем данные для сохранения
            export_data = {
                "metadata": {
                    "exported_at": datetime.now().isoformat(),
                    "total_queries": len(queries) if queries else 1,
                    "total_results": len(results),
                    "collection_name": self.collection_name,
                    "qdrant_url": self.qdrant_url
                },
                "queries": queries if queries else [],
                "results": results
            }
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Результаты сохранены в файл: {output_path}")
            print(f"\n✅ Результаты сохранены в файл: {output_path}")
            
        except Exception as e:
            logger.error(f"Ошибка сохранения результатов: {e}")
            print(f"❌ Ошибка сохранения результатов: {e}")

    async def run_batch_search(self, queries: List[str], limit: int = 10) -> List[Dict[str, Any]]:
        """Выполнить пакетный поиск"""
        all_results = []
        
        print(f"\n🚀 Начинаем пакетный поиск для {len(queries)} запросов...")
        
        for i, query in enumerate(queries, 1):
            print(f"\n[{i}/{len(queries)}] Поиск: '{query}'")
            
            try:
                results = await self.search_similar_products(query, limit)
                
                # Добавляем информацию о запросе к результатам
                query_results = {
                    "query": query,
                    "query_index": i,
                    "results_count": len(results),
                    "results": results
                }
                all_results.append(query_results)
                
                print(f"✅ Найдено {len(results)} результатов")
                
            except Exception as e:
                logger.error(f"Ошибка поиска для запроса '{query}': {e}")
                error_result = {
                    "query": query,
                    "query_index": i,
                    "results_count": 0,
                    "error": str(e),
                    "results": []
                }
                all_results.append(error_result)
                print(f"❌ Ошибка: {e}")
        
        print(f"\n🎯 Пакетный поиск завершен!")
        print(f"Всего запросов: {len(queries)}")
        print(f"Успешных: {len([r for r in all_results if 'error' not in r])}")
        print(f"С ошибками: {len([r for r in all_results if 'error' in r])}")
        
        return all_results

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Поиск товаров через Qdrant')
    parser.add_argument('query', nargs='?', help='Текст для поиска')
    parser.add_argument('--limit', type=int, default=10, help='Количество результатов')
    parser.add_argument('--qdrant-url', default='http://localhost:8000', help='URL Qdrant сервера')
    parser.add_argument('--stats', action='store_true', help='Показать статистику коллекции')
    parser.add_argument('--stats-only', action='store_true', help='Показать только статистику без поиска')
    
    # Новые параметры для пакетной обработки
    parser.add_argument('--batch', action='store_true', help='Пакетный режим обработки')
    parser.add_argument('--queries-file', default='scripts/sample_queries.json', help='Файл с запросами для пакетной обработки')
    parser.add_argument('--output-file', help='Файл для сохранения результатов (по умолчанию: batch_results_TIMESTAMP.json)')
    
    args = parser.parse_args()
    
    searcher = ProductSearchQdrant(qdrant_url=args.qdrant_url)
    
    # Проверяем подключение
    if not searcher.test_connection():
        print("❌ Не удалось подключиться к Qdrant")
        return
    
    # Показываем статистику если запрошено
    if args.stats or args.stats_only:
        searcher.print_collection_info()
    
    # Если только статистика - выходим
    if args.stats_only:
        return
    
    # Пакетный режим
    if args.batch:
        print(f"📦 Пакетный режим: загружаем запросы из {args.queries_file}")
        
        queries = searcher.load_queries_from_file(args.queries_file)
        if not queries:
            print(f"❌ Не удалось загрузить запросы из файла {args.queries_file}")
            return
        
        print(f"✅ Загружено {len(queries)} запросов")
        
        # Выполняем пакетный поиск
        results = await searcher.run_batch_search(queries, args.limit)
        
        # Сохраняем результаты
        if args.output_file:
            output_file = args.output_file
        else:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"batch_search_results_{timestamp}.json"
        
        searcher.save_results_to_file(results, output_file, queries)
        return
    
    # Проверяем наличие запроса для поиска
    if not args.query:
        print("❌ Необходимо указать текст для поиска")
        print("Использование:")
        print("  python -m scripts.search_products_qdrant \"текст запроса\"")
        print("  python -m scripts.search_products_qdrant --batch")
        print("  python -m scripts.search_products_qdrant --stats-only")
        return
    
    # Выполняем поиск
    results = await searcher.search_similar_products(args.query, args.limit)
    searcher.format_search_results(results)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
