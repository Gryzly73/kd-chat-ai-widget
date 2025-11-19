# 🎯 Алгоритм работы правого виджета (Dialog Extraction Mode)

## 📋 Обзор

Правый виджет работает в режиме **Dialog Extraction** (когда `session_id` заканчивается на `_vector`). Этот режим использует диалоговое извлечение характеристик товаров с накоплением контекста между сообщениями.

**Основные отличия от левого виджета:**
- Накопление характеристик между сообщениями
- Подтверждение характеристик перед поиском
- Уточняющие вопросы для недостающих данных
- Гибридный поиск (векторный + BM25) с семантической фильтрацией

---

## 🔍 Векторный и гибридный поиск

### 📊 Архитектура поиска

Правый виджет использует **гибридный поиск**, объединяющий два метода:

1. **Векторный поиск (Qdrant)** - семантический поиск по векторным эмбеддингам
2. **BM25 поиск (MySQL)** - полнотекстовый поиск по ключевым словам

**Преимущества гибридного подхода:**
- Векторный поиск находит семантически близкие товары (синонимы, связанные понятия)
- BM25 поиск находит точные совпадения ключевых слов
- Объединение результатов повышает релевантность

### 🎯 Генерация эмбеддингов (UniversalEmbeddingService)

**Файл:** `scripts/core/universal_embedding_service.py`

**Приоритет методов (Singleton):**
1. **YandexGPT** (256D) - приоритетный метод для совместимости с векторными базами
2. **Sentence Transformers** (312D) - `cointegrated/rubert-tiny2` (русский язык)
3. **OpenAI** (1536D) - `text-embedding-ada-002`
4. **Hash Fallback** (1536D) - резервный метод на основе хеширования

**Особенности:**
- Автоматический выбор лучшего доступного метода
- Кэширование эмбеддингов для оптимизации
- Асинхронная генерация для производительности

### 📦 Qdrant коллекции

Система использует **три коллекции** в зависимости от полноты извлеченных характеристик:

| Коллекция | Размерность | Поля | Когда используется |
|-----------|-------------|------|-------------------|
| `product_embeddings_name_category` | 256D | `name`, `category` | Базовая коллекция (только название и категория) |
| `product_embeddings_extended` | 256D | `name`, `category`, `material`, `color`, `size`, `purpose`, `style`, `room` | Промежуточная коллекция (основные характеристики) |
| `product_embeddings_comprehensive` | 256D | Все 13 полей | Комплексная коллекция (все характеристики) |

**Логика выбора:**
- Если заполнены `occasion`, `design_details`, `features`, `collection`, `quantity` → `comprehensive`
- Иначе, если заполнены `material`, `color`, `size`, `purpose`, `style`, `room` → `extended`
- Иначе → `name_category`

### 🔄 Структурирование запросов

**Файл:** `scripts/core/product_text_structure.py`

**Функции структурирования:**
- `structure_product_text_basic()` - для базовой коллекции
- `structure_product_text_extended()` - для промежуточной коллекции
- `structure_product_text_comprehensive()` - для комплексной коллекции

**Формат структурированного текста:**
```
Категория: {category}
Наименование товара: {name}
Основные характеристики:
- Материал: {material}
- Цвет: {color}
- Размер: {size}
Контекстные характеристики:
- Назначение: {purpose}
- Стиль: {style}
- Помещение: {room}
Повод/событие: {occasion}
Детали дизайна: {design_details}
Особые свойства: {features}
Коллекция: {collection}
Комплектность: {quantity}
```

### ⚖️ Объединение результатов

**Формула финального score:**
```python
final_score = vector_weight × vector_score + bm25_weight × bm25_score
```

**Веса по умолчанию:**
- `vector_weight = 0.7` (70%) - приоритет семантическому поиску
- `bm25_weight = 0.3` (30%) - дополнение точными совпадениями

**Процесс объединения:**
1. Нормализация scores к [0..1]
2. Дедупликация по `product_id`
3. Вычисление `combined_score` для каждого товара
4. Применение `exclude_*` фильтров
5. Сортировка по `combined_score` (убывание)
6. Возврат top-N результатов

### 🔍 Семантическая фильтрация

**Применяется к BM25 результатам:**
- Генерация эмбеддингов для запроса и товаров
- Вычисление косинусного сходства
- Фильтрация по порогу (по умолчанию 0.6)

**Fallback механизмы:**
- **Уровень 1:** если после фильтрации осталось < 30% результатов → порог снижается до 0.4
- **Уровень 2:** если после merge нет результатов → повторный поиск без фильтров

### 📈 Метрики поиска

Каждый результат содержит:
- `vector_score` - релевантность по векторному поиску [0..1]
- `bm25_score` - релевантность по BM25 поиску [0..1]
- `combined_score` - итоговый взвешенный score
- `semantic_similarity` - семантическое сходство (для BM25 результатов)

**📚 Подробнее о генерации эмбеддингов:** см. [EMBEDDINGS_GENERATION_GUIDE.md](./EMBEDDINGS_GENERATION_GUIDE.md)

---

## 🎯 Определение намерения клиента

Процесс определения намерения клиента происходит в два этапа с использованием LLM (YandexGPT):

### 1️⃣ **Базовая классификация (QueryClassifier)**

**Файл:** `scripts/prompts/extraction/test_dialog_extraction.py` → класс `QueryClassifier`

**Процесс:**
1. **Кэширование:** Проверка кэша результатов по MD5 hash запроса
2. **Загрузка промпта:** Промпт загружается один раз на уровне класса (`classification_prompt.txt`)
3. **Запрос к YandexGPT:**
   - Модель: `yandexgpt/latest`
   - Temperature: `0.1` (низкая для стабильности)
   - Max tokens: `200`
   - Промпт: `classification_prompt.txt` + запрос пользователя
4. **Парсинг JSON ответа:**
   - Удаление markdown разметки (```json)
   - Парсинг JSON
   - Сохранение в кэш (до 100 записей)

**Результат:**
```json
{
  "intent": "search_products" | "navigate" | "list_sections" | "text_only",
  "slots": {
    "keywords": "string|null",
    "item_name": "string|null",
    "price_min": "float|null",
    "price_max": "float|null",
    "color": "string|null",
    "limit": "int|null"
  },
  "confidence": 0.0-1.0
}
```

**Типы намерений:**
- **`search_products`** - поиск товаров (ключевые слова: "ищу", "хочу", "найди", "нужна/нужен/нужно [существительное]")
- **`navigate`** - навигация по сайту (маркеры: "перейди", "открой", "покажи раздел")
- **`list_sections`** - список разделов (маркеры: "покажи разделы", "меню сайта", "структура сайта")
- **`text_only`** - текстовый ответ (приветствия, информационные вопросы без поиска)

**Особенности:**
- Конструкции "нужна/нужен/нужно [существительное]" БЕЗ маркеров навигации → `search_products`
- Информационные вопросы ("где производится", "что такое") БЕЗ навигации → `text_only`
- Расплывчатые запросы ("что-нибудь интересное") → `search_products`

---

### 2️⃣ **Контекстный анализ (ContextualIntentAnalyzer)**

**Файл:** `scripts/prompts/extraction/test_dialog_extraction.py` → класс `ContextualIntentAnalyzer`

**Когда выполняется:**
- Если есть активный контекст (`context.extracted_fields` не пуст)
- И запрос НЕ является явным информационным вопросом

**Процесс:**
1. **Кэширование:** Проверка кэша по hash (запрос + контекст + история)
2. **Формирование промпта:**
   - История диалога (последние 3 сообщения)
   - Текущий запрос пользователя
   - Текущий контекст (извлеченные поля)
   - Промпт: `contextual_analysis_prompt.txt`
3. **Запрос к YandexGPT:**
   - Модель: `yandexgpt/latest`
   - Temperature: `0.1`
   - Max tokens: `500`
4. **Парсинг JSON ответа:**
   - Извлечение JSON из текста
   - Сохранение в кэш (до 50 записей)

**Результат:**
```json
{
  "intent": "search_products" | "text_only" | "navigate" | "list_sections",
  "is_new_query": true|false,
  "is_clarification": true|false,
  "is_ambiguous": true|false,
  "has_inheritance": true|false,
  "inherited_fields": ["color", "style", ...] | null,
  "exclude_fields": ["color", "material", ...] | null,
  "should_accumulate_exclude": true|false,
  "is_full_reset": true|false,
  "is_product_question": true|false,
  "confidence": 0.0-1.0,
  "reason": "объяснение решения"
}
```

**Анализируемые аспекты:**

1. **Тип запроса:**
   - `is_new_query` - новый поиск (другой товар)
   - `is_clarification` - уточнение текущего товара
   - `is_ambiguous` - расплывчатый запрос

2. **Семантическая связь:**
   - Синонимы ("свадьба" ↔ "молодожены")
   - Связанные понятия ("день рождения" ↔ "др" ↔ "именины" ↔ "торжество")

3. **Наследование характеристик:**
   - Маркеры: "такой же", "такая же", "в том же стиле", "в том же цвете"
   - Определение полей для наследования: `color`, `style`, `material`, `room`, `occasion`, `purpose`

4. **Накопление исключений:**
   - При изменении характеристики предыдущее значение → `exclude_*`
   - Накопление: "белая" → "красная" → "синяя" → `exclude_color: "белый, красный"`

5. **Вопросы о товаре:**
   - После подтверждения ("да, все верно") + вопрос ("из какого материала?") → `is_product_question=true`
   - Это уточнение, НЕ `text_only`

---

### 3️⃣ **Параллельное выполнение**

**Оптимизация:** Классификация и контекстный анализ выполняются **параллельно** через `asyncio.gather()` для ускорения обработки.

```python
tasks = [
    self.classifier.classify(user_message),  # Базовая классификация
    self.contextual_analyzer.analyze(...)    # Контекстный анализ (если нужно)
]
results = await asyncio.gather(*tasks, return_exceptions=True)
```

---

### 4️⃣ **Объединение результатов и принятие решения**

**Файл:** `scripts/prompts/extraction/test_dialog_extraction.py` → `DialogTester.process_message()`

**Алгоритм принятия решения:**

#### Шаг 1: Получение базовой классификации
```python
intent = classification.get('intent', 'text_only')
confidence = classification.get('confidence', 0.0)
slots = classification.get('slots', {})
```

#### Шаг 2: Проверка маркеров продолжения поиска
Если `intent` в `['text_only', 'navigate']` И есть активный контекст:
- Проверка маркеров наследования: "такой же", "такая же", "в том же стиле"
- Проверка названий товаров: "поднос", "тарелка", "кружка", и т.д.
- Если найдены → переопределение `intent = 'search_products'`

#### Шаг 3: Использование контекстного анализа
Если есть результаты контекстного анализа И `intent != 'search_products'`:

**A. Исключения (НЕ переопределяем):**
- Явный `text_only` или `list_sections` с `confidence >= 0.8` И НЕ расплывчатый запрос
- Явный информационный вопрос ("где производится", "что такое")

**B. Переопределение на `search_products`:**
- Расплывчатый запрос в контексте поиска ("что-нибудь", "что-то красивое")
- Вопрос о товаре после подтверждения (`is_product_question=true` с `confidence >= 0.7`)
- Уточнение характеристики с `confidence >= 0.7`

**C. Fallback к ClarificationAnalyzer:**
- Если контекстный анализ не дал четкого результата
- Дополнительный анализ через `ClarificationAnalyzer.analyze_clarification()`

#### Шаг 4: Финальное решение
```python
# Приоритет:
# 1. Маркеры продолжения поиска → search_products
# 2. Контекстный анализ (если применим) → переопределение intent
# 3. Базовая классификация → исходный intent
```

---

### 5️⃣ **Примеры определения намерения**

**Пример 1: Новый поиск**
```
Пользователь: "Хочу красивую вазу"
→ QueryClassifier: intent="search_products", confidence=0.9
→ ContextualIntentAnalyzer: is_new_query=true (нет контекста)
→ Результат: search_products
```

**Пример 2: Уточнение**
```
Контекст: {name: "ваза", color: "белый"}
Пользователь: "нет, пусть будет красная"
→ QueryClassifier: intent="text_only", confidence=0.6
→ ContextualIntentAnalyzer: is_clarification=true, is_new_query=false
→ Переопределение: intent="search_products" (уточнение цвета)
```

**Пример 3: Наследование**
```
Контекст: {name: "кружка", color: "белый", style: "классический"}
Пользователь: "такой же поднос"
→ QueryClassifier: intent="search_products", confidence=0.9
→ ContextualIntentAnalyzer: has_inheritance=true, inherited_fields=["color", "style"]
→ Результат: search_products с наследованием color и style
```

**Пример 4: Информационный вопрос**
```
Пользователь: "где производится"
→ QueryClassifier: intent="text_only", confidence=0.9
→ ContextualIntentAnalyzer: НЕ выполняется (нет контекста)
→ Результат: text_only (НЕ переопределяется)
```

**Пример 5: Вопрос о товаре после подтверждения**
```
Контекст: {name: "ваза"} (после подтверждения)
Пользователь: "из какого материала?"
→ QueryClassifier: intent="text_only", confidence=0.7
→ ContextualIntentAnalyzer: is_product_question=true, confidence=0.8
→ Переопределение: intent="search_products" (уточнение материала)
```

---

### 6️⃣ **Кэширование**

**QueryClassifier:**
- Кэш до 100 записей
- Ключ: MD5 hash нормализованного запроса
- Стратегия: удаление первых 20 записей при переполнении

**ContextualIntentAnalyzer:**
- Кэш до 50 записей
- Ключ: MD5 hash (запрос + контекст + история)
- Стратегия: удаление первых 10 записей при переполнении

**Оптимизация:**
- Промпты загружаются один раз на уровне класса
- Результаты кэшируются для одинаковых запросов
- Параллельное выполнение ускоряет обработку

---

### 7️⃣ **Обработка ошибок**

**Fallback механизмы:**
- Если API недоступен → `_fallback_analysis()` возвращает базовые значения
- Если JSON не парсится → возврат `text_only` с низким `confidence`
- Если ошибка в запросе → логирование и возврат безопасного результата

**Логирование:**
- Все ошибки логируются через `logger.error()`
- Результаты анализа выводятся в консоль для отладки

---

## 🔄 Работа с контекстом после распознавания намерения поиска

После того, как система определила намерение `search_products`, начинается работа с контекстом диалога.

### 1️⃣ **Извлечение характеристик из запроса**

**Файл:** `scripts/prompts/extraction/test_dialog_extraction.py` → класс `CharacteristicsExtractor`

**Функция:** `extract(query, context)`

**Процесс:**
1. **Кэширование:** Проверка кэша по hash (запрос + контекст)
2. **Формирование промпта:**
   - Базовый промпт: `dialog_extraction_prompt.txt` (245 строк правил)
   - Если есть контекст → добавление текста контекста: "Если в предыдущих данных уже есть поля, дополни их новыми значениями из текущего запроса."
3. **Запрос к YandexGPT:**
   - Модель: `yandexgpt/latest`
   - Temperature: `0.1`
   - Max tokens: `300`
4. **Парсинг JSON ответа:**
   - Удаление markdown разметки
   - Преобразование всех значений в строки
   - Сохранение в кэш (до 100 записей)

**Извлекаемые поля (13 основных + exclude_*):**
- `name` - Название товара
- `category` - Категория товара
- `material` - Материал
- `color` - Цвет
- `size` - Размер
- `purpose` - Назначение
- `style` - Стиль
- `room` - Помещение
- `occasion` - Повод/событие
- `design_details` - Детали дизайна
- `features` - Особые свойства
- `collection` - Коллекция
- `quantity` - Комплектность
- `exclude_color`, `exclude_material`, `exclude_size`, и т.д. - Поля исключений

**Особенности извлечения:**
- Приоритет "подарок" в `purpose` над другими назначениями
- Обработка синонимов для `occasion` ("день рождения" ↔ "др" ↔ "именины" ↔ "торжество")
- Извлечение формы предмета в `design_details` ("квадратный", "круглый")
- Извлечение эстетических характеристик в `features` ("красивый", "стильный")

---

### 2️⃣ **Определение типа запроса: новый или уточнение**

**Алгоритм принятия решения:**

#### Шаг 1: Приоритетная проверка маркеров наследования
```python
# Если есть "такой же [товар]" + новое название товара → принудительно новый запрос
has_inheritance_marker = any(marker in user_lower for marker in ['такой же', 'такая же', ...])
if has_inheritance_marker and new_name:
    is_new = True  # Новый запрос с наследованием
```

#### Шаг 2: Использование контекстного анализа
- Если `contextual_confidence >= 0.7` → используем результат контекстного анализа
- Иначе → fallback к `QueryIntentAnalyzer`

#### Шаг 3: Эвристическая проверка
- Проверка маркеров нового запроса: "еще", "другой товар", "не это", "не то"
- Проверка маркеров полной смены: "нет, забыл", "ошибся", "неправильно"
- Проверка семантической связи по `occasion`/`purpose`

#### Шаг 4: Комбинированная логика
**Приоритет уточнения при наличии контекста:**
- Если есть активный контекст И нет явных маркеров нового запроса → уточнение
- Если есть семантическая связь (совпадение `occasion`/`purpose`) → уточнение
- Если есть маркер полной смены → новый запрос
- Если есть явные маркеры нового запроса И нет семантической связи → новый запрос

---

### 3️⃣ **Наследование характеристик**

**Когда происходит:**
- Есть явные маркеры наследования: "такой же", "такая же", "в том же стиле", "в том же цвете"
- ИЛИ контекстный анализ определил `has_inheritance=true` И есть явные маркеры (двойная проверка)

**Наследуемые поля:**
- `color`, `style`, `material`, `room`, `occasion`, `purpose`
- `exclude_*` поля также наследуются

**Процесс:**
1. Сохранение наследуемых характеристик из текущего контекста
2. Очистка контекста (`context.clear()`)
3. Восстановление наследуемых характеристик в контекст
4. Извлечение характеристик из нового запроса
5. Объединение: новые значения перезаписывают наследуемые (C5)

**Пример:**
```
Контекст: {name: "кружка", color: "белый", style: "классический"}
Запрос: "такой же поднос"
→ Наследуются: {color: "белый", style: "классический"}
→ Извлекается: {name: "поднос"}
→ Результат: {name: "поднос", color: "белый", style: "классический"}
```

---

### 4️⃣ **Обновление контекста**

**Файл:** `scripts/prompts/extraction/test_dialog_extraction.py` → класс `DialogContext`

**Функция:** `update(new_fields, remove_empty, extractor)`

**Алгоритм обновления:**

#### 4.1. Обработка полей исключений (exclude_*)
- Сохранение значений для исключения
- Очистка полей при пустых значениях
- Накопление: "белая" → "красная" → "синяя" → `exclude_color: "белый, красный"` (C2)

#### 4.2. Специальная обработка occasion (проверка синонимов)
**ШАГ 1: Проверка по словарю**
- Использование `find_synonym()` из `text_normalization.py`
- Если новое значение - синоним текущего → сохраняется текущее значение

**ШАГ 2: Проверка через LLM (fallback)**
- Если не найдено в словаре → `extractor.check_synonym_llm()`
- Если LLM подтвердил синонимы → сохраняется текущее значение

**Пример:**
```
Контекст: {occasion: "день рождения"}
Запрос: "для именинника"
→ "именинник" является синонимом "день рождения" → сохраняется "день рождения"
```

#### 4.3. Обычные поля
- Сохранение значений в контекст
- Удаление полей при отрицании (если `remove_empty=True`)

#### 4.4. Сохранение полей между шагами (C10)
- `purpose` и `occasion` НЕ удаляются при отрицании
- Они сохраняются между шагами диалога
- Исключение: если явно отрицаны ("не для подарка") → удаляются

#### 4.5. Обработка отрицаний
- Проверка маркеров отрицания: "не", "нет", "не хочу", "вместо", "а", "но не"
- При отрицании:
  - Предыдущее значение → `exclude_*` (для `color`, `material`, `size`, `style`, `room`)
  - `design_details` и `features` → удаляются (не добавляются в `exclude_*`)
  - `purpose` и `occasion` → сохраняются (если не явно отрицаны)

**Пример накопления исключений (C2):**
```
Шаг 1: "белая ваза"
→ {color: "белый"}

Шаг 2: "нет, лучше красная"
→ {color: "красный", exclude_color: "белый"}

Шаг 3: "а может синяя"
→ {color: "синий", exclude_color: "белый, красный"}  # Накопление!
```

---

### 5️⃣ **Проверка достаточности данных**

**Функции проверки:**
- `has_name_or_category()` - есть ли `name` или `category`
- `has_characteristics()` - есть ли характеристики (material, color, size, и т.д.)
- `has_name()` - есть ли `name`
- `needs_clarification()` - нужны ли уточнения

**Логика проверки:**

#### A. Если есть `name`:
- Показывается подтверждение с перечнем всех полей
- Генерация: `CharacteristicsConfirmationGenerator.generate_confirmation(extracted_fields)`
- Или базовое форматирование: `_format_confirmation_message(extracted_fields)`

#### B. Если нет `name`/`category`:
- Генерация вопроса для уточнения запроса
- `generate_query_clarification_question(extracted_fields)`
- Использование `occasion`, `room`, `purpose` для формирования вопроса

#### C. Если нет характеристик (но есть `name`/`category`):
- Генерация вопроса для уточнения характеристик
- `generate_characteristics_clarification_question(extracted_fields)`
- Предложение конкретных характеристик в зависимости от типа товара

#### D. Если все данные есть:
- Возврат `ready_for_search`
- Показ кнопки "Начать поиск"

---

### 6️⃣ **Генерация ответов**

#### 6.1. Подтверждение характеристик

**Генератор:** `CharacteristicsConfirmationGenerator`

**Процесс:**
1. Запрос к LLM с промптом `confirmation_prompt.txt`
2. Если LLM вернул `None` → базовое форматирование через `_format_confirmation_message()`

**Формат сообщения:**
```
Я подготовил для вас поиск с такими характеристиками:
Товар: ваза
Категория: декор
Цвет: белый
Детали дизайна: не банальная

Правильно ли я описал ваши требования? Хотите ли вы что-то изменить или добавить?
```

**Тип результата:** `characteristics_confirmation` или `name_confirmation`

#### 6.2. Уточняющие вопросы

**Генератор:** `ClarificationQuestionGenerator`

**Типы вопросов:**

**A. Уточнение запроса (нет name/category):**
```
Какой товар вы хотите выбрать для свадьбы? Например, посуда, текстиль или декор?
```

**B. Уточнение характеристик (есть name/category, нет характеристик):**
```
Для более точного подбора посуды, уточните, пожалуйста:
- Материал (фарфор, стекло, керамика и т.д.)
- Цвет
- Размер или объем
- Назначение (для сервировки, подарок и т.д.)
```

**Тип результата:** `needs_clarification` или `needs_characteristics_clarification`

#### 6.3. Готовность к поиску

**Условие:** Есть `name` или `category` И пользователь подтвердил характеристики

**Тип результата:** `ready_for_search`

**Действие:** Показ кнопки "Начать поиск"

---

### 7️⃣ **Примеры работы с контекстом**

**Пример 1: Накопление характеристик**
```
Сообщение 1: "Хочу подарок для свадьбы"
→ Извлечение: {occasion: "свадьба", purpose: "подарочное"}
→ Контекст: {occasion: "свадьба", purpose: "подарочное"}

Сообщение 2: "белая кружка"
→ Извлечение: {name: "кружка", color: "белый"}
→ Обновление контекста: {name: "кружка", color: "белый", occasion: "свадьба", purpose: "подарочное"}
→ Ответ: "Вы ищите (Наименование: кружка, Цвет: белый, Повод: свадьба, Назначение: подарочное) - желаете что-то изменить?"
```

**Пример 2: Наследование характеристик**
```
Контекст: {name: "кружка", color: "белый", style: "классический"}
Запрос: "такой же поднос"
→ Определение: новый запрос с наследованием
→ Наследуются: {color: "белый", style: "классический"}
→ Извлекается: {name: "поднос"}
→ Обновление: {name: "поднос", color: "белый", style: "классический"}
→ Ответ: "Вы ищите (Наименование: поднос, Цвет: белый, Стиль: классический) - желаете что-то изменить?"
```

**Пример 3: Накопление исключений**
```
Контекст: {color: "белый"}
Запрос: "нет, лучше красная"
→ Извлечение: {color: "красный", exclude_color: "белый"}
→ Обновление: {color: "красный", exclude_color: "белый"}

Запрос: "а может синяя"
→ Извлечение: {color: "синий", exclude_color: "красный"}
→ Обновление: {color: "синий", exclude_color: "белый, красный"}  # Накопление!
```

**Пример 4: Сохранение purpose и occasion**
```
Контекст: {name: "ваза", purpose: "подарочное", occasion: "свадьба"}
Запрос: "белая"
→ Извлечение: {color: "белый"}
→ Обновление: {name: "ваза", color: "белый", purpose: "подарочное", occasion: "свадьба"}
→ purpose и occasion сохранились (C10)
```

**Пример 5: Обработка синонимов occasion**
```
Контекст: {occasion: "день рождения"}
Запрос: "для именинника"
→ Проверка синонимов: "именинник" ↔ "день рождения" (словарь)
→ Результат: {occasion: "день рождения"}  # Сохраняется текущее значение
```

---

### 8️⃣ **Кэширование**

**CharacteristicsExtractor:**
- Кэш до 100 записей
- Ключ: MD5 hash (запрос + контекст)
- Стратегия: удаление первых 20 записей при переполнении

**Оптимизация:**
- Промпт загружается один раз на уровне класса
- Результаты кэшируются для одинаковых запросов с одинаковым контекстом

---

### 9️⃣ **Обработка ошибок**

**Fallback механизмы:**
- Если API недоступен → возврат пустого словаря `{}`
- Если JSON не парсится → логирование и возврат пустого словаря
- Если ошибка при проверке синонимов через LLM → продолжение с обычной логикой

**Логирование:**
- Все ошибки логируются через `logger.error()`
- Результаты извлечения выводятся в консоль для отладки

---

## 🔄 Полный алгоритм работы

### 1️⃣ **Frontend: Инициализация виджета**

**Файл:** `frontend/src/components/ChatWidget.js`

**Процесс:**
1. Создание `session_id` с суффиксом `_vector` (например, `ab_test_1234567890_abc_vector`)
2. Установка WebSocket соединения: `ws://{backendUrl}/api/v1/ws/{session_id}`
3. Загрузка истории сообщений из `localStorage` (если есть)
4. Отображение приветственного сообщения и быстрых ответов

**Ключевые состояния:**
- `messages` - массив сообщений (user/assistant)
- `isTyping` - индикатор печати
- `connectionStatus` - статус WebSocket соединения

---

### 2️⃣ **Frontend: Отправка сообщения пользователя**

**Функция:** `handleSendMessage(messageContent)`

**Процесс:**
1. **Валидация:** Проверка, что сообщение не пустое
2. **Оптимистичное обновление UI:**
   - Создание `userMessage` с `id`, `type: "user"`, `content`, `timestamp`
   - Добавление в `messages` через `setMessages()`
   - Показ индикатора "печатает..." (`setIsTyping(true)`)
3. **Формирование WebSocket сообщения:**
   ```javascript
   {
     type: "user_message",
     content: "текст сообщения",
     session_id: session_id,
     message_metadata: { timestamp: "..." }
   }
   ```
4. **Отправка через WebSocket:** `sendMessageWithQueue(messageData)`
   - Сообщение ставится в очередь, если соединение не готово
   - Автоматическая отправка при восстановлении соединения

---

### 3️⃣ **Backend: Прием WebSocket сообщения**

**Файл:** `backend/app/api/websocket.py`

**Функция:** `websocket_handler(websocket, session_id, db)`

**Процесс:**
1. **Определение режима поиска:**
   ```python
   if session_id.endswith("_vector"):
       search_mode = "dialog_extraction"
   elif session_id.endswith("_mysql"):
       search_mode = "mysql"
   else:
       search_mode = "mysql"  # по умолчанию
   ```

2. **Создание/переиспользование сессии:**
   - Создание записи в PostgreSQL через `chat_service.create_session()`
   - Сохранение `user_ip`, `user_agent`

3. **Ожидание сообщений (цикл `while True`):**
   - Прием текста через `websocket.receive_text()` (таймаут 60 сек)
   - Обработка ping-pong для поддержания соединения
   - Парсинг JSON в `WebSocketMessage`

---

### 4️⃣ **Backend: Обработка команды `/clear_context`**

**Процесс:**
1. **Проверка наличия `pending_new_search_message`:**
   - Если есть → это подтверждение очистки, передается в `process_message`
   - Если нет → явная очистка контекста

2. **Явная очистка:**
   ```python
   dialog_extraction_service.clear_context(session_id, explicit_clear=True)
   ```
   - Полная очистка контекста и истории
   - Установка флага `explicitly_cleared = True`
   - Отправка подтверждения: "✅ Контекст очищен. Можете начать новый поиск."

---

### 5️⃣ **Backend: Сохранение сообщения в БД**

**Процесс:**
```python
user_message = ChatMessageCreate(
    message_type="user",
    content=ws_message.content,
    message_metadata=ws_message.message_metadata or {}
)
await chat_service.add_message(db, session_id, user_message)
```
- Сохранение в PostgreSQL для истории
- Используется для получения контекста в будущих запросах

---

### 6️⃣ **Backend: Обработка через Dialog Extraction Service**

**Файл:** `backend/app/services/dialog_extraction/dialog_extraction_service.py`

**Функция:** `process_message(session_id, user_message)`

**Алгоритм обработки:**

#### 6.1. Проверка таймаута контекста
- Если контекст истек (по умолчанию 5 минут) → очистка контекста

#### 6.2. Обновление активности
- `context.update_activity()` - обновление времени последней активности

#### 6.3. Проверка на подтверждение очистки контекста
- Если есть `pending_new_search_message` и сообщение - команда очистки:
  - Сохранение `pending_message`
  - Очистка контекста (без `explicit_clear`)
  - Рекурсивная обработка сохраненного сообщения

#### 6.4. Проверка на явную команду очистки
- Если сообщение содержит команду очистки ("очистить", "сбросить", и т.д.):
  - Очистка контекста с `explicit_clear=True`
  - Возврат сообщения об очистке

#### 6.5. **ПРИОРИТЕТ: Проверка на ответ на подтверждение характеристик**
- Если есть `pending_clarification`:
  - Передача сообщения в `DialogTester.process_message()`
  - `DialogTester` обрабатывает ответ как изменение характеристик
  - Возврат результата с обновленными характеристиками

#### 6.6. Проверка на новый поиск после завершенного поиска
- Если `search_completed = True`:
  - Проверка маркеров нового поиска ("ищу", "хочу", "найди", и т.д.)
  - Если есть маркеры или короткое сообщение (≤5 слов):
    - Сохранение в `pending_new_search_message`
    - Возврат запроса подтверждения: "У вас есть сохраненные характеристики. Очистить и начать новый поиск?"

#### 6.7. Проверка на маркеры нового поиска (обычная проверка)
- Если сообщение содержит маркеры нового поиска:
  - Если есть активный контекст → запрос подтверждения
  - Если нет контекста → очистка и продолжение

#### 6.8. Обработка через DialogTester
- Получение `DialogTester` для сессии (создается при первом обращении)
- Вызов `tester.process_message(user_message)`
- Обработка результата

---

### 7️⃣ **DialogTester: Обработка сообщения**

**Файл:** `scripts/prompts/extraction/test_dialog_extraction.py`

**Класс:** `DialogTester`

**Функция:** `process_message(user_message)`

**Алгоритм:**

#### 7.1. Проверка ожидаемого ответа
- Если есть `pending_clarification`:
  - Вызов `_process_clarification_response(user_message, pending_clarification)`
  - Обработка ответа на уточняющий вопрос или подтверждение

#### 7.2. Параллельный анализ запроса
- **Классификация:** `QueryClassifier.classify(user_message)`
  - Определение `intent`: `search_products`, `navigate`, `list_sections`, `text_only`
  - Извлечение `slots`: `keywords`, `item_name`, `price_min`, `price_max`, `color`, и т.д.
  - `confidence`: уверенность классификации (0.0-1.0)

- **Контекстный анализ:** `ContextualIntentAnalyzer.analyze(user_message, context, history)`
  - `is_new_query`: новый запрос или уточнение
  - `is_clarification`: уточнение предыдущего запроса
  - `is_ambiguous`: расплывчатый запрос
  - `has_inheritance`: наследование характеристик ("такой же товар")
  - `inherited_fields`: поля для наследования
  - `exclude_fields`: поля для исключения

#### 7.3. Обработка по типу интента

**A. `search_products` (поиск товаров):**

1. **Извлечение характеристик:**
   ```python
   extracted = await self.extractor.extract(user_message, self.context)
   ```
   - Извлечение 13 основных полей: `name`, `category`, `material`, `color`, `size`, `purpose`, `style`, `room`, `occasion`, `design_details`, `features`, `collection`, `quantity`
   - Извлечение полей исключений: `exclude_color`, `exclude_material`, и т.д.

2. **Обновление контекста:**
   ```python
   await self.context.update(extracted, remove_empty=True, extractor=self.extractor)
   ```
   - Накопление характеристик между сообщениями
   - Обработка отрицаний (добавление в `exclude_*`)
   - Проверка синонимов для `occasion` (словарь + LLM)
   - Сохранение `purpose` и `occasion` между шагами

3. **Определение достаточности данных:**
   - Если есть `name` → показывается подтверждение с перечнем полей
   - Если нет `name`/`category` → генерируется вопрос для уточнения запроса
   - Если нет характеристик → генерируется вопрос для уточнения характеристик
   - Если все данные есть → возвращается `ready_for_search`

4. **Генерация ответа:**
   - **Подтверждение характеристик:** `CharacteristicsConfirmationGenerator.generate_confirmation(extracted_fields)`
   - **Уточняющий вопрос:** `ClarificationQuestionGenerator.generate_question(...)`
   - **Подтверждение name:** `CharacteristicsExtractor.generate_name_confirmation_message(...)`

**B. `navigate` (навигация):**
- Извлечение `target_url` из slots
- Формирование объекта навигации

**C. `list_sections` (список разделов):**
- Загрузка карты сайта
- Форматирование списка разделов

**D. `text_only` (текстовый ответ):**
- Прямой вызов AI для генерации текстового ответа

#### 7.4. Формирование результата
```python
{
    "type": "ready_for_search" | "needs_clarification" | "characteristics_confirmation" | "name_confirmation" | ...,
    "message": "текст ответа",
    "extracted_fields": {...},
    "question": "уточняющий вопрос" (если есть),
    "suggested_options": [...] (если есть),
    ...
}
```

---

### 8️⃣ **Backend: Обработка результата DialogTester**

**Файл:** `backend/app/services/dialog_extraction/dialog_extraction_service.py`

**Процесс:**
1. **Определение типа результата:**
   - `ready_for_search` → готовность к поиску
   - `characteristics_confirmation` → подтверждение характеристик
   - `name_confirmation` → подтверждение name
   - `needs_clarification` → требуется уточнение
   - `needs_characteristics_clarification` → требуется уточнение характеристик

2. **Формирование ответа для клиента:**
   ```python
   {
       "type": "ai_response",
       "content": result.get("message") or result.get("question"),
       "session_id": session_id,
       "message_metadata": {
           "streaming": False,
           "complete": True,
           "result_type": result.get("type")
       },
       "extracted_fields": result.get("extracted_fields", {}),
       "show_search_button": result.get("show_search_button", False),
       "suggested_options": result.get("suggested_options", [])
   }
   ```

3. **Отправка через WebSocket:**
   ```python
   await send_session_message(session_id, formatted_message)
   ```

---

### 9️⃣ **Frontend: Получение ответа**

**Файл:** `frontend/src/components/ChatWidget.js`

**Обработчик:** `handleWebSocketMessage(message)`

**Процесс:**
1. **Парсинг JSON сообщения**
2. **Обработка типа `ai_response`:**
   - Если `metadata.streaming = true` → обновление streaming сообщения
   - Если `metadata.complete = true` → финализация сообщения
   - Если нет streaming → добавление нового сообщения

3. **Добавление сообщения в UI:**
   ```javascript
   const aiMessage = {
     id: uuidv4(),
     type: "assistant",
     content: data.content,
     product_cards: data.product_cards || null,
     navigation_info: data.navigation_info || null,
     extracted_fields: data.extracted_fields || null,
     show_search_button: data.show_search_button || false,
     suggested_options: data.suggested_options || [],
     timestamp: new Date()
   };
   setMessages(prev => [...prev, aiMessage]);
   ```

4. **Отображение:**
   - Текстовый ответ
   - Кнопка "Начать поиск" (если `show_search_button = true`)
   - Кнопка "Очистить" (если есть контекст)
   - Быстрые ответы (если есть `suggested_options`)

---

### 🔟 **Frontend: Запуск поиска**

**Функция:** `handleStartSearch()`

**Процесс:**
1. **Отправка команды поиска:**
   ```javascript
   {
     type: "start_search",
     session_id: session_id
   }
   ```

2. **Отображение сообщения:** "🔍 Начинаю поиск товаров по введенным параметрам..."

---

### 1️⃣1️⃣ **Backend: Обработка команды `start_search`**

**Файл:** `backend/app/api/websocket.py`

**Процесс:**
1. **Получение извлеченных характеристик:**
   ```python
   extracted_fields = dialog_extraction_service.get_extracted_fields(session_id)
   ```

2. **Выполнение поиска:**
   ```python
   product_cards, search_time, vector_score, bm25_score, warning_message = (
       await dialog_extraction_service.perform_search(session_id, limit=4, mysql_db_provider=mysql_db_provider)
   )
   ```

---

### 1️⃣2️⃣ **Backend: Выполнение поиска товаров**

**Файл:** `backend/app/services/dialog_extraction/dialog_extraction_service.py`

**Функция:** `perform_search(session_id, limit=4, mysql_db_provider)`

**Алгоритм поиска:**

#### 12.1. Получение контекста и извлеченных полей
```python
context = self.get_context(session_id)
extracted_name = context.extracted_fields.get("name", "").strip()
extracted_category = context.extracted_fields.get("category", "").strip()
extracted_purpose = context.extracted_fields.get("purpose", "").strip()
extracted_room = context.extracted_fields.get("room", "").strip()
extracted_occasion = context.extracted_fields.get("occasion", "").strip()
```

#### 12.2. Определение стратегии поиска

**A. Поиск по name (приоритет 1):**
- Если указан `name`:
  - Поиск только по `name` (без `category`)
  - Проверка наличия товаров с совпадением `name`
  - Если найдены → использование результатов

**B. Поиск по category (приоритет 2):**
- Если указана `category` и поиск по `name` не дал результатов:
  - Поиск только по `category` (без `name`)
  - Проверка наличия товаров из нужной категории
  - Если найдены → использование результатов

**C. Общий поиск (приоритет 3):**
- Если поиск по `name` и `category` не дал результатов:
  - Поиск по всем полям (`name`, `category`, `purpose`, `room`, `occasion`, и т.д.)

#### 12.3. Гибридный поиск (Qdrant + MySQL)

**Файл:** `scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py` → класс `FullCharacteristicsHybridSearch`

**Процесс:**

**A. Выбор коллекции Qdrant:**
- **`product_embeddings_name_category`** (базовая): если заполнены только `name` и `category`
- **`product_embeddings_extended`** (промежуточная): если заполнены `material`, `color`, `size`, `purpose`, `style`, `room`
- **`product_embeddings_comprehensive`** (комплексная): если заполнены `occasion`, `design_details`, `features`, `collection`, `quantity`

**B. Структурирование запроса:**
- Формирование структурированного текста из извлеченных полей
- Используются функции из `scripts/core/product_text_structure.py`:
  - `structure_product_text_basic()` - для базовой коллекции
  - `structure_product_text_extended()` - для промежуточной коллекции
  - `structure_product_text_comprehensive()` - для комплексной коллекции
- Формат: "Категория: {category}\nНаименование товара: {name}\nОсновные характеристики:\n- Материал: {material}..."

**C. Векторный поиск (Qdrant):**
- Генерация эмбеддинга запроса через `UniversalEmbeddingService`
  - Приоритетный метод: **YandexGPT** (256D)
  - Fallback: Sentence Transformers (312D) → OpenAI (1536D) → Hash (1536D)
- Поиск в Qdrant через API: `POST /collections/{collection_name}/points/search`
- Метрика расстояния: **Cosine similarity**
- Дедупликация по `product_id`
- Возврат top-N результатов с `vector_score` (уже нормализован в [0..1])

**D. BM25 поиск (MySQL):**
- Загрузка характеристик товаров из JSON (`batch_characteristics_from_sample.json`)
- Построение SQL запроса с `MATCH AGAINST` по полю `structured_text`
- Нормализация BM25 score к [0..1]
- Применение правил релевантности:
  - Проверка соответствия ключевых слов названию
  - Категориальная релевантность
  - Буст/штраф для наборов ("набор", "коллекция", "комплект", "сервиз")
- Фильтрация товаров с score < 0.05

**E. Семантическая фильтрация BM25 результатов:**
- Для каждого BM25 результата:
  - Генерация эмбеддинга товара из `structured_text`
  - Генерация эмбеддинга запроса
  - Вычисление косинусного сходства через `_cosine_similarity()`
- Фильтрация по порогу (по умолчанию 0.6)
- **Fallback уровень 1:** если после фильтрации осталось < 30% результатов → используется более мягкий порог (0.4)

**F. Объединение результатов (Hybrid):**
- Нормализация scores к [0..1]:
  - `vector_score` уже в [0..1] (из Qdrant)
  - `bm25_score` нормализуется: `score / max_score`
- Создание словаря `product_id → результаты`
- Добавление векторных результатов
- Добавление/объединение BM25 результатов (если товар уже есть в словаре - добавляется BM25 score)
- Вычисление финального score:
  ```python
  final_score = vector_weight × vector_score + bm25_weight × bm25_score
  # По умолчанию: vector_weight=0.7, bm25_weight=0.3
  ```
- Применение `exclude_*` фильтров (исключение товаров по `exclude_color`, `exclude_material`, и т.д.)
- Сортировка по `final_score` и возврат top-N результатов

**G. Fallback уровень 2:**
- Если после merge нет результатов → повторный поиск без фильтров
- Используется более мягкий порог семантической фильтрации

#### 12.4. Определение динамического лимита

**Если есть товары с BM25=1.0:**
- `display_limit = 10` (вместо стандартного `limit = 4`)
- Показываем до 10 товаров с BM25=1.0

**Иначе:**
- `display_limit = limit` (обычно 4)

#### 12.5. Получение полных данных из MySQL

**Процесс:**
1. Сбор `product_ids` из результатов поиска (до `display_limit`)
2. SQL запрос к MySQL для получения полных данных:
   - `id`, `name`, `price`, `url`, `image_url_small`, `color`, `category`
3. Объединение данных из Qdrant и MySQL

#### 12.6. Фильтрация результатов

**A. Проверка соответствия name:**
- `_check_name_match(extracted_name, product_name)`
- Поддержка синонимов ("чашка" ↔ "кружка")
- Поддержка частичных совпадений
- Специальная обработка "набор", "коллекция", "комплект", "сервиз"

**B. Проверка соответствия category:**
- `_check_category_match(extracted_category, product_category)`
- Поддержка иерархии категорий (подкатегории → основные категории)
- Поддержка синонимов категорий

**C. Разделение на группы:**
- `exact_match_cards` - товары с точным совпадением `name`
- `alternative_cards` - товары из той же категории, но без точного совпадения `name`
- `category_alternative_cards` - товары из других категорий

#### 12.7. Семантическая фильтрация результатов поиска

**Применяется в `dialog_extraction_service.py` для `alternative_cards` и `category_alternative_cards`:**
- Генерация эмбеддингов для запроса и товаров через `UniversalEmbeddingService`
- Вычисление косинусного сходства через `_cosine_similarity()`
- Фильтрация по порогу `similarity_threshold = 0.5`
- Используется для улучшения релевантности альтернативных товаров

**Примечание:** Это дополнительная фильтрация после гибридного поиска. Семантическая фильтрация BM25 результатов выполняется внутри `FullCharacteristicsHybridSearch` (см. раздел 12.3.E).

#### 12.8. Определение финальных результатов

**Приоритет отображения:**
1. `exact_match_cards` (если есть)
2. `alternative_cards` (если нет `exact_match_cards`)
3. `category_alternative_cards` (если нет `exact_match_cards` и `alternative_cards`)

**Применение лимита:**
- Если есть товары с BM25=1.0 → показываем до 10
- Иначе → показываем до `limit` (обычно 4)

#### 12.9. Формирование предупреждающих сообщений

**Если используются `alternative_cards`:**
```
"Точного совпадения по запросу '{name}' не найдено. 
Можем предложить следующие товары из категории '{category}':"
```

**Если используются `category_alternative_cards`:**
```
"Точного совпадения по запросу '{name}' в категории '{category}' не найдено. 
Можем предложить следующие семантически близкие товары:"
```

#### 12.10. Установка флага завершения поиска
```python
context.search_completed = True
```

---

### 1️⃣3️⃣ **Backend: Формирование ответа с результатами**

**Процесс:**
1. **Формирование текстового ответа:**
   - Если есть `warning_message` → включение в текст
   - Иначе → стандартное сообщение о результатах

2. **Формирование `AIResponse`:**
   ```python
   AIResponse(
       text=ai_text,
       product_cards=product_cards,
       search_time=search_time,
       vector_score=avg_vector_score,
       bm25_score=avg_bm25_score
   )
   ```

3. **Отправка через WebSocket:**
   ```python
   msg = format_ai_message(
       ai_text, session_id, product_cards_out, None, metrics=metrics
   )
   await send_session_message(session_id, msg)
   ```

---

### 1️⃣4️⃣ **Frontend: Отображение результатов**

**Процесс:**
1. **Получение сообщения типа `ai_response`**
2. **Добавление в UI:**
   - Текстовый ответ
   - Карточки товаров (до 20 на frontend)
   - Метрики поиска (Vector Score, BM25 Score, время поиска)

3. **Отображение карточек товаров:**
   - Изображение
   - Название
   - Цена
   - Кнопка "Посмотреть"
   - Метрики (Vector Score, BM25 Score)

---

## 🔄 Цикл диалога

### Пример полного цикла:

1. **Пользователь:** "Хочу красивую вазу, но чтобы не банальная"
   - Извлечение: `{name: "ваза", design_details: "не банальная"}`
   - Ответ: "Я подготовил для вас поиск с такими характеристиками: Товар: ваза, Детали дизайна: не банальная. Правильно ли я описал ваши требования?"

2. **Пользователь:** "да, все верно"
   - Обработка: подтверждение характеристик
   - Ответ: "Готово к поиску. Нажмите кнопку 'Начать поиск'."

3. **Пользователь:** Нажимает "Начать поиск"
   - Выполнение поиска
   - Результаты: до 10 ваз (если есть с BM25=1.0)

4. **Пользователь:** "нет, пусть будут аксессуары"
   - Обработка: изменение характеристик (не новый поиск!)
   - Извлечение: `{category: "аксессуары"}`
   - Обновление контекста: `{name: "ваза", category: "аксессуары", design_details: "не банальная"}`
   - Ответ: "Я подготовил для вас поиск с такими характеристиками: Товар: ваза, Категория: аксессуары, Детали дизайна: не банальная. Правильно ли я описал ваши требования?"

---

## 🎯 Ключевые особенности

### 1. Накопление контекста
- Характеристики накапливаются между сообщениями
- Поддержка отрицаний через `exclude_*` поля
- Сохранение `purpose` и `occasion` между шагами

### 2. Приоритет обработки
1. Ответ на подтверждение (`pending_clarification`)
2. Новый поиск после завершенного (`search_completed`)
3. Обычная обработка через `DialogTester`

### 3. Динамический лимит результатов
- Если есть товары с BM25=1.0 → показываем до 10
- Иначе → показываем до 4 (стандартный лимит)

### 4. Трехуровневая система результатов
- `exact_match_cards` - точные совпадения
- `alternative_cards` - альтернативы из той же категории
- `category_alternative_cards` - альтернативы из других категорий

### 5. Гибридный поиск
- Объединение векторного (Qdrant) и BM25 (MySQL) поиска
- Веса по умолчанию: 70% векторный, 30% BM25
- Автоматический выбор коллекции Qdrant в зависимости от полноты характеристик
- Семантическая фильтрация BM25 результатов с fallback механизмами
- Подробнее см. раздел "🔍 Векторный и гибридный поиск"

---

## 📊 Схема потока данных

```
┌─────────────┐
│  Пользователь │
└──────┬───────┘
       │ Ввод сообщения
       ▼
┌─────────────────┐
│  ChatWidget.js   │
│ handleSendMessage│
└──────┬──────────┘
       │ WebSocket.send()
       ▼
┌─────────────────┐
│  WebSocket API   │
│ /api/v1/ws/{id}  │
└──────┬──────────┘
       │ websocket_handler()
       ▼
┌──────────────────────┐
│ DialogExtractionService│
│   process_message()   │
└──────┬───────────────┘
       │
       ├─→ Проверка pending_clarification
       ├─→ Проверка search_completed
       ├─→ Проверка нового поиска
       │
       ▼
┌─────────────────┐
│  DialogTester   │
│ process_message │
└──────┬──────────┘
       │
       ├─→ QueryClassifier.classify()
       ├─→ ContextualIntentAnalyzer.analyze()
       ├─→ CharacteristicsExtractor.extract()
       ├─→ DialogContext.update()
       │
       ▼
┌─────────────────┐
│  Результат      │
│ (confirmation/  │
│  ready_for_     │
│  search/...)    │
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│  perform_search │
│  (если ready)   │
└──────┬──────────┘
       │
       ├─→ Qdrant (векторный поиск)
       ├─→ MySQL (BM25 поиск)
       ├─→ Фильтрация по name/category
       ├─→ Семантическая фильтрация
       │
       ▼
┌─────────────────┐
│  ProductCards   │
│  (до 10 если    │
│   BM25=1.0)      │
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│  WebSocket      │
│  (отправка)     │
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│  ChatWidget.js  │
│  (отображение)  │
└──────┬──────────┘
       │
       ▼
┌─────────────┐
│  Пользователь │
│  (видит      │
│   результаты)│
└─────────────┘
```

---

## 🔑 Ключевые компоненты

### Frontend:
- **ChatWidget.js** - основной компонент виджета
- **ChatWindow.js** - окно чата
- **MessageList.js** - список сообщений
- **useWebSocket.js** - хук для WebSocket соединения

### Backend:
- **websocket.py** - обработчик WebSocket соединений
- **dialog_extraction_service.py** - сервис диалогового извлечения
- **dialog_context.py** - контекст диалога
- **DialogTester** - тестер диалогового извлечения (из scripts)

### Базы данных:
- **PostgreSQL** - история чатов, сессии, сообщения
- **MySQL** - каталог товаров для поиска
- **Qdrant** - векторное хранилище для семантического поиска

---

## ⚡ Оптимизации

1. **Кэширование промптов** - загрузка один раз на уровне класса
2. **Кэширование результатов LLM** - до 100-200 записей
3. **Параллельное выполнение** - классификация и контекстный анализ параллельно
4. **Очередь сообщений** - автоматическая отправка при восстановлении соединения
5. **Оптимистичное обновление UI** - сообщение показывается сразу
6. **Динамический лимит** - до 10 товаров при BM25=1.0

---

## 📝 Типы ответов

1. **Подтверждение характеристик** - запрос подтверждения перед поиском
2. **Уточняющий вопрос** - вопрос для получения недостающих данных
3. **Готовность к поиску** - все данные собраны, можно искать
4. **Результаты поиска** - текст + карточки товаров
5. **Ошибка** - сообщение об ошибке

---

## 🎯 Особенности режима Dialog Extraction

1. **Накопление контекста** - характеристики сохраняются между сообщениями
2. **Подтверждение перед поиском** - пользователь подтверждает характеристики
3. **Уточняющие вопросы** - система задает вопросы для получения данных
4. **Гибридный поиск** - векторный + BM25 для лучшей релевантности
5. **Семантическая фильтрация** - улучшение релевантности альтернативных товаров
6. **Динамический лимит** - до 10 товаров при BM25=1.0

