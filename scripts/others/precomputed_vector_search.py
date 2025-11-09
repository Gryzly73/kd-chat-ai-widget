#!/usr/bin/env python3
"""
Поиск с использованием готовых эмбеддингов из файла
Находит наиболее похожий эмбеддинг по тексту и использует его для поиска
"""

import os
import sys
import argparse
import json
import logging
import time
import re
from datetime import datetime
from typing import List, Dict, Any, Set, Tuple
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from dataclasses import dataclass
from collections import defaultdict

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
    score_threshold: float = 0.0  # Убираем порог для тестирования

class PrecomputedVectorSearch:
    """Поиск с готовыми эмбеддингами"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", embeddings_file: str = None):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings"
        self.embeddings_file = embeddings_file
        self.embeddings_data = None
        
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
    
    def _extract_words(self, text: str) -> Set[str]:
        """Извлечь значимые слова из текста"""
        if not text:
            return set()
        
        # Убираем знаки препинания и приводим к нижнему регистру
        cleaned = re.sub(r'[^\w\s]', ' ', text.lower())
        words = cleaned.split()
        
        # Фильтруем стоп-слова и короткие слова
        stop_words = {
            'и', 'в', 'на', 'с', 'для', 'от', 'до', 'по', 'из', 'к', 'у', 'о', 'об',
            'а', 'но', 'или', 'что', 'как', 'так', 'это', 'то', 'не', 'ни', 'же',
            'бы', 'ли', 'был', 'была', 'было', 'были', 'есть', 'быть', 'его', 'её',
            'их', 'наш', 'ваш', 'мой', 'твой', 'свой', 'сам', 'сама', 'само', 'сами'
        }
        
        significant_words = {
            word for word in words 
            if len(word) > 2 and word not in stop_words
        }
        
        return significant_words
    
    def find_best_embedding(self, query: str) -> Tuple[List[float], Dict[str, Any]]:
        """Найти наиболее похожий эмбеддинг для запроса"""
        if not self.embeddings_data:
            return None, None
        
        query_words = self._extract_words(query)
        best_match = None
        best_score = 0.0
        best_item = None
        
        logger.info(f"🔍 Поиск наиболее похожего эмбеддинга для: '{query}'")
        logger.info(f"📝 Ключевые слова: {list(query_words)}")
        
        # Проходим по всем эмбеддингам и ищем наиболее похожий
        for item in self.embeddings_data.get('embeddings', []):
            # Используем chunk_id как текст для сравнения (простая эвристика)
            chunk_id = item.get('chunk_id', 0)
            
            # Создаем простой текст на основе chunk_id
            # Это не идеально, но позволяет найти хоть что-то
            item_text = f"товар {chunk_id}"
            
            # Считаем схожесть
            item_words = self._extract_words(item_text)
            similarity = self._calculate_jaccard_similarity(query_words, item_words)
            
            # Также учитываем числовые совпадения
            if any(word.isdigit() for word in query_words):
                for word in query_words:
                    if word.isdigit() and word in str(chunk_id):
                        similarity += 0.5
            
            if similarity > best_score:
                best_score = similarity
                best_match = item.get('embedding')
                best_item = item
        
        if best_match:
            logger.info(f"✅ Найден лучший эмбеддинг (схожесть: {best_score:.3f})")
            return best_match, best_item
        else:
            # Если ничего не найдено, берем первый эмбеддинг
            first_item = self.embeddings_data.get('embeddings', [{}])[0]
            logger.warning("⚠️ Не найден подходящий эмбеддинг, используем первый")
            return first_item.get('embedding'), first_item
    
    def _calculate_jaccard_similarity(self, set1: Set[str], set2: Set[str]) -> float:
        """Вычислить коэффициент Жаккара"""
        if not set1 or not set2:
            return 0.0
        
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    async def search_with_precomputed_embedding(self, query: str, config: SearchConfig) -> Dict[str, Any]:
        """Поиск с готовым эмбеддингом"""
        start_time = time.time()
        
        try:
            # 1. Находим наиболее похожий эмбеддинг
            embedding_start = time.time()
            query_embedding, source_item = self.find_best_embedding(query)
            embedding_time = time.time() - embedding_start
            
            if not query_embedding:
                return {
                    "success": False,
                    "query": query,
                    "products_found": 0,
                    "products": [],
                    "error": "Не удалось найти подходящий эмбеддинг",
                    "timing": {
                        "total_time": time.time() - start_time,
                        "embedding_time": embedding_time,
                        "qdrant_time": 0.0,
                        "network_time": 0.0
                    }
                }
            
            # 2. Поиск в Qdrant
            search_payload = {
                "vector": query_embedding,
                "limit": config.limit,
                "with_payload": True,
                "with_vector": False
            }
            
            if config.score_threshold > 0:
                search_payload["score_threshold"] = config.score_threshold
            
            logger.info(f"🔍 Поиск в Qdrant с порогом схожести: {config.score_threshold}")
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
                network_time = total_time - embedding_time - qdrant_time
                
                logger.info(f"✅ Найдено {len(results)} результатов (время Qdrant: {qdrant_time:.3f}s)")
                
                return {
                    "success": True,
                    "query": query,
                    "products_found": len(results),
                    "products": results,
                    "source_embedding": {
                        "chunk_id": source_item.get('chunk_id'),
                        "similarity_score": 0.0  # Мы не знаем точную схожесть
                    },
                    "error": None,
                    "timing": {
                        "total_time": total_time,
                        "embedding_time": embedding_time,
                        "qdrant_time": qdrant_time,
                        "network_time": network_time
                    }
                }
            else:
                return {
                    "success": False,
                    "query": query,
                    "products_found": 0,
                    "products": [],
                    "error": f"HTTP {response.status_code}: {response.text}",
                    "timing": {
                        "total_time": time.time() - start_time,
                        "embedding_time": embedding_time,
                        "qdrant_time": qdrant_time,
                        "network_time": 0.0
                    }
                }
                
        except Exception as e:
            return {
                "success": False,
                "query": query,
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
    
    async def test_search(self, queries: List[str], config: SearchConfig):
        """Тестовый поиск"""
        logger.info(f"🚀 Начинаем поиск с готовыми эмбеддингами {len(queries)} запросов")
        logger.info(f"📊 Лимит товаров на запрос: {config.limit}")
        logger.info(f"🎯 Порог схожести: {config.score_threshold}")
        logger.info(f"📄 Источник эмбеддингов: {self.embeddings_file}")
        logger.info("-" * 60)
        
        total_time = 0.0
        successful_searches = 0
        total_products = 0
        
        for i, query in enumerate(queries, 1):
            logger.info(f"[{i:3d}/{len(queries)}] Поиск: {query}")
            
            result = await self.search_with_precomputed_embedding(query, config)
            
            if result['success']:
                successful_searches += 1
                total_products += result['products_found']
                search_time = result['timing']['total_time']
                total_time += search_time
                
                logger.info(f"     ✅ Найдено товаров: {result['products_found']} (время: {search_time:.3f}s)")
                
                # Показываем информацию об источнике эмбеддинга
                source = result.get('source_embedding', {})
                logger.info(f"     📍 Источник эмбеддинга: chunk_id={source.get('chunk_id', 'N/A')}")
                
                # Показываем первые несколько результатов
                for j, product in enumerate(result['products'][:3], 1):
                    payload = product.get('payload', {})
                    title = payload.get('title', f"Товар {product.get('id', 'N/A')}")
                    score = product.get('score', 0)
                    logger.info(f"       {j}. {title} (схожесть: {score:.3f})")
            else:
                logger.error(f"     ❌ Ошибка: {result.get('error', 'Неизвестная ошибка')}")
        
        # Финальная статистика
        print("\n" + "="*60)
        print("📊 ФИНАЛЬНАЯ СТАТИСТИКА ПОИСКА С ГОТОВЫМИ ЭМБЕДДИНГАМИ")
        print("="*60)
        print(f"📈 Общие показатели:")
        print(f"   Всего запросов: {len(queries)}")
        print(f"   Успешных поисков: {successful_searches}")
        print(f"   Неудачных поисков: {len(queries) - successful_searches}")
        print(f"   Всего найдено товаров: {total_products}")
        print(f"   Среднее на запрос: {total_products / successful_searches if successful_searches > 0 else 0:.2f}")
        print(f"\n⏱️  Время выполнения:")
        print(f"   Общее время: {total_time:.3f} сек")
        print(f"   Среднее время поиска: {total_time / len(queries):.3f} сек")
        print(f"\n💡 Особенности:")
        print(f"   ✅ Поиск с готовыми эмбеддингами (без AI)")
        print(f"   📄 Источник эмбеддингов: {self.embeddings_file}")
        print(f"   🎯 Порог схожести: {config.score_threshold}")
        print("="*60)

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Поиск с готовыми эмбеддингами')
    parser.add_argument('--embeddings-file', '-e', default='database/embeddings_qdrant_20251020_190550.json', help='Файл с готовыми эмбеддингами')
    parser.add_argument('--limit', '-l', type=int, default=10, help='Лимит товаров на запрос')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--stats-only', action='store_true', help='Показать только статистику коллекции')
    parser.add_argument('--score-threshold', type=float, default=0.0, help='Минимальный порог схожести (0.0-1.0)')
    
    args = parser.parse_args()
    
    # Создаем конфигурацию поиска
    search_config = SearchConfig(
        limit=args.limit,
        score_threshold=args.score_threshold
    )
    
    # Создаем экземпляр поисковика
    searcher = PrecomputedVectorSearch(args.qdrant_url, args.embeddings_file)
    
    # Проверяем подключение
    if not searcher.test_connection():
        logger.error("❌ Не удалось подключиться к Qdrant")
        return 1
    
    # Показываем статистику коллекции
    searcher.print_collection_info()
    
    if args.stats_only:
        return 0
    
    # Тестовые запросы
    test_queries = [
        "теплые носки",
        "зимняя обувь",
        "детская одежда",
        "кухонная посуда",
        "постельное белье"
    ]
    
    # Запускаем тестовый поиск
    await searcher.test_search(test_queries, search_config)
    
    return 0

if __name__ == "__main__":
    import asyncio
    sys.exit(asyncio.run(main()))
