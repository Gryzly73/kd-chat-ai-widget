# 🚀 Пошаговая инструкция по запуску проекта без Docker

## 📋 Обзор

Проект состоит из следующих компонентов:
- **PostgreSQL** (порт 5432) - база данных для чата
- **MySQL** (порт 3306) - база данных каталога товаров
- **Qdrant** (порт 6333) - векторная база данных для поиска товаров
- **Backend (FastAPI)** (порт 8000) - API сервер
- **Frontend** (порт 3000 или 8080) - веб-интерфейс

---

## ⚙️ Предварительная подготовка

### 1. Проверка Python виртуального окружения

Убедитесь, что виртуальное окружение создано и активировано:

```powershell
# Если venv нет в корне проекта
python -m venv venv

# Активация (в PowerShell)
.\venv\Scripts\Activate.ps1

# Или в CMD
venv\Scripts\activate.bat

# Установка зависимостей
cd backend
pip install -r requirements.txt
cd ..
```

### 2. Проверка .env файла

Убедитесь, что файл `.env` существует в корне проекта и содержит:

```env
# PostgreSQL
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
POSTGRES_DB=chat_ai
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password_here

# MySQL
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_DB=kultura
MYSQL_USER=root
MYSQL_PASSWORD=kultura_password

# YandexGPT API (обязательно для диалогового извлечения)
YANDEX_GPT_API_KEY=your_api_key
YANDEX_GPT_FOLDER_ID=your_folder_id

# Qdrant (опционально, но рекомендуется)
QDRANT_URL=http://localhost:6333
```

---

## 🔧 Пошаговый запуск

### **Шаг 1: PostgreSQL** (Обязательно)

**Способ 1: Через скрипт (если есть)**
```batch
start_postgresql.bat
```

**Способ 2: Ручной запуск службы Windows**
```powershell
# От имени администратора
net start postgresql-x64-15
# Или другое имя службы (зависит от версии)
```

**Способ 3: Через Docker (только PostgreSQL)**
```bash
docker run -d --name chat_postgres -e POSTGRES_PASSWORD=your_secure_password_here -e POSTGRES_DB=chat_ai -p 5432:5432 postgres:15
```

**Проверка:**
```powershell
# Проверка подключения
python -c "import psycopg2; psycopg2.connect(host='127.0.0.1', port=5432, user='postgres', password='your_secure_password_here', database='chat_ai')"
```

**Статус:** ✅ PostgreSQL запущен на `localhost:5432`

---

### **Шаг 2: MySQL** (Обязательно)

**Важно:** Требуются права администратора!

**Способ 1: Через скрипт (рекомендуется)**
1. Правый клик на `start_mysql.bat`
2. Выберите "Запуск от имени администратора"

**Способ 2: Ручной запуск службы**
```powershell
# От имени администратора
net start MySQL91
```

**Проверка:**
```powershell
python -c "import pymysql; pymysql.connect(host='127.0.0.1', port=3306, user='root', password='kultura_password', database='kultura')"
```

**Статус:** ✅ MySQL запущен на `localhost:3306`

---

### **Шаг 3: Qdrant** (Обязательно для диалогового извлечения)

**Важно:** Qdrant необходим для работы правого виджета с диалоговым извлечением!

**Способ 1: Через скрипт (если qdrant.exe есть в папке qdrant\)**
```batch
start_qdrant.bat
```

**Способ 2: Ручной запуск**
```powershell
cd qdrant
.\qdrant.exe
```

**Способ 3: Через Docker**
```bash
docker run -d -p 6333:6333 -p 6334:6334 -v qdrant_storage:/qdrant/storage:z --name qdrant qdrant/qdrant
```

**Проверка:**
- Откройте в браузере: http://localhost:6333/dashboard
- Или через curl: `curl http://localhost:6333/health`

**Статус:** ✅ Qdrant запущен на `http://localhost:6333`

---

### **Шаг 4: Backend (FastAPI)** (Обязательно)

**Способ 1: Через скрипт (рекомендуется)**
```batch
start_backend.bat
```

**Способ 2: Ручной запуск**
```powershell
# Активируйте venv
.\venv\Scripts\Activate.ps1

# Перейдите в backend
cd backend

# Запустите
python launch.py
```

**Проверка:**
- Откройте в браузере: http://localhost:8000/api/v1/docs
- Или через curl: `curl http://localhost:8000/health`

**Статус:** ✅ Backend запущен на `http://localhost:8000`

---

### **Шаг 5: Frontend** (Обязательно)

**Вариант A: Простой HTTP сервер (рекомендуется для тестирования)**

**Способ 1: Через скрипт**
```batch
start_simple_server.bat
```

**Способ 2: Ручной запуск**
```powershell
cd frontend
python -m http.server 3000
```

**Доступ:**
- Widget Demo: http://localhost:3000/widget-demo.html
- A/B Test: http://localhost:3000/ab-test-demo.html

**Вариант B: Nginx (для production-подобного окружения)**

**Способ 1: Через скрипт**
```batch
start_nginx.bat
```

**Доступ:**
- Widget Demo: http://localhost:8080/widget-demo.html
- A/B Test: http://localhost:8080/ab-test-demo.html

**Статус:** ✅ Frontend доступен на `http://localhost:3000` или `http://localhost:8080`

---

## ✅ Проверка всех сервисов

### **Автоматическая проверка**

Запустите скрипт проверки:
```batch
check_services.bat
```

Скрипт проверит:
- ✅ PostgreSQL (порт 5432)
- ✅ MySQL (порт 3306)
- ✅ Qdrant (порт 6333)
- ✅ Backend (порт 8000)
- ✅ Nginx (порт 8080) - опционально
- ✅ Переменные окружения (.env файл)

### **Ручная проверка**

```powershell
# PostgreSQL
python -c "import psycopg2; psycopg2.connect(host='127.0.0.1', port=5432, user='postgres', password='your_secure_password_here', database='chat_ai')"

# MySQL
python -c "import pymysql; pymysql.connect(host='127.0.0.1', port=3306, user='root', password='kultura_password', database='kultura')"

# Qdrant
curl http://localhost:6333/health

# Backend
curl http://localhost:8000/health

# Frontend (если используется Nginx)
curl http://localhost:8080/health
```

---

## 🎯 Быстрый запуск (все сервисы)

Если у вас есть скрипт `start_all_services.bat`:

```batch
start_all_services.bat
```

Этот скрипт запустит:
- MySQL
- Qdrant

**Важно:** PostgreSQL и Backend нужно запустить отдельно!

---

## 📝 Рекомендуемый порядок запуска

### **Полный запуск (все сервисы):**

1. **PostgreSQL** → `start_postgresql.bat` или ручной запуск службы
2. **MySQL** → `start_mysql.bat` (от имени администратора)
3. **Qdrant** → `start_qdrant.bat` (обязательно для диалогового извлечения)
4. **Backend** → `start_backend.bat`
5. **Frontend** → `start_simple_server.bat` или `start_nginx.bat`

### **Минимальный запуск (базовая функциональность):**

1. **PostgreSQL** → обязательно
2. **MySQL** → обязательно
3. **Backend** → обязательно
4. **Frontend** → обязательно

**Примечание:** Без Qdrant правый виджет (диалоговое извлечение) не будет работать, но левый виджет (MySQL поиск) будет работать.

---

## 🌐 Доступ к приложению

После запуска всех сервисов:

### **A/B тестирование (основная страница):**
- **С Nginx:** http://localhost:8080/ab-test-demo.html
- **С простым сервером:** http://localhost:3000/ab-test-demo.html

**Описание:**
- **Левый чат** (`*_mysql`) - MySQL поиск (старый алгоритм)
- **Правый чат** (`*_vector`) - Диалоговое извлечение с накоплением контекста

### **Одиночный виджет:**
- **С Nginx:** http://localhost:8080/widget-demo.html
- **С простым сервером:** http://localhost:3000/widget-demo.html

### **API документация:**
- http://localhost:8000/api/v1/docs

---

## 🔍 Проверка работы диалогового извлечения

### **Тест правого виджета:**

1. Откройте: http://localhost:3000/ab-test-demo.html (или 8080)
2. В правом чате введите: "хочу подарок"
3. Система должна:
   - Извлечь характеристики
   - Показать извлеченные поля
   - Показать кнопку "Начать поиск по введенным параметрам"
4. Введите уточнение: "кружку"
5. Система должна:
   - Обновить характеристики (добавить `name: "кружка"`)
   - Показать обновленные поля
   - Показать кнопку поиска
6. Нажмите кнопку "Начать поиск"
7. Система должна выполнить поиск и показать результаты

---

## ⚠️ Устранение проблем

### **Проблема: PostgreSQL не запускается**

**Решение:**
1. Проверьте службу: `services.msc` → найдите PostgreSQL
2. Запустите службу вручную
3. Проверьте порт: `netstat -an | findstr 5432`
4. Проверьте логи PostgreSQL

### **Проблема: MySQL не запускается**

**Решение:**
1. Запустите `start_mysql.bat` **от имени администратора**
2. Проверьте службу: `sc query MySQL91`
3. Проверьте порт: `netstat -an | findstr 3306`
4. Проверьте логи MySQL

### **Проблема: Qdrant не запускается**

**Решение:**
1. Проверьте наличие `qdrant\qdrant.exe`
2. Если файла нет - скачайте: https://github.com/qdrant/qdrant/releases
3. Распакуйте в папку `qdrant\`
4. Запустите `start_qdrant.bat`

### **Проблема: Backend не запускается**

**Решение:**
1. Проверьте виртуальное окружение: `.\venv\Scripts\Activate.ps1`
2. Проверьте зависимости: `pip install -r backend/requirements.txt`
3. Проверьте порт 8000: `netstat -an | findstr 8000`
4. Если порт занят: `stop_backend.bat` или найдите процесс и завершите
5. Проверьте логи: `backend/logs/app.log`

### **Проблема: Frontend не загружается**

**Решение:**
1. Проверьте, что простой сервер запущен: `start_simple_server.bat`
2. Проверьте порт 3000: `netstat -an | findstr 3000`
3. Проверьте, что файлы есть в `frontend/public/`
4. Если используется Nginx - проверьте конфигурацию: `nginx/nginx.local.conf`

### **Проблема: Диалоговое извлечение не работает**

**Решение:**
1. Проверьте, что Qdrant запущен: http://localhost:6333/health
2. Проверьте переменные окружения: `YANDEX_GPT_API_KEY` и `YANDEX_GPT_FOLDER_ID`
3. Проверьте логи backend: `backend/logs/app.log`
4. Убедитесь, что `session_id` заканчивается на `_vector`

---

## 🛑 Остановка сервисов

### **Остановка Backend:**
```batch
stop_backend.bat
```

### **Остановка Nginx:**
```batch
stop_nginx.bat
```

### **Остановка Qdrant:**
- Закройте окно с Qdrant (Ctrl+C)
- Или через Docker: `docker stop qdrant`

### **Остановка PostgreSQL/MySQL:**
- Через службы Windows: `services.msc`
- Или через командную строку (от администратора):
  ```powershell
  net stop postgresql-x64-15
  net stop MySQL91
  ```

---

## 📊 Схема работы после запуска

```
Пользователь → Frontend (http://localhost:3000)
  ↓
WebSocket → Backend (http://localhost:8000)
  ↓
┌─────────────────────────────────────┐
│ Левый виджет (*_mysql)              │
│ → MySQL поиск (старый алгоритм)     │
└─────────────────────────────────────┘
  ↓
┌─────────────────────────────────────┐
│ Правый виджет (*_vector)            │
│ → Диалоговое извлечение              │
│   → QueryClassifier.classify()      │
│   → CharacteristicsExtractor.extract()│
│   → DialogContext.update()           │
│   → Кнопка "Начать поиск"            │
│   → FullCharacteristicsHybridSearch  │
│     (Qdrant + MySQL BM25)            │
└─────────────────────────────────────┘
```

---

## ✅ Чек-лист запуска

- [ ] PostgreSQL запущен и доступен на `localhost:5432`
- [ ] MySQL запущен и доступен на `localhost:3306`
- [ ] Qdrant запущен и доступен на `http://localhost:6333`
- [ ] Backend запущен и доступен на `http://localhost:8000`
- [ ] Frontend запущен и доступен на `http://localhost:3000` или `8080`
- [ ] Файл `.env` настроен правильно
- [ ] Переменные `YANDEX_GPT_API_KEY` и `YANDEX_GPT_FOLDER_ID` установлены
- [ ] `check_services.bat` показывает все сервисы как работающие

---

## 🎯 Готово!

После выполнения всех шагов проект должен быть полностью запущен и готов к использованию.

**Основные URL:**
- A/B тестирование: http://localhost:3000/ab-test-demo.html
- API документация: http://localhost:8000/api/v1/docs
- Qdrant Dashboard: http://localhost:6333/dashboard

**Для проверки работы:**
1. Откройте A/B тестирование
2. Протестируйте левый чат (MySQL поиск)
3. Протестируйте правый чат (диалоговое извлечение с кнопкой поиска)

