# 🔍 Как проверить статус сервисов

## Быстрая проверка

### Windows (PowerShell)
```powershell
.\check_services.bat
```

### Windows (CMD)
```cmd
check_services.bat
```

### Для Docker
```powershell
.\check_services_docker.bat
```

---

## Что проверяет скрипт

Скрипт `check_services.bat` проверяет:

1. ✅ **PostgreSQL** (localhost:5432)
   - База данных для истории чатов
   - Обязателен для работы

2. ✅ **MySQL** (localhost:3306)
   - База данных каталога товаров
   - Обязателен для поиска товаров

3. ⚠️ **Qdrant** (localhost:6333)
   - Векторная база данных
   - Опционален (Vector чат переключится на MySQL если недоступен)

4. ✅ **Backend** (localhost:8000)
   - FastAPI сервер
   - Обязателен для работы

5. ⚠️ **Nginx** (localhost:8080)
   - Frontend сервер
   - Опционален (можно использовать Backend напрямую)

6. ⚠️ **Переменные окружения**
   - YANDEX_GPT_API_KEY
   - YANDEX_GPT_FOLDER_ID

---

## Ручная проверка через браузер

Откройте эти URL для быстрой проверки:

| Сервис | URL | Ожидаемый результат |
|--------|-----|---------------------|
| **Backend Health** | http://localhost:8000/api/v1/health | `{"status":"ok","version":"v1"}` |
| **API Docs** | http://localhost:8000/api/v1/docs | Swagger UI |
| **Frontend** | http://localhost:8080/widget-demo.html | Страница с виджетом |
| **A/B Test** | http://localhost:8080/ab-test-demo.html | Страница A/B тестирования |
| **Qdrant Health** | http://localhost:6333/health | `{"status":"ok"}` |
| **Qdrant Dashboard** | http://localhost:6333/dashboard | Веб-интерфейс Qdrant |

---

## Ручная проверка через командную строку

### PostgreSQL
```bash
python -c "import psycopg2; psycopg2.connect(host='localhost', port=5432, user='postgres', password='your_password', database='chat_ai')"
```

### MySQL
```bash
python -c "import pymysql; pymysql.connect(host='localhost', port=3306, user='root', password='kultura_password', database='kultura')"
```

### Qdrant
```bash
curl http://localhost:6333/health
```

### Backend
```bash
curl http://localhost:8000/api/v1/health
```

### Frontend
```bash
curl http://localhost:8080/health
```

---

## Проверка через Docker

### Статус контейнеров
```bash
docker-compose ps
```

### Логи
```bash
# Все логи
docker-compose logs

# Конкретный сервис
docker-compose logs chat_backend
docker-compose logs qdrant

# В реальном времени
docker-compose logs -f
```

### Проверка портов
```bash
# Windows
netstat -ano | findstr :8000
netstat -ano | findstr :8080
netstat -ano | findstr :6333

# Linux/Mac
lsof -i :8000
lsof -i :8080
lsof -i :6333
```

---

## Интерпретация результатов

### ✅ Все сервисы работают
```
[SUCCESS] Все сервисы работают!
```
**Действие:** Можно использовать проект

### ⚠️ Есть предупреждения
```
[WARNING] Основные сервисы работают!
Обнаружено предупреждений: 2
```
**Действие:** Проверьте предупреждения, но можно использовать

### ❌ Есть ошибки
```
[ERROR] Обнаружено ошибок: 2
```
**Действие:** Исправьте ошибки перед использованием

---

## Быстрые команды для запуска

Если сервисы не запущены:

```bash
# PostgreSQL
start_postgresql.bat

# MySQL
start_mysql.bat

# Backend
start_backend.bat

# Nginx
start_nginx.bat

# Qdrant
docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant
```

Или все сразу через Docker:
```bash
docker-compose up -d
```

---

## Подробная документация

См. [CHECK_STATUS.md](CHECK_STATUS.md) для детальной информации.

