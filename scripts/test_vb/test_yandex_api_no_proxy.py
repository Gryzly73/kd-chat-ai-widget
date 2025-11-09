#!/usr/bin/env python3
"""
Исправленный тест YandexGPT API без прокси
"""

import os
import requests
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()

def test_yandex_api_no_proxy():
    """Тестируем YandexGPT API без прокси"""
    
    # Очищаем переменные прокси
    for proxy_var in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
        if proxy_var in os.environ:
            del os.environ[proxy_var]
    
    api_key = os.getenv("YANDEX_GPT_API_KEY")
    folder_id = os.getenv("YANDEX_GPT_FOLDER_ID")
    
    print(f"API Key: {api_key[:10]}..." if api_key else "API Key: None")
    print(f"Folder ID: {folder_id}")
    
    if not api_key or not folder_id:
        print("API ключи не настроены")
        return
    
    # Создаем сессию без прокси
    session = requests.Session()
    session.proxies = {}
    
    # Тестируем подключение
    print("\n1. Тестируем подключение к YandexGPT...")
    try:
        response = session.get('https://llm.api.cloud.yandex.net', timeout=10)
        print(f"   Статус: {response.status_code}")
        if response.status_code == 200:
            print("   ✅ Подключение работает!")
        else:
            print(f"   ❌ Ошибка: {response.text}")
    except Exception as e:
        print(f"   ❌ Ошибка подключения: {e}")
        return
    
    # Тестируем API
    print("\n2. Тестируем API...")
    try:
        response = session.post(
            "https://llm.api.cloud.yandex.net/foundationModels/v1/completions",
            headers={
                "Authorization": f"Api-Key {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "yandexgpt",
                "messages": [
                    {
                        "role": "user",
                        "text": "Привет!"
                    }
                ],
                "folder_id": folder_id
            },
            timeout=10
        )
        
        print(f"   Статус: {response.status_code}")
        if response.status_code == 200:
            print("   ✅ API работает!")
            data = response.json()
            print(f"   Ответ: {data.get('result', {}).get('alternatives', [{}])[0].get('message', {}).get('text', 'Нет ответа')}")
        else:
            print(f"   ❌ Ошибка API: {response.text}")
            
    except Exception as e:
        print(f"   ❌ Ошибка API: {e}")

def test_network_connectivity():
    """Проверить сетевое подключение"""
    import socket
    
    print("\n3. Проверяем сетевое подключение...")
    try:
        # Проверяем DNS
        ip = socket.gethostbyname('llm.api.cloud.yandex.net')
        print(f"   ✅ DNS разрешение работает: {ip}")
        
        # Проверяем подключение
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex(('llm.api.cloud.yandex.net', 443))
        sock.close()
        
        if result == 0:
            print("   ✅ Подключение к порту 443 работает")
        else:
            print("   ❌ Подключение к порту 443 заблокировано")
            
    except Exception as e:
        print(f"   ❌ Ошибка сетевого подключения: {e}")

if __name__ == "__main__":
    print("ИСПРАВЛЕННЫЙ ТЕСТ YANDEXGPT API (БЕЗ ПРОКСИ)")
    print("=" * 60)
    
    test_yandex_api_no_proxy()
    test_network_connectivity()
    
    print("\n" + "=" * 60)
    print("РЕКОМЕНДАЦИИ:")
    print("1. Если подключение не работает - используйте VPN")
    print("2. Если API не работает - проверьте ключи")
    print("3. Альтернативы: Google AI (бесплатно) или OpenAI (платно)")
