#!/usr/bin/env python3
"""
Исправленный тест YandexGPT API
Проверяет правильные эндпоинты и форматы запросов
"""

import os
import sys
import json
import requests
from typing import Optional, List

def check_available_models(api_key: str):
    """Проверить доступные модели YandexGPT"""
    try:
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/models"
        
        headers = {
            "Authorization": f"Api-Key {api_key}",
            "Content-Type": "application/json"
        }
        
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            models = response.json()
            print("✅ Доступные модели:")
            for model in models.get('models', []):
                print(f"  - {model.get('name', 'unknown')}")
            return True
        else:
            print(f"❌ Ошибка получения моделей: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def check_api_documentation(api_key: str):
    """Проверить API документацию"""
    try:
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1"
        
        headers = {
            "Authorization": f"Api-Key {api_key}",
            "Content-Type": "application/json"
        }
        
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            print("✅ API доступен")
            print(f"Ответ: {response.text}")
            return True
        else:
            print(f"❌ Ошибка API: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def test_embeddings_api(api_key: str, folder_id: str):
    """Тестирование API эмбеддингов YandexGPT"""
    try:
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/embedding"
        
        headers = {
            "Authorization": f"Api-Key {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "yandexgpt",
            "text": "тест для векторизации",
            "folder_id": folder_id
        }
        
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code == 200:
            print("✅ YandexGPT Embeddings API работает!")
            data = response.json()
            print(f"Размер эмбеддинга: {len(data.get('embedding', []))}")
            return True
        else:
            print(f"❌ Ошибка эмбеддингов: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def test_completions_api(api_key: str, folder_id: str):
    """Тестирование API completions YandexGPT"""
    try:
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completions"
        
        headers = {
            "Authorization": f"Api-Key {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "yandexgpt",
            "messages": [
                {
                    "role": "user",
                    "text": "Привет, как дела?"
                }
            ],
            "folder_id": folder_id
        }
        
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code == 200:
            print("✅ YandexGPT Completions API работает!")
            data = response.json()
            print(f"Ответ: {data.get('result', {}).get('alternatives', [{}])[0].get('message', {}).get('text', 'Нет ответа')}")
            return True
        else:
            print(f"❌ Ошибка completions: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def test_alternative_embedding_approach(api_key: str, folder_id: str):
    """Альтернативный подход к эмбеддингам через completions"""
    try:
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completions"
        
        headers = {
            "Authorization": f"Api-Key {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "yandexgpt",
            "messages": [
                {
                    "role": "user",
                    "text": "Создай векторное представление для текста: 'тест для векторизации'"
                }
            ],
            "folder_id": folder_id
        }
        
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code == 200:
            print("✅ Альтернативный подход работает!")
            data = response.json()
            print(f"Ответ: {data.get('result', {}).get('alternatives', [{}])[0].get('message', {}).get('text', 'Нет ответа')}")
            return True
        else:
            print(f"❌ Ошибка альтернативного подхода: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def main():
    """Основная функция"""
    # Загружаем переменные окружения
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv("YANDEX_GPT_API_KEY", "AQVN150z22Bg0fx6kUn2McN0oy_acwLJADrf-cU8")
    folder_id = os.getenv("YANDEX_GPT_FOLDER_ID", "b1gui2b34cvp532mhbas")
    
    print("ИСПРАВЛЕННЫЙ ТЕСТ YANDEXGPT API")
    print("=" * 50)
    print(f"API Key: {api_key[:10]}...")
    print(f"Folder ID: {folder_id}")
    print()
    
    # 1. Проверяем доступные модели
    print("1. Проверяем доступные модели...")
    check_available_models(api_key)
    print()
    
    # 2. Проверяем API документацию
    print("2. Проверяем API документацию...")
    check_api_documentation(api_key)
    print()
    
    # 3. Тестируем эмбеддинги
    print("3. Тестируем эмбеддинги...")
    embeddings_works = test_embeddings_api(api_key, folder_id)
    print()
    
    # 4. Тестируем completions
    print("4. Тестируем completions...")
    completions_works = test_completions_api(api_key, folder_id)
    print()
    
    # 5. Тестируем альтернативный подход
    print("5. Тестируем альтернативный подход к эмбеддингам...")
    alternative_works = test_alternative_embedding_approach(api_key, folder_id)
    print()
    
    # Итоги
    print("ИТОГИ ТЕСТИРОВАНИЯ:")
    print("=" * 30)
    print(f"Эмбеддинги API: {'✅ Работает' if embeddings_works else '❌ Не работает'}")
    print(f"Completions API: {'✅ Работает' if completions_works else '❌ Не работает'}")
    print(f"Альтернативный подход: {'✅ Работает' if alternative_works else '❌ Не работает'}")
    
    if not embeddings_works and completions_works:
        print("\n💡 РЕКОМЕНДАЦИЯ:")
        print("YandexGPT не поддерживает прямые эмбеддинги, но completions работает!")
        print("Можно использовать completions для генерации текстовых описаний,")
        print("а затем векторизировать их через OpenAI или Google AI.")
    
    if not any([embeddings_works, completions_works]):
        print("\n❌ ПРОБЛЕМА:")
        print("YandexGPT API не работает. Проверьте:")
        print("1. Правильность API ключа")
        print("2. Правильность Folder ID")
        print("3. Активность аккаунта")
        print("4. Лимиты использования")

if __name__ == "__main__":
    main()
