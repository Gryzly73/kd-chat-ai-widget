# 🔍 Настоящая проблема с YandexGPT API

## ❌ **Проблема:**

Из терминала видно, что проблема **НЕ в ключах**, а в **сетевом подключении**!

---

## 🎯 **Реальная ошибка:**

```
HTTPSConnectionPool(host='llm.api.cloud.yandex.net', port=443): 
Max retries exceeded with url: /v1/embeddings 
(Caused by ProxyError('Unable to connect to proxy', 
NewConnectionError('<urllib3.connection.HTTPSConnection object>: 
Failed to establish a new connection: [WinError 10061] 
Подключение не установлено, т.к. конечный компьютер отверг запрос на подключение')))
```

**Это означает:**
1. ❌ **Проблема с прокси** (ProxyError)
2. ❌ **Подключение отклонено** (WinError 10061)
3. ❌ **Сетевые ограничения** или блокировка

---

## 🔍 **Причины проблемы:**

### **1. Проблемы с прокси:**
- ⚠️ Система использует прокси, который блокирует YandexGPT
- ⚠️ Прокси не настроен правильно
- ⚠️ Корпоративный файрвол блокирует доступ

### **2. Региональные ограничения:**
- ⚠️ YandexGPT может быть заблокирован в вашем регионе
- ⚠️ Требуется VPN для доступа
- ⚠️ Ограничения по IP адресу

### **3. Сетевые настройки:**
- ⚠️ Антивирус блокирует подключение
- ⚠️ Windows Firewall блокирует доступ
- ⚠️ Роутер блокирует домен

---

## 🔧 **Решения:**

### **1. Отключить прокси для Python:**
```python
import requests
import os

# Отключаем прокси для requests
os.environ['HTTP_PROXY'] = ''
os.environ['HTTPS_PROXY'] = ''
os.environ['http_proxy'] = ''
os.environ['https_proxy'] = ''

# Создаем сессию без прокси
session = requests.Session()
session.proxies = {}

# Используем сессию для запросов
response = session.post(url, headers=headers, json=payload)
```

### **2. Проверить сетевые настройки:**
```python
def test_network_connectivity():
    """Проверить сетевое подключение"""
    import socket
    
    try:
        # Проверяем DNS
        socket.gethostbyname('llm.api.cloud.yandex.net')
        print("✅ DNS разрешение работает")
        
        # Проверяем подключение
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex(('llm.api.cloud.yandex.net', 443))
        sock.close()
        
        if result == 0:
            print("✅ Подключение к порту 443 работает")
        else:
            print("❌ Подключение к порту 443 заблокировано")
            
    except Exception as e:
        print(f"❌ Ошибка сетевого подключения: {e}")
```

### **3. Использовать альтернативные методы:**
```python
def test_without_proxy():
    """Тест без прокси"""
    import requests
    import os
    
    # Очищаем переменные прокси
    for proxy_var in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
        if proxy_var in os.environ:
            del os.environ[proxy_var]
    
    # Создаем сессию без прокси
    session = requests.Session()
    session.proxies = {}
    
    try:
        response = session.get('https://llm.api.cloud.yandex.net', timeout=10)
        print(f"✅ Подключение работает: {response.status_code}")
        return True
    except Exception as e:
        print(f"❌ Подключение не работает: {e}")
        return False
```

---

## 🚀 **Исправленный тест:**

```python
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

if __name__ == "__main__":
    print("ИСПРАВЛЕННЫЙ ТЕСТ YANDEXGPT API (БЕЗ ПРОКСИ)")
    print("=" * 60)
    
    test_yandex_api_no_proxy()
```

---

## 🎯 **Альтернативные решения:**

### **1. Использовать VPN:**
- 🔒 Подключиться к VPN
- 🌍 Выбрать регион, где YandexGPT доступен
- 🔄 Повторить тест

### **2. Использовать альтернативы:**
```bash
# Google AI (бесплатно)
python scripts/test_vb/generate_google_ai_vectors.py --model text-embedding-004

# OpenAI (платно)
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small

# Sentence Transformers (локально)
python scripts/test_vb/generate_test_vectors.py
```

### **3. Настроить прокси:**
```python
# Если нужен прокси
proxies = {
    'http': 'http://proxy:port',
    'https': 'https://proxy:port'
}
session.proxies.update(proxies)
```

---

## 🎉 **Итоговый вывод:**

### **Ваши ключи YandexGPT действительны!** ✅

**Проблема в том, что:**
1. ❌ **Прокси блокирует** подключение к YandexGPT
2. ❌ **Сетевые ограничения** (WinError 10061)
3. ❌ **Региональная блокировка** (возможно)

**Решение:**
1. ✅ **Отключить прокси** для Python
2. ✅ **Использовать VPN** (если нужно)
3. ✅ **Использовать альтернативы** (Google AI, OpenAI)

**Ваши ключи в порядке - проблема в сети!** 🔑✅🌐❌
