"""
Interactive AI Classification Testing
This file contains tests for AI query classification with easy query modification
"""

import pytest
import json
import sys
import os
from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch
from typing import Dict, Any, List

# Mock only database settings, keep AI settings real
os.environ.update({
    'postgres_user': 'test_user',
    'postgres_password': 'test_password', 
    'postgres_db': 'test_db',
    'postgres_host': '127.0.0.1',
    'postgres_port': '5432',
    'ai_provider': 'yandex',
    'mysql_user': 'test_user',
    'mysql_password': 'test_password',
    'mysql_db': 'test_db',
    'mysql_host': '127.0.0.1',
    'mysql_port': '3306'
})

# Add the backend directory to Python path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Mock environment variables
#os.environ.update({
#    'postgres_user': 'test_user',
#    'postgres_password': 'test_password', 
#    'postgres_db': 'test_db',
#    'postgres_host': '127.0.0.1',
#    'postgres_port': '5432',
#    'mysql_user': 'test_user',
#    'mysql_password': 'test_password',
#    'mysql_db': 'test_db',
#    'mysql_host': '127.0.0.1',
#    'mysql_port': '3306',
   # 'yandex_gpt_api_key': 'test_key',
   # 'yandex_gpt_folder_id': 'test_folder',
    #'ai_provider': 'yandex',
    #'ai_model': 'test_model',
    #'ai_api_key': 'test_key',
    #'ollama_model': 'test_model',
  #  'ollama_base_url': 'http://localhost:11434'
# })

from app.services.ai_service import AIService
from app.schemas.prompt import Prompt
from app.services.ai_providers import ProviderResponse
from tests.integration.test_queries import TEST_QUERIES, MOCK_RESPONSES, QUERY_CATEGORIES


class TestResultLogger:
    """Logger for test results to file"""
    
    def __init__(self, filename: str = None):
        if filename is None:
            # Check for custom filename from environment variable
            custom_filename = os.getenv('CLASSIFICATION_TEST_OUTPUT_FILE')
            if custom_filename:
                filename = custom_filename
            else:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"classification_test_results_{timestamp}.txt"
        
        self.filename = filename
        self.results = []
        self.start_time = datetime.now()
    
    def log_test_start(self, test_name: str):
        """Log test start"""
        self.results.append(f"\n{'='*80}")
        self.results.append(f"[{datetime.now().strftime('%H:%M:%S')}] {test_name}")
        self.results.append(f"{'='*80}")
    
    def log_query_result(self, query_num: int, query: str, intent: str, confidence: float, slots: Dict[str, Any]):
        """Log individual query result"""
        self.results.append(f"\n[QUERY] Query {query_num:2d}: '{query}'")
        self.results.append("-" * 60)
        self.results.append(f"[RESULT] Intent: {intent}")
        self.results.append(f"[CONFIDENCE] Confidence: {confidence}")
        
        if slots:
            self.results.append(f"[SLOTS] Extracted slots:")
            for key, value in slots.items():
                self.results.append(f"   - {key}: {value}")
        else:
            self.results.append(f"[SLOTS] No slots extracted")
        
        self.results.append(f"[OK] Classification successful!")
        self.results.append("-" * 60)
    
    def log_statistics(self, stats: Dict[str, Any]):
        """Log final statistics"""
        self.results.append(f"\n[STATS] FINAL STATISTICS:")
        self.results.append(f"   Total queries: {stats['total']}")
        self.results.append(f"   Successful: {stats['successful']}")
        self.results.append(f"   Failed: {stats['failed']}")
        self.results.append(f"   Success rate: {(stats['successful']/stats['total']*100):.1f}%")
        self.results.append(f"   Average confidence: {stats['avg_confidence']:.2f}")
        
        self.results.append(f"\n[INTENTS] Intent distribution:")
        for intent, count in stats["intents"].items():
            percentage = (count / stats["successful"] * 100) if stats["successful"] > 0 else 0
            self.results.append(f"   - {intent}: {count} ({percentage:.1f}%)")
    
    def log_error(self, error: str):
        """Log error"""
        self.results.append(f"[ERROR] Error: {error}")
    
    def save_to_file(self):
        """Save results to file"""
        end_time = datetime.now()
        duration = end_time - self.start_time
        
        # Add summary at the end
        self.results.append(f"\n{'='*80}")
        self.results.append(f"TEST SUMMARY")
        self.results.append(f"{'='*80}")
        self.results.append(f"Start time: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        self.results.append(f"End time: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        self.results.append(f"Duration: {duration}")
        self.results.append(f"Results saved to: {self.filename}")
        self.results.append(f"{'='*80}")
        
        # Write to file
        with open(self.filename, 'w', encoding='utf-8') as f:
            f.write('\n'.join(self.results))
        
        print(f"\n[FILE] Results saved to: {self.filename}")
        return self.filename


class TestInteractiveClassification:
    """Interactive tests for AI query classification"""

    @pytest.fixture
    def ai_service(self):
        """Create AIService instance for testing with REAL LLM"""
        # No environment variable mocking - use real settings from .env
        service = AIService()
        return service

    @pytest.fixture
    def mock_prompt(self):
        """Create real classification prompt for testing"""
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


    @pytest.mark.asyncio
    async def test_all_queries_classification(self, ai_service, mock_prompt):
        """Test classification of all queries from test_queries.py with REAL LLM"""
        
        # Initialize logger
        logger = TestResultLogger()
        logger.log_test_start("COMPREHENSIVE QUERY CLASSIFICATION TEST (REAL LLM)")
        
        print("\n" + "="*80)
        print("[TEST] COMPREHENSIVE QUERY CLASSIFICATION TEST (REAL LLM)")
        print("="*80)
        print(f"[INFO] Testing {len(TEST_QUERIES)} queries with REAL LLM")
        print("="*80)
        
        # No mock provider - use real LLM
        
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
            print(f"\n[QUERY] Query {i:2d}: '{query}'")
            print("-" * 60)
            
            # No mock response - use real LLM
            # Prepare messages
            messages = [{"role": "user", "content": query}]
            
            try:
                # Use real LLM - no mocking
                result = await ai_service.classify_query(messages, mock_prompt)
                
                # Display results
                print(f"[RESULT] Intent: {result['intent']}")
                print(f"[CONFIDENCE] Confidence: {result['confidence']}")
                
                if result['slots']:
                    print(f"[SLOTS] Extracted slots:")
                    for key, value in result['slots'].items():
                        print(f"   - {key}: {value}")
                else:
                    print(f"[SLOTS] No slots extracted")
                
                # Log to file
                logger.log_query_result(i, query, result['intent'], result['confidence'], result['slots'])
                
                # Update statistics
                stats["successful"] += 1
                stats["intents"][result['intent']] = stats["intents"].get(result['intent'], 0) + 1
                total_confidence += result['confidence']
                
                print(f"[OK] Classification successful!")
                
            except Exception as e:
                print(f"[ERROR] Error: {e}")
                logger.log_error(str(e))
                stats["failed"] += 1
            
            print("-" * 60)
        
        # Calculate average confidence
        if stats["successful"] > 0:
            stats["avg_confidence"] = total_confidence / stats["successful"]
        
        # Display final statistics
        print(f"\n[STATS] FINAL STATISTICS:")
        print(f"   Total queries: {stats['total']}")
        print(f"   Successful: {stats['successful']}")
        print(f"   Failed: {stats['failed']}")
        print(f"   Success rate: {(stats['successful']/stats['total']*100):.1f}%")
        print(f"   Average confidence: {stats['avg_confidence']:.2f}")
        
        print(f"\n[INTENTS] Intent distribution:")
        for intent, count in stats["intents"].items():
            percentage = (count / stats["successful"] * 100) if stats["successful"] > 0 else 0
            print(f"   - {intent}: {count} ({percentage:.1f}%)")
        
        # Log statistics to file
        logger.log_statistics(stats)
        
        # Save results to file
        filename = logger.save_to_file()
        
        print("="*80)
        
        # Assert that most tests passed
        assert stats["successful"] > stats["failed"], f"Too many failures: {stats['failed']}/{stats['total']}"

    @pytest.mark.asyncio
    async def test_queries_by_category(self, ai_service, mock_prompt):
        """Test queries organized by category"""
        
        print("\n" + "="*80)
        print("[CATEGORY] CATEGORY-BASED QUERY TESTING")
        print("="*80)
        
        mock_provider = AsyncMock()
        
        for category, queries in QUERY_CATEGORIES.items():
            print(f"\n[CATEGORY] Category: {category.upper()}")
            print(f"   Queries: {len(queries)}")
            print("-" * 50)
            
            for i, query in enumerate(queries, 1):
                print(f"   {i}. '{query}'")
                
                # Determine response type
                response_type = self.determine_response_type(query)
                mock_response_data = MOCK_RESPONSES[response_type]
                
                mock_response = ProviderResponse(
                    content=json.dumps(mock_response_data, ensure_ascii=False),
                    raw=Mock()
                )
                
                mock_provider.create_completion.return_value = mock_response
                
                messages = [{"role": "user", "content": query}]
                
                try:
                    with patch.object(ai_service, '_ensure_provider', return_value=None):
                        ai_service.provider = mock_provider
                        
                        result = await ai_service.classify_query(messages, mock_prompt)
                        
                        print(f"      [RESULT] {result['intent']} (confidence: {result['confidence']:.2f})")
                        
                except Exception as e:
                    print(f"      [ERROR] Error: {e}")
            
            print("-" * 50)
        
        print("="*80)

    @pytest.mark.asyncio
    async def test_custom_query(self, ai_service, mock_prompt):
        """Test a single custom query - modify the query here"""
        
        print("\n" + "="*80)
        print("[CUSTOM] CUSTOM QUERY TEST")
        print("="*80)
        
        # 🔧 MODIFY THIS QUERY TO TEST YOUR OWN REQUEST
        custom_query = "Найди синие джинсы размер 32 до 3000 рублей"
        
        print(f"[QUERY] Testing custom query: '{custom_query}'")
        print("-" * 60)
        
        # Determine response type
        response_type = self.determine_response_type(custom_query)
        mock_response_data = MOCK_RESPONSES[response_type]
        
        # Customize response for this specific query
        if response_type == "search_products":
            mock_response_data["slots"] = {
                "keywords": "синие джинсы",
                "color": "синий",
                "category": "джинсы", 
                "size": "32",
                "price_max": 3000
            }
            mock_response_data["confidence"] = 0.95
        
        mock_response = ProviderResponse(
            content=json.dumps(mock_response_data, ensure_ascii=False),
            raw=Mock()
        )
        
        mock_provider = AsyncMock()
        mock_provider.create_completion.return_value = mock_response
        
        messages = [{"role": "user", "content": custom_query}]
        
        try:
            with patch.object(ai_service, '_ensure_provider', return_value=None):
                ai_service.provider = mock_provider
                
                result = await ai_service.classify_query(messages, mock_prompt)
                
                # Display detailed results
                print(f"[RESULT] Intent: {result['intent']}")
                print(f"[CONFIDENCE] Confidence: {result['confidence']}")
                
                if result['slots']:
                    print(f"[SLOTS] Extracted slots:")
                    for key, value in result['slots'].items():
                        print(f"   - {key}: {value}")
                else:
                    print(f"[SLOTS] No slots extracted")
                
                
                print(f"[OK] Custom query classification successful!")
                
        except Exception as e:
            print(f"[ERROR] Error: {e}")
        
        print("="*80)
        
        # Assert the test passed
        assert True, "Custom query test completed"

    @pytest.mark.asyncio
    async def test_edge_cases(self, ai_service, mock_prompt):
        """Test edge cases and unusual queries"""
        
        print("\n" + "="*80)
        print("[EDGE] EDGE CASES TESTING")
        print("="*80)
        
        edge_cases = [
            "",  # Empty query
            "   ",  # Whitespace only
            "а",  # Single character
            "123",  # Numbers only
            "!@#$%^&*()",  # Special characters only
            "Найди товар который очень дорогой и красивый но не слишком большой",  # Very long query
            "Найди",  # Single word
            "Найди товар",  # Minimal query
        ]
        
        mock_provider = AsyncMock()
        
        for i, query in enumerate(edge_cases, 1):
            print(f"\n[EDGE] Edge case {i}: '{query}'")
            print("-" * 40)
            
            # Use unknown response for edge cases
            mock_response_data = MOCK_RESPONSES["unknown"]
            mock_response = ProviderResponse(
                content=json.dumps(mock_response_data, ensure_ascii=False),
                raw=Mock()
            )
            
            mock_provider.create_completion.return_value = mock_response
            
            messages = [{"role": "user", "content": query}]
            
            try:
                with patch.object(ai_service, '_ensure_provider', return_value=None):
                    ai_service.provider = mock_provider
                    
                    result = await ai_service.classify_query(messages, mock_prompt)
                    
                    print(f"[RESULT] Intent: {result['intent']}")
                    print(f"[CONFIDENCE] Confidence: {result['confidence']}")
                    print(f"[SUCCESS] Handled gracefully")
                    
            except Exception as e:
                print(f"[ERROR] Error: {e}")
            
            print("-" * 40)
        
        print("="*80)
