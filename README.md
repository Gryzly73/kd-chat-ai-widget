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

### Вариант 1: Docker (рекомендуется)

1. Копируем переменные окружения:
   ```bash
   cp env.example .env.docker
   ```

2. Настраиваем в .env.docker:
   - YANDEX_GPT_API_KEY (для YandexGPT)
   - POSTGRES_PASSWORD
   - CORS_ORIGINS

3. Запускаем все сервисы:
   ```bash
   docker compose up -d
   ```

4. Тестируем виджет:
   http://localhost:8080/widget-demo.html

### Вариант 2: Без Docker

📖 **Подробные инструкции:**
- [Быстрый запуск без Docker](docs/QUICK_START_NO_DOCKER.md) - краткая инструкция в 5 шагов
- [Подробная инструкция по запуску](docs/STARTUP_GUIDE_NO_DOCKER.md) - детальное руководство со всеми шагами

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

- **Сессии**: Каждый пользователь получает уникальную сессию
- **Персистентность**: История чатов сохраняется в PostgreSQL
- **Безопасность**: CORS настройки, валидация данных
- **Мониторинг**: Structured logging через structlog
- **Масштабируемость**: Async/await архитектура

## Требования

- Docker & Docker Compose (для Docker варианта)
- API ключ YandexGPT
- PostgreSQL 15+
- MySQL 8+ (для каталога товаров)
- Qdrant (для векторного поиска)
- Node.js 18+ (для разработки)
- Python 3.12+ (для разработки)

## 📚 Документация

### Запуск и настройка проекта

- **[Быстрый запуск без Docker](docs/QUICK_START_NO_DOCKER.md)** - запуск в 5 шагов
- **[Подробная инструкция по запуску](docs/STARTUP_GUIDE_NO_DOCKER.md)** - детальное руководство со всеми шагами, troubleshooting
- **[Проверка статуса сервисов](docs/CHECK_STATUS.md)** - проверка работы всех компонентов
- **[Проверка логов MySQL виджета](docs/CHECK_MYSQL_WIDGET_LOGS.md)** - отладка левого виджета
- **[Сборка виджета](docs/BUILD_WIDGET_SIMPLE.md)** - инструкция по сборке frontend виджета

### Генерация эмбеддингов для векторного поиска

Для работы правого виджета (Dialog Extraction Mode) необходимо создать векторные эмбеддинги товаров:

- **[Порядок запуска скриптов](docs/script_launch_order.md)** - пошаговая инструкция по созданию эмбеддингов
- **[Подробное руководство по генерации](docs/EMBEDDINGS_GENERATION_GUIDE.md)** - детальное описание процесса генерации эмбеддингов
- **[Справочник скриптов](docs/EMBEDDINGS_SCRIPTS_REFERENCE.md)** - краткий справочник всех скриптов с параметрами

**Быстрый старт генерации эмбеддингов:**
```bash
# 1. Извлечение характеристик из БД
python -m scripts.yandexgpt.extract_product_characteristics

# 2. Генерация базовой коллекции
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category

# 3. Генерация расширенной коллекции
python -m scripts.yandexgpt.embeddings.generate_embeddings_extended

# 4. Генерация комплексной коллекции
python -m scripts.yandexgpt.embeddings.generate_embeddings_comprehensive
```

### A/B тестирование

- **[Быстрый старт A/B тестирования](docs/QUICK_START_AB_TEST.md)** - запуск A/B тестирования за 5 минут
- **[Полное руководство по A/B тестированию](docs/AB_TEST_GUIDE.md)** - детальное описание MySQL vs Vector Search

### Архитектура и алгоритмы

- **[Алгоритм работы правого виджета](docs/RIGHT_WIDGET_ALGORITHM.md)** - полное описание Dialog Extraction Mode
- **[Сравнение режимов работы](docs/COMPARISON_VECTOR_VS_DIALOG.md)** - различия между MySQL и Vector режимами
- **[Поток обработки сообщений](docs/MESSAGE_FLOW.md)** - цепочка обработки от Frontend до Backend

### Полный индекс документации

📖 **[Индекс всей документации проекта](docs/README.md)** - структурированный каталог всех документов

---

Проект готов к продакшн деплою и интеграции.
