# 🚀 Руководство по запуску сервисов для проекта YandexGPT

## 📋 Обзор проекта

Проект **yandexgpt** предназначен для генерации эмбеддингов товаров и векторного поиска. Для работы проекта необходимо запустить следующие сервисы:

1. **Qdrant** - векторная база данных для хранения эмбеддингов
2. **MySQL** - реляционная база данных с каталогом товаров
3. **YandexGPT API** - внешний API для генерации эмбеддингов и извлечения характеристик (требует интернет-соединения)

---

## 🔧 1. Qdrant (Векторная база данных)

### Описание
Qdrant используется для хранения векторных представлений (эмбеддингов) товаров и выполнения семантического поиска.

**Порт по умолчанию:** `6333`  
**URL по умолчанию:** `http://localhost:6333`

### Варианты запуска

#### Вариант A: Локальный запуск (Windows) - Рекомендуется

В проекте уже есть готовый исполняемый файл Qdrant:

```batch
# Перейдите в папку с Qdrant
cd qdrant

# Запустите Qdrant
qdrant.exe
```

**Расположение:** `qdrant/qdrant.exe`

После запуска Qdrant будет доступен по адресу:
- **Dashboard:** http://localhost:6333/dashboard
- **API:** http://localhost:6333
- **Health check:** http://localhost:6333/health

#### Вариант B: Docker

Если у вас установлен Docker:

```bash
docker run -d -p 6333:6333 -p 6334:6334 -v qdrant_storage:/qdrant/storage:z --name qdrant qdrant/qdrant
```

#### Вариант C: Скачать и установить вручную

1. Скачайте последнюю версию Qdrant для Windows:
   https://github.com/qdrant/qdrant/releases
   
2. Выберите файл `qdrant-x.x.x-windows-amd64.exe` или `qdrant-x.x.x-windows-amd64.zip`

3. Распакуйте и запустите:
   ```powershell
   .\qdrant.exe
   ```

### Проверка работы Qdrant

```bash
# Проверка через curl
curl http://localhost:6333/collections

# Или откройте в браузере
http://localhost:6333/dashboard
```

### Остановка Qdrant

- Если запущен через `.exe`: нажмите `Ctrl+C` или закройте окно терминала
- Если запущен через Docker: `docker stop qdrant`

---

## 🗄️ 2. MySQL (Реляционная база данных)

### Описание
MySQL содержит каталог товаров с их характеристиками, категориями и другой информацией.

**Порт по умолчанию:** `3306`  
**База данных:** `kultura`

### Запуск MySQL

#### Вариант A: Использование готового скрипта (Windows)

В корне проекта есть скрипт для запуска MySQL:

```batch
# Запустите скрипт от имени администратора
start_mysql.bat
```

**Расположение:** `start_mysql.bat`

**Важно:** Скрипт требует прав администратора для запуска службы MySQL.

#### Вариант B: Ручной запуск службы Windows

```powershell
# Запуск службы MySQL91
net start MySQL91
```

#### Вариант C: Docker

```bash
docker run -d \
  --name mysql \
  -e MYSQL_ROOT_PASSWORD=kultura_password \
  -e MYSQL_DATABASE=kultura \
  -p 3306:3306 \
  mysql:8.0
```

### Настройки подключения

По умолчанию скрипты используют следующие настройки (можно изменить через переменные окружения):

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=kultura_password
DB_NAME=kultura
```

### Проверка работы MySQL

```bash
# Проверка через Python
python -c "import pymysql; pymysql.connect(host='localhost', port=3306, user='root', password='kultura_password', database='kultura'); print('Подключение успешно!')"
```

### Остановка MySQL

```powershell
# Остановка службы
net stop MySQL91
```

---

## 🤖 3. YandexGPT API

### Описание
YandexGPT API используется для:
- Генерации эмбеддингов товаров
- Извлечения характеристик из текстовых описаний товаров
- Структурирования пользовательских запросов

**Требования:** Интернет-соединение и валидные API ключи

### Настройка

#### Шаг 1: Получение API ключей

1. Зарегистрируйтесь в Yandex Cloud: https://cloud.yandex.ru/
2. Создайте сервисный аккаунт
3. Получите API ключ и Folder ID

#### Шаг 2: Настройка переменных окружения

Создайте файл `.env` в корне проекта (или используйте существующий `env.example`):

```env
# YandexGPT API
YANDEX_GPT_API_KEY=your_api_key_here
YANDEX_GPT_FOLDER_ID=your_folder_id_here

# MySQL Database (если нужно переопределить)
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=kultura_password
DB_NAME=kultura
```

**Примечание:** В проекте уже есть файл `env.example` с примером конфигурации.

### Проверка работы YandexGPT API

API проверяется автоматически при запуске скриптов. Если API недоступен, скрипты выдадут соответствующую ошибку.

---

## 📝 Скрипты запуска сервисов

### Доступные скрипты в проекте

#### 1. `start_mysql.bat` (Корень проекта)
Запускает службу MySQL91 на Windows.

**Использование:**
```batch
# Запустите от имени администратора
start_mysql.bat
```

**Расположение:** `start_mysql.bat`

#### 2. Запуск Qdrant вручную

Для Qdrant нет готового `.bat` скрипта, но можно создать свой:

**Создайте файл `start_qdrant.bat` в корне проекта:**

```batch
@echo off
echo Запуск Qdrant...
cd qdrant
start cmd /k qdrant.exe
echo Qdrant запущен на http://localhost:6333
pause
```

### Комплексный скрипт запуска всех сервисов

Можно создать единый скрипт для запуска всех сервисов:

**Создайте файл `start_all_services.bat` в корне проекта:**

```batch
@echo off
echo ========================================
echo Запуск всех сервисов для проекта YandexGPT
echo ========================================
echo.

echo [1/2] Запуск MySQL...
call start_mysql.bat
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Не удалось запустить MySQL
    pause
    exit /b 1
)

echo.
echo [2/2] Запуск Qdrant...
cd qdrant
start cmd /k qdrant.exe
cd ..
timeout /t 3 /nobreak >nul

echo.
echo ========================================
echo Все сервисы запущены!
echo ========================================
echo MySQL: localhost:3306
echo Qdrant: http://localhost:6333
echo.
echo Проверьте работу сервисов перед запуском скриптов проекта.
echo.
pause
```

---

## ✅ Проверка готовности всех сервисов

### Быстрая проверка

Перед запуском скриптов проекта убедитесь, что все сервисы работают:

1. **Qdrant:**
   ```bash
   curl http://localhost:6333/health
   # Или откройте: http://localhost:6333/dashboard
   ```

2. **MySQL:**
   ```bash
   python -c "import pymysql; pymysql.connect(host='localhost', port=3306, user='root', password='kultura_password', database='kultura'); print('OK')"
   ```

3. **YandexGPT API:**
   - Проверяется автоматически при первом использовании
   - Убедитесь, что переменные окружения установлены

### Автоматическая проверка

Создайте скрипт `check_services.bat`:

```batch
@echo off
echo ========================================
echo Проверка сервисов
echo ========================================
echo.

echo [1/3] Проверка Qdrant...
curl -s http://localhost:6333/health >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] Qdrant работает
) else (
    echo [ERROR] Qdrant не доступен
)

echo.
echo [2/3] Проверка MySQL...
python -c "import pymysql; pymysql.connect(host='localhost', port=3306, user='root', password='kultura_password', database='kultura')" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [OK] MySQL работает
) else (
    echo [ERROR] MySQL не доступен
)

echo.
echo [3/3] Проверка переменных окружения...
if defined YANDEX_GPT_API_KEY (
    echo [OK] YANDEX_GPT_API_KEY установлен
) else (
    echo [WARNING] YANDEX_GPT_API_KEY не установлен
)

if defined YANDEX_GPT_FOLDER_ID (
    echo [OK] YANDEX_GPT_FOLDER_ID установлен
) else (
    echo [WARNING] YANDEX_GPT_FOLDER_ID не установлен
)

echo.
pause
```

---

## 🔄 Порядок запуска сервисов

Рекомендуемый порядок запуска:

1. **MySQL** - запустите первым, так как он может потребовать времени на инициализацию
2. **Qdrant** - запустите вторым
3. **Проверьте переменные окружения** для YandexGPT API

После запуска всех сервисов можно приступать к работе со скриптами проекта.

---

## 📚 Связанные документы

- **FINAL_PATHS_REPORT.md** - описание структуры проекта и путей
- **EXTRACT_CHARACTERISTICS_GUIDE.md** - руководство по извлечению характеристик
- **GENERATE_COLLECTIONS_GUIDE.md** - руководство по генерации эмбеддингов
- **SEARCH_FULL_HYBRID_GUIDE.md** - руководство по поиску товаров

---

## 🐛 Решение проблем

### Qdrant не запускается

- Проверьте, не занят ли порт 6333: `netstat -an | findstr 6333`
- Убедитесь, что файл `qdrant.exe` существует и имеет права на выполнение
- Проверьте логи в консоли при запуске

### MySQL не запускается

- Убедитесь, что запускаете скрипт от имени администратора
- Проверьте, что служба MySQL91 установлена: `sc query MySQL91`
- Проверьте логи MySQL

### Ошибки подключения к YandexGPT API

- Проверьте правильность API ключа и Folder ID
- Убедитесь, что есть интернет-соединение
- Проверьте баланс в Yandex Cloud

---

## 📞 Дополнительная информация

Для получения дополнительной информации о проекте см. файл `FINAL_PATHS_REPORT.md` в папке `scripts/`.

