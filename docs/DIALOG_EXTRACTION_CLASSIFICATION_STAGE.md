# 🎯 Этап классификации намерений в диалоговом извлечении

## 📍 На каком этапе происходит классификация?

Классификация намерений пользователя происходит **на самом раннем этапе** обработки сообщения, сразу после предварительных проверок, но **до извлечения характеристик**.

---

## 🔗 Точная последовательность этапов

### **Этап 0: Предварительные проверки** (строки 2877-2909)

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → метод `process_message()` (строки 2871-3863)

1. **Проверка завершенного поиска:**
   - Если `context.search_completed == True` и есть маркеры нового запроса → очистка контекста
   - Маркеры: "ищу", "хочу", "найди", "покажи", "нужен", и т.д.

2. **Проверка ожидаемого ответа:**
   - Если есть `pending_clarification` → обработка через `_process_clarification_response()`
   - **В этом случае классификация НЕ выполняется** (ответ на уточняющий вопрос)

---

### **Этап 1: Классификация намерений** (строки 2942-2970)

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → метод `process_message()` (строки 2942-2970)

**Класс:** `QueryClassifier` (строки 264-383)

**Когда выполняется:**
- После предварительных проверок
- **Перед** извлечением характеристик
- **Перед** контекстным анализом (но может выполняться параллельно)

**Процесс:**
1. **Параллельное выполнение анализов:**
   ```python
   tasks = [self.classifier.classify(user_message)]  # Классификация
   if should_do_contextual:
       tasks.append(self.contextual_analyzer.analyze(...))  # Контекстный анализ (параллельно)
   ```

2. **Вызов классификатора:**
   - `QueryClassifier.classify(user_message)` → запрос к YandexGPT API
   - Промпт: [`scripts/prompts/prompts/classification_prompt.txt`](../scripts/prompts/prompts/classification_prompt.txt)
   - Кэширование результатов (до 100 записей)

3. **Результат классификации:**
   ```python
   {
       "intent": "search_products" | "navigate" | "list_sections" | "text_only",
       "slots": {
           "keywords": "...",
           "item_name": "...",
           "color": "...",
           "price_min": ...,
           "price_max": ...,
           "limit": ...
       },
       "confidence": 0.0-1.0
   }
   ```

**Возможные intent:**
- `search_products` - поиск товаров
- `navigate` - навигация по сайту
- `list_sections` - список разделов
- `text_only` - текстовый ответ (общий диалог, приветствие, вопрос)

---

### **Этап 2: Контекстный анализ** (строки 2972-3020)

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → метод `process_message()` (строки 2972-3020)

**Класс:** `ContextualIntentAnalyzer` (строки 839-1009)

**Когда выполняется:**
- **Параллельно** с классификацией (если есть активный контекст)
- Только если `context.extracted_fields` не пуст
- Не выполняется для информационных вопросов

**Результат:**
- Определяет, является ли запрос новым или уточнением
- Определяет наследование характеристик
- Может переопределить intent из классификации

---

### **Этап 3: Обработка intent** (строки 3189-3863)

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → метод `process_message()` (строки 3189-3863)

**Если `intent == "search_products"`:**
1. Извлечение характеристик через `CharacteristicsExtractor.extract()`
2. Обновление контекста через `DialogContext.update()`
3. Генерация уточняющих вопросов (если нужно)
4. Подтверждение характеристик (если есть `name`)

**Если `intent != "search_products"`:**
- Показывается режим (navigate, list_sections, text_only)
- Контекст сохраняется, но не обновляется

---

## 📊 Схема потока обработки

```
Пользователь отправляет сообщение
  ↓
[Этап 0] Предварительные проверки
  ├─ Проверка search_completed + маркеры нового запроса
  └─ Проверка pending_clarification
      ↓ (если нет pending_clarification)
[Этап 1] Классификация намерений ← ВОТ ЗДЕСЬ!
  ├─ QueryClassifier.classify(user_message)
  └─ Параллельно: ContextualIntentAnalyzer.analyze() (если есть контекст)
      ↓
[Этап 2] Определение финального intent
  ├─ Использование результатов классификации
  ├─ Переопределение через контекстный анализ (если нужно)
  └─ Проверка маркеров наследования ("такой же")
      ↓
[Этап 3] Обработка в зависимости от intent
  ├─ Если search_products → извлечение характеристик
  └─ Иначе → показ режима
```

---

## 🔍 Детали классификации

### **Класс QueryClassifier**

**Файл:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → класс `QueryClassifier` (строки 264-383)

**Метод:** `classify(query: str) -> Dict[str, Any]`

**Процесс:**
1. Проверка кэша (по MD5 hash запроса)
2. Загрузка промпта классификации (кэшируется на уровне класса)
3. Запрос к YandexGPT API:
   - URL: `https://llm.api.cloud.yandex.net/foundationModels/v1/completion`
   - Параметры: `temperature=0.1`, `maxTokens=200`
   - Промпт: системный промпт + запрос пользователя
4. Парсинг JSON ответа (очистка от markdown)
5. Сохранение в кэш (до 100 записей)

**Промпт:** [`scripts/prompts/prompts/classification_prompt.txt`](../scripts/prompts/prompts/classification_prompt.txt)

**Кэширование:**
- Ключ: MD5 hash нормализованного запроса
- Размер кэша: до 100 записей
- Стратегия очистки: удаление первых 20 записей при переполнении

---

## ⚡ Оптимизация: параллельное выполнение

**Важно:** Классификация и контекстный анализ выполняются **параллельно** через `asyncio.gather()`:

```python
tasks = [self.classifier.classify(user_message)]  # Задача 1
if should_do_contextual:
    tasks.append(self.contextual_analyzer.analyze(...))  # Задача 2 (параллельно)

results = await asyncio.gather(*tasks, return_exceptions=True)
```

Это ускоряет обработку, так как оба анализа независимы и могут выполняться одновременно.

---

## 🎯 Влияние классификации на дальнейшую обработку

### **Если `intent == "search_products"`:**
- Выполняется извлечение характеристик
- Обновляется контекст диалога
- Генерируются уточняющие вопросы (если нужно)
- Показывается подтверждение с кнопкой поиска

### **Если `intent != "search_products"`:**
- Показывается сообщение о режиме (navigate, list_sections, text_only)
- Контекст сохраняется, но не обновляется
- Поиск товаров не выполняется

---

## 📝 Примеры

### **Пример 1: Поиск товаров**
```
Пользователь: "найди пижаму"
  ↓
[Классификация] intent = "search_products", confidence = 0.95
  ↓
[Извлечение] name = "пижама", category = "текстиль"
  ↓
[Результат] "Найдено: пижама. Начать поиск?" + кнопка
```

### **Пример 2: Навигация**
```
Пользователь: "перейди в раздел посуды"
  ↓
[Классификация] intent = "navigate", confidence = 0.9
  ↓
[Результат] "Режим: Навигация по сайту" (без извлечения характеристик)
```

### **Пример 3: Текстовый ответ**
```
Пользователь: "привет"
  ↓
[Классификация] intent = "text_only", confidence = 0.85
  ↓
[Результат] "Режим: Текстовый ответ" (общий диалог)
```

---

## 🔗 Связанные файлы

1. **Классификатор:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → класс `QueryClassifier` (строки 264-383)
2. **Промпт классификации:** [`scripts/prompts/prompts/classification_prompt.txt`](../scripts/prompts/prompts/classification_prompt.txt)
3. **Обработка сообщений:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → метод `process_message()` (строки 2871-3863)
4. **Контекстный анализатор:** [`scripts/prompts/extraction/test_dialog_extraction.py`](../scripts/prompts/extraction/test_dialog_extraction.py) → класс `ContextualIntentAnalyzer` (строки 839-1009)

---

## ✅ Вывод

**Классификация намерений происходит:**
- **На этапе 1** обработки сообщения
- **До** извлечения характеристик
- **Параллельно** с контекстным анализом (если есть активный контекст)
- **Определяет дальнейший путь** обработки (поиск товаров или другой режим)

Это ключевой этап, который определяет, будет ли система извлекать характеристики товаров или обрабатывать запрос в другом режиме.

