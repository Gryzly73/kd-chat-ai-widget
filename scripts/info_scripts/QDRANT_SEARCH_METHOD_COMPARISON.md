# 🔍 Сравнение методов поиска в Qdrant

## ❓ Вопрос: Одинаковая ли методика поиска по векторной базе данных?

## ✅ Ответ: Практически ОДИНАКОВАЯ, но есть НЕБОЛЬШИЕ различия

---

## 📊 Код поиска в Qdrant

### 1️⃣ **search_products_yandex.py** (строки 129-139):

```python
async def search_similar_products(self, query_text: str, limit: int = 10):
    """Поиск похожих товаров"""
    
    # Генерируем эмбединг для запроса
    query_embedding = await self.generate_yandex_query_embedding(query_text)
    
    # Поиск в Qdrant
    search_data = {
        "vector": query_embedding,
        "limit": limit,
        "with_payload": True  # ← Только payload
    }
    
    response = requests.post(
        f"{self.qdrant_url}/collections/{self.collection_name}/points/search",
        json=search_data,
        timeout=10
    )
```

### 2️⃣ **yandex_gpt_integrated_search.py** (строки 219-231):

```python
async def search_in_qdrant(self, structured_query: str, limit: int = 5):
    """Поиск в Qdrant с использованием структурированного запроса"""
    
    # Генерируем эмбеддинг для структурированного запроса
    embedding_result = await self.embedding_service.generate_embedding(structured_query)
    
    # Подготавливаем запрос к Qdrant
    search_payload = {
        "vector": embedding_result.embedding,
        "limit": limit,
        "with_payload": True,
        "with_vector": False  # ← Не возвращаем вектор
    }
    
    # Выполняем поиск
    response = requests.post(
        f"{self.qdrant_url}/collections/product_embeddings/points/search",
        json=search_payload,
        headers={"Content-Type": "application/json"}
    )
```

---

## 🔍 Сравнительная таблица

| Параметр | search_products_yandex | yandex_gpt_integrated_search | Одинаково? |
|----------|------------------------|------------------------------|------------|
| **Эндпоинт** | `/points/search` | `/points/search` | ✅ Да |
| **Параметр `vector`** | ✅ Есть | ✅ Есть | ✅ Да |
| **Параметр `limit`** | ✅ Есть | ✅ Есть | ✅ Да |
| **`with_payload`** | ✅ `True` | ✅ `True` | ✅ Да |
| **`with_vector`** | ❌ Не указан | ✅ `False` | ⚠️ Разное |
| **Метод поиска** | Cosine similarity | Cosine similarity | ✅ Да |
| **Параметры фильтрации** | ❌ Нет | ❌ Нет | ✅ Да |

---

## ⚠️ Различия

### 1️⃣ Параметр `with_vector`

**search_products_yandex.py:**
```python
search_data = {
    "vector": query_embedding,
    "limit": limit,
    "with_payload": True
    # ❌ with_vector не указан (по умолчанию False)
}
```

**yandex_gpt_integrated_search.py:**
```python
search_payload = {
    "vector": embedding_result.embedding,
    "limit": limit,
    "with_payload": True,
    "with_vector": False  # ✅ Явно указано
}
```

**Вывод:** 
- Технически разное, но результат одинаковый
- `with_vector=False` по умолчанию в Qdrant
- Явное указание `False` - это просто лучшая практика

---

### 2️⃣ Коллекции Qdrant

**search_products_yandex.py:**
```python
# Строка 48
self.collection_name = "product_embeddings_yandex"

# Строка 136
f"{self.qdrant_url}/collections/{self.collection_name}/points/search"
# → collections/product_embeddings_yandex/points/search
```

**yandex_gpt_integrated_search.py:**
```python
# Строка 228
f"{self.qdrant_url}/collections/product_embeddings/points/search"
# → collections/product_embeddings/points/search
```

**Вывод:**
- ❌ **Разные коллекции!**
- `product_embeddings_yandex` vs `product_embeddings`
- Это означает, что они работают с **разными данными**

---

### 3️⃣ Метод векторизации

**search_products_yandex.py:**
```python
# Строки 66-102
async def generate_yandex_query_embedding(self, query_text: str) -> List[float]:
    """Генерирует эмбединг для поискового запроса через YandexGPT"""
    
    # YandexGPT Embeddings API напрямую
    response = requests.post(
        "https://llm.api.cloud.yandex.net/foundationModels/v1/textEmbedding",
        json={
            "modelUri": model_uri,  # YandexGPT Embeddings
            "text": query_text
        }
    )
    # Размер вектора: 256
```

**yandex_gpt_integrated_search.py:**
```python
# Строки 211-212
# Генерируем эмбеддинг для структурированного запроса
embedding_result = await self.embedding_service.generate_embedding(structured_query)
# Universal Embedding Service
# Размер вектора: зависит от метода (312 или 1536)
```

**Вывод:**
- ❌ **Разные методы векторизации!**
- YandexGPT Embeddings (256D) vs Universal Embedding Service (312D или 1536D)
- Разные размеры векторов требуют **совместимых** коллекций

---

## 🔍 Детальный анализ формата запроса

### Оба скрипта отправляют идентичный JSON в Qdrant:

```json
{
  "vector": [0.123, -0.456, 0.789, ...],
  "limit": 10,
  "with_payload": true
}
```

**Метод поиска:** Vector similarity search (Cosine)

---

## 📊 Сравнение параметров поиска

### search_products_yandex.py:

```python
# API запрос к Qdrant
POST /collections/product_embeddings_yandex/points/search
{
    "vector": [...],        # Вектор запроса (256D)
    "limit": 10,            # Количество результатов
    "with_payload": true    # Возвращать payload
}

# Возвращает:
{
    "result": [
        {
            "id": 123,
            "score": 0.85,
            "payload": {...}  # Данные товара
        }
    ]
}
```

### yandex_gpt_integrated_search.py:

```python
# API запрос к Qdrant
POST /collections/product_embeddings/points/search
{
    "vector": [...],          # Вектор запроса (312D или 1536D)
    "limit": 5,               # Количество результатов
    "with_payload": true,    # Возвращать payload
    "with_vector": false      # НЕ возвращать вектор
}

# Возвращает (и форматирует):
{
    "result": [
        {
            "id": 123,
            "score": 0.85,
            "payload": {...}  # Данные товара
        }
    ]
}
# → Форматируется в свои структуры данных
```

---

## ✅ Итоговый вывод

### Методика поиска в Qdrant:

| Аспект | Оценка |
|--------|--------|
| **API метод** | ✅ Одинаковый (`POST /points/search`) |
| **Тип поиска** | ✅ Одинаковый (vector similarity) |
| **Метрика расстояния** | ✅ Одинаковая (Cosine) |
| **Параметры запроса** | ⚠️ Почти одинаковые (`with_vector` - разница) |
| **Коллекция** | ❌ Разные! |
| **Размер вектора** | ❌ Разные! |
| **Обработка результатов** | ⚠️ Разная (один форматирует) |

---

## 🎯 Заключение

### **Методика поиска: ОДИНАКОВАЯ** (за исключением мелких деталей)

Оба скрипта используют:
- ✅ Один и тот же API эндпоинт Qdrant
- ✅ Один и тот же метод векторного поиска
- ✅ Одинаковую метрику расстояния (Cosine)
- ✅ Одинаковые параметры поиска

### **Но есть важные различия:**

1. ❌ **Разные коллекции** - работают с разными данными
2. ❌ **Разные размеры векторов** - 256 vs 312/1536
3. ⚠️ **Разные методы векторизации** - разный источник эмбеддингов
4. ⚠️ **Разная обработка результатов** - один форматирует вывод

### **Практическая совместимость: НЕТ**

Эти два скрипта **НЕ совместимы**, потому что:
- Используют разные коллекции Qdrant
- Используют векторы разных размеров
- Нельзя заменить один другим без реконфигурации

---

## 📝 Рекомендации

### Если нужно унифицировать:

1. ✅ Использовать одинаковые коллекции
2. ✅ Использовать одинаковые размеры векторов
3. ✅ Добавить обработку ошибок в обоих
4. ✅ Явно указывать `with_vector: False`

### Идеальная конфигурация:

```python
# Оба скрипта должны использовать:
search_payload = {
    "vector": query_embedding,
    "limit": limit,
    "with_payload": True,
    "with_vector": False,  # ✅ Явно указано
    "score_threshold": 0.7  # ✅ Опционально
}
```

