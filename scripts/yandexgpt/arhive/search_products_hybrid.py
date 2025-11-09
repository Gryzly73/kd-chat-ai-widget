#!/usr/bin/env python3
"""
Гибридный поиск товаров: YandexGPT Embeddings + MySQL BM25
Объединяет векторный поиск с полнотекстовым поиском MySQL

Использование: 
  python search_products_hybrid.py "текст запроса" [--limit N] [--vector-weight W] [--bm25-weight W]
  python search_products_hybrid.py --batch [--queries-file FILE]
"""

import os
import sys
import argparse
import json
import logging
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional
import pymysql
import requests
from dotenv import load_dotenv
from pymysql.cursors import DictCursor

# Загружаем переменные из .env файла
load_dotenv()

# Добавить путь к scripts для импорта универсального сервиса
scripts_path = os.path.join(os.path.dirname(__file__), '..')
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

from scripts.core.universal_embedding_service import UniversalEmbeddingService, EmbeddingMethod

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class HybridSearchEngine:
    """Гибридный поиск товаров: векторный + BM25"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", 
                 vector_weight: float = 0.7, 
                 bm25_weight: float = 0.3,
                 collection: str = "yandex"):
        self.qdrant_url = qdrant_url.rstrip('/')
        
        # Поддержка разных коллекций
        collection_map = {
            'yandex': 'product_embeddings_yandex',
            'name_short': 'product_embeddings_name_short',
            'name_only': 'product_embeddings_name_only'
        }
        self.collection_name = collection_map.get(collection, f"product_embeddings_{collection}")
        self.embedding_service = UniversalEmbeddingService()
        
        # Веса для гибридного поиска
        self.vector_weight = vector_weight
        self.bm25_weight = bm25_weight
        
        # Настройки MySQL для BM25
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', 3306)),
            'user': os.getenv('DB_USER', 'root'),
            'password': os.getenv('DB_PASSWORD', 'kultura_password'),
            'database': os.getenv('DB_NAME', 'kultura'),
            'charset': 'utf8mb4',
            'cursorclass': DictCursor
        }
        self.db_connection = None
    
    def connect_to_database(self) -> bool:
        """Подключиться к MySQL"""
        try:
            self.db_connection = pymysql.connect(**self.db_config)
            logger.info(f"[SUCCESS] Подключение к MySQL установлено")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к MySQL: {e}")
            return False
    
    def close_database_connection(self):
        """Закрыть подключение к MySQL"""
        if self.db_connection:
            self.db_connection.close()
            logger.info("[INFO] Подключение к MySQL закрыто")
    
    def test_qdrant_connection(self) -> bool:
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
    
    async def generate_query_embedding(self, query_text: str) -> List[float]:
        """Генерирует эмбеддинг для поискового запроса"""
        try:
            logger.info(f"[EMBEDDING] Генерируем эмбединг для запроса: '{query_text[:100]}...'")
            
            # Явно указываем YandexGPT для совместимости с базой (256 измерений)
            # База содержит эмбеддинги YandexGPT, поэтому запросы должны быть тоже YandexGPT
            embedding_result = await self.embedding_service.generate_embedding(
                query_text, 
                method=EmbeddingMethod.YANDEX_GPT  # Фиксируем YandexGPT для совместимости
            )
            
            logger.info(f"[EMBEDDING] Эмбеддинг сгенерирован:")
            logger.info(f"   Метод: {embedding_result.method.value}")
            logger.info(f"   Размер: {embedding_result.dimensions} измерений")
            
            return embedding_result.embedding
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации эмбединга: {e}")
            logger.info(f"[FALLBACK] Пробуем fallback метод...")
            
            # Fallback на любой доступный метод
            try:
                embedding_result = await self.embedding_service.generate_embedding(query_text)
                logger.info(f"[EMBEDDING] Fallback успешен: {embedding_result.method.value}")
                return embedding_result.embedding
            except:
                return []
    
    async def vector_search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Выполнить векторный поиск в Qdrant"""
        try:
            logger.info(f"[VECTOR] Векторный поиск: '{query}'")
            
            # Генерируем эмбеддинг
            query_embedding = await self.generate_query_embedding(query)
            
            if not query_embedding:
                return []
            
            # Поиск в Qdrant
            search_data = {
                "vector": query_embedding,
                "limit": limit * 2,  # Берем больше для переранжирования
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
                logger.info(f"[VECTOR] Найдено {len(results)} товаров")
                return results
            else:
                logger.error(f"[ERROR] Ошибка векторного поиска: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка векторного поиска: {e}")
            return []
    
    def bm25_search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Выполнить BM25 поиск в MySQL"""
        try:
            logger.info(f"[BM25] Поиск BM25: '{query}'")
            
            if not self.db_connection:
                if not self.connect_to_database():
                    return []
            
            cursor = self.db_connection.cursor()
            
            # MySQL FULLTEXT поиск с BM25 (MATCH ... AGAINST)
            sql = """
            SELECT 
                id, 
                name, 
                short, 
                text,
                MATCH(name, short, text) AGAINST(%s IN NATURAL LANGUAGE MODE) AS bm25_score
            FROM catalog
            WHERE MATCH(name, short, text) AGAINST(%s IN NATURAL LANGUAGE MODE)
            ORDER BY bm25_score DESC
            LIMIT %s
            """
            
            cursor.execute(sql, (query, query, limit * 2))  # Берем больше для переранжирования
            results = cursor.fetchall()
            
            logger.info(f"[BM25] Найдено {len(results)} товаров")
            return results
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка BM25 поиска: {e}")
            logger.info(f"[INFO] Возможно, требуется создание FULLTEXT индекса")
            return []
    
    def merge_results(self, vector_results: List[Dict], 
                     bm25_results: List[Dict],
                     limit: int = 10) -> List[Dict[str, Any]]:
        """Объединить результаты векторного и BM25 поиска"""
        logger.info(f"[MERGE] Объединяем результаты с весами: вектор={self.vector_weight}, BM25={self.bm25_weight}")
        
        hybrid_scores = {}
        
        # Добавляем векторные результаты
        for item in vector_results:
            payload = item.get('payload', {})
            product_id = payload.get('product_id')
            
            if product_id:
                hybrid_scores[product_id] = {
                    'vector_score': item.get('score', 0),
                    'bm25_score': 0,
                    'combined_score': self.vector_weight * item.get('score', 0),
                    'product_data': payload
                }
        
        # Добавляем BM25 результаты
        for item in bm25_results:
            product_id = item.get('id')
            bm25_score = item.get('bm25_score', 0)
            
            if product_id:
                if product_id in hybrid_scores:
                    # Товар есть в обоих списках - объединяем
                    hybrid_scores[product_id]['bm25_score'] = bm25_score
                    hybrid_scores[product_id]['combined_score'] += self.bm25_weight * bm25_score
                else:
                    # Товар только в BM25
                    hybrid_scores[product_id] = {
                        'vector_score': 0,
                        'bm25_score': bm25_score,
                        'combined_score': self.bm25_weight * bm25_score,
                        'product_data': {
                            'product_id': product_id,
                            'product_name': item.get('name'),
                            'product_short': item.get('short'),
                            'product_text': item.get('text')
                        }
                    }
        
        # Сортируем по combined_score
        sorted_results = sorted(
            hybrid_scores.items(),
            key=lambda x: x[1]['combined_score'],
            reverse=True
        )
        
        # Дедупликация: возвращаем только уникальные product_id
        seen_product_ids = set()
        results = []
        for product_id, scores in sorted_results[:limit * 2]:  # Берем больше для фильтрации
            if product_id not in seen_product_ids:
                seen_product_ids.add(product_id)
                result = {
                    'product_id': product_id,
                    'vector_score': scores['vector_score'],
                    'bm25_score': scores['bm25_score'],
                    'combined_score': scores['combined_score'],
                    'payload': scores['product_data']
                }
                results.append(result)
                
                if len(results) >= limit:
                    break
        
        logger.info(f"[MERGE] Итоговых результатов: {len(results)} (после дедупликации)")
        return results
    
    async def search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Выполнить гибридный поиск"""
        import time
        start_time = time.time()
        
        logger.info(f"[HYBRID] Гибридный поиск: '{query}'")
        
        # Параллельный поиск
        vector_results = await self.vector_search(query, limit)
        bm25_results = self.bm25_search(query, limit)
        
        # Объединение результатов
        merged_results = self.merge_results(vector_results, bm25_results, limit)
        
        search_time = time.time() - start_time
        
        return {
            'query': query,
            'results': merged_results,
            'search_time': search_time,
            'results_count': len(merged_results),
            'vector_weight': self.vector_weight,
            'bm25_weight': self.bm25_weight,
            'collection_name': self.collection_name
        }
    
    def format_search_results(self, result: Dict[str, Any]) -> None:
        """Форматированный вывод результатов"""
        print("\n" + "="*80)
        print("ГИБРИДНЫЙ ПОИСК: ВЕКТОР + BM25")
        print("="*80)
        
        print(f"\n📝 Запрос: '{result['query']}'")
        print(f"📚 Коллекция: {result.get('collection_name', 'N/A')}")
        print(f"⏱️  Время поиска: {result['search_time']:.3f}с")
        print(f"⚖️  Веса: вектор={result['vector_weight']}, BM25={result['bm25_weight']}")
        print(f"📊 Найдено товаров: {result['results_count']}")
        
        results = result.get('results', [])
        if not results:
            print("\n❌ Товары не найдены")
            return
        
        print("\n" + "-" * 80)
        
        for i, item in enumerate(results, 1):
            payload = item.get('payload', {})
            
            print(f"\n[ТОВАР] #{i}")
            print(f"   ID: {payload.get('product_id', 'N/A')}")
            print(f"   Название: {payload.get('product_name', 'N/A')}")
            print(f"   Векторный score: {item['vector_score']:.4f}")
            print(f"   BM25 score: {item['bm25_score']:.4f}")
            print(f"   Combined score: {item['combined_score']:.4f}")
            
            # Показываем краткое описание
            short = payload.get('product_short', '')
            if short:
                print(f"   Описание: {short[:100]}...")
    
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
                    queries = []
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            queries.append(line)
                    return queries
        except Exception as e:
            logger.error(f"Ошибка загрузки файла {file_path}: {e}")
            return []
    
    def save_results(self, results: List[Dict], output_file: str, queries: List[str] = None):
        """Сохранить результаты в файл"""
        try:
            os.makedirs(str(RESULTS_DIR), exist_ok=True)
            
            output_path = os.path.join(str(RESULTS_DIR), output_file)
            
            # Упрощенный формат результатов
            simplified_results = []
            
            for result_group in results:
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
                        "score": result.get("combined_score", 0),
                        "payload": {
                            "product_id": payload.get("product_id"),
                            "product_name": payload.get("product_name", "")
                        }
                    })
                
                simplified_results.append(simplified_query)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(simplified_results, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Результаты сохранены: {output_path}")
            print(f"\n✅ Результаты сохранены: {output_path}")
            
        except Exception as e:
            logger.error(f"Ошибка сохранения: {e}")
    
    async def run_batch_search(self, queries: List[str], limit: int = 4):
        """Выполнить пакетный поиск"""
        all_results = []
        
        for i, query in enumerate(queries, 1):
            logger.info(f"[{i}/{len(queries)}] Обработка: '{query}'")
            
            try:
                result = await self.search(query, limit)
                all_results.append(result)
                self.format_search_results(result)
                
                if i < len(queries):
                    await asyncio.sleep(0.5)
                    
            except Exception as e:
                logger.error(f"Ошибка обработки запроса '{query}': {e}")
        
        return all_results

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Гибридный поиск товаров: вектор + BM25')
    parser.add_argument('query', nargs='?', help='Текст для поиска')
    parser.add_argument('--limit', type=int, default=4, help='Количество результатов')
    parser.add_argument('--vector-weight', type=float, default=0.7, help='Вес векторного поиска (0-1)')
    parser.add_argument('--bm25-weight', type=float, default=0.3, help='Вес BM25 поиска (0-1)')
    parser.add_argument('--collection', default='yandex', help='Коллекция для поиска: yandex (name+short+text), name_short (name+short), name_only (name)')
    parser.add_argument('--batch', action='store_true', help='Пакетный режим')
    parser.add_argument('--queries-file', default='scripts/sample_queries.json', help='Файл с запросами')
    parser.add_argument('--output-file', help='Файл для сохранения результатов')
    
    args = parser.parse_args()
    
    # Проверяем веса
    if args.vector_weight + args.bm25_weight != 1.0:
        print("[WARNING] Веса не суммируются в 1.0, будут нормализованы")
        total = args.vector_weight + args.bm25_weight
        args.vector_weight /= total
        args.bm25_weight /= total
    
    searcher = HybridSearchEngine(
        vector_weight=args.vector_weight,
        bm25_weight=args.bm25_weight,
        collection=args.collection
    )
    
    # Проверяем подключение к Qdrant
    if not searcher.test_qdrant_connection():
        print("[ERROR] Не удалось подключиться к Qdrant")
        return
    
    # Пакетный режим
    if args.batch:
        queries = searcher.load_queries_from_file(args.queries_file)
        if not queries:
            print(f"❌ Не удалось загрузить запросы из {args.queries_file}")
            return
        
        print(f"✅ Загружено {len(queries)} запросов")
        results = await searcher.run_batch_search(queries, args.limit)
        
        # Сохраняем результаты
        if args.output_file:
            output_file = args.output_file
        else:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"hybrid_search_results_{timestamp}.json"
        
        searcher.save_results(results, output_file, queries)
        return
    
    # Проверяем наличие запроса
    if not args.query:
        print("[ERROR] Необходимо указать текст для поиска")
        print("Использование:")
        print("  python -m scripts.yandexgpt.search_products_hybrid \"текст запроса\"")
        print("  python -m scripts.yandexgpt.search_products_hybrid --batch")
        return
    
    # Выполняем поиск
    result = await searcher.search(args.query, args.limit)
    searcher.format_search_results(result)
    
    # Закрываем подключения
    searcher.close_database_connection()

if __name__ == "__main__":
    asyncio.run(main())

