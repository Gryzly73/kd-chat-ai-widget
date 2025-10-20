#!/usr/bin/env python3
"""
Интерактивный режим для тестирования запросов с AI классификацией
Использование: python interactive_test.py
"""

import os
import sys
import asyncio
import json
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

class InteractiveQueryTester:
    """Интерактивное тестирование запросов"""
    
    def __init__(self):
        self.ai_service = AIService()
        self.classification_prompt = self._create_prompt()
        self.history = []
        self.stats = {
            "total": 0,
            "successful": 0,
            "failed": 0,
            "intents": {},
            "avg_confidence": 0.0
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
    
    def _print_welcome(self):
        """Вывести приветствие"""
        print(f"\n{'='*80}")
        print("🤖 ИНТЕРАКТИВНОЕ ТЕСТИРОВАНИЕ AI КЛАССИФИКАЦИИ ЗАПРОСОВ")
        print(f"{'='*80}")
        print("Доступные команды:")
        print("  - Введите запрос для тестирования")
        print("  - 'help' - показать справку")
        print("  - 'examples' - показать примеры запросов")
        print("  - 'history' - показать историю тестов")
        print("  - 'stats' - показать статистику")
        print("  - 'save' - сохранить результаты в файл")
        print("  - 'quit' или 'exit' - выйти")
        print(f"{'='*80}")
    
    def _print_examples(self):
        """Показать примеры запросов"""
        print(f"\n{'='*80}")
        print("📝 ПРИМЕРЫ ЗАПРОСОВ ДЛЯ ТЕСТИРОВАНИЯ")
        print(f"{'='*80}")
        
        examples = {
            "Поиск товаров": [
                "найди красные кроссовки",
                "хочу купить телефон Samsung",
                "покажи ноутбуки Dell",
                "ищу платье размер M",
                "найди товары со скидкой 50%"
            ],
            "Навигация": [
                "покажи раздел обувь",
                "перейди в категорию электроника",
                "открой каталог одежды",
                "покажи все разделы"
            ],
            "Информация": [
                "сколько стоит доставка?",
                "какие способы оплаты?",
                "как оформить заказ?",
                "помоги с выбором"
            ],
            "Приветствие": [
                "привет",
                "спасибо",
                "пока",
                "помогите"
            ]
        }
        
        for category, queries in examples.items():
            print(f"\n🔹 {category}:")
            for query in queries:
                print(f"   - {query}")
        
        print(f"{'='*80}")
    
    def _print_history(self):
        """Показать историю тестов"""
        if not self.history:
            print("\n📝 История пуста. Выполните несколько тестов для просмотра истории.")
            return
        
        print(f"\n{'='*80}")
        print(f"📝 ИСТОРИЯ ТЕСТОВ ({len(self.history)} записей)")
        print(f"{'='*80}")
        
        for i, record in enumerate(self.history[-10:], 1):  # Показываем последние 10
            status = "✅" if record["success"] else "❌"
            print(f"{i:2d}. {status} {record['query']}")
            if record["success"]:
                print(f"    Intent: {record['intent']}, Confidence: {record['confidence']}")
            else:
                print(f"    Error: {record['error']}")
        
        if len(self.history) > 10:
            print(f"... и еще {len(self.history) - 10} записей")
        
        print(f"{'='*80}")
    
    def _print_stats(self):
        """Показать статистику"""
        print(f"\n{'='*80}")
        print("📊 СТАТИСТИКА ТЕСТИРОВАНИЯ")
        print(f"{'='*80}")
        
        if self.stats["total"] == 0:
            print("Статистика пуста. Выполните несколько тестов для просмотра статистики.")
            print(f"{'='*80}")
            return
        
        print(f"Всего запросов: {self.stats['total']}")
        print(f"Успешных: {self.stats['successful']}")
        print(f"Неудачных: {self.stats['failed']}")
        print(f"Процент успеха: {(self.stats['successful']/self.stats['total']*100):.1f}%")
        print(f"Средняя уверенность: {self.stats['avg_confidence']:.2f}")
        
        print(f"\nРаспределение по типам интентов:")
        for intent, count in self.stats["intents"].items():
            percentage = (count / self.stats["successful"] * 100) if self.stats["successful"] > 0 else 0
            print(f"   - {intent}: {count} ({percentage:.1f}%)")
        
        print(f"{'='*80}")
    
    async def _test_query(self, query: str) -> Dict[str, Any]:
        """Тестировать один запрос"""
        print(f"\n{'='*80}")
        print(f"🧪 ТЕСТИРОВАНИЕ: '{query}'")
        print(f"{'='*80}")
        print(f"⏰ Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("-" * 80)
        
        messages = [{"role": "user", "content": query}]
        
        result = {
            "query": query,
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
            print(f"🎯 Intent: {result['intent']}")
            print(f"📊 Confidence: {result['confidence']}")
            print(f"⏱️  Время выполнения: {duration:.2f} сек")
            
            if result['slots']:
                print(f"🔍 Извлеченные слоты:")
                for key, value in result['slots'].items():
                    if value is not None:
                        print(f"   - {key}: {value}")
            else:
                print(f"🔍 Слоты не извлечены")
            
            print(f"✅ Статус: Успешно!")
            
            # Обновляем статистику
            self.stats["total"] += 1
            self.stats["successful"] += 1
            self.stats["intents"][result['intent']] = self.stats["intents"].get(result['intent'], 0) + 1
            
            # Пересчитываем среднюю уверенность
            if self.stats["successful"] > 0:
                total_confidence = sum(r["confidence"] for r in self.history if r["success"]) + result["confidence"]
                self.stats["avg_confidence"] = total_confidence / self.stats["successful"]
            
        except Exception as e:
            result["error"] = str(e)
            self.stats["total"] += 1
            self.stats["failed"] += 1
            print(f"❌ Ошибка: {e}")
        
        # Добавляем в историю
        self.history.append(result)
        
        return result
    
    def _save_results(self):
        """Сохранить результаты в файл"""
        if not self.history:
            print("\n📝 Нет данных для сохранения. Выполните несколько тестов.")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"interactive_test_results_{timestamp}.json"
        
        data = {
            "timestamp": datetime.now().isoformat(),
            "stats": self.stats,
            "history": self.history
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"\n💾 Результаты сохранены в файл: {filename}")
    
    async def run(self):
        """Запустить интерактивный режим"""
        self._print_welcome()
        
        while True:
            try:
                user_input = input("\n🔤 Введите запрос или команду: ").strip()
                
                if not user_input:
                    continue
                
                # Команды
                if user_input.lower() in ['quit', 'exit', 'выход']:
                    print("\n👋 До свидания!")
                    break
                elif user_input.lower() == 'help':
                    self._print_welcome()
                elif user_input.lower() == 'examples':
                    self._print_examples()
                elif user_input.lower() == 'history':
                    self._print_history()
                elif user_input.lower() == 'stats':
                    self._print_stats()
                elif user_input.lower() == 'save':
                    self._save_results()
                else:
                    # Тестируем запрос
                    await self._test_query(user_input)
            
            except KeyboardInterrupt:
                print("\n\n👋 До свидания!")
                break
            except EOFError:
                print("\n\n👋 До свидания!")
                break
            except Exception as e:
                print(f"\n❌ Ошибка: {e}")

async def main():
    """Главная функция"""
    tester = InteractiveQueryTester()
    await tester.run()

if __name__ == "__main__":
    asyncio.run(main())
