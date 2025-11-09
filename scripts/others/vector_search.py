#!/usr/bin/env python3
"""
Векторный поиск по готовым эмбеддингам
Генерирует эмбеддинг для запроса и ищет похожие векторы в Qdrant
"""

import os
import sys
import argparse
import json
import logging
import time
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from dataclasses import dataclass

# Добавить путь к backend для импорта AI сервиса
backend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

try:
    from backend.app.services.ai_service import AIService
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False
    print("⚠️ AI сервис недоступен")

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
    score_threshold: float = 0.7

class VectorSearch:
    """Векторный поиск по готовым эмбеддингам"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings"
        
        # AI сервис
        if AI_AVAILABLE:
            self.ai_service = AIService()
        else:
            self.ai_service = None
        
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
    
    async def generate_query_embedding(self, query: str) -> List[float]:
        """Генерировать эмбеддинг для запроса"""
        if not self.ai_service or not AI_AVAILABLE:
            logger.warning("⚠️ AI сервис недоступен, используем случайный вектор")
            import random
            return [random.uniform(-1, 1) for _ in range(1536)]
        
        try:
            messages = [{"role": "user", "content": query}]
            embedding = await self.ai_service.generate_embedding(messages)
            return embedding
        except Exception as e:
            logger.error(f"❌ Ошибка генерации эмбеддинга: {e}")
            # Возвращаем случайный вектор как fallback
            import random
            return [random.uniform(-1, 1) for _ in range(1536)]
    
    async def vector_search(self, query: str, config: SearchConfig) -> Dict[str, Any]:
        """Векторный поиск"""
        start_time = time.time()
        
        try:
            # 1. Генерируем эмбеддинг для запроса
            logger.info(f"🧠 Генерация эмбеддинга для запроса: '{query}'")
            embedding_start = time.time()
            query_embedding = await self.generate_query_embedding(query)
            embedding_time = time.time() - embedding_start
            
            logger.info(f"✅ Эмбеддинг сгенерирован (время: {embedding_time:.3f}s)")
            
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
        logger.info(f"🚀 Начинаем векторный поиск {len(queries)} запросов")
        logger.info(f"📊 Лимит товаров на запрос: {config.limit}")
        logger.info(f"🎯 Порог схожести: {config.score_threshold}")
        logger.info(f"🤖 AI сервис: {'Доступен' if AI_AVAILABLE else 'Недоступен'}")
        logger.info("-" * 60)
        
        total_time = 0.0
        successful_searches = 0
        total_products = 0
        
        for i, query in enumerate(queries, 1):
            logger.info(f"[{i:3d}/{len(queries)}] Поиск: {query}")
            
            result = await self.vector_search(query, config)
            
            if result['success']:
                successful_searches += 1
                total_products += result['products_found']
                search_time = result['timing']['total_time']
                total_time += search_time
                
                logger.info(f"     ✅ Найдено товаров: {result['products_found']} (время: {search_time:.3f}s)")
                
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
        print("📊 ФИНАЛЬНАЯ СТАТИСТИКА ВЕКТОРНОГО ПОИСКА")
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
        print(f"   ✅ Векторный поиск по готовым эмбеддингам")
        print(f"   🤖 AI генерация эмбеддингов: {'Включена' if AI_AVAILABLE else 'Отключена'}")
        print(f"   🎯 Порог схожести: {config.score_threshold}")
        print("="*60)

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Векторный поиск по готовым эмбеддингам')
    parser.add_argument('--limit', '-l', type=int, default=10, help='Лимит товаров на запрос')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--stats-only', action='store_true', help='Показать только статистику коллекции')
    parser.add_argument('--score-threshold', type=float, default=0.7, help='Минимальный порог схожести (0.0-1.0)')
    
    args = parser.parse_args()
    
    # Создаем конфигурацию поиска
    search_config = SearchConfig(
        limit=args.limit,
        score_threshold=args.score_threshold
    )
    
    # Создаем экземпляр поисковика
    searcher = VectorSearch(args.qdrant_url)
    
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
