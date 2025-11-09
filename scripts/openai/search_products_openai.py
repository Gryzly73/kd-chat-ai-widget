#!/usr/bin/env python3
"""
Скрипт для поиска товаров через OpenAI text-embedding-ada-002 эмбеддинги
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

class OpenAIProductSearch:
    """Поиск товаров через OpenAI эмбеддинги"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", collection_name: str = "product_embeddings_openai"):
        self.qdrant_url = qdrant_url
        self.collection_name = collection_name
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
    
    async def generate_openai_query_embedding(self, query_text: str) -> List[float]:
        """Генерирует эмбединг для поискового запроса через OpenAI"""
        try:
            logger.info(f"[EMBEDDING] Генерируем OpenAI эмбединг для запроса: '{query_text}'")
            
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
                    "input": query_text
                },
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                embedding_vector = data["data"][0]["embedding"]
                
                logger.info(f"[EMBEDDING] OpenAI эмбединг сгенерирован:")
                logger.info(f"   Размер: {len(embedding_vector)} измерений")
                logger.info(f"   Первые 5 значений: {embedding_vector[:5]}")
                
                return embedding_vector
            else:
                raise Exception(f"OpenAI API error: {response.status_code} - {response.text}")
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации OpenAI эмбединга: {e}")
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
            query_embedding = await self.generate_openai_query_embedding(query_text)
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
                return results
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
        print("РЕЗУЛЬТАТЫ ПОИСКА OPENAI")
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
            print("ИНФОРМАЦИЯ О КОЛЛЕКЦИИ OPENAI")
            print("="*60)
            print(f"Название: {self.collection_name}")
            print(f"Количество точек (чанков): {stats.get('points_count', 'N/A')}")
            print(f"Размер вектора: {vectors_config.get('size', 'N/A')}")
            print(f"Метрика расстояния: {vectors_config.get('distance', 'N/A')}")
            print("="*60)
        else:
            print(f"[ERROR] Не удалось получить информацию о коллекции {self.collection_name}")
    
    def load_queries_from_file(self, file_path: str) -> List[str]:
        """Загрузить запросы из файла"""
        try:
            if not os.path.exists(file_path):
                logger.error(f"[ERROR] Файл не найден: {file_path}")
                return []
            
            with open(file_path, 'r', encoding='utf-8') as f:
                if file_path.endswith('.json'):
                    data = json.load(f)
                    if isinstance(data, list):
                        return data
                    else:
                        logger.error(f"[ERROR] JSON файл должен содержать массив строк")
                        return []
                elif file_path.endswith('.txt'):
                    return [line.strip() for line in f if line.strip()]
                elif file_path.endswith('.csv'):
                    import csv
                    reader = csv.reader(f)
                    return [row[0] for row in reader if row and row[0].strip()]
                else:
                    logger.error(f"[ERROR] Неподдерживаемый формат файла: {file_path}")
                    return []
                    
        except Exception as e:
            logger.error(f"[ERROR] Ошибка загрузки файла {file_path}: {e}")
            return []
    
    def save_results_to_file(self, results: List[Dict[str, Any]], output_file: str, queries: List[str] = None):
        """Сохранить результаты в файл"""
        try:
            # Создаем директорию results если не существует
            os.makedirs(str(RESULTS_DIR), exist_ok=True)
            
            if not output_file:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = f"results/openai_batch_results_{timestamp}.json"
            
            output_path = output_file
            
            # Создаем упрощенный формат для лучшей читаемости
            simplified_results = self._create_simplified_results(results, queries)
            
            export_data = {
                "metadata": {
                    "exported_at": datetime.now().isoformat(),
                    "total_queries": len(queries) if queries else 1,
                    "total_results": len(results),
                    "collection_name": self.collection_name,
                    "qdrant_url": self.qdrant_url,
                    "method": "openai_text_embedding_ada_002"
                },
                "queries": queries if queries else [],
                "results": results,
                "simplified_results": simplified_results
            }
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            # Создаем дополнительный упрощенный файл для лучшей читаемости
            simplified_path = output_path.replace('.json', '_simplified.json')
            with open(simplified_path, 'w', encoding='utf-8') as f:
                json.dump(simplified_results, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Результаты сохранены в файл: {output_path}")
            logger.info(f"Упрощенные результаты сохранены в файл: {simplified_path}")
            print(f"\n✅ Результаты сохранены в файл: {output_path}")
            print(f"✅ Упрощенные результаты сохранены в файл: {simplified_path}")
            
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
                        "product_name": payload.get("product_name", "Неизвестно"),
                        "product_id": payload.get("product_id", "Неизвестно"),
                        "similarity_score": round(result.get("score", 0), 4),
                        "similarity_percent": f"{round(result.get('score', 0) * 100, 1)}%"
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
                    "product_name": payload.get("product_name", "Неизвестно"),
                    "product_id": payload.get("product_id", "Неизвестно"),
                    "similarity_score": round(result.get("score", 0), 4),
                    "similarity_percent": f"{round(result.get('score', 0) * 100, 1)}%"
                })
            
            simplified.append(simplified_query)
        
        return simplified

    async def run_batch_search(self, queries: List[str], limit: int = 10) -> List[Dict[str, Any]]:
        """Выполнить пакетный поиск"""
        all_results = []
        
        print(f"\n🚀 Начинаем пакетный поиск через OpenAI для {len(queries)} запросов...")
        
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
        
        print(f"\n🎯 Пакетный поиск через OpenAI завершен!")
        print(f"Всего запросов: {len(queries)}")
        print(f"Успешных: {len([r for r in all_results if 'error' not in r])}")
        print(f"С ошибками: {len([r for r in all_results if 'error' in r])}")
        
        return all_results

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Поиск товаров через OpenAI text-embedding-ada-002 Embeddings')
    parser.add_argument('query', nargs='?', help='Текст для поиска')
    parser.add_argument('--limit', type=int, default=10, help='Количество результатов')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--collection-name', default='product_embeddings_openai', help='Название коллекции в Qdrant')
    parser.add_argument('--stats', action='store_true', help='Показать статистику коллекции')
    parser.add_argument('--stats-only', action='store_true', help='Показать только статистику без поиска')
    
    # Новые параметры для пакетной обработки
    parser.add_argument('--batch', action='store_true', help='Пакетный режим обработки')
    parser.add_argument('--queries-file', default='scripts/sample_queries.json', help='Файл с запросами для пакетной обработки')
    parser.add_argument('--output-file', help='Файл для сохранения результатов (по умолчанию: openai_batch_results_TIMESTAMP.json)')
    
    args = parser.parse_args()
    
    searcher = OpenAIProductSearch(
        qdrant_url=args.qdrant_url,
        collection_name=args.collection_name
    )
    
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
        print(f"📦 Пакетный режим OpenAI: загружаем запросы из {args.queries_file}")
        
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
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"results/openai_batch_results_{timestamp}.json"
        
        searcher.save_results_to_file(results, output_file, queries)
        return
    
    # Проверяем наличие запроса для поиска
    if not args.query:
        print("[ERROR] Необходимо указать текст для поиска")
        print("Использование:")
        print("  python scripts/search_products_openai.py \"текст запроса\"")
        print("  python scripts/search_products_openai.py --batch")
        print("  python scripts/search_products_openai.py --stats-only")
        return
    
    # Выполняем поиск
    results = await searcher.search_similar_products(args.query, args.limit)
    searcher.format_search_results(results)

if __name__ == "__main__":
    asyncio.run(main())
