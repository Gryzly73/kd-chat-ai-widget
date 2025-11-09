# 📊 Сравнение обработки текста: YandexGPT vs OpenAI

## ✅ Ответ: Текст векторизуется как есть, БЕЗ локальной предобработки

---

## 🔍 Анализ generate_embeddings_yandex.py

### **Создание чанков** (строки 155-182):

```python
def create_chunks_for_product(self, product: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Создать чанки для товара"""
    chunks = []
    
    # Используем только поле name
    product_name = product.get('name', '')  # ← Берется как есть
    
    if not product_name:
        logger.warning(f"[WARN] Товар {product['id']} не имеет названия")
        return chunks
    
    # Создаем один чанк с названием товара
    chunk = {
        'chunk_text': product_name,  # ← Без обработки!
        ...
    }
    chunks.append(chunk)
    
    return chunks
```

**Обработка:** ❌ Нет

---

### **Генерация эмбеддинга** (строки 184-251):

```python
async def generate_yandex_embedding(self, chunk_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Сгенерировать эмбединг через YandexGPT API"""
    try:
        chunk_text = chunk_data['chunk_text']  # ← Берется как есть
        
        # ... код ...
        
        # Вызов YandexGPT Embeddings API
        model_uri = f"emb://{folder_id}/text-search-doc/latest"
        response = requests.post(
            "https://llm.api.cloud.yandex.net/foundationModels/v1/textEmbedding",
            headers={...},
            json={
                "modelUri": model_uri,
                "text": chunk_text  # ← Отправляется БЕЗ обработки!
            },
            timeout=30
        )
```

**Обработка:** ❌ Нет

---

## 📋 Сравнительная таблица

| Компонент | OpenAI скрипты | Yandex скрипт |
|-----------|----------------|---------------|
| **Создание чанков** | ❌ Нет обработки | ❌ Нет обработки |
| **Отправка в API** | ❌ Как есть | ❌ Как есть |
| **Токенизация** | ✅ На стороне API | ✅ На стороне API |
| **Нормализация** | ✅ На стороне API | ✅ На стороне API |
| **Усечение текста** | ✅ На стороне API | ✅ На стороне API |

---

## 🔍 Поиск обработки текста в коде

```bash
# Результат grep:
# Нет методов обработки текста:
# ❌ .strip()
# ❌ .lower()  
# ❌ .replace()
# ❌ preprocess()
# ❌ normalize()
```

**Вывод:** Никакой предобработки нет!

---

## 🤖 Что делают API на своей стороне

### **OpenAI API:**

```python
# Отправлено:
"  Салатник БОЛЬШОЙ  "

# OpenAI делает:
1. Токенизация → ["салатник", "большой"]
2. Нормализация регистра
3. Удаление лишних пробелов
4. Генерация вектора размером 1536
```

### **YandexGPT API:**

```python
# Отправлено:
"  Салатник БОЛЬШОЙ  "

# YandexGPT делает:
1. Токенизация → ["салатник", "большой"] 
2. Нормализация регистра
3. Удаление лишних пробелов
4. Генерация вектора размером 256
```

---

## ⚠️ Разница в размерностях

| API | Размер вектора | Скрипт |
|-----|----------------|---------|
| **OpenAI** | 1536 измерений | `generate_embeddings_openai.py` |
| **YandexGPT** | 256 измерений | `generate_embeddings_yandex.py` |

### Проблема совместимости:

```python
# OpenAI создает коллекцию с размером 1536
collection_config = {
    "vectors": {
        "size": 1536,  # ← OpenAI
        "distance": "Cosine"
    }
}

# YandexGPT создает коллекцию с размером 256
collection_config = {
    "vectors": {
        "size": 256,  # ← YandexGPT
        "distance": "Cosine"
    }
}
```

**❌ Векторы НЕ совместимы!** Разные размеры = невозможно сравнивать.

---

## 📊 Сравнение кода

### **generate_embeddings_openai.py:**

```python
# Строка 223
json={
    "model": "text-embedding-ada-002",
    "input": chunk_text  # ← Без обработки
}
```

### **generate_embeddings_yandex.py:**

```python
# Строка 210-213
json={
    "modelUri": model_uri,
    "text": chunk_text  # ← Без обработки
}
```

**Вывод:** Идентичная обработка (то есть её отсутствие)!

---

## ✅ Итоговое заключение

### **Оба скрипта:**

1. ❌ **НЕ обрабатывают** текст локально
2. ✅ **Отправляют** текст как есть в API
3. ✅ **API обрабатывают** текст автоматически на своей стороне

### **Различия:**

| Аспект | OpenAI | YandexGPT |
|--------|--------|-----------|
| Размер вектора | 1536 | 256 |
| Модель | text-embedding-ada-002 | text-search-doc |
| API endpoint | /v1/embeddings | /foundationModels/v1/textEmbedding |
| Обработка | ✅ OpenAI делает | ✅ Yandex делает |

### **Вывод:**

**Текст НЕ проходит обработку в обоих скриптах. API делают обработку автоматически на своей стороне.**

---

## 🚨 Важное замечание

### НЕСОВМЕСТИМОСТЬ векторов:

```python
# ❌ НЕЛЬЗЯ смешивать:
# 1. Создать коллекцию для OpenAI (1536 измерений)
# 2. Попытаться вставить YandexGPT векторы (256 измерений)
# → ОШИБКА: размеры не совпадают!

# ✅ ПРАВИЛЬНО:
# 1. OpenAI → OpenAI коллекция (1536)
# 2. YandexGPT → YandexGPT коллекция (256)
```

**Рекомендация:** Используйте разные коллекции для разных моделей!

