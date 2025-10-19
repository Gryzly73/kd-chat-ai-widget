#!/usr/bin/env python3
"""
Быстрое тестирование одного запроса с AI классификацией
Использование: python quick_test_query.py "ваш запрос"
"""

import os
import sys
import asyncio
import json
from datetime import datetime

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

class QuickQueryTester:
    """Быстрое тестирование запросов"""
    
    def __init__(self):
        self.ai_service = AIService()
        self.classification_prompt = self._create_prompt()
    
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
    
    async def test_query(self, query: str):
        """Тестировать один запрос"""
        print(f"\n{'='*80}")
        print(f"[QUICK TEST] Тестирование запроса: '{query}'")
        print(f"{'='*80}")
        print(f"[ВРЕМЯ] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("-" * 80)
        
        messages = [{"role": "user", "content": query}]
        
        try:
            start_time = datetime.now()
            result = await self.ai_service.classify_query(messages, self.classification_prompt)
            end_time = datetime.now()
            
            # Время выполнения
            duration = (end_time - start_time).total_seconds()
            
            # Результаты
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
            
            # JSON результат
            print(f"\n[JSON] Полный результат:")
            print(json.dumps(result, ensure_ascii=False, indent=2))
            
            return result
            
        except Exception as e:
            print(f"[ОШИБКА] ❌ Классификация не удалась: {e}")
            return None

async def main():
    """Главная функция"""
    if len(sys.argv) < 2:
        print("Использование: python quick_test_query.py \"ваш запрос\"")
        print("\nПримеры:")
        print('python quick_test_query.py "найди красные кроссовки"')
        print('python quick_test_query.py "покажи раздел обувь"')
        print('python quick_test_query.py "сколько стоит доставка?"')
        return
    
    query = sys.argv[1]
    tester = QuickQueryTester()
    
    result = await tester.test_query(query)
    
    if result:
        print(f"\n{'='*80}")
        print("[ЗАКЛЮЧЕНИЕ] Тест завершен успешно!")
        print(f"{'='*80}")
    else:
        print(f"\n{'='*80}")
        print("[ЗАКЛЮЧЕНИЕ] Тест завершен с ошибкой!")
        print(f"{'='*80}")

if __name__ == "__main__":
    asyncio.run(main())
