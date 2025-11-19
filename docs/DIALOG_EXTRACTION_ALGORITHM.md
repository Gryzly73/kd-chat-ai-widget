# 🗣️ Алгоритм диалогового извлечения характеристик (Dialog Extraction)

## ⚠️ Важное примечание

> **Этот документ описывает тестовый скрипт** `test_dialog_extraction.py`, который используется для разработки и тестирования диалогового извлечения характеристик.
> 
> **Для production реализации** см. [RIGHT_WIDGET_ALGORITHM.md](./RIGHT_WIDGET_ALGORITHM.md), который описывает работу правого виджета в режиме Dialog Extraction (сессии с суффиксом `_vector`).
> 
> **Связь:** Тестовый скрипт использует ту же логику, что и production реализация, но работает в терминале и полезен для разработки и отладки.

---

## 📋 Общая схема

Скрипт `test_dialog_extraction.py` предназначен для тестирования и демонстрации диалогового извлечения характеристик товаров из запросов пользователя с накоплением контекста между сообщениями.

**Основные возможности:**
- Классификация намерений пользователя (поиск товаров, навигация, текстовый ответ)
- Извлечение характеристик товара через LLM с учетом контекста диалога
- Управление контекстом диалога (накопление, наследование, очистка)
- Генерация уточняющих вопросов
- Подтверждение характеристик перед поиском
- Интеграция с гибридным поиском товаров

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py)

---

## 🔗 Цепочка вызовов функций

### 1️⃣ **Точка входа: DialogTester.process_message()**

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) (строки 2871-3863)

**Основной алгоритм обработки сообщения:**

1. **Проверка ожидаемого ответа:** Если есть `pending_clarification` (ожидаемый ответ на уточняющий вопрос), вызывается `_process_clarification_response()` для обработки ответа пользователя.

2. **Параллельный анализ запроса:**
   - `QueryClassifier.classify()` - классификация намерения пользователя
   - `ContextualIntentAnalyzer.analyze()` - контекстный анализ (если есть активный контекст)

3. **Определение intent:** На основе результатов классификации определяется тип запроса:
   - `search_products` - поиск товаров
   - `navigate` - навигация по сайту
   - `list_sections` - список разделов
   - `text_only` - текстовый ответ

4. **Обработка поиска товаров:** Если `intent == "search_products"`:
   - Вызывается `CharacteristicsExtractor.extract()` для извлечения характеристик
   - Вызывается `DialogContext.update()` для обновления контекста
   - Определяется достаточность данных для поиска

5. **Генерация ответа:** В зависимости от наличия данных:
   - Если есть `name` → показывается подтверждение с перечнем полей
   - Если нет `name`/`category` → генерируется вопрос для уточнения запроса
   - Если нет характеристик → генерируется вопрос для уточнения характеристик
   - Если все данные есть → возвращается `ready_for_search`

---

### 2️⃣ **Классификация запросов: QueryClassifier**

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → класс `QueryClassifier` (строки 264-383)

**Функция:** `classify(query: str) -> Dict[str, Any]`

**Процесс:**
1. Проверка кэша результатов (по MD5 hash запроса)
2. Загрузка промпта классификации из файла (кэшируется на уровне класса)
3. Запрос к YandexGPT API с промптом и запросом пользователя
4. Парсинг JSON ответа (очистка от markdown разметки)
5. Сохранение результата в кэш (до 100 записей)

**Промпт:** [`scripts/prompts/prompts/classification_prompt.txt`](../scripts/prompts/prompts/classification_prompt.txt)

**Результат:**
- `intent`: Тип намерения (search_products, navigate, list_sections, text_only)
- `slots`: Извлеченные слоты (keywords, item_name, price_min, price_max, color, limit)
- `confidence`: Уверенность классификации (0.0-1.0)

---

### 3️⃣ **Контекстный анализ: ContextualIntentAnalyzer**

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → класс `ContextualIntentAnalyzer` (строки 839-1009)

**Функция:** `analyze(current_query, context, conversation_history) -> Dict[str, Any]`

**Процесс:**
1. Проверка кэша результатов (по hash запроса + контекста + истории)
2. Формирование промпта с контекстом диалога и историей сообщений
3. Запрос к YandexGPT API для анализа запроса в контексте
4. Парсинг JSON ответа
5. Сохранение результата в кэш (до 50 записей)

**Промпт:** [`scripts/prompts/prompts/contextual_analysis_prompt.txt`](../scripts/prompts/prompts/contextual_analysis_prompt.txt)

**Результат:**
- `intent`: Тип намерения в контексте
- `is_new_query`: Является ли запрос новым (требует очистки контекста)
- `is_clarification`: Является ли запрос уточнением предыдущего
- `is_ambiguous`: Расплывчатый ли запрос (требует уточнения)
- `has_inheritance`: Есть ли наследование характеристик ("такой же товар")
- `inherited_fields`: Список полей для наследования
- `exclude_fields`: Список полей для исключения
- `should_accumulate_exclude`: Нужно ли накапливать exclude_* поля
- `is_full_reset`: Требуется ли полная очистка контекста
- `is_product_question`: Является ли запрос вопросом о товаре
- `confidence`: Уверенность анализа (0.0-1.0)
- `reason`: Причина решения

**Назначение:** Определяет, является ли запрос новым или уточнением предыдущего, с учетом контекста диалога и истории сообщений.

---

### 4️⃣ **Извлечение характеристик: CharacteristicsExtractor**

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → класс `CharacteristicsExtractor` (строки 1012-1449)

**Функция:** `extract(query: str, context: Optional[DialogContext]) -> Dict[str, str]`

**Процесс:**
1. Проверка кэша результатов (по hash запроса + контекста)
2. Формирование промпта с контекстом (если есть предыдущие данные)
3. Запрос к YandexGPT API для извлечения характеристик
4. Парсинг JSON ответа (очистка от markdown, преобразование в строки)
5. Сохранение результата в кэш (до 100 записей)

**Промпт:** [`scripts/prompts/prompts/dialog_extraction_prompt.txt`](../scripts/prompts/prompts/dialog_extraction_prompt.txt) (245 строк с детальными правилами)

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

**Особенности:**
- Учитывает контекст предыдущих сообщений для накопления характеристик
- Поддерживает поля исключений для обработки отрицаний
- Использует тот же промпт, что и векторный поиск (согласованность)

**Дополнительная функция:** `check_synonym_llm(word1, word2) -> bool` - проверка синонимов через LLM (строки 1160-1245)

---

### 5️⃣ **Обновление контекста: DialogContext**

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → класс `DialogContext` (строки 61-261)

**Функция:** `update(new_fields: Dict[str, str], remove_empty: bool, extractor) -> None`

**Процесс обновления:**

1. **Обработка полей исключений (exclude_*):**
   - Сохранение значений для исключения
   - Очистка полей при пустых значениях

2. **Специальная обработка occasion (проверка синонимов):**
   - ШАГ 1: Проверка по словарю синонимов через `find_synonym()` из `text_normalization.py`
   - ШАГ 2: Если не найдено в словаре - проверка через LLM через `extractor.check_synonym_llm()`
   - Если значения являются синонимами - сохраняется текущее значение

3. **Обычные поля:**
   - Сохранение значений в контекст
   - Удаление полей при отрицании (если `remove_empty=True`)

4. **Сохранение полей между шагами:**
   - `purpose` и `occasion` НЕ удаляются при отрицании (C10)
   - Они сохраняются между шагами диалога

**Вспомогательные функции:**
- `get_context_text()` - получение текстового представления контекста для промпта
- `has_name_or_category()` - проверка наличия name или category
- `has_characteristics()` - проверка наличия характеристик
- `has_name()` - проверка наличия name
- `clear()` - очистка контекста
- `add_to_history()` - добавление сообщения в историю диалога
- `get_recent_history()` - получение последних N сообщений
- `get_history_text()` - получение текстового представления истории

**Вспомогательный файл:** [`scripts/prompts/extraction/text_normalization.py`](../scripts/prompts/extraction/text_normalization.py) → функции `find_synonym()`, `normalize_text()`, словарь `SYNONYMS_DICT`

---

### 6️⃣ **Обработка ответов на уточняющие вопросы**

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → `DialogTester._process_clarification_response()` (строки 1898-2284)

**Типы обработки:**

1. **Подтверждение name (`_process_name_confirmation_response`):**
   - Определение типа ответа (подтверждение, изменение, добавление)
   - Если подтверждение → готовность к поиску
   - Если изменение → извлечение новых характеристик и обновление контекста
   - Проверка на информационные вопросы (обработка как новый запрос)
   - Обработка маркеров наследования ("такой же товар")
   - Обработка расплывчатых запросов ("что-то еще красивое")

2. **Подтверждение характеристик (`_process_confirmation_response`):**
   - Аналогичная логика для подтверждения характеристик
   - Накопление exclude_* полей при изменении характеристик (C2)

3. **Уточнение запроса (query_clarification):**
   - Обработка ответа на вопрос о name/category
   - Извлечение характеристик из ответа

4. **Уточнение характеристик (characteristics_clarification):**
   - Обработка ответа на вопрос о характеристиках
   - Извлечение характеристик с учетом контекста
   - Обработка отрицаний и коротких ответов

**Особенности:**
- Проверка маркеров полной смены запроса ("нет, забыл", "ошибся")
- Проверка маркеров нового запроса ("ищу", "хочу", "найди")
- Обработка коротких ответов (1-3 слова) как характеристик
- Проверка расплывчатых ответов ("что-то", "что-нибудь")

---

### 7️⃣ **Генерация вопросов и подтверждений**

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → класс `CharacteristicsExtractor` (строки 1247-1361)

**Функции генерации:**

1. **`generate_query_clarification_question()`** - Генерация вопроса для уточнения запроса (когда нет name/category)
   - Использует `occasion`, `room`, `purpose` для формирования вопроса
   - Предлагает указать тип товара или конкретное наименование

2. **`generate_characteristics_clarification_question()`** - Генерация вопроса для уточнения характеристик (когда есть name/category, но нет характеристик)
   - Предлагает конкретные характеристики в зависимости от типа товара
   - Для посуды: материал, цвет, размер, назначение
   - Для текстиля: материал, цвет, размер, назначение

3. **`generate_name_confirmation_message()`** - Генерация сообщения подтверждения с перечнем полей (когда распознан name)
   - Формирует список всех распознанных полей
   - Предлагает изменить или добавить характеристики

4. **`generate_post_search_clarification_question()`** - Генерация вопроса для уточнения характеристик после результата поиска

**Вспомогательные классы:**

- **`ClarificationQuestionGenerator`** - Генератор уточняющих вопросов через LLM (строки 386-509)
  - Промпт: [`scripts/prompts/prompts/clarification_question_prompt.txt`](../scripts/prompts/prompts/clarification_question_prompt.txt)
  - Функция: `generate_question(current_query, context, confidence)`

- **`CharacteristicsConfirmationGenerator`** - Генератор сообщений для подтверждения характеристик через LLM (строки 512-616)
  - Промпт: [`scripts/prompts/prompts/confirmation_prompt.txt`](../scripts/prompts/prompts/confirmation_prompt.txt)
  - Функция: `generate_confirmation(extracted_fields)`

---

### 8️⃣ **Анализ уточнений: ClarificationAnalyzer**

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → класс `ClarificationAnalyzer` (строки 619-724)

**Функция:** `analyze_clarification(current_query, context) -> Tuple[bool, float, str, Optional[str]]`

**Процесс:**
1. Формирование промпта с контекстом
2. Запрос к YandexGPT API для анализа уточнения
3. Парсинг JSON ответа

**Промпт:** [`scripts/prompts/prompts/clarification_analysis_prompt.txt`](../scripts/prompts/prompts/clarification_analysis_prompt.txt)

**Результат:**
- `is_clarification`: Является ли запрос уточнением
- `confidence`: Уверенность анализа (0.0-1.0)
- `reason`: Причина решения
- `clarifies_field`: Какое поле уточняется (если известно)

**Назначение:** Определяет, является ли запрос уточнением к предыдущему поиску товаров.

---

### 9️⃣ **Анализ намерения: QueryIntentAnalyzer**

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → класс `QueryIntentAnalyzer` (строки 727-836)

**Функция:** `analyze(current_query, previous_context) -> Tuple[bool, float, str]`

**Процесс:**
1. Формирование промпта с предыдущим контекстом
2. Запрос к YandexGPT API для анализа намерения
3. Парсинг JSON ответа

**Промпт:** [`scripts/prompts/prompts/query_intent_analysis_prompt.txt`](../scripts/prompts/prompts/query_intent_analysis_prompt.txt)

**Результат:**
- `is_new_query`: Является ли запрос новым
- `confidence`: Уверенность анализа (0.0-1.0)
- `reason`: Причина решения

**Назначение:** Определяет, является ли запрос новым или уточнением предыдущего запроса.

---

### 🔟 **Выполнение поиска: DialogTester.perform_search()**

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → класс `DialogTester` (строки 1611-1639)

**Функция:** `perform_search(extracted_fields: Dict[str, str], limit: int = 5) -> Optional[Dict[str, Any]]`

**Процесс:**
1. Получение экземпляра поисковика через `_get_searcher()` (кэшируется)
2. Вызов `FullCharacteristicsHybridSearch.search()` с параметром `external_characteristics`
3. Возврат результатов поиска

**Используемый класс:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → `FullCharacteristicsHybridSearch`

**Дополнительные функции:**
- `format_search_results_for_file()` - форматирование результатов для сохранения в файл (строки 1641-1751)
- `format_search_results_for_terminal()` - форматирование результатов для вывода в терминал (строки 1753-1800)
- `save_search_results_to_file_async()` - сохранение результатов в JSON файл (строки 1802-1867)

**Особенности:**
- Передает извлеченные характеристики напрямую в поисковик (без повторного извлечения)
- Использует гибридный поиск (векторный + BM25)
- Результаты автоматически сохраняются в JSON файлы

---

## 📊 Схема диалога

**Пример полного диалога:**

1. **Пользователь:** "хочу подарок для свадьбы"
   - Классификация: `intent = "search_products"`
   - Извлечение: `{occasion: "свадьба", purpose: "подарочное"}`
   - Проверка: `has_name_or_category = False`
   - Ответ: "Какой тип товара Вас интересует? Посуда, текстиль или декор?"

2. **Пользователь:** "посуда"
   - Извлечение: `{category: "посуда"}`
   - Контекст: `{occasion: "свадьба", purpose: "подарочное", category: "посуда"}`
   - Проверка: `has_name_or_category = True`, `has_characteristics = False`
   - Ответ: "Для более точного подбора посуды, уточните: материал, цвет, размер..."

3. **Пользователь:** "белая кружка с золотой каемкой"
   - Извлечение: `{name: "кружка", color: "белый", design_details: "золотая каемка"}`
   - Контекст: накопление всех полей
   - Проверка: `has_name = True`
   - Ответ: "Вы ищите (Наименование: кружка, Категория: посуда, Цвет: белый, Детали дизайна: золотая каемка, Повод: свадьба, Назначение: подарочное) - желаете что-то изменить?"

4. **Пользователь:** "да, все верно"
   - Обработка: подтверждение характеристик
   - Ответ: "Готово к поиску! Нажмите Tab для запуска поиска"

5. **Пользователь:** Tab (или команда 'search')
   - Выполнение: `perform_search(extracted_fields)`
   - Результат: Список товаров с метриками поиска

---

## 🔄 Управление контекстом

### **Накопление характеристик**

Контекст накапливает характеристики между сообщениями:

- **Сообщение 1:** "хочу подарок для свадьбы"
  - Контекст: `{occasion: "свадьба", purpose: "подарочное"}`

- **Сообщение 2:** "белая кружка"
  - Контекст: `{name: "кружка", color: "белый", occasion: "свадьба", purpose: "подарочное"}`

### **Наследование характеристик**

При новом запросе с маркером "такой же":

- **Предыдущий контекст:** `{name: "кружка", color: "белый", style: "классический"}`
- **Новый запрос:** "такой же поднос"
- **Наследуются:** `color`, `style`, `occasion`, `purpose`
- **НЕ наследуется:** `name` (новое значение)

**Логика наследования:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) (строки 3453-3516)

### **Обработка отрицаний**

- **Запрос:** "не белая, а красная"
- **Извлечение:** `{color: "красный", exclude_color: "белый"}`
- **При обновлении контекста:**
  - `color` обновляется на "красный"
  - `exclude_color` накапливается: "белый"

### **Накопление exclude_* полей (C2)**

При изменении характеристики предыдущее значение добавляется в exclude_*:

- **Текущий контекст:** `{color: "белый"}`
- **Новый запрос:** "красная"
- **Результат:** `{color: "красный", exclude_color: "белый"}`

---

## ⚙️ Оптимизации

### **1. Кэширование промптов**

Промпты загружаются один раз на уровне класса и переиспользуются между экземплярами.

### **2. Кэширование результатов**

- **Классификация:** Кэш до 100 записей (MD5 hash запроса)
- **Контекстный анализ:** Кэш до 50 записей (hash запроса + контекста)
- **Извлечение:** Кэш до 100 записей (hash запроса + контекста)
- **Проверка синонимов:** Кэш до 200 записей (пара слов)

### **3. Параллельное выполнение**

Классификация и контекстный анализ выполняются параллельно через `asyncio.gather()` для ускорения обработки.

### **4. Асинхронные HTTP запросы**

Все запросы к YandexGPT API выполняются через `asyncio.to_thread()` для неблокирующего выполнения.

---

## 📚 Связанные файлы проекта

### Основные файлы:

1. **Основной скрипт:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) (4229 строк)
2. **Нормализация текста:** [`scripts/prompts/extraction/text_normalization.py`](../scripts/prompts/extraction/text_normalization.py)
   - Функции: `normalize_text()`, `find_synonym()`, `expand_keywords_with_synonyms()`, `check_keywords_fuzzy()`, `fuzzy_match_words()`
   - Словарь: `SYNONYMS_DICT`

### Промпты:

3. **Классификация:** [`scripts/prompts/prompts/classification_prompt.txt`](../scripts/prompts/prompts/classification_prompt.txt)
4. **Извлечение характеристик:** [`scripts/prompts/prompts/dialog_extraction_prompt.txt`](../scripts/prompts/prompts/dialog_extraction_prompt.txt) (245 строк)
5. **Контекстный анализ:** [`scripts/prompts/prompts/contextual_analysis_prompt.txt`](../scripts/prompts/prompts/contextual_analysis_prompt.txt)
6. **Анализ уточнений:** [`scripts/prompts/prompts/clarification_analysis_prompt.txt`](../scripts/prompts/prompts/clarification_analysis_prompt.txt)
7. **Генерация вопросов:** [`scripts/prompts/prompts/clarification_question_prompt.txt`](../scripts/prompts/prompts/clarification_question_prompt.txt)
8. **Подтверждение:** [`scripts/prompts/prompts/confirmation_prompt.txt`](../scripts/prompts/prompts/confirmation_prompt.txt)
9. **Проверка синонимов:** [`scripts/prompts/prompts/synonym_check_prompt.txt`](../scripts/prompts/prompts/synonym_check_prompt.txt)
10. **Анализ намерения:** [`scripts/prompts/prompts/query_intent_analysis_prompt.txt`](../scripts/prompts/prompts/query_intent_analysis_prompt.txt)

### Интеграция с поиском:

11. **Гибридный поиск:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → `FullCharacteristicsHybridSearch`

---

## 🎯 Режимы работы

### **1. Интерактивный режим**

```bash
python scripts/prompts/extraction/test_dialog_extraction.py
```

**Команды:**
- Ввод запроса - обработка сообщения
- `Tab` или `search` - запуск поиска
- `clear` - очистка контекста
- `context` - показать текущий контекст
- `quit` или `exit` - выход

### **2. Одиночный запрос**

```bash
python scripts/prompts/extraction/test_dialog_extraction.py --query "хочу подарок для свадьбы"
```

### **3. Пакетный режим**

```bash
python scripts/prompts/extraction/test_dialog_extraction.py --file queries.json --output results.json --auto-search
```

**Параметры:**
- `--file` - JSON файл с массивом запросов
- `--output` - файл для сохранения результатов
- `--keep-context` - сохранять контекст между запросами
- `--auto-search` - автоматически выполнять поиск при `ready_for_search`
- `--search-limit` - количество результатов поиска (по умолчанию: 5)

---

## 📝 Примечания

- **Контекст диалога:** Характеристики накапливаются между сообщениями для естественного диалога
- **Обработка отрицаний:** Поддерживаются поля исключений (`exclude_*`) и удаление полей при отрицании
- **Проверка синонимов:** Для `occasion` используется двухуровневая проверка (словарь + LLM)
- **Сохранение полей:** `purpose` и `occasion` сохраняются между шагами (C10)
- **Наследование:** При новом запросе с маркером "такой же" наследуются характеристики предыдущего товара
- **Кэширование:** Все LLM запросы кэшируются для оптимизации производительности
- **Параллельность:** Классификация и контекстный анализ выполняются параллельно

---

## 🔗 Связь с векторным поиском

Скрипт `test_dialog_extraction.py` использует тот же промпт извлечения характеристик (`dialog_extraction_prompt.txt`), что и векторный поиск, обеспечивая согласованность извлечения характеристик между тестовым скриптом и основным приложением.

**Интеграция:**
- Извлеченные характеристики передаются в `FullCharacteristicsHybridSearch` через параметр `external_characteristics`
- Это позволяет тестировать извлечение характеристик независимо от основного приложения
- Результаты поиска форматируются и сохраняются в JSON файлы для анализа
