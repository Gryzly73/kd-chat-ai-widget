# 🎯 Алгоритм работы правого виджета (Dialog Extraction Mode)

## 📋 Обзор

Правый виджет работает в режиме **Dialog Extraction** (когда `session_id` заканчивается на `_vector`). Этот режим использует диалоговое извлечение характеристик товаров с накоплением контекста между сообщениями.

**Основные отличия от левого виджета:**
- Накопление характеристик между сообщениями
- Подтверждение характеристик перед поиском
- Уточняющие вопросы для недостающих данных
- Гибридный поиск (векторный + BM25) с семантической фильтрацией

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

**A. Векторный поиск (Qdrant):**
- Формирование запроса из извлеченных полей
- Поиск в Qdrant по векторным эмбеддингам
- Получение результатов с `vector_score`

**B. BM25 поиск (MySQL):**
- Формирование SQL запроса с FULLTEXT поиском
- Поиск по ключевым словам, категории, названию
- Получение результатов с `bm25_score`

**C. Объединение результатов:**
- Объединение результатов из Qdrant и MySQL
- Дедупликация по `product_id`
- Сортировка по релевантности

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

#### 12.7. Семантическая фильтрация

**Для `alternative_cards` и `category_alternative_cards`:**
- Генерация эмбеддингов для запроса и товаров
- Вычисление косинусного сходства
- Фильтрация по порогу `similarity_threshold = 0.5`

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

### 5. Семантическая фильтрация
- Для альтернативных товаров применяется семантическая фильтрация
- Порог сходства: 0.5
- Используется для улучшения релевантности результатов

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

