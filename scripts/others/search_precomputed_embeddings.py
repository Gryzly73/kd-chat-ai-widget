#!/usr/bin/env python3
"""
Скрипт для поиска по готовым эмбеддингам из JSON файла
Использует предварительно сгенерированные эмбеддинги без обращения к AI
"""

import os
import sys
import argparse
import json
import csv
import logging
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import numpy as np
from dataclasses import dataclass

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class SearchConfig:
    """Конфигурация поиска"""
    limit: int = 10
    distance_threshold: float = 0.0
    with_payload: bool = True
    score_threshold: Optional[float] = None

@dataclass
class PerformanceMetrics:
    """Метрики производительности"""
    total_queries: int = 0
    successful_searches: int = 0
    failed_searches: int = 0
    total_products_found: int = 0
    avg_products_per_query: float = 0.0
    avg_search_time: float = 0.0
    min_search_time: float = float('inf')
    max_search_time: float = 0.0
    total_execution_time: float = 0.0

class PrecomputedEmbeddingSearch:
    """Поиск по готовым эмбеддингам"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", embeddings_file: str = None):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings"
        self.embeddings_file = embeddings_file
        self.embeddings_data = None
        self.metrics = PerformanceMetrics()
        
        # Настройка HTTP сессии
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=4,
            pool_maxsize=8
        )
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # Загружаем эмбеддинги
        if embeddings_file:
            self.load_embeddings()
    
    def load_embeddings(self):
        """Загрузить эмбеддинги из JSON файла"""
        try:
            with open(self.embeddings_file, 'r', encoding='utf-8') as f:
                self.embeddings_data = json.load(f)
            
            logger.info(f"✅ Загружено {len(self.embeddings_data.get('embeddings', []))} эмбеддингов из файла")
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки эмбеддингов: {e}")
            self.embeddings_data = None
    
    def test_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        try:
            response = self.session.get(f"{self.qdrant_url}/collections", timeout=5)
            if response.status_code == 200:
                logger.info(f"✅ Подключение к Qdrant установлено: {self.qdrant_url}")
                return True
            else:
                logger.error(f"❌ Qdrant недоступен: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к Qdrant: {e}")
            return False
    
    def print_collection_info(self):
        """Показать информацию о коллекции"""
        try:
            response = self.session.get(f"{self.qdrant_url}/collections/{self.collection_name}")
            if response.status_code == 200:
                stats = response.json()
                if 'result' in stats:
                    result = stats.get('result', {})
                    config = result.get('config', {})
                    params = config.get('params', {})
                    vectors = params.get('vectors', {})
                    
                    print(f"📊 Информация о коллекции '{self.collection_name}':")
                    print(f"   Название: {result.get('name', self.collection_name)}")
                    print(f"   Размер вектора: {vectors.get('size', 'N/A')}")
                    print(f"   Метрика расстояния: {vectors.get('distance', 'N/A')}")
                    print(f"   Количество точек (чанков): {result.get('points_count', 'N/A')}")
                    print(f"   Статус: {result.get('status', 'N/A')}")
                    print("="*60)
                else:
                    print(f"📊 Информация о коллекции '{self.collection_name}':")
                    print(f"   Название: {stats.get('name', self.collection_name)}")
                    print(f"   Размер вектора: {stats.get('vectors', {}).get('size', 'N/A')}")
                    print(f"   Метрика расстояния: {stats.get('vectors', {}).get('distance', 'N/A')}")
                    print(f"   Количество точек (чанков): {stats.get('points_count', 'N/A')}")
                    print(f"   Статус: {stats.get('status', 'N/A')}")
                    print("="*60)
            else:
                logger.error(f"❌ Не удалось получить информацию о коллекции: {response.status_code}")
        except Exception as e:
            logger.error(f"❌ Ошибка при получении информации о коллекции: {e}")
    
    def find_similar_embedding(self, query_text: str) -> Optional[List[float]]:
        """Найти наиболее похожий эмбеддинг для запроса"""
        if not self.embeddings_data:
            return None
        
        embeddings = self.embeddings_data.get('embeddings', [])
        if not embeddings:
            return None
        
        # Простой поиск по тексту в payload
        query_lower = query_text.lower()
        best_match = None
        best_score = 0.0
        
        for embedding_item in embeddings:
            payload = embedding_item.get('payload', {})
            title = payload.get('title', '').lower()
            description = payload.get('description', '').lower()
            
            # Простая оценка схожести по тексту
            title_score = self._text_similarity(query_lower, title)
            desc_score = self._text_similarity(query_lower, description)
            total_score = max(title_score, desc_score)
            
            if total_score > best_score:
                best_score = total_score
                best_match = embedding_item.get('embedding')
        
        return best_match
    
    def _text_similarity(self, text1: str, text2: str) -> float:
        """Простая оценка схожести текста"""
        if not text1 or not text2:
            return 0.0
        
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    def search_similar_products(self, query_text: str, config: SearchConfig) -> Dict[str, Any]:
        """Поиск похожих товаров по готовым эмбеддингам"""
        start_time = time.time()
        
        try:
            # Находим наиболее похожий эмбеддинг
            embedding = self.find_similar_embedding(query_text)
            
            if not embedding:
                return {
                    "success": False,
                    "query": query_text,
                    "products_found": 0,
                    "products": [],
                    "error": "Не удалось найти подходящий эмбеддинг",
                    "timing": {
                        "total_time": time.time() - start_time,
                        "embedding_time": 0.0,
                        "qdrant_time": 0.0,
                        "network_time": 0.0
                    }
                }
            
            # Поиск в Qdrant
            search_payload = {
                "vector": embedding,
                "limit": config.limit,
                "with_payload": config.with_payload,
                "with_vector": False
            }
            
            if config.score_threshold is not None:
                search_payload["score_threshold"] = config.score_threshold
            
            qdrant_start = time.time()
            response = self.session.post(
                f"{self.qdrant_url}/collections/{self.collection_name}/points/search",
                json=search_payload,
                timeout=30
            )
            qdrant_time = time.time() - qdrant_start
            
            if response.status_code == 200:
                response_data = response.json()
                if 'result' in response_data:
                    results = response_data.get('result', [])
                else:
                    results = response_data if isinstance(response_data, list) else []
                
                total_time = time.time() - start_time
                network_time = total_time - qdrant_time
                
                return {
                    "success": True,
                    "query": query_text,
                    "products_found": len(results),
                    "products": results,
                    "error": None,
                    "timing": {
                        "total_time": total_time,
                        "embedding_time": 0.0,  # Используем готовые эмбеддинги
                        "qdrant_time": qdrant_time,
                        "network_time": network_time
                    }
                }
            else:
                return {
                    "success": False,
                    "query": query_text,
                    "products_found": 0,
                    "products": [],
                    "error": f"HTTP {response.status_code}: {response.text}",
                    "timing": {
                        "total_time": time.time() - start_time,
                        "embedding_time": 0.0,
                        "qdrant_time": qdrant_time,
                        "network_time": 0.0
                    }
                }
                
        except Exception as e:
            return {
                "success": False,
                "query": query_text,
                "products_found": 0,
                "products": [],
                "error": str(e),
                "timing": {
                    "total_time": time.time() - start_time,
                    "embedding_time": 0.0,
                    "qdrant_time": 0.0,
                    "network_time": 0.0
                }
            }
    
    def load_queries_from_file(self, file_path: str) -> List[str]:
        """Загрузить запросы из файла"""
        queries = []
        
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                logger.error(f"❌ Файл не найден: {file_path}")
                return queries
            
            if file_path.suffix.lower() == '.json':
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        queries = data
                    elif isinstance(data, dict) and 'queries' in data:
                        queries = data['queries']
            
            elif file_path.suffix.lower() == '.txt':
                with open(file_path, 'r', encoding='utf-8') as f:
                    queries = [line.strip() for line in f if line.strip() and not line.startswith('#')]
            
            elif file_path.suffix.lower() == '.csv':
                with open(file_path, 'r', encoding='utf-8', newline='') as f:
                    reader = csv.reader(f)
                    next(reader)  # Пропускаем заголовок
                    queries = [row[0] for row in reader if row and row[0].strip()]
            
            logger.info(f"✅ Загружено {len(queries)} запросов из файла: {file_path}")
            return queries
            
        except Exception as e:
            logger.error(f"❌ Ошибка при загрузке файла: {e}")
            return queries
    
    def run_batch_search(self, queries: List[str], config: SearchConfig):
        """Запустить пакетный поиск"""
        start_time = time.time()
        self.metrics.total_queries = len(queries)
        
        logger.info(f"🚀 Начинаем пакетный поиск {len(queries)} запросов")
        logger.info(f"📊 Лимит товаров на запрос: {config.limit}")
        logger.info(f"🔗 Qdrant URL: {self.qdrant_url}")
        logger.info(f"📄 Используем готовые эмбеддинги из: {self.embeddings_file}")
        logger.info("-" * 60)
        
        results = []
        total_search_time = 0.0
        
        for i, query in enumerate(queries, 1):
            logger.info(f"[{i:3d}/{len(queries)}] Поиск: {query}")
            
            result = self.search_similar_products(query, config)
            result.update({
                "query_index": i,
                "timestamp": datetime.now().isoformat()
            })
            
            results.append(result)
            
            if result['success']:
                self.metrics.successful_searches += 1
                self.metrics.total_products_found += result['products_found']
                search_time = result['timing']['total_time']
                total_search_time += search_time
                
                self.metrics.min_search_time = min(self.metrics.min_search_time, search_time)
                self.metrics.max_search_time = max(self.metrics.max_search_time, search_time)
                
                logger.info(f"     ✅ Найдено товаров: {result['products_found']} (время: {search_time:.3f}s)")
            else:
                self.metrics.failed_searches += 1
                logger.error(f"     ❌ Ошибка: {result.get('error', 'Неизвестная ошибка')}")
        
        self.metrics.total_execution_time = time.time() - start_time
        
        # Вычисляем средние значения
        if self.metrics.successful_searches > 0:
            self.metrics.avg_products_per_query = self.metrics.total_products_found / self.metrics.successful_searches
        
        if self.metrics.total_queries > 0:
            self.metrics.avg_search_time = total_search_time / self.metrics.total_queries
        
        # Выводим финальную статистику
        self.print_final_stats()
        
        return results
    
    def print_final_stats(self):
        """Вывести финальную статистику"""
        print("\n" + "="*80)
        print("📊 ФИНАЛЬНАЯ СТАТИСТИКА ПОИСКА ПО ГОТОВЫМ ЭМБЕДДИНГАМ")
        print("="*80)
        
        print(f"📈 Общие показатели:")
        print(f"   Всего запросов: {self.metrics.total_queries}")
        print(f"   Успешных поисков: {self.metrics.successful_searches}")
        print(f"   Неудачных поисков: {self.metrics.failed_searches}")
        if self.metrics.total_queries > 0:
            success_rate = (self.metrics.successful_searches / self.metrics.total_queries) * 100
            print(f"   Процент успеха: {success_rate:.1f}%")
        
        print(f"\n📦 Товары:")
        print(f"   Всего найдено: {self.metrics.total_products_found}")
        print(f"   Среднее на запрос: {self.metrics.avg_products_per_query:.2f}")
        
        print(f"\n⏱️  Время выполнения:")
        print(f"   Общее время: {self.metrics.total_execution_time:.3f} сек")
        print(f"   Среднее время поиска: {self.metrics.avg_search_time:.3f} сек")
        if self.metrics.min_search_time != float('inf'):
            print(f"   Минимальное время: {self.metrics.min_search_time:.3f} сек")
        print(f"   Максимальное время: {self.metrics.max_search_time:.3f} сек")
        
        print(f"\n💡 Особенности:")
        print(f"   ✅ Используются готовые эмбеддинги (без AI)")
        print(f"   ⚡ Быстрый поиск по текстовой схожести")
        print(f"   📄 Источник эмбеддингов: {self.embeddings_file}")
        
        print("="*80)

def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Поиск по готовым эмбеддингам')
    parser.add_argument('--queries-file', '-f', help='Файл с запросами (JSON, TXT, CSV)')
    parser.add_argument('--embeddings-file', '-e', default='database/embeddings_qdrant_20251020_190550.json', help='Файл с готовыми эмбеддингами')
    parser.add_argument('--limit', '-l', type=int, default=10, help='Лимит товаров на запрос')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--stats-only', action='store_true', help='Показать только статистику коллекции')
    parser.add_argument('--score-threshold', type=float, help='Минимальный порог схожести (0.0-1.0)')
    
    args = parser.parse_args()
    
    # Создаем конфигурацию поиска
    search_config = SearchConfig(
        limit=args.limit,
        score_threshold=args.score_threshold
    )
    
    # Создаем экземпляр поисковика
    searcher = PrecomputedEmbeddingSearch(args.qdrant_url, args.embeddings_file)
    
    # Проверяем подключение
    if not searcher.test_connection():
        logger.error("❌ Не удалось подключиться к Qdrant")
        return 1
    
    # Показываем статистику коллекции
    searcher.print_collection_info()
    
    if args.stats_only:
        return 0
    
    # Загружаем запросы
    queries = []
    
    if args.queries_file:
        queries = searcher.load_queries_from_file(args.queries_file)
        if not queries:
            logger.error("❌ Не удалось загрузить запросы из файла")
            return 1
    else:
        # Если файл не указан, используем тестовые запросы
        queries = [
            "носок",
            "теплые носки с рисунком",
            "посуда для ужина",
            "большая сковорода",
            "белая постель"
        ]
        logger.info(f"📝 Используем тестовые запросы: {len(queries)} шт.")
    
    # Запускаем пакетный поиск
    results = searcher.run_batch_search(queries, search_config)
    
    # Сохраняем результаты
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"precomputed_search_results_{timestamp}.json"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "qdrant_url": args.qdrant_url,
                "embeddings_file": args.embeddings_file,
                "total_queries": len(queries),
                "execution_time": searcher.metrics.total_execution_time
            },
            "performance_metrics": searcher.metrics.__dict__,
            "results": results
        }, f, ensure_ascii=False, indent=2, default=str)
    
    logger.info(f"💾 Результаты сохранены в: {output_file}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
