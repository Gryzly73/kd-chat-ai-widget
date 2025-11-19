# 🔍 Проверка статуса сервисов

## Быстрая проверка

### Windows (Без Docker)
```bash
check_services.bat
```

### Windows (С Docker)
```bash
check_services_docker.bat
```

### Linux/Mac
```bash
./check_services.sh
# или
docker-compose ps  # для Docker
```

---

## Ручная проверка

### 1. PostgreSQL
```bash
# Windows
python -c "import psycopg2; psycopg2.connect(host='localhost', port=5432, user='postgres', password='your_password', database='chat_ai')"

# Linux/Mac
psql -h localhost -U postgres -d chat_ai
```

**Ожидаемый результат:** Подключение успешно

---

### 2. MySQL
```bash
# Windows
python -c "import pymysql; pymysql.connect(host='localhost', port=3306, user='root', password='kultura_password', database='kultura')"

# Linux/Mac
mysql -h localhost -u root -p kultura
```

**Ожидаемый результат:** Подключение успешно

---

### 3. Qdrant
```bash
curl http://localhost:6333/health
```

**Ожидаемый результат:**
```json
{"status":"ok"}
```

**Или через браузер:**
- http://localhost:6333/health
- http://localhost:6333/dashboard

---

### 4. Backend (FastAPI)
```bash
curl http://localhost:8000/api/v1/health
```

**Ожидаемый результат:**
```json
{"status":"ok","version":"v1"}
```

**Или через браузер:**
- http://localhost:8000/api/v1/health
- http://localhost:8000/api/v1/docs (Swagger UI)

---

### 5. Frontend (Nginx)
```bash
curl http://localhost:8080/health
```

**Или через браузер:**
- http://localhost:8080/widget-demo.html
- http://localhost:8080/ab-test-demo.html

---

## Проверка через Docker

### Статус всех контейнеров
```bash
docker-compose ps
```

**Ожидаемый результат:**
```
NAME            STATUS          PORTS
chat_backend    Up 5 minutes    8000/tcp
chat_frontend   Up 5 minutes    0.0.0.0:8080->80/tcp
chat_postgres   Up 5 minutes    5432/tcp
qdrant          Up 5 minutes    0.0.0.0:6333->6333/tcp, 0.0.0.0:6334->6334/tcp
```

### Логи контейнеров
```bash
# Все логи
docker-compose logs

# Логи конкретного сервиса
docker-compose logs chat_backend
docker-compose logs qdrant

# Следить за логами в реальном времени
docker-compose logs -f
```

### Проверка здоровья контейнеров
```bash
docker-compose ps --format "table {{.Name}}\t{{.Status}}"
```

---

## Проверка процессов (Windows)

### Через Task Manager
1. Откройте Диспетчер задач (Ctrl+Shift+Esc)
2. Вкладка "Службы"
3. Найдите:
   - `postgresql-12` или `postgresql-x64-*`
   - `MySQL91` или `MySQL80`

### Через командную строку
```bash
# Список процессов Python (Backend)
tasklist | findstr python

# Список процессов nginx
tasklist | findstr nginx

# Список процессов PostgreSQL
tasklist | findstr postgres

# Список процессов MySQL
tasklist | findstr mysql
```

---

## Проверка портов

### Windows
```bash
netstat -ano | findstr :8000   # Backend
netstat -ano | findstr :8080   # Frontend/Nginx
netstat -ano | findstr :5432   # PostgreSQL
netstat -ano | findstr :3306   # MySQL
netstat -ano | findstr :6333   # Qdrant
```

### Linux/Mac
```bash
lsof -i :8000   # Backend
lsof -i :8080   # Frontend/Nginx
lsof -i :5432   # PostgreSQL
lsof -i :3306   # MySQL
lsof -i :6333   # Qdrant
```

---

## Типичные проблемы

### Проблема: "Port already in use"

**Решение:**
```bash
# Windows - найти процесс
netstat -ano | findstr :8000
# Запомните PID (последний столбец)

# Убить процесс
taskkill /PID <PID> /F

# Или использовать другой порт в настройках
```

### Проблема: "Connection refused"

**Причины:**
1. Сервис не запущен
2. Неправильный хост/порт в настройках
3. Файрвол блокирует соединение

**Решение:**
- Проверьте, что сервис запущен
- Проверьте настройки в `.env`
- Проверьте файрвол

### Проблема: "Permission denied" (PostgreSQL/MySQL)

**Решение:**
- Запустите скрипты от имени администратора
- Проверьте права доступа к БД
- Проверьте пароли в `.env`

---

## Быстрые команды

### Запуск всех сервисов (без Docker)
```bash
start_postgresql.bat
start_mysql.bat
start_backend.bat
start_nginx.bat
docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant
```

### Запуск всех сервисов (Docker)
```bash
docker-compose up -d
```

### Остановка всех сервисов (Docker)
```bash
docker-compose down
```

### Перезапуск сервиса (Docker)
```bash
docker-compose restart chat_backend
```

---

## Проверка через браузер

Откройте следующие URL для проверки:

1. **Backend Health**: http://localhost:8000/api/v1/health
2. **API Docs**: http://localhost:8000/api/v1/docs
3. **Frontend**: http://localhost:8080/widget-demo.html
4. **A/B Test**: http://localhost:8080/ab-test-demo.html
5. **Qdrant Health**: http://localhost:6333/health
6. **Qdrant Dashboard**: http://localhost:6333/dashboard

---

## Автоматическая проверка

Скрипт `check_services.bat` автоматически проверяет:
- ✅ PostgreSQL
- ✅ MySQL
- ✅ Qdrant
- ✅ Backend (FastAPI)
- ✅ Frontend (Nginx)
- ✅ Переменные окружения

Запустите его для полной диагностики системы.

