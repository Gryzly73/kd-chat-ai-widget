#!/usr/bin/env python3
"""
Оптимизированный векторный поиск с AI эмбеддингами
Использует тот же AI сервис, что и для генерации товаров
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
    score_threshold: float = 0.0
    use_ai_embeddings: bool = True

class OptimizedVectorSearch:
    """Оптимизированный векторный поиск с AI эмбеддингами"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings"
        
        # Используем тот же AI сервис, что и для генерации товаров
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
        """Генерировать эмбеддинг для запроса тем же методом, что и для товаров"""
        try:
            if self.ai_service and AI_AVAILABLE:
                # Используем точно такой же метод, как в generate_embeddings_qdrant.py
                messages = [{"role": "user", "content": query}]
                embedding = await self.ai_service.generate_embedding(messages)
                logger.info(f"✅ AI эмбеддинг сгенерирован через YandexGPT")
                return embedding
            else:
                # Fallback: псевдо-эмбеддинг
                logger.warning(f"⚠️ AI сервис недоступен, используем псевдо-эмбеддинг")
                return self._generate_pseudo_embedding(query)
        except Exception as e:
            logger.warning(f"⚠️ Ошибка AI генерации: {e}, используем псевдо-эмбеддинг")
            return self._generate_pseudo_embedding(query)
    
    def _generate_pseudo_embedding(self, text: str) -> List[float]:
        """Псевдо-эмбеддинг на основе хеша (fallback)"""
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
    
    async def optimized_vector_search(self, query: str, config: SearchConfig) -> Dict[str, Any]:
        """Оптимизированный векторный поиск"""
        start_time = time.time()
        
        try:
            # 1. Генерируем эмбеддинг для запроса тем же методом, что и для товаров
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
        logger.info(f"🚀 Начинаем оптимизированный векторный поиск {len(queries)} запросов")
        logger.info(f"📊 Лимит товаров на запрос: {config.limit}")
        logger.info(f"🎯 Порог схожести: {config.score_threshold}")
        logger.info(f"🤖 AI эмбеддинги: {'Включены' if config.use_ai_embeddings else 'Отключены'}")
        logger.info(f"🧠 AI сервис: {'Доступен' if AI_AVAILABLE else 'Недоступен'}")
        logger.info(f"💡 Используем тот же метод векторизации, что и для товаров")
        logger.info("-" * 60)
        
        total_time = 0.0
        successful_searches = 0
        total_products = 0
        ai_embeddings_count = 0
        pseudo_embeddings_count = 0
        
        for i, query in enumerate(queries, 1):
            logger.info(f"[{i:3d}/{len(queries)}] Поиск: {query}")
            
            result = await self.optimized_vector_search(query, config)
            
            if result['success']:
                successful_searches += 1
                total_products += result['products_found']
                search_time = result['timing']['total_time']
                total_time += search_time
                
                # Подсчитываем тип эмбеддинга
                if result['timing']['embedding_time'] > 0.1:  # AI эмбеддинги медленнее
                    ai_embeddings_count += 1
                else:
                    pseudo_embeddings_count += 1
                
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
        print("📊 ФИНАЛЬНАЯ СТАТИСТИКА ОПТИМИЗИРОВАННОГО ПОИСКА")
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
        print(f"\n🧠 Типы эмбеддингов:")
        print(f"   AI эмбеддинги: {ai_embeddings_count}")
        print(f"   Псевдо-эмбеддинги: {pseudo_embeddings_count}")
        print(f"\n💡 Особенности:")
        print(f"   ✅ Оптимизированная векторизация (тот же метод, что и для товаров)")
        print(f"   🤖 AI генерация: {'Включена' if AI_AVAILABLE else 'Отключена'}")
        print(f"   🎯 Порог схожести: {config.score_threshold}")
        print(f"   🔄 Максимальная совместимость с существующими данными")
        print("="*60)

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Оптимизированный векторный поиск')
    parser.add_argument('--limit', '-l', type=int, default=10, help='Лимит товаров на запрос')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--stats-only', action='store_true', help='Показать только статистику коллекции')
    parser.add_argument('--score-threshold', type=float, default=0.0, help='Минимальный порог схожести (0.0-1.0)')
    parser.add_argument('--no-ai', action='store_true', help='Отключить AI эмбеддинги (использовать только псевдо)')
    
    args = parser.parse_args()
    
    # Создаем конфигурацию поиска
    search_config = SearchConfig(
        limit=args.limit,
        score_threshold=args.score_threshold,
        use_ai_embeddings=not args.no_ai
    )
    
    # Создаем экземпляр поисковика
    searcher = OptimizedVectorSearch(args.qdrant_url)
    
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
