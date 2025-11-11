# 🧪 A/B Testing Guide: MySQL vs Vector Search

## 📋 Обзор

Этот проект поддерживает A/B тестирование двух подходов к поиску товаров:
- **MySQL Search (Old)**: Традиционный поиск через MySQL FULLTEXT
- **Vector Search (New)**: Гибридный поиск через Qdrant (векторный) + MySQL (BM25)

## 🚀 Запуск проекта

> **Важно**: Для A/B тестирования с векторным поиском требуется Qdrant. MySQL чат будет работать без Qdrant, но Vector чат автоматически переключится на MySQL при недоступности Qdrant.

### Вариант 1: Без Docker (Локальный запуск)

#### Требования:
- Python 3.10+
- Node.js 18+
- PostgreSQL 12+
- MySQL 8+
- Qdrant (опционально, для векторного поиска)
- Nginx (опционально, для фронтенда)

#### Шаг 1: Подготовка окружения

```bash
# 1. Клонирование репозитория (если еще не сделано)
git clone <repository-url>
cd kd-chat-ai-widget

# 2. Создание виртуального окружения Python
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
# или
source venv/bin/activate  # Linux/Mac

# 3. Установка зависимостей Python
pip install -r requirements.txt

# 4. Установка зависимостей Frontend
cd ../frontend
npm install
```

#### Шаг 2: Настройка переменных окружения

Создайте файл `.env` в корне проекта (на основе `env.example`):

```env
# PostgreSQL
POSTGRES_DB=chat_ai
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password_here
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432

# MySQL
MYSQL_DB=kultura
MYSQL_USER=kultura_user
MYSQL_PASSWORD=your_secure_password_here
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306

# YandexGPT
YANDEX_GPT_API_KEY=your_api_key
YANDEX_GPT_FOLDER_ID=your_folder_id

# Qdrant (для векторного поиска)
QDRANT_URL=http://localhost:6333
```

#### Шаг 3: Запуск баз данных

**Windows:**
```bash
# PostgreSQL (требуются права администратора)
start_postgresql.bat

# MySQL (требуются права администратора)
start_mysql.bat

# Qdrant (обязательно для векторного поиска)
# Вариант 1: Через Docker (рекомендуется)
docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant

# Вариант 2: Локальная установка (если установлен)
# Запустите qdrant.exe
```

**Linux/Mac:**
```bash
# PostgreSQL
sudo systemctl start postgresql

# MySQL
sudo systemctl start mysql

# Qdrant (обязательно для векторного поиска)
docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant
```

**Проверка Qdrant:**
```bash
# Проверка доступности
curl http://localhost:6333/health

# Должен вернуть: {"status":"ok"}
```

#### Шаг 4: Запуск Backend

```bash
cd backend
python launch.py
```

Backend будет доступен на `http://localhost:8000`

#### Шаг 5: Запуск Frontend (опционально, для разработки)

```bash
cd frontend
npm start
```

Или используйте Nginx для production:

```bash
# Windows
start_nginx.bat

# Linux/Mac
sudo systemctl start nginx
```

#### Шаг 6: Проверка сервисов

```bash
# Windows
check_services.bat

# Linux/Mac
./check_services.sh
```

#### Шаг 7: Открытие A/B тестирования

Откройте в браузере:
- **A/B Testing Page**: `http://localhost:8080/ab-test-demo.html`
- **Обычный чат**: `http://localhost:8080/widget-demo.html`

---

### Вариант 2: С Docker (Docker Compose)

#### Требования:
- Docker 20.10+
- Docker Compose 2.0+

#### Шаг 1: Подготовка

```bash
# Клонирование репозитория
git clone <repository-url>
cd kd-chat-ai-widget
```

#### Шаг 2: Настройка переменных окружения

Создайте файл `.env` в корне проекта (см. выше).

#### Шаг 3: Запуск всех сервисов

```bash
# Запуск всех контейнеров (включая Qdrant)
docker-compose up -d

# Просмотр логов
docker-compose logs -f

# Просмотр логов конкретного сервиса
docker-compose logs -f chat_backend
docker-compose logs -f qdrant

# Проверка статуса
docker-compose ps

# Проверка здоровья сервисов
docker-compose ps --format "table {{.Name}}\t{{.Status}}"
```

**Сервисы будут доступны:**
- Backend: `http://localhost:8000`
- Frontend: `http://localhost:8080`
- Qdrant API: `http://localhost:6333`
- Qdrant Dashboard: `http://localhost:6333/dashboard`

#### Шаг 4: Остановка сервисов

```bash
# Остановка всех контейнеров
docker-compose down

# Остановка с удалением volumes
docker-compose down -v
```

#### Шаг 5: Открытие A/B тестирования

Откройте в браузере:
- **A/B Testing Page**: `http://localhost:8080/ab-test-demo.html`
- **Обычный чат**: `http://localhost:8080/widget-demo.html`

---

## 🧪 Использование A/B тестирования

### Как работает A/B тестирование

1. **Два независимых чата**:
   - Левый чат: MySQL Search (старый подход)
   - Правый чат: Vector Search (новый подход)

2. **Независимые сессии**:
   - Каждый чат использует свой `session_id`:
     - MySQL: `{base_session_id}_mysql`
     - Vector: `{base_session_id}_vector`

3. **Параллельное тестирование**:
   - Можно вести диалог в обоих чатах одновременно
   - Каждый чат работает независимо

4. **Метрики в реальном времени**:
   - Количество сообщений
   - Количество найденных товаров
   - Среднее время поиска
   - Векторные и BM25 scores (для Vector чата)

5. **Сравнительная панель**:
   - Разница во времени ответа
   - Разница в количестве найденных товаров
   - Сравнение скорости поиска

### Примеры тестирования

1. **Отправьте одинаковый запрос в оба чата**:
   ```
   MySQL: "найди синее покрывало"
   Vector: "найди синее покрывало"
   ```
   Сравните результаты и метрики.

2. **Проверьте разные типы запросов**:
   - Поиск по цвету
   - Поиск по категории
   - Поиск по материалу
   - Комплексные запросы

3. **Следите за метриками**:
   - Какой подход быстрее?
   - Какой находит больше товаров?
   - Какой дает более релевантные результаты?

---

## 📊 Интерпретация метрик

### MySQL Chat Metrics:
- **Messages**: Количество сообщений в чате
- **Products Found**: Среднее количество товаров на запрос
- **Avg Search Time**: Среднее время поиска
- **Total Products**: Общее количество найденных товаров

### Vector Chat Metrics:
- **Messages**: Количество сообщений в чате
- **Products Found**: Среднее количество товаров на запрос
- **Avg Search Time**: Среднее время поиска
- **Avg Vector Score**: Средний векторный score (близость к запросу)
- **Avg BM25 Score**: Средний BM25 score (текстовое соответствие)
- **Total Products**: Общее количество найденных товаров

### Comparison Panel:
- **Response Time Diff**: Разница во времени ответа (Vector - MySQL)
- **Products Found Diff**: Разница в количестве товаров (Vector - MySQL)
- **Search Speed**: Процентное изменение скорости (положительное = Vector быстрее)

---

## 🔧 Настройка режима поиска

### Автоматическое определение

Режим поиска определяется автоматически по `session_id`:
- Если `session_id` заканчивается на `_vector` → Vector Search
- Если `session_id` заканчивается на `_mysql` → MySQL Search
- Иначе → MySQL Search (по умолчанию)

### Ручная настройка (для разработки)

В файле `backend/app/api/websocket.py` можно изменить логику определения режима.

---

## 🐛 Troubleshooting

### Проблема: Qdrant недоступен

**Решение:**
- Убедитесь, что Qdrant запущен: `docker ps | grep qdrant`
- Проверьте URL в `.env`: `QDRANT_URL=http://localhost:6333`
- Vector чат автоматически переключится на MySQL при ошибке

### Проблема: Оба чата показывают одинаковые результаты

**Решение:**
- Проверьте, что `session_id` правильно формируется (должен заканчиваться на `_mysql` или `_vector`)
- Проверьте логи backend: должны быть записи с `search_mode`

### Проблема: Метрики не обновляются

**Решение:**
- Откройте консоль браузера (F12) и проверьте ошибки
- Убедитесь, что `chat-widget.js` загружен
- Проверьте, что WebSocket соединения установлены

### Проблема: Backend не запускается

**Решение:**
- Проверьте, что все базы данных запущены
- Проверьте `.env` файл
- Проверьте логи: `backend/logs/app.log`

---

## 📝 Логирование

### Backend логи:
- Расположение: `backend/logs/app.log`
- Уровень: INFO (можно изменить в `backend/app/core/logging.py`)

### Frontend логи:
- Откройте консоль браузера (F12)
- Все события WebSocket и метрики логируются в консоль

---

## 🎯 Следующие шаги

1. **Сбор данных**: Используйте A/B тестирование для сбора метрик
2. **Анализ результатов**: Сравните производительность обоих подходов
3. **Оптимизация**: Настройте веса векторного и BM25 поиска
4. **Внедрение**: Примите решение о переходе на векторный поиск

---

## 📚 Дополнительные ресурсы

- [Документация Qdrant](https://qdrant.tech/documentation/)
- [Векторный поиск в скриптах](scripts/yandexgpt/BATCH_TEST_GUIDE.md)
- [Описание потока сообщений](docs/MESSAGE_FLOW.md)

