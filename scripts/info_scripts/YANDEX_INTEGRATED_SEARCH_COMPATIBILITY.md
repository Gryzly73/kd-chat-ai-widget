# 🔗 Совместимость yandex_gpt_integrated_search.py

## ❓ С каким скриптом генерации векторной базы совместим поиск?

## ✅ Ответ: С ДВУМЯ скриптами!

---

## 📊 Анализ коллекций

### **yandex_gpt_integrated_search.py** использует:

```python
# Строка 228
f"{self.qdrant_url}/collections/product_embeddings/points/search"

# Коллекция: product_embeddings
# Векторизация: Universal Embedding Service
# Размер вектора: зависит от метода (312, 1536, или 1024)
```

---

## ✅ Совместимые скрипты генерации

### 1️⃣ **generate_embeddings_qdrant.py**

#### Параметры:
```python
# Строка 52
self.collection_name = "product_embeddings"  # ✅ Та же коллекция!

# Строки 71-79
embedding_service = UniversalEmbeddingService()
qdrant_config = embedding_service.get_qdrant_config()

collection_config = {
    "vectors": {
        "size": qdrant_config["vector_size"],  # ✅ Динамический размер!
        "distance": qdrant_config["distance"]
    }
}
```

#### Особенности:
- ✅ Использует **Universal Embedding Service**
- ✅ **Автоматически** определяет размер вектора
- ✅ Размер зависит от доступного метода:
  - Sentence Transformers: **312**
  - OpenAI: **1536**
  - YandexGPT: **1024**
  - Hash Fallback: **1536**

#### Векторизация товаров:
```python
# Строки в скрипте используют Universal Embedding Service
embedding_service = UniversalEmbeddingService()
embedding_result = await embedding_service.generate_embedding(chunk_text)
```

**Вывод:** ✅ **ПОЛНОСТЬЮ СОВМЕСТИМ**

---

### 2️⃣ **generate_russian_embeddings.py**

#### Параметры:
```python
# Строка 127
self.collection_name = "product_embeddings"  # ✅ Та же коллекция!

# Строки 95-96
if self.model and len(embedding_vector) == 312:  # ✅ Sentence Transformers
    return 'sentence_transformer'

# Строки 51-53
models_to_try = [
    'cointegrated/rubert-tiny2',  # Размер: 312
    ...
]
```

#### Особенности:
- ✅ Использует **Sentence Transformers**
- ✅ Фиксированный размер вектора: **312**
- ✅ Специально для русского языка

#### Векторизация товаров:
```python
# Строки 76-82
def generate_embedding(self, text: str) -> List[float]:
    if self.model:
        embedding = self.model.encode(text, convert_to_tensor=False)
        return embedding.tolist()  # Размер: 312
```

**Вывод:** ✅ **СОВМЕСТИМ** (если Universal Service использует Sentence Transformers)

---

## ⚠️ Важное условие совместимости

### Размеры векторов должны совпадать!

#### generate_embeddings_qdrant.py:
```
Размер вектора: ДИНАМИЧЕСКИЙ
- Sentence Transformers: 312
- OpenAI: 1536
- YandexGPT: 1024
- Hash: 1536
```

#### generate_russian_embeddings.py:
```
Размер вектора: ФИКСИРОВАННЫЙ = 312
```

#### yandex_gpt_integrated_search.py:
```
Размер вектора: ЗАВИСИТ ОТ UNIVERSAL EMBEDDING SERVICE
- Sentence Transformers: 312
- OpenAI: 1536
- YandexGPT: 1024
- Hash: 1536
```

---

## ✅ Сценарии совместимости

### Сценарий 1: Полная совместимость

```bash
# Шаг 1: Генерация с generate_embeddings_qdrant.py
python generate_embeddings_qdrant.py --limit 100
# Создает коллекцию product_embeddings с Universal Service
# Размер: определяется автоматически (312, 1536, или 1024)

# Шаг 2: Поиск с yandex_gpt_integrated_search.py
python yandex_gpt_integrated_search.py
# Использует ту же коллекцию product_embeddings
# Universal Service генерирует векторы того же размера
```

**Результат:** ✅ Работает идеально

---

### Сценарий 2: Условная совместимость

```bash
# Шаг 1: Генерация с generate_russian_embeddings.py
python generate_russian_embeddings.py --limit 100
# Создает коллекцию product_embeddings
# Размер: 312 (Sentence Transformers)

# Шаг 2: Поиск с yandex_gpt_integrated_search.py
python yandex_gpt_integrated_search.py
# Использует Universal Service
```

**Совместимость:** ✅ Работает, ЕСЛИ Universal Service использует Sentence Transformers (312)

**Если Universal Service использует OpenAI (1536):** ❌ **НЕ РАБОТАЕТ** - размеры не совпадают!

---

## 🔍 Проверка совместимости

### Как проверить размер вектора коллекции:

```python
import requests

# Проверяем размер вектора в коллекции
response = requests.get("http://localhost:6333/collections/product_embeddings")
collection_info = response.json()

vector_size = collection_info['result']['config']['params']['vectors']['size']
print(f"Размер вектора: {vector_size}")
```

---

## 📊 Сравнительная таблица

| Скрипт | Коллекция | Метод векторизации | Размер вектора | Совместимость |
|--------|-----------|-------------------|----------------|---------------|
| generate_embeddings_qdrant | `product_embeddings` | Universal Service | Динамический (312/1536/1024) | ✅ Полная |
| generate_russian_embeddings | `product_embeddings` | Sentence Transformers | 312 | ⚠️ Условная |
| generate_embeddings_yandex | `product_embeddings_yandex` | YandexGPT Embeddings | 256 | ❌ НЕ совместим |

---

## ✅ Итоговый ответ

### **Совместим с:**

1. ✅ **generate_embeddings_qdrant.py** - ПОЛНАЯ СОВМЕСТИМОСТЬ
   - Оба используют Universal Embedding Service
   - Оба создают коллекцию `product_embeddings`
   - Размеры векторов автоматически совпадают

2. ⚠️ **generate_russian_embeddings.py** - УСЛОВНАЯ СОВМЕСТИМОСТЬ
   - Оба используют коллекцию `product_embeddings`
   - Работает ТОЛЬКО если Universal Service использует Sentence Transformers (312)
   - НЕ работает если Universal Service использует OpenAI (1536)

### **НЕ совместим с:**

3. ❌ **generate_embeddings_yandex.py**
   - Разные коллекции: `product_embeddings_yandex` vs `product_embeddings`
   - Разные размеры: 256 vs 312/1536

---

## 🎯 Рекомендации

### Для гарантированной совместимости:

```bash
# Используйте generate_embeddings_qdrant.py
python -m scripts.generate_embeddings_qdrant --limit 100

# Затем используйте yandex_gpt_integrated_search.py
python -m scripts.yandex_gpt_integrated_search
```

**Преимущества:**
- ✅ Оба используют Universal Embedding Service
- ✅ Автоматическое определение размеров
- ✅ Гарантированная совместимость

### Проверка перед использованием:

```python
# Проверьте, какой метод использует Universal Service
from universal_embedding_service import UniversalEmbeddingService

service = UniversalEmbeddingService()
service.print_status()

# Проверьте размер коллекции
# Должен совпадать с размером, который генерирует Universal Service
```

---

## 📝 Вывод

**yandex_gpt_integrated_search.py** полностью совместим с:
- ✅ `generate_embeddings_qdrant.py` - рекомендуемый вариант
- ⚠️ `generate_russian_embeddings.py` - с условием одинакового размера (312)

**Ключевой фактор:** Размер вектора должен совпадать!

