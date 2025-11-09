#!/usr/bin/env python3
"""python tests/integration/detailed_test.py

# Указать имя файла
python tests/integration/detailed_test.py --output my_test_results

# Выбрать формат (json, csv, txt, all)
python tests/integration/detailed_test.py --format json

# Выбрать набор запросов (basic, extended)
python tests/integration/detailed_test.py --queries extended

# Ограничить количество запросов
python tests/integration/detailed_test.py --limit 5

# Комбинированные параметры
python tests/integration/detailed_test.py --output detailed_results --format all --queries basic --limit 10

Это автономный скрипт для детального тестирования AI классификации с расширенной аналитикой и сохранением результатов в различных форматах. В отличие от run_classification_with_file_output.py, он работает напрямую без pytest.
🔧 Ключевые функции:
1. Детальное тестирование запросов:
Тестирует каждый запрос индивидуально
Измеряет время выполнения
Записывает все ошибки
Собирает подробную статистику
Скрипт создает свой собственный промпт (строки 60-98)

"""

import os
import sys
import asyncio
import json
import csv
import argparse
from datetime import datetime
from typing import Dict, List, Any

# Мокирование БД
os.environ.update({
    'postgres_user': 'test_user',
    'postgres_password': 'test_password', 
    'postgres_db': 'test_db',
    'postgres_host': '127.0.0.1',
    'postgres_port': '5432',
    'mysql_user': 'test_user',
    'mysql_password': 'test_password',
    'mysql_db': 'test_db',
    'mysql_host': '127.0.0.1',
    'mysql_port': '3306'
})

# Добавить путь к backend
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

# Импорты
from backend.app.services.ai_service import AIService
from backend.app.schemas.prompt import Prompt
from tests.integration.test_queries import TEST_QUERIES, TEST_QUERIES_1

class DetailedQueryTester:
    """Детальное тестирование с сохранением результатов"""
    
    def __init__(self):
        self.ai_service = AIService()
        self.classification_prompt = self._create_prompt()
        self.results = []
        self.stats = {
            "total": 0,
            "successful": 0,
            "failed": 0,
            "intents": {},
            "avg_confidence": 0.0,
            "avg_duration": 0.0,
            "min_confidence": 1.0,
            "max_confidence": 0.0,
            "min_duration": float('inf'),
            "max_duration": 0.0
        }
    
    def _create_prompt(self):
        """Создать промпт для классификации"""
        return Prompt(
            name="classification_prompt",
            description="Real classification prompt for AI assistant",
            content="""ВАЖНО: ОТВЕЧАЙТЕ ТОЛЬКО ОДНИМ ВАЛИДНЫМ JSON-ОБЪЕКТОМ и НИЧЕГО БОЛЕЕ.

Строгое описание формата ответа:
{
  "intent": "navigate" | "list_sections" | "search_products" | "text_only",
  "slots": { ... } | null,
  "confidence": 0.0-1.0
}

ПРАВИЛА КЛАССИФИКАЦИИ:

1. "search_products" - пользователь ищет товары:
   - keywords: основные ключевые слова поиска
   - category: категория товара (обувь, одежда, электроника, etc.)
   - brand: бренд (если указан)
   - color: цвет (если указан)
   - size: размер (если указан)
   - price_min/price_max: диапазон цен (если указан)

2. "navigate" - пользователь хочет перейти в раздел:
   - section: название раздела
   - category: подкатегория (если указана)

3. "list_sections" - пользователь просит показать разделы каталога

4. "text_only" - обычный текстовый запрос, не связанный с поиском товаров

ПРИМЕРЫ:
Запрос: "Найди красные кроссовки Nike до 5000 рублей"
Ответ: {"intent": "search_products", "slots": {"keywords": "кроссовки", "brand": "Nike", "color": "красный", "price_max": 5000, "category": "обувь"}, "confidence": 0.95}

Запрос: "Покажи раздел электроники"
Ответ: {"intent": "navigate", "slots": {"section": "электроника"}, "confidence": 0.9}"""
        )
    
    async def test_single_query(self, query: str, index: int) -> Dict[str, Any]:
        """Тестировать один запрос с детальной информацией"""
        print(f"[{index:3d}] Тестирование: {query}")
        
        messages = [{"role": "user", "content": query}]
        
        result = {
            "index": index,
            "query": query,
            "success": False,
            "intent": None,
            "confidence": None,
            "slots": None,
            "slots_count": 0,
            "duration": 0.0,
            "error": None,
            "timestamp": datetime.now().isoformat(),
            "ai_provider": "yandex",
            "model": "yandexgpt-lite"
        }
        
        try:
            start_time = datetime.now()
            classification_result = await self.ai_service.classify_query(messages, self.classification_prompt)
            end_time = datetime.now()
            
            duration = (end_time - start_time).total_seconds()
            
            # Заполняем результат
            result.update({
                "success": True,
                "intent": classification_result['intent'],
                "confidence": classification_result['confidence'],
                "slots": classification_result['slots'],
                "slots_count": len(classification_result['slots']) if classification_result['slots'] else 0,
                "duration": duration
            })
            
            # Обновляем статистику
            self.stats["successful"] += 1
            self.stats["intents"][result['intent']] = self.stats["intents"].get(result['intent'], 0) + 1
            
            # Обновляем min/max значения
            self.stats["min_confidence"] = min(self.stats["min_confidence"], result['confidence'])
            self.stats["max_confidence"] = max(self.stats["max_confidence"], result['confidence'])
            self.stats["min_duration"] = min(self.stats["min_duration"], duration)
            self.stats["max_duration"] = max(self.stats["max_duration"], duration)
            
            print(f"     ✅ {result['intent']} (conf: {result['confidence']:.2f}, time: {duration:.2f}s)")
            
        except Exception as e:
            result["error"] = str(e)
            self.stats["failed"] += 1
            print(f"     ❌ Ошибка: {e}")
        
        return result
    
    async def test_all_queries(self, queries: List[str]):
        """Тестировать все запросы"""
        print(f"\n{'='*80}")
        print(f"🔬 ДЕТАЛЬНОЕ ТЕСТИРОВАНИЕ {len(queries)} ЗАПРОСОВ")
        print(f"{'='*80}")
        print(f"⏰ Начало: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🤖 AI Provider: YandexGPT")
        print(f"📊 Модель: yandexgpt-lite")
        print("-" * 80)
        
        self.stats["total"] = len(queries)
        total_duration = 0.0
        
        # Тестируем каждый запрос
        for i, query in enumerate(queries, 1):
            result = await self.test_single_query(query, i)
            self.results.append(result)
            
            if result["success"]:
                total_duration += result["duration"]
        
        # Вычисляем средние значения
        if self.stats["successful"] > 0:
            self.stats["avg_confidence"] = sum(r["confidence"] for r in self.results if r["success"]) / self.stats["successful"]
            self.stats["avg_duration"] = total_duration / self.stats["successful"]
        
        # Выводим финальную статистику
        self._print_final_stats()
    
    def _print_final_stats(self):
        """Вывести финальную статистику"""
        print(f"\n{'='*80}")
        print("📊 ДЕТАЛЬНАЯ СТАТИСТИКА")
        print(f"{'='*80}")
        
        print(f"📈 Общие показатели:")
        print(f"   Всего запросов: {self.stats['total']}")
        print(f"   Успешных: {self.stats['successful']}")
        print(f"   Неудачных: {self.stats['failed']}")
        print(f"   Процент успеха: {(self.stats['successful']/self.stats['total']*100):.1f}%")
        
        print(f"\n🎯 Уверенность:")
        print(f"   Средняя: {self.stats['avg_confidence']:.3f}")
        print(f"   Минимальная: {self.stats['min_confidence']:.3f}")
        print(f"   Максимальная: {self.stats['max_confidence']:.3f}")
        
        print(f"\n⏱️  Время выполнения:")
        print(f"   Среднее: {self.stats['avg_duration']:.3f} сек")
        print(f"   Минимальное: {self.stats['min_duration']:.3f} сек")
        print(f"   Максимальное: {self.stats['max_duration']:.3f} сек")
        
        print(f"\n📊 Распределение по интентам:")
        for intent, count in self.stats["intents"].items():
            percentage = (count / self.stats["successful"] * 100) if self.stats["successful"] > 0 else 0
            print(f"   - {intent}: {count} ({percentage:.1f}%)")
        
        print(f"{'='*80}")
    
    def save_json(self, filename: str):
        """Сохранить результаты в JSON формате"""
        data = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "ai_provider": "yandex",
                "model": "yandexgpt-lite",
                "total_queries": self.stats["total"]
            },
            "statistics": self.stats,
            "results": self.results
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 JSON результаты сохранены в: {filename}")
    
    def save_csv(self, filename: str):
        """Сохранить результаты в CSV формате"""
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Заголовки
            writer.writerow([
                'Index', 'Query', 'Success', 'Intent', 'Confidence', 
                'Slots_Count', 'Duration', 'Error', 'Timestamp'
            ])
            
            # Данные
            for result in self.results:
                writer.writerow([
                    result['index'],
                    result['query'],
                    result['success'],
                    result['intent'],
                    result['confidence'],
                    result['slots_count'],
                    result['duration'],
                    result['error'],
                    result['timestamp']
                ])
        
        print(f"💾 CSV результаты сохранены в: {filename}")
    
    def save_detailed_report(self, filename: str):
        """Сохранить детальный отчет в текстовом формате"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("="*80 + "\n")
            f.write("ДЕТАЛЬНЫЙ ОТЧЕТ ТЕСТИРОВАНИЯ AI КЛАССИФИКАЦИИ\n")
            f.write("="*80 + "\n")
            f.write(f"Дата и время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"AI Provider: YandexGPT\n")
            f.write(f"Модель: yandexgpt-lite\n")
            f.write(f"Всего запросов: {self.stats['total']}\n")
            f.write("\n")
            
            # Статистика
            f.write("СТАТИСТИКА:\n")
            f.write("-" * 40 + "\n")
            f.write(f"Успешных: {self.stats['successful']}\n")
            f.write(f"Неудачных: {self.stats['failed']}\n")
            f.write(f"Процент успеха: {(self.stats['successful']/self.stats['total']*100):.1f}%\n")
            f.write(f"Средняя уверенность: {self.stats['avg_confidence']:.3f}\n")
            f.write(f"Среднее время: {self.stats['avg_duration']:.3f} сек\n")
            f.write("\n")
            
            # Распределение по интентам
            f.write("РАСПРЕДЕЛЕНИЕ ПО ИНТЕНТАМ:\n")
            f.write("-" * 40 + "\n")
            for intent, count in self.stats["intents"].items():
                percentage = (count / self.stats["successful"] * 100) if self.stats["successful"] > 0 else 0
                f.write(f"{intent}: {count} ({percentage:.1f}%)\n")
            f.write("\n")
            
            # Детальные результаты
            f.write("ДЕТАЛЬНЫЕ РЕЗУЛЬТАТЫ:\n")
            f.write("-" * 40 + "\n")
            for result in self.results:
                f.write(f"\n[{result['index']:3d}] {result['query']}\n")
                if result['success']:
                    f.write(f"     Intent: {result['intent']}\n")
                    f.write(f"     Confidence: {result['confidence']:.3f}\n")
                    f.write(f"     Duration: {result['duration']:.3f} сек\n")
                    f.write(f"     Slots: {result['slots_count']}\n")
                    if result['slots']:
                        for key, value in result['slots'].items():
                            if value is not None:
                                f.write(f"       - {key}: {value}\n")
                else:
                    f.write(f"     ERROR: {result['error']}\n")
        
        print(f"💾 Детальный отчет сохранен в: {filename}")

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Детальное тестирование запросов с сохранением результатов')
    parser.add_argument('--output', '-o', default='detailed_test_results', help='Базовое имя файла для сохранения')
    parser.add_argument('--format', choices=['json', 'csv', 'txt', 'all'], default='all', help='Формат сохранения')
    parser.add_argument('--queries', choices=['basic', 'extended'], default='basic', help='Набор запросов')
    parser.add_argument('--limit', type=int, help='Ограничить количество запросов')
    
    args = parser.parse_args()
    
    # Выбираем набор запросов
    if args.queries == 'basic':
        queries = TEST_QUERIES
    else:
        queries = TEST_QUERIES_1
    
    # Ограничиваем количество если нужно
    if args.limit:
        queries = queries[:args.limit]
    
    tester = DetailedQueryTester()
    await tester.test_all_queries(queries)
    
    # Сохраняем результаты
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if args.format in ['json', 'all']:
        tester.save_json(f"{args.output}_{timestamp}.json")
    
    if args.format in ['csv', 'all']:
        tester.save_csv(f"{args.output}_{timestamp}.csv")
    
    if args.format in ['txt', 'all']:
        tester.save_detailed_report(f"{args.output}_{timestamp}.txt")

if __name__ == "__main__":
    asyncio.run(main())
