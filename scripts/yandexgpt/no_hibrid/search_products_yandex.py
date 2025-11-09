#!/usr/bin/env python3
"""
Скрипт для поиска товаров через YandexGPT Embeddings и Qdrant
Использование: 
  python search_products_yandex.py "текст запроса" [--limit N] [--qdrant-url URL]
  python search_products_yandex.py --batch [--queries-file FILE] [--output-file FILE]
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

from backend.app.services.ai_service import AIService
from scripts.core.universal_embedding_service import UniversalEmbeddingService

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class YandexGPTProductSearch:
    """Поиск товаров через YandexGPT Embeddings"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings_yandex"
        self.ai_service = AIService()
        self.universal_embedding_service = UniversalEmbeddingService()
    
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
    
    async def generate_yandex_query_embedding(self, query_text: str) -> List[float]:
        """Генерирует эмбединг для поискового запроса через YandexGPT"""
        try:
            logger.info(f"[EMBEDDING] Генерируем YandexGPT эмбединг для запроса: '{query_text}'")
            
            # Проверяем наличие API ключей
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
                    "text": query_text
                },
                timeout=30,
                proxies={"http": None, "https": None}  # Отключаем прокси
            )
            
            if response.status_code == 200:
                data = response.json()
                embedding_vector = data.get("embedding", [])
                
                logger.info(f"[EMBEDDING] YandexGPT эмбединг сгенерирован:")
                logger.info(f"   Размер: {len(embedding_vector)} измерений")
                logger.info(f"   Первые 5 значений: {embedding_vector[:5]}")
                
                return embedding_vector
            else:
                raise Exception(f"YandexGPT API error: {response.status_code} - {response.text}")
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации YandexGPT эмбединга: {e}")
            logger.info(f"[FALLBACK] Используем универсальный сервис...")
            
            # Fallback на универсальный сервис
            embedding_result = await self.universal_embedding_service.generate_embedding(query_text)
            
            logger.info(f"[EMBEDDING] Fallback эмбединг сгенерирован:")
            logger.info(f"   Метод: {embedding_result.method.value}")
            logger.info(f"   Размер: {embedding_result.dimensions} измерений")
            
            return embedding_result.embedding
    
    async def search_similar_products(self, query_text: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Поиск похожих товаров"""
        try:
            logger.info(f"[SEARCH] Поиск товаров по запросу: '{query_text}'")
            
            # Генерируем эмбединг для запроса
            query_embedding = await self.generate_yandex_query_embedding(query_text)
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
                results = response_data.get('result', [])
                logger.info(f"[SUCCESS] Найдено {len(results)} товаров")
                
                # Дедупликация по product_id
                seen_product_ids = set()
                unique_results = []
                for item in results:
                    payload = item.get('payload', {})
                    product_id = payload.get('product_id')
                    
                    if product_id and product_id not in seen_product_ids:
                        seen_product_ids.add(product_id)
                        unique_results.append(item)
                
                # Ограничиваем количеством результатов
                unique_results = unique_results[:limit]
                
                logger.info(f"[FILTER] После дедупликации: {len(unique_results)} уникальных товаров (лимит: {limit})")
                return unique_results
            else:
                logger.error(f"[ERROR] Ошибка поиска в Qdrant: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка поиска: {e}")
            return []
    
    def format_search_results(self, results: List[Dict[str, Any]]) -> None:
        """Форматированный вывод результатов поиска"""
        if not results:
            print("[ERROR] Товары не найдены")
            return
        
        print("\n" + "="*80)
        print("РЕЗУЛЬТАТЫ ПОИСКА YANDEXGPT")
        print("="*80)

        for i, result in enumerate(results, 1):
            payload = result.get('payload', {})
            score = result.get('score', 0)
            
            print(f"\n[PRODUCT] Товар #{i}")
            print(f"   ID товара: {payload.get('product_id', 'N/A')}")
            print(f"   Название: {payload.get('product_name', 'N/A')}")
            print(f"   Поле: {payload.get('field_name', 'N/A')}")
            print(f"   Чанк: {payload.get('chunk_index', 'N/A')}")
            print(f"   Схожесть: {score:.4f}")
            print(f"   Текст: {payload.get('chunk_text', 'N/A')[:100]}...")
            print(f"   Тип эмбединга: {payload.get('embedding_type', 'N/A')}")
            print(f"   Создан: {payload.get('generated_at', 'N/A')}")
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Получить статистику коллекции"""
        try:
            response = requests.get(f"{self.qdrant_url}/collections/{self.collection_name}", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return data.get('result', {})
            else:
                logger.error(f"[ERROR] Ошибка получения статистики: {response.status_code}")
                return {}
        except Exception as e:
            logger.error(f"[ERROR] Ошибка получения статистики: {e}")
            return {}
    
    def print_collection_info(self):
        """Вывести информацию о коллекции"""
        stats = self.get_collection_stats()
        
        if stats:
            config = stats.get('config', {})
            vectors_config = config.get('params', {}).get('vectors', {})
            
            print("\n" + "="*60)
            print("ИНФОРМАЦИЯ О КОЛЛЕКЦИИ YANDEXGPT")
            print("="*60)
            print(f"Название: {self.collection_name}")
            print(f"Количество точек (чанков): {stats.get('points_count', 'N/A')}")
            print(f"Размер вектора: {vectors_config.get('size', 'N/A')}")
            print(f"Метрика расстояния: {vectors_config.get('distance', 'N/A')}")
            print(f"Статус: {stats.get('status', 'N/A')}")
            print("="*60)
        else:
            print("[ERROR] Не удалось получить информацию о коллекции")

    def load_queries_from_file(self, file_path: str) -> List[str]:
        """Загрузить запросы из файла"""
        try:
            # Если файл не найден по указанному пути, пробуем рядом со скриптом
            if not os.path.exists(file_path):
                script_dir = os.path.dirname(os.path.abspath(__file__))
                local_path = os.path.join(script_dir, os.path.basename(file_path))
                if os.path.exists(local_path):
                    file_path = local_path
                    logger.info(f"Файл найден рядом со скриптом: {file_path}")
                else:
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
            
            # Упрощенный формат результатов
            simplified_results = []
            
            for i, result_group in enumerate(results):
                query = result_group.get("query", "")
                query_results = result_group.get("results", [])
                
                # Формируем упрощенную структуру
                simplified_query = {
                    "query": query,
                    "results_count": len(query_results),
                    "results": []
                }
                
                for result in query_results:
                    payload = result.get("payload", {})
                    simplified_query["results"].append({
                        "score": result.get("score", 0),
                        "payload": {
                            "product_id": payload.get("product_id"),
                            "product_name": payload.get("product_name", "")
                        }
                    })
                
                simplified_results.append(simplified_query)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(simplified_results, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Результаты сохранены в файл: {output_path}")
            print(f"\n✅ Результаты сохранены в файл: {output_path}")
            
        except Exception as e:
            logger.error(f"Ошибка сохранения результатов: {e}")
            print(f"❌ Ошибка сохранения результатов: {e}")
    
    def _create_simplified_results(self, results: List[Dict[str, Any]], queries: List[str] = None) -> List[Dict[str, Any]]:
        """Создать упрощенный формат результатов для лучшей читаемости"""
        simplified = []
        
        if queries and len(queries) > 1:
            # Пакетный поиск - группируем по запросам
            for result_group in results:
                query = result_group.get("query", "")
                query_results = result_group.get("results", [])
                
                simplified_query = {
                    "query": query,
                    "results_count": len(query_results),
                    "top_results": []
                }
                
                for i, result in enumerate(query_results[:3], 1):  # Только топ-3
                    payload = result.get("payload", {})
                    simplified_query["top_results"].append({
                        "rank": i,
                        "score": round(result.get("score", 0), 4),
                        "product_id": payload.get("product_id", "Неизвестно"),
                        "product_name": payload.get("product_name", "Неизвестно"),
                        "chunk_text": payload.get("chunk_text", "Неизвестно")
                    })
                
                simplified.append(simplified_query)
        else:
            # Одиночный поиск
            query = queries[0] if queries else "Неизвестный запрос"
            simplified_query = {
                "query": query,
                "results_count": len(results),
                "top_results": []
            }
            
            for i, result in enumerate(results[:5], 1):  # Топ-5 для одиночного поиска
                payload = result.get("payload", {})
                simplified_query["top_results"].append({
                    "rank": i,
                    "score": round(result.get("score", 0), 4),
                    "product_id": payload.get("product_id", "Неизвестно"),
                    "product_name": payload.get("product_name", "Неизвестно"),
                    "chunk_text": payload.get("chunk_text", "Неизвестно")
                })
            
            simplified.append(simplified_query)
        
        return simplified

    async def run_batch_search(self, queries: List[str], limit: int = 4) -> List[Dict[str, Any]]:
        """Выполнить пакетный поиск"""
        all_results = []
        
        print(f"\n🚀 Начинаем пакетный поиск через YandexGPT для {len(queries)} запросов...")
        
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
        
        print(f"\n🎯 Пакетный поиск через YandexGPT завершен!")
        print(f"Всего запросов: {len(queries)}")
        print(f"Успешных: {len([r for r in all_results if 'error' not in r])}")
        print(f"С ошибками: {len([r for r in all_results if 'error' in r])}")
        
        return all_results

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Поиск товаров через YandexGPT Embeddings')
    parser.add_argument('query', nargs='?', help='Текст для поиска')
    parser.add_argument('--limit', type=int, default=4, help='Количество результатов')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--stats', action='store_true', help='Показать статистику коллекции')
    parser.add_argument('--stats-only', action='store_true', help='Показать только статистику без поиска')
    
    # Новые параметры для пакетной обработки
    parser.add_argument('--batch', action='store_true', help='Пакетный режим обработки')
    parser.add_argument('--queries-file', default='scripts/sample_queries.json', help='Файл с запросами для пакетной обработки')
    parser.add_argument('--output-file', help='Файл для сохранения результатов (по умолчанию: yandex_batch_results_TIMESTAMP.json)')
    
    args = parser.parse_args()
    
    searcher = YandexGPTProductSearch(qdrant_url=args.qdrant_url)
    
    # Проверяем подключение
    if not searcher.test_connection():
        print("[ERROR] Не удалось подключиться к Qdrant")
        return
    
    # Показываем статистику если запрошено
    if args.stats or args.stats_only:
        searcher.print_collection_info()
    
    # Если только статистика - выходим
    if args.stats_only:
        return
    
    # Пакетный режим
    if args.batch:
        print(f"📦 Пакетный режим YandexGPT: загружаем запросы из {args.queries_file}")
        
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
            output_file = f"yandex_batch_results_{timestamp}.json"
        
        searcher.save_results_to_file(results, output_file, queries)
        return
    
    # Проверяем наличие запроса для поиска
    if not args.query:
        print("[ERROR] Необходимо указать текст для поиска")
        print("Использование:")
        print("  python -m scripts.search_products_yandex \"текст запроса\"")
        print("  python -m scripts.search_products_yandex --batch")
        print("  python -m scripts.search_products_yandex --stats-only")
        return
    
    # Выполняем поиск
    results = await searcher.search_similar_products(args.query, args.limit)
    searcher.format_search_results(results)

if __name__ == "__main__":
    asyncio.run(main())
