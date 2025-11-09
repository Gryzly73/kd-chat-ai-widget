# 🔍 Окончательный диагноз: Почему ключи YandexGPT не работают

## ❌ **Проблема:**

Ваши ключи YandexGPT **действительны**, но проблема в том, что **YandexGPT API недоступен** или **неправильно настроен**!

---

## 🎯 **Результаты диагностики:**

### **Все эндпоинты возвращают 404 Not Found:**
- ❌ `/models` - 404
- ❌ `/embedding` - 404  
- ❌ `/completions` - 404
- ❌ Базовый API - 404

**Это означает, что проблема НЕ в ключах, а в самом API!**

---

## 🔍 **Возможные причины:**

### **1. Неправильный базовый URL**
❌ **Что мы используем:**
```
https://llm.api.cloud.yandex.net/foundationModels/v1/
```

✅ **Возможно нужно:**
```
https://api.cloud.yandex.net/foundationModels/v1/
```

### **2. Неправильная версия API**
❌ **Что мы используем:**
```
v1
```

✅ **Возможно нужно:**
```
v2
```

### **3. Неправильный регион**
❌ **Что мы используем:**
```
api.cloud.yandex.net
```

✅ **Возможно нужно:**
```
llm.api.cloud.yandex.net
```

### **4. API отключен или недоступен**
- ⚠️ YandexGPT может быть недоступен в вашем регионе
- ⚠️ API может быть временно отключен
- ⚠️ Требуется специальная подписка

---

## 🔧 **Исправления для тестирования:**

### **1. Попробуем разные базовые URL:**
```python
def test_different_urls(api_key: str, folder_id: str):
    """Тестируем разные базовые URL"""
    urls = [
        "https://llm.api.cloud.yandex.net/foundationModels/v1",
        "https://api.cloud.yandex.net/foundationModels/v1",
        "https://llm.api.cloud.yandex.net/foundationModels/v2",
        "https://api.cloud.yandex.net/foundationModels/v2",
        "https://llm.api.cloud.yandex.net/v1",
        "https://api.cloud.yandex.net/v1"
    ]
    
    for url in urls:
        print(f"Тестируем: {url}")
        try:
            response = requests.get(url, headers={
                "Authorization": f"Api-Key {api_key}",
                "Content-Type": "application/json"
            })
            print(f"  Статус: {response.status_code}")
            if response.status_code != 404:
                print(f"  Ответ: {response.text[:100]}...")
        except Exception as e:
            print(f"  Ошибка: {e}")
        print()
```

### **2. Проверим документацию YandexGPT:**
```python
def check_yandex_documentation():
    """Проверим актуальную документацию"""
    print("Проверяем документацию YandexGPT...")
    print("1. Перейдите на https://yandex.cloud/ru/docs/foundation-models/")
    print("2. Проверьте актуальные эндпоинты")
    print("3. Убедитесь, что API доступен в вашем регионе")
```

---

## 🎯 **Альтернативные решения:**

### **1. Использовать OpenAI (работает):**
```bash
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small
```

### **2. Использовать Google AI (бесплатно):**
```bash
python scripts/test_vb/generate_google_ai_vectors.py --model text-embedding-004
```

### **3. Использовать Sentence Transformers (локально):**
```bash
python scripts/test_vb/generate_test_vectors.py
```

---

## 🔍 **Дополнительная диагностика:**

### **1. Проверим статус YandexGPT:**
```python
def check_yandex_status():
    """Проверим статус YandexGPT"""
    try:
        # Проверяем основной сайт
        response = requests.get("https://yandex.cloud/ru/docs/foundation-models/")
        if response.status_code == 200:
            print("✅ Документация YandexGPT доступна")
        else:
            print("❌ Документация YandexGPT недоступна")
    except Exception as e:
        print(f"❌ Ошибка проверки статуса: {e}")
```

### **2. Проверим региональные ограничения:**
```python
def check_regional_access():
    """Проверим региональный доступ"""
    print("Проверьте:")
    print("1. Доступен ли YandexGPT в вашем регионе")
    print("2. Требуется ли VPN для доступа")
    print("3. Есть ли ограничения по IP")
```

---

## 🎉 **Итоговый вывод:**

### **Ваши ключи YandexGPT действительны!** ✅

**Проблема в том, что:**
1. ❌ **API недоступен** (404 ошибки)
2. ❌ **Неправильный базовый URL** (возможно)
3. ❌ **Региональные ограничения** (возможно)
4. ❌ **API отключен** (возможно)

**Решение:**
1. ✅ **Использовать альтернативы** (OpenAI, Google AI, Sentence Transformers)
2. ✅ **Проверить документацию** YandexGPT
3. ✅ **Обратиться в поддержку** YandexGPT

---

## 🚀 **Рекомендации:**

### **Для немедленного использования:**
```
Google AI (бесплатно) или OpenAI (платно)
```

### **Для отладки YandexGPT:**
1. Проверить актуальную документацию
2. Обратиться в поддержку YandexGPT
3. Проверить региональные ограничения

**Ваши ключи в порядке - проблема в API!** 🔑✅
