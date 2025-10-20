# backend/tests/test_classify_query_real_llm.py
"""
Тестирование функции classify_query() с реальным LLM
Использует TEST_QUERIES из test_queries.py
"""

import os
import pytest
import json
import sys
from datetime import datetime
from pathlib import Path

# Мокируем ТОЛЬКО настройки БД в самом начале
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

# ДОБАВИТЬ ПУТЬ К КОРНЕВОЙ ДИРЕКТОРИИ ПРОЕКТА
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Добавить корневую директорию проекта в PYTHONPATH
# project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# os.environ['PYTHONPATH'] = project_root + os.pathsep + os.environ.get('PYTHONPATH', '')



# Импорты
from tests.integration.test_queries import TEST_QUERIES
from backend.app.services.ai_service import AIService
from backend.app.schemas.prompt import Prompt


# Импорты ПОСЛЕ мокирования
# from app.services.ai_service import AIService
# from app.schemas.prompt import Prompt
# from .test_queries import TEST_QUERIES

class TestClassifyQueryRealLLM:
    """Тесты функции classify_query() с реальным LLM"""
    
    @pytest.fixture
    def ai_service(self):
        """Create AIService with real LLM but mocked DB settings"""
        service = AIService()
        return service
    
    @pytest.fixture
    def classification_prompt(self):
        """Create real classification prompt"""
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
    
    @pytest.mark.asyncio
    async def test_single_classify_query(self, ai_service, classification_prompt):
        """Test classify_query() with single query from TEST_QUERIES"""
        
        # Используем первый запрос из TEST_QUERIES
        query = TEST_QUERIES[0]
        print(f"\n[TEST] Testing classify_query() with: '{query}'")
        print("-" * 60)
        
        messages = [{"role": "user", "content": query}]
        
        try:
            result = await ai_service.classify_query(messages, classification_prompt)
            
            print(f"[RESULT] Intent: {result['intent']}")
            print(f"[CONFIDENCE] Confidence: {result['confidence']}")
            
            if result['slots']:
                print(f"[SLOTS] Extracted slots:")
                for key, value in result['slots'].items():
                    print(f"   - {key}: {value}")
            else:
                print(f"[SLOTS] No slots extracted")
            
            print(f"[OK] classify_query() works correctly!")
            
            # Assertions
            assert 'intent' in result
            assert 'confidence' in result
            assert result['confidence'] >= 0.0
            assert result['confidence'] <= 1.0
            
        except Exception as e:
            print(f"[ERROR] classify_query() failed: {e}")
            raise
    
    @pytest.mark.asyncio
    async def test_classify_query_with_real_llm(self, ai_service, classification_prompt):
        """Test classify_query() function with real LLM using TEST_QUERIES"""
        
        print("\n" + "="*80)
        print("[TEST] TESTING classify_query() WITH REAL LLM")
        print("="*80)
        print(f"[INFO] Testing {len(TEST_QUERIES)} queries from test_queries.py")
        print("="*80)
        
        # Statistics
        stats = {
            "total": len(TEST_QUERIES),
            "successful": 0,
            "failed": 0,
            "intents": {},
            "avg_confidence": 0.0
        }
        
        total_confidence = 0.0
        
        for i, query in enumerate(TEST_QUERIES, 1):
            print(f"\n[QUERY {i:2d}] {query}")
            print("-" * 60)
            
            # Prepare messages for classify_query()
            messages = [{"role": "user", "content": query}]
            
            try:
                # ВЫЗЫВАЕМ classify_query() с реальным LLM
                result = await ai_service.classify_query(messages, classification_prompt)
                
                # Display results
                print(f"[RESULT] Intent: {result['intent']}")
                print(f"[CONFIDENCE] Confidence: {result['confidence']}")
                
                if result['slots']:
                    print(f"[SLOTS] Extracted slots:")
                    for key, value in result['slots'].items():
                        print(f"   - {key}: {value}")
                else:
                    print(f"[SLOTS] No slots extracted")
                
                # Update statistics
                stats["successful"] += 1
                stats["intents"][result['intent']] = stats["intents"].get(result['intent'], 0) + 1
                total_confidence += result['confidence']
                
                print(f"[OK] classify_query() successful!")
                
            except Exception as e:
                print(f"[ERROR] classify_query() failed: {e}")
                stats["failed"] += 1
            
            print("-" * 60)
        
        # Calculate average confidence
        if stats["successful"] > 0:
            stats["avg_confidence"] = total_confidence / stats["successful"]
        
        # Display final statistics
        print(f"\n[STATS] CLASSIFY_QUERY() TEST RESULTS:")
        print(f"   Total queries: {stats['total']}")
        print(f"   Successful: {stats['successful']}")
        print(f"   Failed: {stats['failed']}")
        print(f"   Success rate: {(stats['successful']/stats['total']*100):.1f}%")
        print(f"   Average confidence: {stats['avg_confidence']:.2f}")
        
        print(f"\n[INTENTS] Intent distribution:")
        for intent, count in stats["intents"].items():
            percentage = (count / stats["successful"] * 100) if stats["successful"] > 0 else 0
            print(f"   - {intent}: {count} ({percentage:.1f}%)")
        
        print("="*80)
        
        # Assert that most tests passed
        assert stats["successful"] > stats["failed"], f"Too many failures: {stats['failed']}/{stats['total']}"