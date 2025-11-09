"""
Unit tests for AIService.classify_query() method
Тестирование AI классификации - проверка работы метода classify_query()
Проверка обработки ошибок - тестирование различных edge cases
Ensemble voting - проверка голосования между несколькими провайдерами
Изоляция тестов - использование моков для независимого тестирования

✅ Что тестируется:
Успешная классификация
Обработка невалидного JSON
Пустые сообщения
Ensemble голосование
Исключения провайдеров
Извлечение JSON из текста
Нормализация ответов
❌ Что НЕ тестируется:
Реальные AI провайдеры (используются моки)
Интеграция с базой данных
Производительность
Нагрузочное тестирование

"""

import pytest
import json
import sys
import os
from unittest.mock import AsyncMock, Mock, patch
from typing import Dict, Any, List

# Add the backend directory to Python path
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Mock all the required environment variables before importing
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
    'mysql_port': '3306',
    #'yandex_gpt_api_key': 'test_key',
    #'yandex_gpt_folder_id': 'test_folder',
   # 'ai_provider': 'test',
   # 'ai_model': 'test_model',
    'ai_api_key': 'test_key',
    'ollama_model': 'test_model',
    'ollama_base_url': 'http://localhost:11434'
})

from app.services.ai_service import AIService
from app.schemas.prompt import Prompt
from app.services.ai_providers import ProviderResponse


class TestAIServiceClassifyQuery:
    """Test cases for AIService.classify_query() method"""

    @pytest.fixture
    def ai_service(self):
        """Create AIService instance for testing"""
        service = AIService()
        return service

    @pytest.fixture
    def mock_prompt(self):
        """Create mock prompt for testing"""
        return Prompt(
            name="test_prompt",
            description="Test prompt for classification",
            content="Classify the user intent and extract slots from the message."
        )

    @pytest.fixture
    def sample_messages(self):
        """Sample messages for testing"""
        return [
           # {"role": "user", "content": "Найди красные кроссовки до 5000 рублей"},
            {"role": "user", "content": "Найди белую постель"},            
            {"role": "assistant", "content": "Ищу красные кроссовки в вашем бюджете..."},
            {"role": "user", "content": "Покажи раздел обувь"}
        ]

    @pytest.fixture
    def mock_provider_response(self):
        """Mock provider response for testing"""
        return ProviderResponse(
            content='{"intent": "search_products", "slots": {"keywords": "красные кроссовки", "color": "красный", "price_max": 5000}, "confidence": 0.9}',
            raw=Mock()
        )

    @pytest.mark.asyncio
    async def test_classify_query_success(self, ai_service, mock_prompt, sample_messages, mock_provider_response):
        """Test successful classification with valid JSON response"""
        
        # Mock the provider
        mock_provider = AsyncMock()
        mock_provider.create_completion.return_value = mock_provider_response
        
        with patch.object(ai_service, '_ensure_provider', return_value=None):
            ai_service.provider = mock_provider
            
            result = await ai_service.classify_query(sample_messages, mock_prompt)
            
            # Verify the result structure
            assert isinstance(result, dict)
            assert "intent" in result
            assert "slots" in result
            assert "confidence" in result
            assert "raw" in result
            
            # Verify specific values
            assert result["intent"] == "search_products"
            assert result["confidence"] == 0.9
            assert result["slots"]["keywords"] == "красные кроссовки"
            assert result["slots"]["color"] == "красный"
            assert result["slots"]["price_max"] == 5000
            
            # Verify provider was called 3 times (ensemble)
            assert mock_provider.create_completion.call_count == 3

    @pytest.mark.asyncio
    async def test_classify_query_with_invalid_json(self, ai_service, mock_prompt, sample_messages):
        """Test classification with invalid JSON response"""
        
        # Mock provider returning invalid JSON
        invalid_response = ProviderResponse(
            content='{"intent": "search_products", "slots": {"keywords": "test"}, "confidence": 0.8',  # Missing closing brace
            raw=Mock()
        )
        
        mock_provider = AsyncMock()
        mock_provider.create_completion.return_value = invalid_response
        
        with patch.object(ai_service, '_ensure_provider', return_value=None):
            ai_service.provider = mock_provider
            
            result = await ai_service.classify_query(sample_messages, mock_prompt)
            
            # Should fallback to default values
            assert result["intent"] == "unknown"
            assert result["confidence"] == 0.0
            assert result["slots"] is None

    @pytest.mark.asyncio
    async def test_classify_query_with_empty_messages(self, ai_service, mock_prompt):
        """Test classification with empty messages list"""
        
        mock_provider_response = ProviderResponse(
            content='{"intent": "text", "slots": null, "confidence": 0.7}',
            raw=Mock()
        )
        
        mock_provider = AsyncMock()
        mock_provider.create_completion.return_value = mock_provider_response
        
        with patch.object(ai_service, '_ensure_provider', return_value=None):
            ai_service.provider = mock_provider
            
            result = await ai_service.classify_query([], mock_prompt)
            
            # Should still work with empty messages
            assert result["intent"] == "text"
            assert result["confidence"] == 0.7

    @pytest.mark.asyncio
    async def test_classify_query_ensemble_majority_voting(self, ai_service, mock_prompt, sample_messages):
        """Test ensemble classification with majority voting"""
        
        # Mock different responses for ensemble voting
        responses = [
            ProviderResponse(content='{"intent": "search_products", "confidence": 0.9}', raw=Mock()),
            ProviderResponse(content='{"intent": "search_products", "confidence": 0.8}', raw=Mock()),
            ProviderResponse(content='{"intent": "navigate", "confidence": 0.7}', raw=Mock()),
        ]
        
        mock_provider = AsyncMock()
        mock_provider.create_completion.side_effect = responses
        
        with patch.object(ai_service, '_ensure_provider', return_value=None):
            ai_service.provider = mock_provider
            
            result = await ai_service.classify_query(sample_messages, mock_prompt)
            
            # Should pick majority intent (search_products) with highest confidence
            assert result["intent"] == "search_products"
            assert result["confidence"] == 0.9  # Highest confidence among search_products votes

    @pytest.mark.asyncio
    async def test_classify_query_provider_exception(self, ai_service, mock_prompt, sample_messages):
        """Test classification when provider raises exception"""
        
        mock_provider = AsyncMock()
        mock_provider.create_completion.side_effect = Exception("Provider error")
        
        with patch.object(ai_service, '_ensure_provider', return_value=None):
            ai_service.provider = mock_provider
            
            # Should raise the exception
            with pytest.raises(Exception, match="Provider error"):
                await ai_service.classify_query(sample_messages, mock_prompt)

    @pytest.mark.asyncio
    async def test_classify_query_with_json_extraction(self, ai_service, mock_prompt, sample_messages):
        """Test classification with JSON extraction from text"""
        
        # Mock response with JSON embedded in text
        response_with_text = ProviderResponse(
            content='Here is the classification: {"intent": "search_products", "confidence": 0.85} and some extra text',
            raw=Mock()
        )
        
        mock_provider = AsyncMock()
        mock_provider.create_completion.return_value = response_with_text
        
        with patch.object(ai_service, '_ensure_provider', return_value=None):
            ai_service.provider = mock_provider
            
            result = await ai_service.classify_query(sample_messages, mock_prompt)
            
            # Should extract JSON from text
            assert result["intent"] == "search_products"
            assert result["confidence"] == 0.85

    @pytest.mark.asyncio
    async def test_classify_query_normalizes_response(self, ai_service, mock_prompt, sample_messages):
        """Test that response is properly normalized with default values"""
        
        # Mock response missing some fields
        incomplete_response = ProviderResponse(
            content='{"intent": "search_products"}',  # Missing confidence, slots, raw
            raw=Mock()
        )
        
        mock_provider = AsyncMock()
        mock_provider.create_completion.return_value = incomplete_response
        
        with patch.object(ai_service, '_ensure_provider', return_value=None):
            ai_service.provider = mock_provider
            
            result = await ai_service.classify_query(sample_messages, mock_prompt)
            
            # Should have all required fields with defaults
            assert result["intent"] == "search_products"
            assert result["slots"] is None  # Default value
            assert result["confidence"] == 0.0  # Default value
            assert "raw" in result  # Should be added