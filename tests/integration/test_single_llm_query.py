#!/usr/bin/env python3
"""
Тестовый скрипт для проверки работы LLM с одним запросом
Использование: python test_single_llm_query.py
"""
import os
# Mock only database settings, keep AI settings real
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
# После мокирования, перед созданием AIService:
import importlib
from app.core import config
importlib.reload(config)  # Перезагрузить модуль настроек
import asyncio
import sys
from datetime import datetime

# Add the backend directory to Python path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.services.ai_service import AIService
from app.schemas.prompt import Prompt

async def test_single_query():
    """Test single query with real LLM"""
    print("🚀 Тестирование LLM с одним запросом...")
    print("="*60)
    
    # Create AI service
    service = AIService()
    
    # Create real classification prompt
    prompt = Prompt(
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
   - limit: количество результатов (по умолчанию 10)

2. "navigate" - пользователь хочет перейти в раздел:
   - section: название раздела
   - category: подкатегория (если указана)

3. "list_sections" - пользователь просит показать разделы каталога

4. "text_only" - обычный текстовый запрос, не связанный с поиском товаров

ПРИМЕРЫ:
Запрос: "Найди красные кроссовки Nike до 5000 рублей"
Ответ: {"intent": "search_products", "slots": {"keywords": "кроссовки", "brand": "Nike", "color": "красный", "price_max": 5000, "category": "обувь"}, "confidence": 0.95}

Запрос: "Покажи раздел электроники"
Ответ: {"intent": "navigate", "slots": {"section": "электроника"}, "confidence": 0.9}

Запрос: "Какие разделы есть в каталоге?"
Ответ: {"intent": "list_sections", "slots": null, "confidence": 0.85}

Запрос: "Привет, как дела?"
Ответ: {"intent": "text_only", "slots": null, "confidence": 0.8}"""
    )
    
    # Test queries
    test_queries = [
        "Найди красные кроссовки Nike до 5000 рублей",
        "Покажи раздел электроники", 
        "Какие разделы есть в каталоге?",
        "Привет, как дела?",
        "Хочу купить iPhone 15 Pro Max"
    ]
    
    print(f"📝 Тестируем {len(test_queries)} запросов...")
    print("="*60)
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n[QUERY {i}] {query}")
        print("-" * 40)
        
        messages = [{"role": "user", "content": query}]
        
        try:
            start_time = datetime.now()
            result = await service.classify_query(messages, prompt)
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            print(f"✅ Intent: {result['intent']}")
            print(f"📊 Confidence: {result['confidence']}")
            print(f"⏱️  Duration: {duration:.2f}s")
            
            if result['slots']:
                print(f"🏷️  Slots:")
                for key, value in result['slots'].items():
                    print(f"   - {key}: {value}")
            else:
                print(f"🏷️  No slots extracted")
                
        except Exception as e:
            print(f"❌ Error: {e}")
        
        print("-" * 40)
    
    print("\n🎉 Тестирование завершено!")
    print("="*60)

async def test_custom_query():
    """Test with custom user input"""
    print("🎯 Тестирование с пользовательским запросом...")
    print("="*60)
    
    # Get user input
    query = input("Введите ваш запрос: ").strip()
    if not query:
        print("❌ Пустой запрос!")
        return
    
    # Create AI service
    service = AIService()
    
    # Create prompt
    prompt = Prompt(
        name="classification_prompt",
        description="Real classification prompt",
        content="""ВАЖНО: ОТВЕЧАЙТЕ ТОЛЬКО ОДНИМ ВАЛИДНЫМ JSON-ОБЪЕКТОМ и НИЧЕГО БОЛЕЕ.
{
  "intent": "navigate" | "list_sections" | "search_products" | "text_only",
  "slots": { ... } | null,
  "confidence": 0.0-1.0
}"""
    )
    
    messages = [{"role": "user", "content": query}]
    
    try:
        print(f"🔄 Обрабатываем запрос: '{query}'")
        start_time = datetime.now()
        
        result = await service.classify_query(messages, prompt)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        print(f"\n✅ Результат:")
        print(f"   Intent: {result['intent']}")
        print(f"   Confidence: {result['confidence']}")
        print(f"   Duration: {duration:.2f}s")
        
        if result['slots']:
            print(f"   Slots: {result['slots']}")
        else:
            print(f"   Slots: None")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def main():
    """Main function"""
    print("🤖 LLM Classification Test")
    print("="*60)
    print("1. Тест с предустановленными запросами")
    print("2. Тест с пользовательским запросом")
    print("3. Выход")
    print("="*60)
    
    choice = input("Выберите опцию (1-3): ").strip()
    
    if choice == "1":
        asyncio.run(test_single_query())
    elif choice == "2":
        asyncio.run(test_custom_query())
    elif choice == "3":
        print("👋 До свидания!")
    else:
        print("❌ Неверный выбор!")

if __name__ == "__main__":
    main()
