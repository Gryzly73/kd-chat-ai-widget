#!/usr/bin/env python3
"""
Скрипт для тестирования производительности поиска в Qdrant
Позволяет сравнивать различные конфигурации и оптимизации
"""

import os
import sys
import argparse
import json
import time
import asyncio
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

# Добавить путь к backend для импорта AI сервиса
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from search_products_qdrant_batch import BatchProductSearchQdrant, SearchConfig

class PerformanceTester:
    """Тестер производительности для Qdrant"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url
        self.test_results = []
        
    def generate_test_queries(self, count: int = 50) -> List[str]:
        """Генерировать тестовые запросы"""
        base_queries = [
            "носок", "теплые носки", "зимние носки", "детские носки",
            "посуда", "кухонная посуда", "столовая посуда", "керамическая посуда",
            "постель", "постельное белье", "белая постель", "детская постель",
            "обувь", "зимняя обувь", "спортивная обувь", "детская обувь",
            "одежда", "детская одежда", "зимняя одежда", "спортивная одежда",
            "игрушки", "детские игрушки", "мягкие игрушки", "развивающие игрушки",
            "книги", "детские книги", "художественная литература", "учебники",
            "электроника", "смартфоны", "ноутбуки", "планшеты",
            "мебель", "кухонная мебель", "детская мебель", "офисная мебель",
            "спорт", "спортивные товары", "фитнес", "тренажеры"
        ]
        
        # Дублируем и модифицируем запросы для достижения нужного количества
        queries = []
        while len(queries) < count:
            for base_query in base_queries:
                if len(queries) >= count:
                    break
                queries.append(base_query)
        
        return queries[:count]
    
    async def run_performance_test(self, 
                                 test_name: str,
                                 queries: List[str],
                                 config: SearchConfig,
                                 max_workers: int = 4,
                                 parallel: bool = True,
                                 iterations: int = 1) -> Dict[str, Any]:
        """Запустить тест производительности"""
        
        print(f"\n🧪 Запуск теста: {test_name}")
        print(f"   Запросов: {len(queries)}")
        print(f"   Лимит товаров: {config.limit}")
        print(f"   Параллельно: {'Да' if parallel else 'Нет'}")
        if parallel:
            print(f"   Потоков: {max_workers}")
        print(f"   Итераций: {iterations}")
        
        all_results = []
        
        for iteration in range(iterations):
            print(f"\n   Итерация {iteration + 1}/{iterations}")
            
            searcher = BatchProductSearchQdrant(self.qdrant_url, max_workers)
            
            # Проверяем подключение
            if not searcher.test_connection():
                print(f"   ❌ Не удалось подключиться к Qdrant")
                continue
            
            # Запускаем поиск
            start_time = time.time()
            await searcher.run_batch_search(queries, config, parallel)
            end_time = time.time()
            
            # Собираем результаты
            iteration_result = {
                "iteration": iteration + 1,
                "total_time": end_time - start_time,
                "metrics": searcher.metrics,
                "success_rate": (searcher.metrics.successful_searches / searcher.metrics.total_queries) * 100 if searcher.metrics.total_queries > 0 else 0
            }
            
            all_results.append(iteration_result)
            
            print(f"   ✅ Время выполнения: {iteration_result['total_time']:.3f} сек")
            print(f"   📊 Успешность: {iteration_result['success_rate']:.1f}%")
        
        # Вычисляем средние значения
        if all_results:
            avg_total_time = sum(r['total_time'] for r in all_results) / len(all_results)
            avg_success_rate = sum(r['success_rate'] for r in all_results) / len(all_results)
            
            # Агрегируем метрики
            total_queries = sum(r['metrics'].total_queries for r in all_results)
            total_successful = sum(r['metrics'].successful_searches for r in all_results)
            total_products = sum(r['metrics'].total_products_found for r in all_results)
            
            avg_embedding_time = sum(r['metrics'].embedding_generation_time for r in all_results) / len(all_results)
            avg_qdrant_time = sum(r['metrics'].qdrant_search_time for r in all_results) / len(all_results)
            avg_network_time = sum(r['metrics'].network_overhead_time for r in all_results) / len(all_results)
            
            test_result = {
                "test_name": test_name,
                "config": {
                    "limit": config.limit,
                    "parallel": parallel,
                    "max_workers": max_workers,
                    "iterations": iterations
                },
                "queries_count": len(queries),
                "iterations": iterations,
                "avg_total_time": avg_total_time,
                "avg_success_rate": avg_success_rate,
                "total_queries": total_queries,
                "total_successful": total_successful,
                "total_products_found": total_products,
                "avg_embedding_time": avg_embedding_time,
                "avg_qdrant_time": avg_qdrant_time,
                "avg_network_time": avg_network_time,
                "queries_per_second": total_queries / avg_total_time if avg_total_time > 0 else 0,
                "detailed_results": all_results
            }
            
            self.test_results.append(test_result)
            return test_result
        
        return None
    
    def run_comprehensive_test(self, qdrant_url: str = "http://localhost:6333"):
        """Запустить комплексный тест производительности"""
        
        print("🚀 ЗАПУСК КОМПЛЕКСНОГО ТЕСТА ПРОИЗВОДИТЕЛЬНОСТИ QDRANT")
        print("=" * 80)
        
        # Генерируем тестовые запросы
        test_queries = self.generate_test_queries(20)
        
        # Определяем тестовые конфигурации
        test_configs = [
            # Базовые тесты
            ("Последовательный поиск", SearchConfig(limit=5), 1, False, 2),
            ("Параллельный поиск (2 потока)", SearchConfig(limit=5), 2, True, 2),
            ("Параллельный поиск (4 потока)", SearchConfig(limit=5), 4, True, 2),
            ("Параллельный поиск (8 потоков)", SearchConfig(limit=5), 8, True, 2),
            
            # Тесты с разными лимитами
            ("Лимит 1 товар", SearchConfig(limit=1), 4, True, 2),
            ("Лимит 10 товаров", SearchConfig(limit=10), 4, True, 2),
            ("Лимит 20 товаров", SearchConfig(limit=20), 4, True, 2),
            
            # Тесты с фильтрами
            ("С порогом схожести 0.7", SearchConfig(limit=10, score_threshold=0.7), 4, True, 2),
            ("С порогом схожести 0.5", SearchConfig(limit=10, score_threshold=0.5), 4, True, 2),
        ]
        
        # Запускаем все тесты
        for test_name, config, max_workers, parallel, iterations in test_configs:
            await self.run_performance_test(
                test_name, test_queries, config, max_workers, parallel, iterations
            )
        
        # Выводим сводную таблицу
        self.print_summary_table()
        
        # Сохраняем результаты
        self.save_results()
        
        # Создаем графики
        self.create_performance_charts()
    
    def print_summary_table(self):
        """Вывести сводную таблицу результатов"""
        print("\n" + "=" * 120)
        print("📊 СВОДНАЯ ТАБЛИЦА РЕЗУЛЬТАТОВ ТЕСТИРОВАНИЯ")
        print("=" * 120)
        
        print(f"{'Тест':<30} {'Время (с)':<10} {'QPS':<8} {'Успех %':<8} {'Товары':<8} {'Эмбедд':<8} {'Qdrant':<8} {'Сеть':<8}")
        print("-" * 120)
        
        for result in self.test_results:
            print(f"{result['test_name']:<30} "
                  f"{result['avg_total_time']:<10.3f} "
                  f"{result['queries_per_second']:<8.1f} "
                  f"{result['avg_success_rate']:<8.1f} "
                  f"{result['total_products_found']:<8} "
                  f"{result['avg_embedding_time']:<8.3f} "
                  f"{result['avg_qdrant_time']:<8.3f} "
                  f"{result['avg_network_time']:<8.3f}")
        
        print("=" * 120)
    
    def save_results(self):
        """Сохранить результаты в файл"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"performance_test_results_{timestamp}.json"
        
        data = {
            "timestamp": datetime.now().isoformat(),
            "qdrant_url": self.qdrant_url,
            "test_results": self.test_results
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"\n💾 Результаты сохранены в: {filename}")
    
    def create_performance_charts(self):
        """Создать графики производительности"""
        try:
            import matplotlib.pyplot as plt
            
            # График времени выполнения
            plt.figure(figsize=(15, 10))
            
            # Подграфик 1: Время выполнения
            plt.subplot(2, 2, 1)
            test_names = [r['test_name'] for r in self.test_results]
            times = [r['avg_total_time'] for r in self.test_results]
            plt.bar(range(len(test_names)), times)
            plt.title('Время выполнения тестов')
            plt.ylabel('Время (секунды)')
            plt.xticks(range(len(test_names)), test_names, rotation=45, ha='right')
            
            # Подграфик 2: Запросов в секунду
            plt.subplot(2, 2, 2)
            qps = [r['queries_per_second'] for r in self.test_results]
            plt.bar(range(len(test_names)), qps, color='green')
            plt.title('Запросов в секунду (QPS)')
            plt.ylabel('QPS')
            plt.xticks(range(len(test_names)), test_names, rotation=45, ha='right')
            
            # Подграфик 3: Распределение времени
            plt.subplot(2, 2, 3)
            embedding_times = [r['avg_embedding_time'] for r in self.test_results]
            qdrant_times = [r['avg_qdrant_time'] for r in self.test_results]
            network_times = [r['avg_network_time'] for r in self.test_results]
            
            x = range(len(test_names))
            plt.bar(x, embedding_times, label='Эмбеддинги', alpha=0.7)
            plt.bar(x, qdrant_times, bottom=embedding_times, label='Qdrant', alpha=0.7)
            plt.bar(x, network_times, bottom=[e+q for e,q in zip(embedding_times, qdrant_times)], 
                   label='Сеть', alpha=0.7)
            plt.title('Распределение времени выполнения')
            plt.ylabel('Время (секунды)')
            plt.legend()
            plt.xticks(x, test_names, rotation=45, ha='right')
            
            # Подграфик 4: Успешность
            plt.subplot(2, 2, 4)
            success_rates = [r['avg_success_rate'] for r in self.test_results]
            plt.bar(range(len(test_names)), success_rates, color='orange')
            plt.title('Процент успешных запросов')
            plt.ylabel('Процент (%)')
            plt.xticks(range(len(test_names)), test_names, rotation=45, ha='right')
            
            plt.tight_layout()
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            chart_filename = f"performance_charts_{timestamp}.png"
            plt.savefig(chart_filename, dpi=300, bbox_inches='tight')
            plt.show()
            
            print(f"📊 Графики сохранены в: {chart_filename}")
            
        except ImportError:
            print("⚠️  matplotlib не установлен, графики не созданы")
        except Exception as e:
            print(f"❌ Ошибка при создании графиков: {e}")

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Тестирование производительности Qdrant')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--queries-count', type=int, default=20, help='Количество тестовых запросов')
    parser.add_argument('--iterations', type=int, default=2, help='Количество итераций для каждого теста')
    
    args = parser.parse_args()
    
    tester = PerformanceTester(args.qdrant_url)
    await tester.run_comprehensive_test(args.qdrant_url)

if __name__ == "__main__":
    asyncio.run(main())
