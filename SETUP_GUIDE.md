# 🚀 Руководство по настройке и запуску проекта

## Быстрый старт

### Вариант 1: Автоматическая настройка и запуск

```bash
# Проверка зависимостей и автоматический запуск всех сервисов
setup_and_check.bat --auto-start
```

Этот скрипт:
- ✅ Проверит все зависимости (Python, Node.js, Docker)
- ✅ Проверит статус всех сервисов
- ✅ Автоматически запустит не запущенные сервисы
- ✅ Покажет итоговый статус

### Вариант 2: Только проверка

```bash
# Только проверка без запуска
setup_and_check.bat
```

---

## Что делает скрипт `setup_and_check.bat`

### Этап 1: Проверка зависимостей

Проверяет наличие:
1. **Python 3.10+** — для Backend
2. **Node.js 18+** — для Frontend (опционально)
3. **Docker** — для Qdrant (опционально)
4. **Виртуальное окружение** — `backend/venv`
5. **Файл .env** — переменные окружения

### Этап 2: Проверка статуса сервисов

Проверяет статус:
1. **PostgreSQL** (порт 5432)
2. **MySQL** (порт 3306)
3. **Qdrant** (порт 6333)
4. **Backend** (порт 8000)
5. **Nginx** (порт 8080)

### Этап 3: Автоматический запуск (если `--auto-start`)

Если сервис не запущен и указан флаг `--auto-start`:
- **PostgreSQL** → вызывает `start_postgresql.bat`
- **MySQL** → вызывает `start_mysql.bat`
- **Qdrant** → запускает Docker контейнер
- **Backend** → вызывает `start_backend.bat`
- **Nginx** → вызывает `start_nginx.bat`

### Этап 4: Проверка переменных окружения

Проверяет наличие в `.env`:
- `YANDEX_GPT_API_KEY`
- `YANDEX_GPT_FOLDER_ID`

---

## Использование

### Первый запуск

```bash
# 1. Проверка зависимостей
setup_and_check.bat

# 2. Если все зависимости установлены, запуск сервисов
setup_and_check.bat --auto-start
```

### Ежедневное использование

```bash
# Быстрая проверка и запуск
setup_and_check.bat --auto-start
```

### Только проверка статуса

```bash
# Проверка без запуска
setup_and_check.bat

# Или используйте отдельный скрипт
check_services.bat
```

---

## Ручной запуск сервисов

Если автоматический запуск не работает, запустите вручную:

### 1. PostgreSQL
```bash
start_postgresql.bat
```
**Требуются права администратора**

### 2. MySQL
```bash
start_mysql.bat
```
**Требуются права администратора**

### 3. Qdrant
```bash
docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant
```

### 4. Backend
```bash
start_backend.bat
```

### 5. Nginx
```bash
start_nginx.bat
```

---

## Проверка после запуска

После запуска всех сервисов проверьте:

```bash
check_services.bat
```

Или откройте в браузере:
- **Backend**: http://localhost:8000/api/v1/health
- **Frontend**: http://localhost:8080/widget-demo.html
- **A/B Test**: http://localhost:8080/ab-test-demo.html

---

## Решение проблем

### Проблема: "Требуются права администратора"

**Решение:**
- Запустите скрипт от имени администратора
- Или запустите `start_postgresql.bat` и `start_mysql.bat` вручную от администратора

### Проблема: "Python не найден"

**Решение:**
- Установите Python 3.10+ с https://www.python.org/
- Добавьте Python в PATH при установке

### Проблема: "Docker не найден"

**Решение:**
- Установите Docker Desktop с https://www.docker.com/
- Запустите Docker Desktop
- Qdrant не обязателен для работы (Vector чат переключится на MySQL)

### Проблема: "Файл .env не найден"

**Решение:**
```bash
copy env.example .env
# Отредактируйте .env и добавьте ваши ключи API
```

### Проблема: "Виртуальное окружение не найдено"

**Решение:**
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

---

## Примеры вывода

### Успешный запуск
```
[SUCCESS] Все сервисы запущены и работают!

Система готова к использованию:
  - Обычный чат: http://localhost:8080/widget-demo.html
  - A/B тестирование: http://localhost:8080/ab-test-demo.html
  - API документация: http://localhost:8000/api/v1/docs
```

### С предупреждениями
```
[WARNING] Основные зависимости установлены
Обнаружено предупреждений: 2

Для запуска всех сервисов используйте:
  setup_and_check.bat --auto-start
```

### С ошибками
```
[ERROR] Обнаружено ошибок: 1
Обнаружено предупреждений: 2

Исправьте ошибки перед использованием проекта.
```

---

## Дополнительные скрипты

- `check_services.bat` — проверка статуса всех сервисов
- `check_services_docker.bat` — проверка Docker контейнеров
- `start_postgresql.bat` — запуск PostgreSQL
- `start_mysql.bat` — запуск MySQL
- `start_backend.bat` — запуск Backend
- `start_nginx.bat` — запуск Nginx
- `start_qdrant.bat` — запуск Qdrant

---

## Следующие шаги

После успешного запуска:

1. **Откройте A/B тестирование**: http://localhost:8080/ab-test-demo.html
2. **Протестируйте оба чата**: MySQL и Vector
3. **Сравните метрики**: время ответа, количество товаров
4. **Соберите данные**: для принятия решения о переходе на Vector поиск

