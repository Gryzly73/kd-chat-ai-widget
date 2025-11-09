# 🚀 Руководство по запуску проекта без Docker

## 📋 Необходимые службы

Для работы проекта **без Docker** необходимо запустить следующие службы:

### Обязательные службы:
1. **PostgreSQL** (порт 5432) - база данных для чата
2. **MySQL** (порт 3306) - база данных каталога продуктов
3. **Backend (FastAPI)** (порт 8000) - API сервер

### Опциональные службы:
4. **Qdrant** (порт 6333) - векторная база данных для поиска товаров (только для расширенных функций)

---

## 🔧 Пошаговая инструкция

### 1. PostgreSQL (Обязательно)

#### Вариант A: Установка локально
1. Скачайте и установите PostgreSQL 15+ с официального сайта: https://www.postgresql.org/download/windows/
2. Создайте базу данных и пользователя:
   ```sql
   CREATE DATABASE chat_ai;
   CREATE USER postgres WITH PASSWORD 'your_secure_password_here';
   GRANT ALL PRIVILEGES ON DATABASE chat_ai TO postgres;
   ```

#### Вариант B: Запуск через Docker (только PostgreSQL)
```bash
docker run -d --name chat_postgres -e POSTGRES_PASSWORD=your_secure_password_here -e POSTGRES_DB=chat_ai -p 5432:5432 postgres:15
```

### 2. MySQL (Обязательно)

#### Запуск через скрипт (требуются права администратора):
1. Правый клик на `start_mysql.bat`
2. Выберите "Запуск от имени администратора"

Или запустите службу вручную:
```powershell
# От имени администратора
net start MySQL91
```

#### Проверка подключения:
```bash
python -c "import pymysql; pymysql.connect(host='localhost', port=3306, user='root', password='kultura_password', database='kultura')"
```

### 3. Qdrant (Опционально - для поиска товаров)

#### Запуск через скрипт:
```bash
.\start_qdrant.bat
```

Или вручную:
```bash
cd qdrant
qdrant.exe
```

Qdrant будет доступен на:
- Dashboard: http://localhost:6333/dashboard
- API: http://localhost:6333

### 4. Backend (FastAPI)

#### Запуск:
```bash
cd backend
python launch.py
```

Backend будет доступен на: http://localhost:8000

---

## ✅ Проверка всех служб

Запустите скрипт проверки:
```bash
.\check_services.bat
```

Или проверьте вручную:

```bash
# Проверка PostgreSQL
python -c "import socket; s = socket.socket(); result = s.connect_ex(('127.0.0.1', 5432)); print('PostgreSQL:', 'OK' if result == 0 else 'НЕДОСТУПЕН'); s.close()"

# Проверка MySQL
python -c "import socket; s = socket.socket(); result = s.connect_ex(('127.0.0.1', 3306)); print('MySQL:', 'OK' if result == 0 else 'НЕДОСТУПЕН'); s.close()"

# Проверка Qdrant
curl http://localhost:6333/health
```

---

## 📝 Настройка .env файла

Убедитесь, что файл `.env` существует и содержит правильные настройки:

```env
# PostgreSQL (локальный запуск)
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
POSTGRES_DB=chat_ai
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password_here

# MySQL (локальный запуск)
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_DB=kultura
MYSQL_USER=kultura_user
MYSQL_PASSWORD=your_secure_password_here

# YandexGPT API
YANDEX_GPT_API_KEY=your_api_key
YANDEX_GPT_FOLDER_ID=your_folder_id
```

---

## 🎯 Порядок запуска (рекомендуемый)

1. **PostgreSQL** - запустите первым
2. **MySQL** - запустите вторым (через `start_mysql.bat` от имени администратора)
3. **Qdrant** - опционально (через `start_qdrant.bat`)
4. **Backend** - запустите последним (`cd backend && python launch.py`)

---

## ⚠️ Важные замечания

1. **MySQL требует прав администратора** для запуска службы Windows
2. **PostgreSQL** должен быть установлен и запущен как служба Windows
3. **Qdrant** не обязателен для базовой работы чата, только для поиска товаров
4. Приложение будет работать с предупреждениями, если БД недоступны, но функциональность будет ограничена

---

## 🔍 Устранение проблем

### PostgreSQL не запускается:
- Проверьте, что служба PostgreSQL запущена: `services.msc`
- Проверьте порт 5432: `netstat -an | findstr 5432`

### MySQL не запускается:
- Запустите `start_mysql.bat` **от имени администратора**
- Проверьте службу: `sc query MySQL91`
- Проверьте порт 3306: `netstat -an | findstr 3306`

### Backend не подключается к БД:
- Проверьте настройки в `.env` файле
- Убедитесь, что хосты указаны как `127.0.0.1` (не `localhost` или имена Docker контейнеров)
- Проверьте логи: `backend/logs/app.log`

