# ⚠️ УСТАРЕВШИЙ ДОКУМЕНТ

> **Этот документ описывает устаревшую реализацию векторного поиска.**
> 
> **Актуальная документация:** См. [RIGHT_WIDGET_ALGORITHM.md](./RIGHT_WIDGET_ALGORITHM.md) для описания работы правого виджета в режиме Dialog Extraction.
> 
> **Примечание:** В текущей реализации для сессий с суффиксом `_vector` используется `search_mode = "dialog_extraction"`, а не `"vector"`. Обработка происходит через `dialog_extraction_service`, а не через `vector_product_service`, как описано в этом документе.

---

# 🔍 Алгоритм векторного поиска (Vector Search) [УСТАРЕЛО]

## 📋 Общая схема

> **⚠️ УСТАРЕВШАЯ ИНФОРМАЦИЯ:** Этот раздел описывает старую реализацию, которая больше не используется для сессий с суффиксом `_vector`.

Векторный поиск использовался в правом чате на странице A/B тестирования ([`frontend/public/ab-test-demo.html`](../frontend/public/ab-test-demo.html)) для сессий с суффиксом `_vector` в `session_id`.

**Основные возможности:**
- Гибридный поиск (векторный + BM25)
- Извлечение характеристик товара через LLM
- Векторная валидация категории
- Семантическая фильтрация результатов
- Взвешенное объединение результатов

---

## 🔗 Цепочка вызовов функций

### 1️⃣ **Точка входа: WebSocket Handler**

**Файл:** [`backend/app/api/websocket.py`](../backend/app/api/websocket.py) (строки 34-64)

**Процесс (УСТАРЕЛО):**
1. Получение WebSocket соединения и `session_id`
2. Определение режима поиска по суффиксу `session_id`:
   - `*_vector` → `search_mode = "vector"` ⚠️ **УСТАРЕЛО:** Теперь используется `"dialog_extraction"`
   - `*_mysql` → `search_mode = "mysql"`
3. Вызов `_run_ai_task()` для обработки сообщения
4. Передача `search_mode` в `generate_and_persist_ai()`

**⚠️ ВАЖНО:** В текущей реализации для `*_vector` сессий используется `search_mode = "dialog_extraction"`, и обработка происходит через `dialog_extraction_service.process_message()`, а не через `generate_and_persist_ai()`. См. [RIGHT_WIDGET_ALGORITHM.md](./RIGHT_WIDGET_ALGORITHM.md) для актуальной информации.

---

### 2️⃣ **Классификация намерения и обработка**

**Файл:** [`backend/app/services/ai_worker.py`](../backend/app/services/ai_worker.py) (строки 461-580)

**Функция:** `generate_and_persist_ai(..., search_mode="vector")`

**Процесс:**
1. Классификация намерения пользователя через `ai_service.classify_query()`
2. Создание `AIRequestHandler` с `search_mode="vector"`
3. Обработка в зависимости от намерения:
   - Если `intent == "search_products"` → вызов `handler.handle_search_products()`
4. Извлечение `products_query` из ответа AI через `_normalize_full_response()`
5. Выполнение поиска товаров через `handler.perform_product_search()` с передачей `search_mode`

---

### 3️⃣ **Выбор метода поиска**

**Файл:** [`backend/app/services/ai_worker.py`](../backend/app/services/ai_worker.py) → функция `perform_product_search()` (строки 345-458)

**Процесс:**
1. Проверка `search_mode`:
   - Если `search_mode == "vector"` → вызов `vector_product_service.search_products()`
   - Иначе → вызов обычного MySQL поиска
2. Fallback: если векторный поиск не вернул результатов → переключение на MySQL поиск
3. Возврат результатов с метриками: `(product_cards, search_time, vector_score, bm25_score)`

---

### 4️⃣ **Векторный поиск: VectorProductService**

**Файл:** [`backend/app/services/vector_product_service.py`](../backend/app/services/vector_product_service.py) (строки 132-253)

**Функция:** `search_products(query_params, mysql_db_provider) -> Tuple[List[ProductCard], float, float, float]`

**Процесс:**
1. Извлечение параметров запроса (`keywords`, `limit`)
2. Получение экземпляра `FullCharacteristicsHybridSearch` через `_get_searcher()` (ленивая инициализация)
3. Выполнение гибридного поиска через `searcher.search()`
4. Извлечение результатов и метрик из ответа поисковика
5. Конвертация результатов в `ProductCard`:
   - Если доступен `mysql_db_provider` → получение полных данных из MySQL по `product_id`
   - Иначе → использование данных из payload результатов поиска
6. Вычисление средних scores (`avg_vector_score`, `avg_bm25_score`)
7. Возврат: `(product_cards, search_time, avg_vector_score, avg_bm25_score)`

---

### 5️⃣ **Гибридный поиск: FullCharacteristicsHybridSearch**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → класс `FullCharacteristicsHybridSearch`, метод `search()` (строки 1625-1824)

**Функция:** `search(user_query, limit=10, external_characteristics=None) -> Dict[str, Any]`

**Основные этапы:**

#### **Этап 1: Извлечение и подготовка характеристик**

1. **Извлечение характеристик через LLM** (`extract_product_info()`):
   - Извлечение 13 полей: `name`, `category`, `material`, `color`, `size`, `purpose`, `style`, `room`, `occasion`, `design_details`, `features`, `collection`, `quantity`
   - Используется промпт: [`scripts/prompts/prompts/dialog_extraction_prompt.txt`](../scripts/prompts/prompts/dialog_extraction_prompt.txt)
   - Нормализация категории через `normalize_category()` (проверка в БД, синонимы)

2. **Валидация категории** (`_validate_category_with_vectors()`):
   - Векторная валидация категории через сравнение эмбеддингов с категориями из БД
   - Используется `UniversalEmbeddingService` для генерации эмбеддингов

3. **Выбор коллекции Qdrant** (`select_collection()`):
   - Если заполнены `occasion`, `design_details`, `features`, `collection`, `quantity` → `product_embeddings_comprehensive`
   - Иначе, если заполнены `material`, `color`, `size`, `purpose`, `style`, `room` → `product_embeddings_extended`
   - Иначе → `product_embeddings_name_category`

4. **Структурирование запроса** (`structure_query_for_collection()`):
   - Формирование структурированного текста для генерации эмбеддинга
   - Формат зависит от выбранной коллекции
   - Используются функции из [`scripts/core/product_text_structure.py`](../scripts/core/product_text_structure.py)

#### **Этап 2: Параллельный поиск**

1. **Векторный поиск в Qdrant** (`vector_search()`):
   - Генерация эмбеддинга запроса через `generate_query_embedding()` (использует `UniversalEmbeddingService`)
   - Поиск в Qdrant через API: `POST /collections/{collection_name}/points/search`
   - Дедупликация по `product_id`
   - Возврат top-N результатов с `vector_score`

2. **BM25 поиск в MySQL** (`bm25_search()`):
   - Загрузка характеристик товаров из JSON через `load_extracted_characteristics()`
   - Построение SQL запроса с `MATCH AGAINST` по полю `structured_text`
   - Нормализация BM25 score к [0..1]
   - Применение правил релевантности (проверка соответствия ключевых слов названию, категориальная релевантность, буст/штраф для наборов)
   - Фильтрация товаров с score < 0.05

**Выполнение:** Векторный и BM25 поиск выполняются параллельно через `asyncio.gather()`.

#### **Этап 3: Семантическая фильтрация BM25**

**Функция:** `_filter_bm25_results_by_semantics()`

**Процесс:**
1. Для каждого BM25 результата:
   - Генерация эмбеддинга товара из `structured_text`
   - Генерация эмбеддинга запроса
   - Вычисление косинусного сходства через `_cosine_similarity()`
2. Фильтрация по порогу (по умолчанию 0.6)
3. Fallback: если после фильтрации осталось < 30% результатов → используется более мягкий порог (0.4)

#### **Этап 4: Объединение результатов (Hybrid)**

**Функция:** `merge_results()` (строки 1422-1623)

**Процесс:**
1. Нормализация scores к [0..1]:
   - `vector_score` уже в [0..1] (из Qdrant)
   - `bm25_score` нормализуется: `score / max_score`
2. Создание словаря `product_id → результаты`
3. Добавление векторных результатов
4. Добавление/объединение BM25 результатов (если товар уже есть в словаре - добавляется BM25 score)
5. Вычисление финального score: `final_score = vector_weight × vector_score + bm25_weight × bm25_score`
   - По умолчанию: `vector_weight=0.7`, `bm25_weight=0.3`
6. Применение `exclude_*` фильтров (исключение товаров по `exclude_color`, `exclude_material`, и т.д.)
7. Сортировка по `final_score` и возврат top-N результатов

#### **Этап 5: Формирование результата**

**Возвращаемые данные:**
- `results`: Список товаров с метриками
- `search_time`: Время выполнения поиска
- `collection_used`: Использованная коллекция Qdrant
- `structured_query`: Структурированный запрос
- `vector_count`, `bm25_count`, `merged_count`: Количество результатов на каждом этапе

---

## 🔬 Детали ключевых этапов

### **Этап 1.1: Извлечение характеристик через LLM**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `extract_product_info()` (строки 610-702)

**Функция:** `extract_product_info(query: str) -> Tuple[str, str, ..., str]` (13 полей)

**Процесс:**

1. **Загрузка системного промпта:**
   - Путь: `scripts/prompts/prompts/dialog_extraction_prompt.txt`
   - Промпт содержит детальные правила извлечения для каждого из 13 полей
   - Если файл не найден → используется fallback промпт

2. **Формирование запроса к YandexGPT API:**
   - URL: `https://llm.api.cloud.yandex.net/foundationModels/v1/completion`
   - Параметры: `temperature=0.1` (низкая для детерминированности), `maxTokens=500`
   - Сообщения: системный промпт + запрос пользователя

3. **Обработка ответа LLM:**
   - Очистка от markdown разметки (если есть блоки ` ```json ... ``` `)
   - Удаление переносов строк
   - Парсинг JSON (обработка списков, fallback через regex при ошибках)

4. **Извлечение 13 полей:**
   - Использование `_safe_str()` для безопасного преобразования значений в строки
   - Поля: `name`, `category`, `material`, `color`, `size`, `purpose`, `style`, `room`, `occasion`, `design_details`, `features`, `collection`, `quantity`

5. **Нормализация категории:**
   - Вызов `normalize_category()` (строки 123-163)
   - Проверка точного совпадения в БД
   - Проверка, является ли `name` категорией
   - Поиск по синонимам через словарь

6. **Обработка ошибок:**
   - При ошибке API → возврат исходного запроса в `name`, остальные поля пустые
   - При ошибке парсинга → попытка извлечения JSON через regex
   - При полной неудаче → все поля пустые (кроме `name` = исходный запрос)

**Промпт:** [`scripts/prompts/prompts/dialog_extraction_prompt.txt`](../scripts/prompts/prompts/dialog_extraction_prompt.txt) (245 строк)

**Правила извлечения (из промпта):**
- Извлечение только явно упомянутого (не придумывать информацию)
- Обработка синонимов ("мужская" = "мужской" = "для мужчин")
- Обработка отрицаний (exclude_* поля)
- Контекстные ответы (короткие ответы с учетом контекста)
- Приоритеты (конкретный повод приоритетнее общего)

**Вспомогательная функция:** `_safe_str()` (строки 116-120) - безопасное преобразование в строку с удалением пробелов

**Влияние на последующие этапы:**
- Выбор коллекции Qdrant зависит от заполненных полей
- Структурирование запроса зависит от выбранной коллекции
- Валидация категории использует извлеченную категорию

---

### **Этап 1.2: Валидация категории**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `_validate_category_with_vectors()` (строки 358-420)

**Процесс:**
1. Загрузка категорий из БД через `load_categories_from_db()`
2. Генерация эмбеддингов для категорий из БД (кэширование)
3. Генерация эмбеддинга для категории из LLM
4. Вычисление косинусного сходства с каждой категорией из БД
5. Выбор категории с максимальным сходством (если сходство > порога)
6. Fallback: если векторная валидация не дала результата → используется `normalize_category()`

**Использует:** `UniversalEmbeddingService` для генерации эмбеддингов

---

### **Этап 1.3: Выбор коллекции Qdrant**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → функция `select_collection()` (строки 705-738)

**Логика выбора:**
- Если заполнены поля: `occasion`, `design_details`, `features`, `collection`, `quantity` → `product_embeddings_comprehensive`
- Иначе, если заполнены: `material`, `color`, `size`, `purpose`, `style`, `room` → `product_embeddings_extended`
- Иначе → `product_embeddings_name_category`

**Fallback:** Если выбранная коллекция недоступна, пробуются более общие коллекции.

---

### **Этап 1.4: Структурирование запроса**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `structure_query_for_collection()` (строки 740-774)

**Процесс:**
1. Определение формата структурирования в зависимости от коллекции
2. Вызов соответствующих функций из `product_text_structure.py`:
   - `structure_product_text_basic()` - для `name_category`
   - `structure_product_text_extended()` - для `extended`
   - `structure_product_text_comprehensive()` - для `comprehensive`

**Файл:** [`scripts/core/product_text_structure.py`](../scripts/core/product_text_structure.py) → функции структурирования

**Результат:** Структурированный текст для генерации эмбеддинга запроса.

---

### **Этап 2.1: Векторный поиск в Qdrant**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `vector_search()` (строки 807-843)

**Процесс:**
1. Генерация эмбеддинга запроса через `generate_query_embedding(structured_query)`
   - Использует `UniversalEmbeddingService` с методом `YANDEX_GPT`
   - Файл: [`scripts/core/universal_embedding_service.py`](../scripts/core/universal_embedding_service.py) → класс `UniversalEmbeddingService`
2. Поиск в Qdrant через API: `POST /collections/{collection_name}/points/search`
   - Параметры: `vector` (эмбеддинг), `limit` (в 2 раза больше для дедупликации), `with_payload=true`
3. Дедупликация по `product_id` (сохраняется товар с максимальным score)
4. Возврат top-N результатов с `vector_score` (уже нормализован к [0..1])

---

### **Этап 2.2: BM25 поиск в MySQL**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `bm25_search()` (строки 1056-1181)

**Процесс:**
1. Загрузка характеристик товаров из JSON через `load_extracted_characteristics()` (строки 846-882)
2. Построение SQL запроса с `MATCH AGAINST` по полю `structured_text`:
   - Используется `IN BOOLEAN MODE` для расширенного поиска
   - Фильтрация по категории (`cat.name = %s`)
   - Фильтрация по наличию товара (`c.stock > 0`)
3. Нормализация BM25 score к [0..1]: `score / max_score`
4. Применение правил релевантности:
   - Проверка соответствия ключевых слов названию товара
   - Категориальная релевантность
   - Буст/штраф для наборов (комплектов)
5. Фильтрация товаров с score < 0.05
6. Возврат обогащенных результатов (с нормализованным score)

---

### **Этап 3.1: Семантическая фильтрация BM25**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `_filter_bm25_results_by_semantics()`

**Процесс:**
1. Для каждого BM25 результата:
   - Генерация эмбеддинга товара из `structured_text`
   - Генерация эмбеддинга запроса
   - Вычисление косинусного сходства через `_cosine_similarity()`
2. Фильтрация по порогу (по умолчанию `similarity_threshold=0.6`)
   - Если сходство >= порога → товар сохраняется
   - Иначе → товар исключается
3. Fallback: если после фильтрации осталось < 30% результатов → используется более мягкий порог (0.4)

**Назначение:** Улучшение качества BM25 результатов путем фильтрации по семантической близости.

---

### **Этап 4.1: Объединение результатов (Hybrid)**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `merge_results()` (строки 1422-1623)

**Процесс:**
1. Нормализация scores к [0..1]:
   - `vector_score` уже в [0..1] (из Qdrant)
   - `bm25_score` нормализуется: `score / max_score`
2. Создание словаря `product_id → результаты`
3. Добавление векторных результатов (с `vector_score`, `bm25_score=0.0`)
4. Добавление/объединение BM25 результатов:
   - Если товар уже есть в словаре → добавляется `bm25_score`
   - Иначе → добавляется новый товар (с `vector_score=0.0`)
5. Вычисление финального score: `final_score = vector_weight × vector_score + bm25_weight × bm25_score`
   - По умолчанию: `vector_weight=0.7`, `bm25_weight=0.3`
6. Применение `exclude_*` фильтров:
   - Исключение товаров по `exclude_color`, `exclude_material`, `exclude_size`, и т.д.
7. Сортировка по `final_score` (по убыванию)
8. Возврат top-N результатов

**Дедупликация:** Товары с одинаковым `product_id` объединяются (scores суммируются).

---

## 📊 Метрики и результаты

После выполнения поиска возвращаются:

1. **product_cards**: Список товаров в формате `ProductCard`
2. **search_time**: Время выполнения поиска (секунды)
3. **vector_score**: Средний векторный score (0..1)
4. **bm25_score**: Средний BM25 score (0..1)

Эти метрики передаются в `AIResponse` и затем в WebSocket сообщение:

**Файл:** [`backend/app/schemas/ai_response.py`](../backend/app/schemas/ai_response.py) → класс `AIResponse` (строки 19-28)

**Файл:** [`backend/app/api/utils.py`](../backend/app/api/utils.py) → функция `format_ai_message()` (строки 26-45) - формирование WebSocket сообщения

---

## 🔄 Fallback механизмы

1. **Fallback коллекций:** Если выбранная коллекция недоступна, пробуются более общие:
   - `comprehensive` → `extended` → `name_category`

2. **Fallback фильтрации:** Если после семантической фильтрации осталось < 30% результатов, используется более мягкий порог (0.4 вместо 0.6)

3. **Fallback уровня 2:** Если после merge нет результатов, выполняется повторный поиск с более мягкими критериями

4. **Fallback на MySQL:** Если векторный поиск не вернул результатов, выполняется обычный MySQL поиск

---

## ⚙️ Конфигурация

Настройки находятся в [`backend/app/core/config.py`](../backend/app/core/config.py) → класс `SearchSettings`:

**Параметры:**
- `qdrant_url`: URL Qdrant сервера (по умолчанию: "http://localhost:6333")
- `vector_weight`: Вес векторного поиска (по умолчанию: 0.7)
- `bm25_weight`: Вес BM25 поиска (по умолчанию: 0.3)
- `semantic_threshold`: Порог семантической близости (по умолчанию: 0.6)
- `enable_ab_testing`: Включить A/B тестирование (по умолчанию: False)
- `ab_test_ratio`: Процент запросов для A/B тестирования (по умолчанию: 1.0)

---

## 🎯 Итоговая схема

```
Пользователь → WebSocket → websocket_handler
  ↓
Определение search_mode по session_id (*_vector)
  ↓
generate_and_persist_ai(search_mode="vector")
  ↓
Классификация намерения → handle_search_products
  ↓
perform_product_search (search_mode="vector")
  ↓
vector_product_service.search_products
  ↓
FullCharacteristicsHybridSearch.search
  ↓
┌─────────────────────────────────────┐
│ 1. Извлечение характеристик (LLM)   │
│ 2. Валидация категории               │
│ 3. Выбор коллекции Qdrant            │
│ 4. Структурирование запроса          │
└─────────────────────────────────────┘
  ↓
┌─────────────────────────────────────┐
│ ПАРАЛЛЕЛЬНО:                        │
│  • Векторный поиск (Qdrant)         │
│  • BM25 поиск (MySQL)               │
└─────────────────────────────────────┘
  ↓
Семантическая фильтрация BM25 результатов
  ↓
Объединение с весами (0.7 vector + 0.3 BM25)
  ↓
Конвертация в ProductCard
  ↓
Возврат: (product_cards, search_time, vector_score, bm25_score)
```

---

## 📝 Примечания

- **Асинхронность:** Векторный и BM25 поиск выполняются параллельно через `asyncio.gather()`
- **Дедупликация:** Товары с одинаковым `product_id` объединяются
- **Семантическая фильтрация:** BM25 результаты фильтруются по косинусному сходству эмбеддингов
- **Взвешенное объединение:** Финальный score = 0.7 × vector_score + 0.3 × bm25_score
- **Fallback:** Множественные уровни fallback для обеспечения надежности
- **Кэширование:** Эмбеддинги категорий кэшируются для оптимизации

---

## 📚 Связанные файлы проекта

### Основные файлы алгоритма:

1. **WebSocket обработчик:** [`backend/app/api/websocket.py`](../backend/app/api/websocket.py) (строки 34-64)
2. **AI Worker:** [`backend/app/services/ai_worker.py`](../backend/app/services/ai_worker.py) (строки 345-458, 461-580)
3. **Vector Product Service:** [`backend/app/services/vector_product_service.py`](../backend/app/services/vector_product_service.py) (строки 132-253)
4. **Гибридный поиск:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) (класс `FullCharacteristicsHybridSearch`)

### Вспомогательные файлы:

5. **Промпт извлечения:** [`scripts/prompts/prompts/dialog_extraction_prompt.txt`](../scripts/prompts/prompts/dialog_extraction_prompt.txt) (245 строк)
6. **Структурирование текста:** [`scripts/core/product_text_structure.py`](../scripts/core/product_text_structure.py) (функции `structure_product_text_*`)
7. **Генерация эмбеддингов:** [`scripts/core/universal_embedding_service.py`](../scripts/core/universal_embedding_service.py) (класс `UniversalEmbeddingService`)
8. **Схемы данных:** [`backend/app/schemas/ai_response.py`](../backend/app/schemas/ai_response.py) (класс `AIResponse`, строки 19-28)
9. **WebSocket утилиты:** [`backend/app/api/utils.py`](../backend/app/api/utils.py) (функция `format_ai_message()`, строки 26-45)
10. **Конфигурация:** [`backend/app/core/config.py`](../backend/app/core/config.py) (класс `SearchSettings`)
11. **Frontend A/B тест:** [`frontend/public/ab-test-demo.html`](../frontend/public/ab-test-demo.html)
