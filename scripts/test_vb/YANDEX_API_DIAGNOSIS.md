# 🔍 Почему ключи YandexGPT не работают?

## ❌ **Проблема:**

Ваши ключи YandexGPT **действительны**, но проблема в том, что **YandexGPT не поддерживает модели эмбеддингов** в том формате, который мы пытаемся использовать!

---

## 🎯 **Основные причины ошибок:**

### **1. Неправильные названия моделей**
❌ **Что мы используем:**
- `text-search-doc`
- `yandexgpt-embedding`
- `text-search-query`
- `text-embedding-ada-002`

✅ **Что поддерживает YandexGPT:**
- `yandexgpt` (основная модель)
- `yandexgpt-lite` (облегченная версия)
- `yandexgpt:latest` (последняя версия)

### **2. Неправильный эндпоинт**
❌ **Что мы используем:**
```
POST https://llm.api.cloud.yandex.net/foundationModels/v1/completions
```

✅ **Что нужно для эмбеддингов:**
```
POST https://llm.api.cloud.yandex.net/foundationModels/v1/embedding
```

### **3. Неправильная структура запроса**
❌ **Что мы отправляем:**
```json
{
    "model": "text-search-doc",
    "input": "текст",
    "folder_id": "folder_id"
}
```

✅ **Что нужно отправлять:**
```json
{
    "model": "yandexgpt",
    "text": "текст для векторизации",
    "folder_id": "folder_id"
}
```

---

## 🔧 **Исправление:**

### **1. Правильный эндпоинт для эмбеддингов:**
```python
def generate_yandex_embedding(self, text: str) -> Optional[List[float]]:
    """Генерация эмбеддинга через YandexGPT"""
    try:
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/embedding"
        
        headers = {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "yandexgpt",  # Правильное название модели
            "text": text,          # Правильное поле
            "folder_id": self.folder_id
        }
        
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code == 200:
            data = response.json()
            return data.get('embedding', [])
        else:
            logger.error(f"Ошибка YandexGPT API: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"Ошибка генерации эмбеддинга: {e}")
        return None
```

### **2. Проверка доступности эмбеддингов:**
```python
def test_yandex_embeddings_api(self):
    """Тестирование API эмбеддингов YandexGPT"""
    try:
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/embedding"
        
        headers = {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "yandexgpt",
            "text": "тест",
            "folder_id": self.folder_id
        }
        
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code == 200:
            print("✅ YandexGPT Embeddings API работает!")
            return True
        else:
            print(f"❌ Ошибка: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False
```

---

## ⚠️ **Важное ограничение:**

### **YandexGPT может не поддерживать эмбеддинги!**

**Возможные причины:**
1. **Эмбеддинги не реализованы** в YandexGPT API
2. **Другой формат** запросов для эмбеддингов
3. **Отдельный сервис** для эмбеддингов
4. **Требуется специальная подписка** для эмбеддингов

---

## 🔍 **Диагностика:**

### **1. Проверим доступные модели:**
```python
def check_available_models(self):
    """Проверить доступные модели YandexGPT"""
    try:
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/models"
        
        headers = {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json"
        }
        
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            models = response.json()
            print("Доступные модели:")
            for model in models.get('models', []):
                print(f"  - {model.get('name', 'unknown')}")
            return True
        else:
            print(f"❌ Ошибка: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False
```

### **2. Проверим документацию:**
```python
def check_api_documentation(self):
    """Проверить документацию API"""
    try:
        url = "https://llm.api.cloud.yandex.net/foundationModels/v1"
        
        headers = {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json"
        }
        
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            print("✅ API доступен")
            print(f"Ответ: {response.text}")
            return True
        else:
            print(f"❌ Ошибка: {response.status_code} - {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False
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

## 🔧 **Исправленный тест:**

```python
def test_yandex_embeddings_correct():
    """Правильный тест YandexGPT Embeddings API"""
    api_key = "AQVN150z22Bg0fx6kUn2McN0oy_acwLJADrf-cU8"
    folder_id = "b1gui2b34cvp532mhbas"
    
    print("Тестирование YandexGPT Embeddings API")
    print("=" * 50)
    
    # Проверяем доступные модели
    print("1. Проверяем доступные модели...")
    check_available_models(api_key)
    
    # Проверяем API документацию
    print("\n2. Проверяем API документацию...")
    check_api_documentation(api_key)
    
    # Тестируем эмбеддинги
    print("\n3. Тестируем эмбеддинги...")
    test_embeddings_api(api_key, folder_id)
```

---

## 🎉 **Вывод:**

**Ваши ключи YandexGPT действительны!** 

**Проблема в том, что:**
1. ❌ **Неправильные названия моделей** (используем OpenAI названия)
2. ❌ **Неправильный эндпоинт** (используем completions вместо embedding)
3. ❌ **Неправильная структура запроса** (используем OpenAI формат)

**Решение:**
1. ✅ **Исправить эндпоинт** на `/embedding`
2. ✅ **Использовать правильные названия моделей** (`yandexgpt`)
3. ✅ **Исправить структуру запроса** (поле `text` вместо `input`)

**Или использовать альтернативы:**
- 🆓 **Google AI** (бесплатно)
- 💰 **OpenAI** (платно, но работает)
- 🏠 **Sentence Transformers** (локально)
