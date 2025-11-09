# -*- coding: utf-8 -*-
"""
Этот файл содержит unit тесты для проверки базовой функциональности системы. Он предназначен для демонстрации и проверки работы pytest и основных компонентов.
🎯 Основное предназначение:
Проверка работоспособности pytest - убедиться, что тестовая среда настроена правильно
Демонстрация AI сервиса - показать, как работает классификация запросов
Визуализация обработки данных - наглядное представление результатов
Базовые smoke тесты - быстрая проверка, что ничего не сломалось

✅ Хорошо для:
Smoke тестов - быстрая проверка работоспособности
Демонстраций - показать, как работает система
Отладки - проверить, что компоненты работают
Документации - примеры использования API
❌ НЕ подходит для:
Реального тестирования - слишком простые проверки
Интеграционных тестов - нет взаимодействия с внешними системами
Нагрузочного тестирования - нет проверки производительности
"""

import pytest
import json
import sys
import os
from unittest.mock import AsyncMock, Mock, patch

# Add the backend directory to Python path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Mock environment variables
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
   # 'yandex_gpt_api_key': 'test_key',
   # 'yandex_gpt_folder_id': 'test_folder',
   # 'ai_provider': 'test',
   # 'ai_model': 'test_model',
    'ai_api_key': 'test_key',
    'ollama_model': 'test_model',
    'ollama_base_url': 'http://localhost:11434'
})

from app.services.ai_service import AIService
from app.schemas.prompt import Prompt
from app.services.ai_providers import ProviderResponse


def test_simple():
    """Simple test to verify pytest is working"""
    print("\n" + "="*50)
    print("🧪 RUNNING SIMPLE TESTS")
    print("="*50)
    
    # Basic assertions
    assert 1 + 1 == 2
    print("✅ Basic math test passed")
    
    assert "привет" == "привет"
    print("✅ Unicode string test passed")
    
    print("\n🎉 All simple tests passed!")
    print("="*50)


@pytest.mark.asyncio
async def test_ai_service_classification_demo():
    """Demo test showing AI service classification in action"""
    print("\n" + "="*60)
    print("🤖 AI SERVICE CLASSIFICATION DEMO")
    print("="*60)
    
    # Create AI service
    ai_service = AIService()
    
    # Create test prompt
    prompt = Prompt(
        name="demo_prompt",
        description="Demo prompt for classification",
        content="Classify the user intent and extract slots from the message."
    )
    
    # Test messages
    test_messages = [
        {"role": "user", "content": "Найди красные кроссовки до 5000 рублей"},
        {"role": "assistant", "content": "Ищу красные кроссовки в вашем бюджете..."},
        {"role": "user", "content": "Покажи раздел обувь"}
    ]
    
    print(f"📝 Test messages:")
    for i, msg in enumerate(test_messages, 1):
        print(f"   {i}. {msg['role']}: {msg['content']}")
    
    # Mock provider response
    mock_response = ProviderResponse(
        content='{"intent": "search_products", "slots": {"keywords": "красные кроссовки", "color": "красный", "price_max": 5000}, "confidence": 0.9}',
        raw=Mock()
    )
    
    # Mock the provider
    mock_provider = AsyncMock()
    mock_provider.create_completion.return_value = mock_response
    
    print(f"\n🔧 Mock provider configured")
    print(f"📊 Expected response: {mock_response.content}")
    
    # Test classification
    with patch.object(ai_service, '_ensure_provider', return_value=None):
        ai_service.provider = mock_provider
        
        print(f"\n⚡ Running classification...")
        result = await ai_service.classify_query(test_messages, prompt)
        
        # Display results
        print(f"\n📋 CLASSIFICATION RESULTS:")
        print(f"   Intent: {result['intent']}")
        print(f"   Confidence: {result['confidence']}")
        print(f"   Slots: {json.dumps(result['slots'], ensure_ascii=False, indent=6)}")
        
        # Verify results
        assert result["intent"] == "search_products"
        assert result["confidence"] == 0.9
        assert result["slots"]["keywords"] == "красные кроссовки"
        assert result["slots"]["color"] == "красный"
        assert result["slots"]["price_max"] == 5000
        
        print(f"\n✅ All classification assertions passed!")
        print(f"🎯 Provider was called {mock_provider.create_completion.call_count} times (ensemble)")
    
    print("\n🎉 AI Service demo completed successfully!")
    print("="*60)


def test_data_processing_visualization():
    """Test showing data processing with visual output"""
    print("\n" + "="*50)
    print("📊 DATA PROCESSING VISUALIZATION")
    print("="*50)
    
    # Sample data processing
    sample_data = {
        "user_query": "Найди синие джинсы размер 32",
        "processed_intent": "search_products",
        "extracted_slots": {
            "keywords": "синие джинсы",
            "color": "синий",
            "category": "джинсы",
            "size": "32"
        },
        "confidence": 0.85,
        "processing_time": "0.15s"
    }
    
    print(f"📥 Input query: {sample_data['user_query']}")
    print(f"🎯 Detected intent: {sample_data['processed_intent']}")
    print(f"⚡ Processing time: {sample_data['processing_time']}")
    print(f"📈 Confidence: {sample_data['confidence']}")
    
    print(f"\n🔍 Extracted slots:")
    for key, value in sample_data['extracted_slots'].items():
        print(f"   • {key}: {value}")
    
    # Visual representation
    print(f"\n📊 Visual representation:")
    print(f"   Query: {'█' * len(sample_data['user_query'])}")
    print(f"   Intent: {'█' * int(sample_data['confidence'] * 20)} ({sample_data['confidence']})")
    print(f"   Slots: {'█' * len(sample_data['extracted_slots'])} ({len(sample_data['extracted_slots'])} items)")
    
    # Assertions
    assert sample_data['processed_intent'] == "search_products"
    assert sample_data['confidence'] > 0.8
    assert len(sample_data['extracted_slots']) == 4
    
    print(f"\n✅ Data processing visualization completed!")
    print("="*50)