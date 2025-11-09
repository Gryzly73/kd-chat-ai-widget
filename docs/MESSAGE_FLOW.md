# 🔄 Цепочка обработки запроса: от пользователя до ответа AI

## 📋 Обзор

Документ описывает полный поток обработки сообщения пользователя от момента отправки через WebSocket до получения ответа от AI системы.

---

## 🎯 Основная цепочка обработки

```
Пользователь → Frontend → WebSocket → Backend → AI Service → AI Provider → Ответ → Frontend → Пользователь
```

---

## 📝 Детальная схема обработки

### 1️⃣ **Frontend: Отправка сообщения**

**Файл:** `frontend/src/components/ChatWidget.js`

**Функция:** `handleSendMessage()`

**Процесс:**
1. Пользователь вводит сообщение в чат
2. Сообщение добавляется в UI сразу (оптимистичное обновление)
3. Формируется объект `messageData`:
   ```javascript
   {
     type: "user_message",
     content: "текст сообщения",
     session_id: "session_id",
     message_metadata: { timestamp: "..." }
   }
   ```
4. Отправка через WebSocket: `sendMessageWithQueue(messageData)`
5. Показывается индикатор "печатает..."

**WebSocket URL:** `ws://localhost:8000/api/v1/ws/{session_id}`

---

### 2️⃣ **Backend: Прием WebSocket соединения**

**Файл:** `backend/app/api/v1/ws.py`

**Функция:** `websocket_chat()`

**Процесс:**
1. FastAPI принимает WebSocket соединение на `/api/v1/ws/{session_id}`
2. Вызывается `websocket_handler(websocket, session_id, db)`

---

### 3️⃣ **Backend: Обработка WebSocket сообщения**

**Файл:** `backend/app/api/websocket.py`

**Функция:** `websocket_handler()`

**Процесс:**

#### 3.1. Инициализация соединения
- Создается `connection_id = f"{session_id}_{id(websocket)}"`
- Подключение регистрируется в `manager.connect()`
- Создается или переиспользуется сессия чата в БД

#### 3.2. Ожидание сообщений (цикл `while True`)
- Прием текста через `websocket.receive_text()` (таймаут 60 сек)
- Обработка ping-pong сообщений для поддержания соединения
- Парсинг JSON в `WebSocketMessage`

#### 3.3. Обработка `user_message`
```python
if ws_message.type == "user_message" and ws_message.content:
    # Сохранение сообщения в БД
    user_message = ChatMessageCreate(
        message_type="user",
        content=ws_message.content,
        message_metadata=ws_message.message_metadata or {}
    )
    await chat_service.add_message(db, session_id, user_message)
    
    # Получение истории для AI (последние 10 сообщений)
    messages_for_ai = await chat_service.get_messages_for_ai(
        db, session_id, limit=10
    )
    
    # Запуск AI задачи в фоне
    ai_task = asyncio.create_task(_run_ai_task(messages_for_ai))
    manager.active_ai_tasks[session_id] = ai_task
```

---

### 4️⃣ **Backend: Генерация AI ответа**

**Файл:** `backend/app/api/websocket.py`

**Функция:** `_run_ai_task()`

**Процесс:**

#### 4.1. Загрузка промптов
```python
from app.services.prompts.prompts import get_prompts
prompts: PromptFile = await get_prompts()
```

#### 4.2. Вызов основной функции генерации
```python
payload = await generate_and_persist_ai(
    db, session_id, messages_for_ai, prompts, mysql_db_provider()
)
```

---

### 5️⃣ **Backend: AI Worker - Оркестрация**

**Файл:** `backend/app/services/ai_worker.py`

**Функция:** `generate_and_persist_ai()`

**Процесс:**

#### 5.1. Классификация намерения пользователя
```python
classifier_result = await ai_service.classify_query(
    messages_for_ai, prompts.class_prompt
)
```

**Что происходит:**
- Запускается 3 независимых запроса к AI (ensemble)
- Каждый запрос возвращает JSON с `intent`, `slots`, `confidence`
- Выбирается majority vote (наиболее частый intent)
- Если confidence >= 0.8, используется классификация

**Возможные интенты:**
- `search_products` - поиск товаров
- `navigate` - навигация по сайту
- `list_sections` - список разделов
- `text` - обычный текстовый ответ

#### 5.2. Обработка по типу интента

**Создается `AIRequestHandler`:**
```python
handler = AIRequestHandler(
    ai_service, product_service, prompts, messages_for_ai
)
```

**Маршрутизация:**

**A. `search_products`** → `handler.handle_search_products(slots)`
- Извлекаются параметры поиска из `slots` (keywords, color, price_min, price_max, item_name)
- Формируется `products_query`
- Генерируется текстовый ответ через AI с запросом товаров
- Выполняется поиск товаров в MySQL (если `products_query` не пустой)

**B. `navigate`** → `handler.handle_navigate(slots)`
- Извлекается `target_url` из slots
- Если URL не указан, генерируется уточняющий вопрос через AI
- Формируется объект навигации

**C. `list_sections`** → `handler.handle_list_sections()`
- Загружается карта сайта (`site_map`)
- Форматируется текстовый список разделов
- Без вызова AI (детерминированный ответ)

**D. `text` или низкая confidence** → `handler.handle_text()`
- Прямой вызов AI для генерации текстового ответа
- Используется `prompts.base_prompt`

#### 5.3. Нормализация ответа
```python
ai_text_response, products_query, navigation_info, product_cards = (
    _normalize_full_response(full_response)
)
```

**Что нормализуется:**
- `ai_text_response` - текстовый ответ AI
- `products_query` - параметры поиска товаров
- `navigation_info` - информация для навигации
- `product_cards` - карточки товаров

#### 5.4. Поиск товаров (если требуется)
```python
if products_query and mysql_db_provider:
    product_cards = await handler.perform_product_search(
        products_query, mysql_db_provider
    )
```

**Процесс поиска:**
1. `ProductService.search_products()` строит SQL запрос
2. `ProductSQLQueryBuilder` формирует запрос с фильтрами:
   - По ключевым словам (FULLTEXT поиск)
   - По цвету
   - По названию товара
   - По цене (min/max)
   - По наличию на складе
3. Выполнение запроса к MySQL
4. Преобразование результатов в `ProductCard` объекты
5. Обработка URL изображений и товаров

#### 5.5. Сохранение ответа в БД
```python
assistant_message = ChatMessageCreate(
    message_type="assistant",
    content=ai_text_response,
    message_metadata=message_metadata
)
await chat_service.add_message(db, session_id, assistant_message)
```

#### 5.6. Формирование `AIResponse`
```python
return AIResponse(
    text=ai_text_response,
    products_query=products_query,
    navigation=navigation_info,
    product_cards=product_cards
)
```

---

### 6️⃣ **Backend: AI Service - Взаимодействие с провайдером**

**Файл:** `backend/app/services/ai_service.py`

**Класс:** `AIService`

#### 6.1. `classify_query()` - Классификация
```python
async def classify_query(self, messages, prompt):
    # 3 независимых запроса с temperature=0.0
    for _ in range(3):
        provider_resp = await self.provider.create_completion(
            base_messages, temperature=0.0, max_tokens=200
        )
    # Majority vote
```

#### 6.2. `generate_response()` - Генерация ответа
```python
async def generate_response(self, messages, prompt):
    raw = await self._generate_openai_response(messages, prompt)
    parsed = parse_ai_response(response_text)
    return parsed
```

#### 6.3. `_generate_openai_response()` - Запрос к провайдеру
```python
# Формирование сообщений для AI
openai_messages = [
    {"role": "system", "content": prompt.content},
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."}
]

# Вызов провайдера
response = await self.provider.create_completion(
    openai_messages, 
    temperature=0.2, 
    max_tokens=1000
)
```

---

### 7️⃣ **Backend: AI Provider - Запрос к YandexGPT**

**Файл:** `backend/app/services/ai_providers.py`

**Класс:** `YandexProvider`

**Метод:** `create_completion()`

**Процесс:**
1. Преобразование сообщений в формат YandexGPT:
   ```python
   yandex_messages = [
       {"role": "system", "text": "..."},
       {"role": "user", "text": "..."}
   ]
   ```

2. Формирование payload:
   ```python
   payload = {
       "modelUri": f"gpt://{folder_id}/{model}/latest",
       "completionOptions": {
           "stream": False,
           "temperature": 0.2,
           "maxTokens": 1000
       },
       "messages": yandex_messages
   }
   ```

3. HTTP POST запрос к YandexGPT API:
   ```python
   async with aiohttp.ClientSession() as session:
       async with session.post(
           "https://llm.api.cloud.yandex.net/foundationModels/v1/completion",
           json=payload,
           headers={"Authorization": f"Bearer {api_key}"}
       ) as response:
           result = await response.json()
   ```

4. Извлечение текста ответа:
   ```python
   content = result["result"]["alternatives"][0]["message"]["text"]
   return ProviderResponse(content=content, raw=result)
   ```

---

### 8️⃣ **Backend: Парсинг и валидация ответа**

**Файл:** `backend/app/services/ai_parser.py`

**Функция:** `parse_ai_response()`

**Процесс:**
1. Попытка парсинга JSON из ответа
2. Если JSON не найден, извлечение JSON блока из текста
3. Валидация через Pydantic модель `AIResponse`
4. Возврат структурированного ответа:
   ```python
   {
       "text": "текст ответа",
       "products_query": {...},
       "navigation": {...},
       "product_cards": [...]
   }
   ```

---

### 9️⃣ **Backend: Отправка ответа клиенту**

**Файл:** `backend/app/api/websocket.py`

**Функция:** `_run_ai_task()` (продолжение)

**Процесс:**
```python
# Форматирование сообщения
msg = format_ai_message(
    ai_text, session_id, product_cards_out, navigation
)

# Отправка через WebSocket
await send_session_message(session_id, msg)
```

**Формат сообщения:**
```json
{
  "type": "ai_response",
  "content": "текст ответа AI",
  "session_id": "session_id",
  "message_metadata": {"streaming": false, "complete": true},
  "product_cards": [...],
  "navigation_info": {...}
}
```

**Файл:** `backend/app/api/utils.py`

**Функция:** `send_session_message()`
```python
await manager.send_to_session(message.model_dump_json(), session_id)
```

**Файл:** `backend/app/api/ws_connection_manager.py`

**Класс:** `ConnectionManager`

**Метод:** `send_to_session()`
- Находит все активные соединения для сессии
- Отправляет сообщение через WebSocket
- Если соединений нет, ставит в очередь

---

### 🔟 **Frontend: Получение и отображение ответа**

**Файл:** `frontend/src/hooks/useWebSocket.js`

**Хук:** `useWebSocket()`

**Процесс:**
1. Получение сообщения через WebSocket
2. Парсинг JSON
3. Вызов callback `onMessage` с данными

**Файл:** `frontend/src/components/ChatWidget.js`

**Обработчик:** `onMessage` callback

**Процесс:**
```javascript
onMessage: (data) => {
  if (data.type === "ai_response") {
    // Добавление сообщения в UI
    const aiMessage = {
      id: uuidv4(),
      type: "assistant",
      content: data.content,
      productCards: data.product_cards,
      navigation: data.navigation_info,
      timestamp: new Date()
    };
    setMessages(prev => [...prev, aiMessage]);
    setIsTyping(false);
  }
}
```

4. Отображение в UI:
   - Текстовый ответ
   - Карточки товаров (если есть)
   - Навигационные ссылки (если есть)

---

## 📊 Диаграмма потока данных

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
│ /api/v1/ws/{id} │
└──────┬──────────┘
       │ websocket_handler()
       ▼
┌─────────────────┐
│  chat_service   │
│  add_message()  │ ← Сохранение в PostgreSQL
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│  _run_ai_task() │
└──────┬──────────┘
       │
       ▼
┌──────────────────────┐
│ generate_and_persist_ai│
└──────┬───────────────┘
       │
       ├─→ classify_query() → AI Provider → YandexGPT API
       │
       ├─→ handle_search_products() → ProductService → MySQL
       │
       ├─→ handle_navigate() → Site Map
       │
       └─→ handle_text() → AI Provider → YandexGPT API
       │
       ▼
┌─────────────────┐
│  AIResponse      │
│  (text, cards)  │
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│ format_ai_message│
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│ send_to_session │
│  (WebSocket)    │
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│  ChatWidget.js  │
│   onMessage()   │
└──────┬──────────┘
       │
       ▼
┌─────────────┐
│  Пользователь │
│  (видит ответ)│
└─────────────┘
```

---

## 🔑 Ключевые компоненты

### Базы данных:
- **PostgreSQL** - история чатов, сессии, сообщения
- **MySQL** - каталог товаров для поиска

### Сервисы:
- **ChatService** - управление сессиями и сообщениями
- **AIService** - взаимодействие с AI провайдерами
- **ProductService** - поиск товаров в MySQL
- **AIWorker** - оркестрация генерации ответов

### Провайдеры AI:
- **YandexProvider** - YandexGPT API
- **OllamaProvider** - локальный Ollama (опционально)

### Менеджеры:
- **ConnectionManager** - управление WebSocket соединениями
- **AIRequestHandler** - обработка разных типов запросов

---

## ⚡ Оптимизации

1. **Ensemble классификация** - 3 запроса для повышения точности
2. **Кэширование провайдеров** - переиспользование экземпляров
3. **Асинхронная обработка** - AI задачи выполняются в фоне
4. **Очередь сообщений** - если WebSocket отключен, сообщения ставятся в очередь
5. **Оптимистичное обновление UI** - сообщение показывается сразу

---

## 🎯 Типы ответов

1. **Текстовый ответ** - обычный ответ AI
2. **Ответ с товарами** - текст + карточки товаров
3. **Навигационный ответ** - текст + ссылка на раздел
4. **Список разделов** - структурированный список без AI

---

## 📝 Логирование

Все этапы логируются через `structlog`:
- Прием сообщений
- Классификация интента
- Запросы к AI
- Поиск товаров
- Отправка ответов
- Ошибки на каждом этапе

Логи сохраняются в: `backend/logs/app.log`

