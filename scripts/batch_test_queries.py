#!/usr/bin/env python3
"""
Тестирование всех запросов из test_queries.py с AI классификацией
Использование: python batch_test_queries.py [--save-results]
"""

import os
import sys
import asyncio
import json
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

class BatchQueryTester:
    """Тестирование множества запросов"""
    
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
            "avg_duration": 0.0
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
        """Тестировать один запрос"""
        print(f"\n[ЗАПРОС {index:2d}] {query}")
        print("-" * 80)
        
        messages = [{"role": "user", "content": query}]
        
        result = {
            "query": query,
            "index": index,
            "success": False,
            "intent": None,
            "confidence": None,
            "slots": None,
            "duration": 0.0,
            "error": None,
            "timestamp": datetime.now().isoformat()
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
                "duration": duration
            })
            
            # Выводим результат
            print(f"[РЕЗУЛЬТАТ] Intent: {result['intent']}")
            print(f"[УВЕРЕННОСТЬ] Confidence: {result['confidence']}")
            print(f"[ВРЕМЯ] Выполнение: {duration:.2f} сек")
            
            if result['slots']:
                print(f"[СЛОТЫ] Извлеченные слоты:")
                for key, value in result['slots'].items():
                    if value is not None:
                        print(f"   - {key}: {value}")
            else:
                print(f"[СЛОТЫ] Слоты не извлечены")
            
            print(f"[СТАТУС] ✅ Успешно!")
            
            # Обновляем статистику
            self.stats["successful"] += 1
            self.stats["intents"][result['intent']] = self.stats["intents"].get(result['intent'], 0) + 1
            
        except Exception as e:
            result["error"] = str(e)
            self.stats["failed"] += 1
            print(f"[ОШИБКА] ❌ Классификация не удалась: {e}")
        
        return result
    
    async def test_all_queries(self, queries: List[str], save_results: bool = False):
        """Тестировать все запросы"""
        print(f"\n{'='*80}")
        print(f"[BATCH TEST] Тестирование {len(queries)} запросов")
        print(f"{'='*80}")
        print(f"[ВРЕМЯ] Начало: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"[РЕЖИМ] Сохранение результатов: {'Да' if save_results else 'Нет'}")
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
        
        # Сохраняем результаты если нужно
        if save_results:
            self._save_results()
    
    def _print_final_stats(self):
        """Вывести финальную статистику"""
        print(f"\n{'='*80}")
        print("[СТАТИСТИКА] РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ")
        print(f"{'='*80}")
        print(f"Всего запросов: {self.stats['total']}")
        print(f"Успешных: {self.stats['successful']}")
        print(f"Неудачных: {self.stats['failed']}")
        print(f"Процент успеха: {(self.stats['successful']/self.stats['total']*100):.1f}%")
        print(f"Средняя уверенность: {self.stats['avg_confidence']:.2f}")
        print(f"Среднее время выполнения: {self.stats['avg_duration']:.2f} сек")
        
        print(f"\n[РАСПРЕДЕЛЕНИЕ] По типам интентов:")
        for intent, count in self.stats["intents"].items():
            percentage = (count / self.stats["successful"] * 100) if self.stats["successful"] > 0 else 0
            print(f"   - {intent}: {count} ({percentage:.1f}%)")
        
        print(f"{'='*80}")
    
    def _save_results(self):
        """Сохранить результаты в файл"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"batch_test_results_{timestamp}.json"
        
        data = {
            "timestamp": datetime.now().isoformat(),
            "stats": self.stats,
            "results": self.results
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"[СОХРАНЕНИЕ] Результаты сохранены в файл: {filename}")

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Тестирование запросов с AI классификацией')
    parser.add_argument('--save-results', action='store_true', help='Сохранить результаты в файл')
    parser.add_argument('--queries', choices=['basic', 'extended'], default='basic', 
                       help='Какой набор запросов использовать (basic/extended)')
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
    
    tester = BatchQueryTester()
    await tester.test_all_queries(queries, args.save_results)

if __name__ == "__main__":
    asyncio.run(main())
