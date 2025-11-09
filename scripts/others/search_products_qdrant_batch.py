#!/usr/bin/env python3
"""
Расширенный скрипт для пакетного поиска товаров через Qdrant векторную базу данных
Поддерживает загрузку запросов из файла и сохранение результатов в файл
Оптимизирован для работы с реальным Qdrant сервером
Использование: python search_products_qdrant_batch.py [--queries-file FILE] [--output-file FILE] [--limit N] [--qdrant-url URL]
"""

# Загружаем переменные окружения из .env файла
try:
    from dotenv import load_dotenv
    load_dotenv()  # Загружает .env из корня проекта
except ImportError:
    pass  # python-dotenv не установлен

import os
import sys
import argparse
import json
import csv
import logging
import asyncio
import time
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import concurrent.futures
from dataclasses import dataclass

# Добавить путь к backend для импорта AI сервиса
backend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from backend.app.services.ai_service import AIService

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
    with_vector: bool = False
    score_threshold: Optional[float] = None
    filter_conditions: Optional[Dict] = None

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
    embedding_generation_time: float = 0.0
    qdrant_search_time: float = 0.0
    network_overhead_time: float = 0.0

class BatchProductSearchQdrant:
    """Пакетный поиск товаров через Qdrant с оптимизациями для реального сервера"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", max_workers: int = 4):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings"
        self.ai_service = AIService()
        self.results = []
        self.metrics = PerformanceMetrics()
        self.max_workers = max_workers
        
        # Настройка HTTP сессии с пулингом соединений
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=max_workers,
            pool_maxsize=max_workers * 2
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
                if 'result' in stats:  # Real Qdrant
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
                else:  # Mock server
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
    
    async def search_similar_products(self, query_text: str, config: SearchConfig) -> Dict[str, Any]:
        """Поиск похожих товаров с детальными метриками производительности"""
        start_time = time.time()
        embedding_time = 0.0
        qdrant_time = 0.0
        
        try:
            # Генерируем эмбеддинг для запроса
            embedding_start = time.time()
            messages = [{"role": "user", "content": query_text}]
            embedding = await self.ai_service.generate_embedding(messages)
            embedding_time = time.time() - embedding_start
            
            # Подготавливаем payload для поиска
            search_payload = {
                "vector": embedding,
                "limit": config.limit,
                "with_payload": config.with_payload,
                "with_vector": config.with_vector
            }
            
            # Добавляем фильтры если есть
            if config.filter_conditions:
                search_payload["filter"] = config.filter_conditions
            
            if config.score_threshold is not None:
                search_payload["score_threshold"] = config.score_threshold
            
            # Поиск в Qdrant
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
                    # Настоящий Qdrant
                    results = response_data.get('result', [])
                else:
                    # Mock сервер возвращает массив напрямую
                    results = response_data if isinstance(response_data, list) else []
                
                total_time = time.time() - start_time
                network_time = total_time - embedding_time - qdrant_time
                
                return {
                    "success": True,
                    "query": query_text,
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
                    "query": query_text,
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
                "query": query_text,
                "products_found": 0,
                "products": [],
                "error": str(e),
                "timing": {
                    "total_time": time.time() - start_time,
                    "embedding_time": embedding_time,
                    "qdrant_time": qdrant_time,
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
            
            # Определяем формат файла
            if file_path.suffix.lower() == '.json':
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        queries = data
                    elif isinstance(data, dict) and 'queries' in data:
                        queries = data['queries']
                    else:
                        logger.error("❌ Неверный формат JSON файла")
                        return queries
            
            elif file_path.suffix.lower() == '.txt':
                with open(file_path, 'r', encoding='utf-8') as f:
                    queries = [line.strip() for line in f if line.strip() and not line.startswith('#')]
            
            elif file_path.suffix.lower() == '.csv':
                with open(file_path, 'r', encoding='utf-8', newline='') as f:
                    reader = csv.reader(f)
                    next(reader)  # Пропускаем заголовок
                    queries = [row[0] for row in reader if row and row[0].strip()]
            
            else:
                logger.error(f"❌ Неподдерживаемый формат файла: {file_path.suffix}")
                return queries
            
            logger.info(f"✅ Загружено {len(queries)} запросов из файла: {file_path}")
            return queries
            
        except Exception as e:
            logger.error(f"❌ Ошибка при загрузке файла: {e}")
            return queries
    
    def save_results_to_file(self, output_file: str, format_type: str = 'json'):
        """Сохранить результаты в файл"""
        try:
            output_path = Path(output_file)
            
            if format_type.lower() == 'json':
                data = {
                    "metadata": {
                        "timestamp": datetime.now().isoformat(),
                        "qdrant_url": self.qdrant_url,
                        "collection_name": self.collection_name,
                        "total_queries": self.metrics.total_queries,
                        "execution_time": self.metrics.total_execution_time,
                        "parallel_execution": True,
                        "max_workers": self.max_workers
                    },
                    "performance_metrics": {
                        "total_queries": self.metrics.total_queries,
                        "successful_searches": self.metrics.successful_searches,
                        "failed_searches": self.metrics.failed_searches,
                        "total_products_found": self.metrics.total_products_found,
                        "avg_products_per_query": self.metrics.avg_products_per_query,
                        "avg_search_time": self.metrics.avg_search_time,
                        "min_search_time": self.metrics.min_search_time,
                        "max_search_time": self.metrics.max_search_time,
                        "total_execution_time": self.metrics.total_execution_time,
                        "embedding_generation_time": self.metrics.embedding_generation_time,
                        "qdrant_search_time": self.metrics.qdrant_search_time,
                        "network_overhead_time": self.metrics.network_overhead_time
                    },
                    "results": self.results
                }
                
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                
                logger.info(f"💾 JSON результаты сохранены в: {output_path}")
            
            elif format_type.lower() == 'csv':
                with open(output_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    
                    # Заголовки
                    writer.writerow([
                        'Query', 'Success', 'Products_Found', 'Total_Time', 
                        'Embedding_Time', 'Qdrant_Time', 'Network_Time',
                        'Error', 'Timestamp'
                    ])
                    
                    # Данные
                    for result in self.results:
                        timing = result.get('timing', {})
                        writer.writerow([
                            result['query'],
                            result['success'],
                            result['products_found'],
                            timing.get('total_time', 0),
                            timing.get('embedding_time', 0),
                            timing.get('qdrant_time', 0),
                            timing.get('network_time', 0),
                            result.get('error', ''),
                            result.get('timestamp', '')
                        ])
                
                logger.info(f"💾 CSV результаты сохранены в: {output_path}")
            
            elif format_type.lower() == 'txt':
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write("="*80 + "\n")
                    f.write("РЕЗУЛЬТАТЫ ПАКЕТНОГО ПОИСКА ТОВАРОВ\n")
                    f.write("="*80 + "\n")
                    f.write(f"Дата и время: {datetime.now().strftime('%Y-%d-%m %H:%M:%S')}\n")
                    f.write(f"Qdrant URL: {self.qdrant_url}\n")
                    f.write(f"Коллекция: {self.collection_name}\n")
                    f.write(f"Всего запросов: {self.metrics.total_queries}\n")
                    f.write(f"Параллельное выполнение: {'Да' if True else 'Нет'}\n")
                    f.write(f"Максимум потоков: {self.max_workers}\n")
                    f.write("\n")
                    
                    # Статистика
                    f.write("СТАТИСТИКА:\n")
                    f.write("-" * 40 + "\n")
                    f.write(f"Успешных поисков: {self.metrics.successful_searches}\n")
                    f.write(f"Неудачных поисков: {self.metrics.failed_searches}\n")
                    f.write(f"Всего товаров найдено: {self.metrics.total_products_found}\n")
                    f.write(f"Среднее товаров на запрос: {self.metrics.avg_products_per_query:.2f}\n")
                    f.write(f"Среднее время поиска: {self.metrics.avg_search_time:.3f} сек\n")
                    f.write(f"Общее время выполнения: {self.metrics.total_execution_time:.3f} сек\n")
                    f.write("\n")
                    
                    # Детализация времени
                    f.write("ДЕТАЛИЗАЦИЯ ВРЕМЕНИ:\n")
                    f.write("-" * 40 + "\n")
                    f.write(f"Генерация эмбеддингов: {self.metrics.embedding_generation_time:.3f} сек\n")
                    f.write(f"Поиск в Qdrant: {self.metrics.qdrant_search_time:.3f} сек\n")
                    f.write(f"Сетевые задержки: {self.metrics.network_overhead_time:.3f} сек\n")
                    f.write("\n")
                    
                    # Детальные результаты
                    f.write("ДЕТАЛЬНЫЕ РЕЗУЛЬТАТЫ:\n")
                    f.write("-" * 40 + "\n")
                    for i, result in enumerate(self.results, 1):
                        f.write(f"\n[{i:3d}] {result['query']}\n")
                        if result['success']:
                            timing = result.get('timing', {})
                            f.write(f"     ✅ Найдено товаров: {result['products_found']}\n")
                            f.write(f"     ⏱️  Общее время: {timing.get('total_time', 0):.3f} сек\n")
                            f.write(f"     🧠 Эмбеддинг: {timing.get('embedding_time', 0):.3f} сек\n")
                            f.write(f"     🔍 Qdrant: {timing.get('qdrant_time', 0):.3f} сек\n")
                            f.write(f"     🌐 Сеть: {timing.get('network_time', 0):.3f} сек\n")
                            if result['products']:
                                f.write(f"     📦 Товары:\n")
                                for j, product in enumerate(result['products'][:5], 1):  # Показываем только первые 5
                                    payload = product.get('payload', {})
                                    f.write(f"       {j}. {payload.get('title', 'Без названия')} (score: {product.get('score', 'N/A')})\n")
                                if len(result['products']) > 5:
                                    f.write(f"       ... и еще {len(result['products']) - 5} товаров\n")
                        else:
                            f.write(f"     ❌ Ошибка: {result.get('error', 'Неизвестная ошибка')}\n")
                
                logger.info(f"💾 Текстовый отчет сохранен в: {output_path}")
            
            else:
                logger.error(f"❌ Неподдерживаемый формат: {format_type}")
                
        except Exception as e:
            logger.error(f"❌ Ошибка при сохранении файла: {e}")
    
    async def run_batch_search(self, queries: List[str], config: SearchConfig, parallel: bool = True):
        """Запустить пакетный поиск с поддержкой параллельного выполнения"""
        start_time = time.time()
        self.metrics.total_queries = len(queries)
        
        logger.info(f"🚀 Начинаем пакетный поиск {len(queries)} запросов")
        logger.info(f"📊 Лимит товаров на запрос: {config.limit}")
        logger.info(f"🔗 Qdrant URL: {self.qdrant_url}")
        logger.info(f"⚡ Параллельное выполнение: {'Да' if parallel else 'Нет'}")
        if parallel:
            logger.info(f"👥 Максимум потоков: {self.max_workers}")
        logger.info("-" * 60)
        
        if parallel and len(queries) > 1:
            await self._run_parallel_search(queries, config)
        else:
            await self._run_sequential_search(queries, config)
        
        self.metrics.total_execution_time = time.time() - start_time
        self._calculate_final_metrics()
        self.print_final_stats()
    
    async def _run_sequential_search(self, queries: List[str], config: SearchConfig):
        """Последовательный поиск"""
        for i, query in enumerate(queries, 1):
            logger.info(f"[{i:3d}/{len(queries)}] Поиск: {query}")
            
            result = await self.search_similar_products(query, config)
            result.update({
                "query_index": i,
                "timestamp": datetime.now().isoformat()
            })
            
            self.results.append(result)
            self._update_metrics(result)
            
            if result['success']:
                logger.info(f"     ✅ Найдено товаров: {result['products_found']} (время: {result['timing']['total_time']:.3f}s)")
            else:
                logger.error(f"     ❌ Ошибка: {result.get('error', 'Неизвестная ошибка')}")
    
    async def _run_parallel_search(self, queries: List[str], config: SearchConfig):
        """Параллельный поиск"""
        semaphore = asyncio.Semaphore(self.max_workers)
        
        async def search_with_semaphore(query_data):
            async with semaphore:
                query, index = query_data
                logger.info(f"[{index:3d}/{len(queries)}] Поиск: {query}")
                
                result = await self.search_similar_products(query, config)
                result.update({
                    "query_index": index,
                    "timestamp": datetime.now().isoformat()
                })
                
                if result['success']:
                    logger.info(f"     ✅ Найдено товаров: {result['products_found']} (время: {result['timing']['total_time']:.3f}s)")
                else:
                    logger.error(f"     ❌ Ошибка: {result.get('error', 'Неизвестная ошибка')}")
                
                return result
        
        # Создаем задачи для параллельного выполнения
        tasks = [search_with_semaphore((query, i)) for i, query in enumerate(queries, 1)]
        
        # Выполняем все задачи параллельно
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Обрабатываем результаты
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"❌ Ошибка в параллельном поиске: {result}")
                continue
            
            self.results.append(result)
            self._update_metrics(result)
    
    def _update_metrics(self, result: Dict[str, Any]):
        """Обновить метрики на основе результата поиска"""
        if result['success']:
            self.metrics.successful_searches += 1
            self.metrics.total_products_found += result['products_found']
            
            timing = result.get('timing', {})
            search_time = timing.get('total_time', 0.0)
            
            # Обновляем временные метрики
            self.metrics.min_search_time = min(self.metrics.min_search_time, search_time)
            self.metrics.max_search_time = max(self.metrics.max_search_time, search_time)
            
            # Накапливаем времена для разных этапов
            self.metrics.embedding_generation_time += timing.get('embedding_time', 0.0)
            self.metrics.qdrant_search_time += timing.get('qdrant_time', 0.0)
            self.metrics.network_overhead_time += timing.get('network_time', 0.0)
        else:
            self.metrics.failed_searches += 1
    
    def _calculate_final_metrics(self):
        """Вычислить финальные метрики"""
        if self.metrics.successful_searches > 0:
            self.metrics.avg_products_per_query = self.metrics.total_products_found / self.metrics.successful_searches
        
        if self.metrics.total_queries > 0:
            self.metrics.avg_search_time = (
                self.metrics.embedding_generation_time + 
                self.metrics.qdrant_search_time + 
                self.metrics.network_overhead_time
            ) / self.metrics.total_queries
    
    def print_final_stats(self):
        """Вывести детальную финальную статистику"""
        print("\n" + "="*80)
        print("📊 ФИНАЛЬНАЯ СТАТИСТИКА ПАКЕТНОГО ПОИСКА")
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
        
        print(f"\n🔧 Детализация времени:")
        print(f"   Генерация эмбеддингов: {self.metrics.embedding_generation_time:.3f} сек")
        print(f"   Поиск в Qdrant: {self.metrics.qdrant_search_time:.3f} сек")
        print(f"   Сетевые задержки: {self.metrics.network_overhead_time:.3f} сек")
        
        if self.metrics.total_execution_time > 0:
            embedding_percent = (self.metrics.embedding_generation_time / self.metrics.total_execution_time) * 100
            qdrant_percent = (self.metrics.qdrant_search_time / self.metrics.total_execution_time) * 100
            network_percent = (self.metrics.network_overhead_time / self.metrics.total_execution_time) * 100
            
            print(f"\n📊 Распределение времени:")
            print(f"   Эмбеддинги: {embedding_percent:.1f}%")
            print(f"   Qdrant: {qdrant_percent:.1f}%")
            print(f"   Сеть: {network_percent:.1f}%")
        
        print("="*80)

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Пакетный поиск товаров через Qdrant с оптимизациями')
    parser.add_argument('--queries-file', '-f', help='Файл с запросами (JSON, TXT, CSV)')
    parser.add_argument('--output-file', '-o', help='Файл для сохранения результатов')
    parser.add_argument('--format', choices=['json', 'csv', 'txt'], default='json', help='Формат выходного файла')
    parser.add_argument('--limit', '-l', type=int, default=10, help='Лимит товаров на запрос')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--stats-only', action='store_true', help='Показать только статистику коллекции')
    parser.add_argument('--parallel', action='store_true', default=True, help='Использовать параллельное выполнение')
    parser.add_argument('--max-workers', type=int, default=4, help='Максимальное количество параллельных потоков')
    parser.add_argument('--score-threshold', type=float, help='Минимальный порог схожести (0.0-1.0)')
    parser.add_argument('--distance-threshold', type=float, default=0.0, help='Максимальное расстояние для фильтрации')
    
    args = parser.parse_args()
    
    # Создаем конфигурацию поиска
    search_config = SearchConfig(
        limit=args.limit,
        distance_threshold=args.distance_threshold,
        score_threshold=args.score_threshold
    )
    
    # Создаем экземпляр поисковика
    searcher = BatchProductSearchQdrant(args.qdrant_url, args.max_workers)
    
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
            "белая постель",
            "детская одежда",
            "зимние ботинки",
            "кухонные принадлежности",
            "постельное белье",
            "спортивная обувь"
        ]
        logger.info(f"📝 Используем тестовые запросы: {len(queries)} шт.")
    
    # Запускаем пакетный поиск
    await searcher.run_batch_search(queries, search_config, args.parallel)
    
    # Сохраняем результаты
    if args.output_file:
        searcher.save_results_to_file(args.output_file, args.format)
    else:
        # Автоматическое имя файла
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_filename = f"batch_search_results_{timestamp}.{args.format}"
        searcher.save_results_to_file(default_filename, args.format)
    
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
