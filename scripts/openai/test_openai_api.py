#!/usr/bin/env python3
"""
Тестовый скрипт для проверки подключения к OpenAI API
"""

import os
import requests
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

def test_openai_connection():
    """Тестировать подключение к OpenAI API"""
    print("🔍 Тестируем подключение к OpenAI API...")
    
    # Проверяем наличие API ключа
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ OPENAI_API_KEY не найден в переменных окружения")
        print("💡 Добавьте OPENAI_API_KEY в файл .env")
        return False
    
    print(f"✅ API ключ найден: {api_key[:10]}...")
    
    # Тестируем API
    try:
        response = requests.post(
            "https://api.openai.com/v1/embeddings",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "text-embedding-ada-002",
                "input": "Тестовый текст для проверки API"
            },
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            embedding = data["data"][0]["embedding"]
            
            print("✅ Подключение к OpenAI API успешно!")
            print(f"📊 Размер эмбединга: {len(embedding)} измерений")
            print(f"📈 Первые 5 значений: {embedding[:5]}")
            print(f"💰 Использовано токенов: {data.get('usage', {}).get('total_tokens', 'N/A')}")
            
            return True
        else:
            print(f"❌ Ошибка API: {response.status_code}")
            print(f"📝 Ответ: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        return False

def test_models():
    """Тестировать доступные модели"""
    print("\n🔍 Проверяем доступные модели...")
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ OPENAI_API_KEY не найден")
        return
    
    try:
        response = requests.get(
            "https://api.openai.com/v1/models",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            models = data.get("data", [])
            
            embedding_models = [model for model in models if "embedding" in model.get("id", "").lower()]
            
            print(f"✅ Найдено {len(embedding_models)} моделей эмбедингов:")
            for model in embedding_models:
                print(f"   📦 {model['id']}")
                
        else:
            print(f"❌ Ошибка получения моделей: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    print("="*60)
    print("ТЕСТ ПОДКЛЮЧЕНИЯ К OPENAI API")
    print("="*60)
    
    success = test_openai_connection()
    
    if success:
        test_models()
    
    print("\n" + "="*60)
    if success:
        print("✅ Все тесты пройдены успешно!")
        print("🚀 Можно использовать OpenAI для генерации эмбедингов")
    else:
        print("❌ Тесты не пройдены")
        print("🔧 Проверьте настройки API ключа")
    print("="*60)
