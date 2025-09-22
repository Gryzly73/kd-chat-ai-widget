# Chat AI Widget - Умный чат-виджет для интернет-магазинов

## Описание
Современный AI-чат виджет для e-commerce сайтов с поддержкой YandexGPT.
Виджет интегрируется в любой сайт и предоставляет умного помощника для покупателей.

## Технологии
**Backend:**
- FastAPI с WebSocket поддержкой
- PostgreSQL + SQLAlchemy ORM
- AI сервис (YandexGPT)
- Docker контейнеризация

**Frontend:**
- React виджет с современным UI
- WebSocket для real-time чата
- Standalone сборка для интеграции
- Responsive дизайн

## Возможности
✅ Real-time чат через WebSocket
✅ Сохранение истории сообщений
✅ Адаптивный дизайн
✅ Простая интеграция (2 строки кода)

## Быстрый запуск

1. Копируем переменные окружения:
   cp env.example .env.docker

2. Настраиваем в .env.docker:
   - YANDEX_GPT_API_KEY (для YandexGPT)
   - POSTGRES_PASSWORD
   - CORS_ORIGINS

3. Запускаем все сервисы:
   docker compose up -d

4. Тестируем виджет:
   http://localhost:8080/widget-demo.html

## Сервисы

- **Backend API**: http://localhost:8000
- **Frontend Widget**: http://localhost:3000 (dev)
- **Nginx Production**: http://localhost:8080
- **PostgreSQL**: localhost:5432

## Интеграция в сайт

Добавьте 2 строки в HTML:
```html
<div id="chat-widget"></div>
<script src="http://localhost:8080/chat-widget.js"></script>
<script>
  ChatAIWidget.init('chat-widget', null, {
    backendUrl: 'ws://localhost:8080/api/v1'
  });
</script>
```

## API Endpoints

- `POST /api/v1/chat/send` - Отправка сообщения
- `WS /api/v1/ws/chat/{session_id}` - WebSocket чат
- `GET /api/v1/health` - Проверка состояния

## Разработка

**Backend разработка:**
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**Frontend разработка:**
```bash
cd frontend
npm install
npm start
```

**Сборка standalone виджета:**
```bash
cd frontend
npm run build:widget
```

Файл виджета: `frontend/dist/chat-widget.js`

## Особенности

- **WebSocket streaming**: Токены AI передаются в реальном времени
- **Сессии**: Каждый пользователь получает уникальную сессию
- **Персистентность**: История чатов сохраняется в PostgreSQL
- **Безопасность**: CORS настройки, валидация данных
- **Мониторинг**: Structured logging через structlog
- **Масштабируемость**: Async/await архитектура

## Требования

- Docker & Docker Compose
- API ключ YandexGPT
- PostgreSQL 15+
- Node.js 18+ (для разработки)
- Python 3.12+ (для разработки)

Проект готов к продакшн деплою и интеграции в любой веб-сайт.
