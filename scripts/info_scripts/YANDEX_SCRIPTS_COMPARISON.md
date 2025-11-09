# 📊 Сравнение Yandex скриптов поиска

## 📁 Три скрипта для работы с YandexGPT

### 1. `search_products_yandex.py` - Прямой поиск
### 2. `yandex_gpt_integrated_search.py` - Интегрированный поиск  
### 3. `yandex_gpt_query_transformer.py` - Преобразователь запросов

---

## 🔍 Общее между скриптами

### ✅ Используют одинаковые API

| Компонент | Все три скрипта |
|-----------|----------------|
| **YandexGPT API** | ✅ Используют |
| **YandexGPT Embeddings** | ✅ Используют |
| **Qdrant** | ✅ Используют |
| **Universal Embedding Service** | ✅ Используют |

### ✅ Имеют fallback механизмы

```python
# Все три скрипта имеют:
- YandexGPT API (основной)
- Universal Embedding Service (fallback)
- Локальные маппинги (fallback)
```

### ✅ Поддерживают пакетный режим

```python
# Все три скрипта:
- Загружают запросы из файла
- Обрабатывают несколько запросов
- Сохраняют результаты
```

---

## 🔑 Ключевые отличия

### 1️⃣ **search_products_yandex.py** - Прямой поиск

#### Назначение:
Прямой поиск товаров по запросу через YandexGPT embeddings.

#### Архитектура:
```
Пользователь → Запрос → YandexGPT Embeddings → Qdrant → Результаты
```

#### Функционал:
- ✅ Генерация эмбеддинга запроса через YandexGPT
- ✅ Поиск похожих товаров в Qdrant
- ✅ Пакетный режим
- ✅ Сохранение результатов

#### Код:
```python
# Строки 66-117
async def generate_yandex_query_embedding(self, query_text: str) -> List[float]:
    """Генерирует эмбединг для поискового запроса через YandexGPT"""
    # Прямая генерация эмбеддинга через YandexGPT API
    response = requests.post(
        "https://llm.api.cloud.yandex.net/foundationModels/v1/textEmbedding",
        json={
            "modelUri": model_uri,
            "text": query_text  # ← Прямая векторизация!
        }
    )
```

**Особенность:** Запрос векторизуется **как есть**, без трансформации.

---

### 2️⃣ **yandex_gpt_integrated_search.py** - Интегрированный поиск

#### Назначение:
Структурное преобразование запроса через YandexGPT + поиск в Qdrant.

#### Архитектура:
```
Пользователь → Запрос → YandexGPT структурный анализ → 
Структурированный запрос → Embedding → Qdrant → Результаты
```

#### Функционал:
- ✅ **Структурное преобразование** запроса через YandexGPT
- ✅ Получение `product_name` и `description` из LLM
- ✅ Создание структурированного запроса с шаблоном
- ✅ Генерация эмбеддинга для структурированного запроса
- ✅ Поиск в Qdrant

#### Код:
```python
# Строки 108-174
async def transform_with_yandex(self, query: str) -> Dict[str, Any]:
    """Преобразовать запрос с помощью YandexGPT"""
    # Сначала LLM анализирует запрос
    prompt = f"{self.system_prompt}\n\nЗАПРОС ПОЛЬЗОВАТЕЛЯ: {query}"
    
    # Получаем структурный ответ от YandexGPT
    response = requests.post(
        "https://llm.api.cloud.yandex.net/foundationModels/v1/completion",
        json={
            "modelUri": f"gpt://{self.yandex_folder_id}/yandexgpt",
            "messages": [{"role": "user", "text": prompt}]
        }
    )
    # Возвращает: {"product_name": "...", "description": "..."}

# Затем создается структурированный запрос
structured_query = "Наименование товара - {name}, описание товара - {description}"
# И только потом векторизуется
```

**Особенность:** Запрос **трансформируется** LLM перед векторизацией.

#### Шаблон:
```python
# Строка 61
self.template = "Наименование товара - {name}, описание товара - {description}"

# Пример:
original_query: "носок"
→ YandexGPT анализирует
→ product_name: "носки"
→ description: "теплые домашние носки"
→ structured_query: "Наименование товара - носки, описание товара - теплые домашние носки"
→ Векторизуется
```

---

### 3️⃣ **yandex_gpt_query_transformer.py** - Преобразователь запросов

#### Назначение:
ТОЛЬКО структурное преобразование запросов, БЕЗ поиска.

#### Архитектура:
```
Пользователь → Запрос → YandexGPT структурный анализ → Структурированный запрос
```

#### Функционал:
- ✅ **Структурное преобразование** запроса
- ✅ Получение `product_name` и `description`
- ✅ Пакетная обработка запросов
- ✅ Сохранение трансформаций
- ❌ НЕ выполняет поиск в Qdrant
- ❌ НЕ генерирует эмбеддинги

#### Код:
```python
# Строки 101-167
async def transform_with_yandex(self, query: str) -> Dict[str, Any]:
    """Преобразовать запрос с помощью YandexGPT"""
    # Аналогично yandex_gpt_integrated_search.py
    # Но НЕ делает векторизацию и поиск
```

**Особенность:** Только **преобразование**, без поиска.

---

## 📊 Сравнительная таблица

| Функция | search_products_yandex | yandex_gpt_integrated_search | yandex_gpt_query_transformer |
|---------|------------------------|------------------------------|--------------------------------|
| **Векторизация запроса** | ✅ YandexGPT Embeddings | ✅ Universal Embedding | ❌ Нет |
| **Поиск в Qdrant** | ✅ Да | ✅ Да | ❌ Нет |
| **Структурная трансформация** | ❌ Нет | ✅ Да (через LLM) | ✅ Да (через LLM) |
| **LLM анализ** | ❌ Нет | ✅ YandexGPT Completion | ✅ YandexGPT Completion |
| **Шаблон запроса** | ❌ Нет | ✅ Есть | ✅ Есть |
| **Fallback маппинги** | ✅ Есть | ✅ Есть | ✅ Есть |
| **Пакетный режим** | ✅ Да | ✅ Да | ✅ Да |
| **Сохранение результатов** | ✅ Да | ✅ Да | ✅ Да |
| **Размер вектора** | 256 | Определяется Universal Service | N/A |
| **Коллекция Qdrant** | product_embeddings_yandex | product_embeddings | N/A |

---

## 🔄 Workflow сравнение

### **search_products_yandex.py:**
```
Запрос "носок"
    ↓
Векторизация через YandexGPT Embeddings (256D)
    ↓
Поиск в Qdrant
    ↓
Результаты
```

### **yandex_gpt_integrated_search.py:**
```
Запрос "носок"
    ↓
YandexGPT LLM анализ → product_name: "носки", description: "теплые носки"
    ↓
Структурный запрос: "Наименование товара - носки, описание товара - теплые носки"
    ↓
Векторизация через Universal Embedding Service
    ↓
Поиск в Qdrant
    ↓
Результаты
```

### **yandex_gpt_query_transformer.py:**
```
Запрос "носок"
    ↓
YandexGPT LLM анализ → product_name: "носки", description: "теплые носки"
    ↓
Структурный запрос: "Наименование товара - носки, описание товара - теплые носки"
    ↓
Сохранение в файл
    ↓
КОНЕЦ (без поиска)
```

---

## 🎯 Когда использовать какой скрипт?

### **search_products_yandex.py** - Когда нужен:
- ✅ Простой и быстрый поиск
- ✅ Прямая векторизация без трансформации
- ✅ Работа с существующими эмбеддингами в `product_embeddings_yandex`
- ✅ Минимальная латентность (без LLM анализа)

**Пример использования:**
```python
# Пользователь ищет товары по простому запросу
python -m scripts.search_products_yandex "салатник" --limit 5
```

---

### **yandex_gpt_integrated_search.py** - Когда нужен:
- ✅ Улучшение качества поиска за счет структурной трансформации
- ✅ Интеллектуальная обработка неясных запросов
- ✅ Работа с контекстом запроса
- ✅ Исправление опечаток и расширение коротких запросов

**Пример использования:**
```python
# Пользователь делает неясный запрос
"плеттт" → LLM анализирует → "плетеные изделия" → вектор → поиск
```

**Промт (строка 64-89):**
- Анализирует запрос пользователя
- Определяет product_name и description
- Исправляет опечатки
- Расширяет короткие запросы

---

### **yandex_gpt_query_transformer.py** - Когда нужен:
- ✅ ТОЛЬКО трансформация запросов (без поиска)
- ✅ Подготовка запросов для последующего использования
- ✅ Анализ качества трансформаций
- ✅ Демонстрация работы LLM

**Пример использования:**
```python
# Подготовка запросов для другого скрипта
python -m scripts.yandex_gpt_query_transformer
# Создает файл с трансформированными запросами
```

---

## 🔍 Детальное сравнение функций

### 1. Генерация эмбеддингов

**search_products_yandex.py:**
```python
# YandexGPT Embeddings API напрямую
POST /foundationModels/v1/textEmbedding
{
    "modelUri": "emb://folder/text-search-doc/latest",
    "text": query_text
}
# Размер: 256 измерений
```

**yandex_gpt_integrated_search.py:**
```python
# Universal Embedding Service
embedding_result = await self.embedding_service.generate_embedding(structured_query)
# Размер: зависит от метода (312 или 1536)
```

**yandex_gpt_query_transformer.py:**
```python
# НЕ генерирует эмбеддинги!
```

---

### 2. Обработка запроса

**search_products_yandex.py:**
```python
query = "носок"
# → Векторизуется как есть
```

**yandex_gpt_integrated_search.py:**
```python
query = "носок"
# → YandexGPT LLM анализирует
# → product_name: "носки"
# → description: "теплые домашние носки"
# → Структурный запрос: "Наименование товара - носки, описание товара - теплые домашние носки"
# → Векторизуется
```

**yandex_gpt_query_transformer.py:**
```python
query = "носок"
# → YandexGPT LLM анализирует
# → product_name: "носки"
# → description: "теплые домашние носки"
# → Сохраняет в файл
```

---

### 3. Поиск в Qdrant

**search_products_yandex.py:**
```python
collection_name = "product_embeddings_yandex"
# Поиск с 256-мерными векторами
```

**yandex_gpt_integrated_search.py:**
```python
collection_name = "product_embeddings"
# Поиск с векторами из Universal Service
```

**yandex_gpt_query_transformer.py:**
```python
# НЕ делает поиск!
```

---

## 📊 Сравнение промптов

### search_products_yandex.py
**Промпт:** ❌ Нет (прямая векторизация)

### yandex_gpt_integrated_search.py
**Промпт (строки 64-89):**
```
Ты - эксперт по анализу пользовательских запросов для интернет-магазина товаров для дома и интерьера.

ТВОЯ ЗАДАЧА:
На основе запроса пользователя определи:
1. Название товара (product_name)
2. Описание товара (description)

ПРАВИЛА:
- Если запрос короткий (1-2 слова), расширь его
- Если запрос содержит опечатки, исправь их
- Учитывай контекст использования
```

### yandex_gpt_query_transformer.py
**Промпт (строки 59-82):**
```
# Аналогичный промпт
Ты - эксперт по анализу пользовательских запросов...
```

---

## ✅ Итоговое заключение

### Общее:
- Все три скрипта используют YandexGPT API
- Все имеют fallback механизмы
- Все поддерживают пакетный режим

### Отличия:

| Скрипт | Трансформация запроса | Поиск в Qdrant | Использование |
|--------|----------------------|-----------------|---------------|
| search_products_yandex | ❌ Нет | ✅ Да | Быстрый прямой поиск |
| yandex_gpt_integrated | ✅ Да (LLM) | ✅ Да | Качественный интеллектуальный поиск |
| yandex_gpt_query_transformer | ✅ Да (LLM) | ❌ Нет | Только трансформация запросов |

---

## 🎯 Рекомендации по использованию

### Для production:
- **search_products_yandex.py** - базовый поиск, низкая латентность
- **yandex_gpt_integrated_search.py** - улучшенное качество, но медленнее

### Для эксперимента:
- **yandex_gpt_query_transformer.py** - анализ и тестирование трансформаций

### Для разработки:
- Все три скрипта полезны для разных сценариев

