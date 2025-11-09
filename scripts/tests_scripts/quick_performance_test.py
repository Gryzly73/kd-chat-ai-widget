#!/usr/bin/env python3
"""
Быстрый тест производительности Qdrant
Простой скрипт для быстрой проверки производительности поиска
"""

import os
import sys
import argparse
import time
import asyncio
from datetime import datetime

# Добавить путь к backend для импорта AI сервиса
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from search_products_qdrant_batch import BatchProductSearchQdrant, SearchConfig

async def quick_performance_test(qdrant_url: str = "http://localhost:6333", 
                               queries_count: int = 10,
                               limit: int = 10,
                               max_workers: int = 4):
    """Быстрый тест производительности"""
    
    print("🚀 БЫСТРЫЙ ТЕСТ ПРОИЗВОДИТЕЛЬНОСТИ QDRANT")
    print("=" * 60)
    
    # Тестовые запросы
    test_queries = [
        "носок", "теплые носки", "посуда", "кухонная посуда",
        "постель", "постельное белье", "обувь", "зимняя обувь",
        "одежда", "детская одежда"
    ][:queries_count]
    
    print(f"📝 Тестовых запросов: {len(test_queries)}")
    print(f"📊 Лимит товаров: {limit}")
    print(f"👥 Потоков: {max_workers}")
    print(f"🔗 Qdrant URL: {qdrant_url}")
    print("-" * 60)
    
    # Создаем конфигурацию
    config = SearchConfig(limit=limit)
    
    # Создаем поисковик
    searcher = BatchProductSearchQdrant(qdrant_url, max_workers)
    
    # Проверяем подключение
    if not searcher.test_connection():
        print("❌ Не удалось подключиться к Qdrant")
        return
    
    # Показываем информацию о коллекции
    searcher.print_collection_info()
    
    # Запускаем тест
    print("\n🧪 Запуск теста производительности...")
    start_time = time.time()
    
    await searcher.run_batch_search(test_queries, config, parallel=True)
    
    end_time = time.time()
    total_time = end_time - start_time
    
    # Выводим результаты
    print("\n" + "=" * 60)
    print("📊 РЕЗУЛЬТАТЫ БЫСТРОГО ТЕСТА")
    print("=" * 60)
    
    print(f"⏱️  Общее время: {total_time:.3f} сек")
    print(f"📈 Запросов в секунду: {len(test_queries) / total_time:.2f}")
    print(f"✅ Успешных поисков: {searcher.metrics.successful_searches}")
    print(f"❌ Неудачных поисков: {searcher.metrics.failed_searches}")
    print(f"📦 Всего товаров найдено: {searcher.metrics.total_products_found}")
    
    if searcher.metrics.successful_searches > 0:
        print(f"📊 Среднее товаров на запрос: {searcher.metrics.avg_products_per_query:.2f}")
    
    print(f"\n🔧 Детализация времени:")
    print(f"   Генерация эмбеддингов: {searcher.metrics.embedding_generation_time:.3f} сек")
    print(f"   Поиск в Qdrant: {searcher.metrics.qdrant_search_time:.3f} сек")
    print(f"   Сетевые задержки: {searcher.metrics.network_overhead_time:.3f} сек")
    
    # Процентное распределение
    if total_time > 0:
        embedding_percent = (searcher.metrics.embedding_generation_time / total_time) * 100
        qdrant_percent = (searcher.metrics.qdrant_search_time / total_time) * 100
        network_percent = (searcher.metrics.network_overhead_time / total_time) * 100
        
        print(f"\n📊 Распределение времени:")
        print(f"   Эмбеддинги: {embedding_percent:.1f}%")
        print(f"   Qdrant: {qdrant_percent:.1f}%")
        print(f"   Сеть: {network_percent:.1f}%")
    
    # Рекомендации по оптимизации
    print(f"\n💡 РЕКОМЕНДАЦИИ:")
    if embedding_percent > 60:
        print("   ⚠️  Генерация эмбеддингов занимает много времени - рассмотрите кэширование")
    if qdrant_percent < 20:
        print("   ⚠️  Qdrant работает очень быстро - возможно, стоит увеличить нагрузку")
    if network_percent > 30:
        print("   ⚠️  Высокие сетевые задержки - проверьте подключение к Qdrant")
    
    if searcher.metrics.avg_search_time < 0.5:
        print("   ✅ Отличная производительность! Система работает быстро")
    elif searcher.metrics.avg_search_time < 1.0:
        print("   ✅ Хорошая производительность")
    else:
        print("   ⚠️  Производительность можно улучшить")
    
    print("=" * 60)

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Быстрый тест производительности Qdrant')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--queries-count', type=int, default=10, help='Количество тестовых запросов')
    parser.add_argument('--limit', type=int, default=10, help='Лимит товаров на запрос')
    parser.add_argument('--max-workers', type=int, default=4, help='Максимальное количество потоков')
    
    args = parser.parse_args()
    
    await quick_performance_test(
        args.qdrant_url, 
        args.queries_count, 
        args.limit, 
        args.max_workers
    )

if __name__ == "__main__":
    asyncio.run(main())
