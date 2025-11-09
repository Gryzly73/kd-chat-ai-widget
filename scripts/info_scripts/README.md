# 📁 Scripts Directory

Папка `scripts` содержит набор утилит для работы с AI классификацией, векторными базами данных, тестированием и проверкой зависимостей.

## 🆕 **НОВОЕ: ПАКЕТНАЯ ФУНКЦИОНАЛЬНОСТЬ**

Все основные скрипты поиска теперь поддерживают пакетную обработку:
- **Загрузка запросов** из файлов (JSON, TXT, CSV)
- **Пакетный поиск** по всем запросам
- **Автоматическое сохранение** результатов в папку `results/`

**Быстрый старт:**
```bash
# Пакетный поиск через основной скрипт
python -m scripts.search_products_qdrant --batch --limit 5

# Пакетный поиск через YandexGPT
python -m scripts.search_products_yandex --batch --limit 3
```

📖 **Подробная документация:** [BATCH_FUNCTIONALITY_GUIDE.md](BATCH_FUNCTIONALITY_GUIDE.md)

---

## 🎯 Общая структура

```
scripts/
├── 🔧 Утилиты проверки
│   └── check_dependencies.py
├── 🤖 AI/ML скрипты  
│   ├── generate_embeddings_qdrant.py
│   └── load_embeddings_to_mock.py
├── 🔍 Поиск и векторные БД
│   ├── search_products_qdrant.py
│   ├── search_products_qdrant_batch.py
│   ├── performance_test_qdrant.py
│   └── quick_performance_test.py
└── 🧪 Тестирование
    ├── batch_test_queries.py
    ├── interactive_test.py
    └── quick_test_query.py
```

---

## 🔧 Утилиты проверки

### `check_dependencies.py`
**Назначение:** Проверка зависимостей и окружения

**Ресурсы:**
- Python версия
- Установленные модули
- API ключи
- БД соединения

**Функции проверяет:**
- ✅ Версию Python (3.8+)
- ✅ Установленные модули (requests, mysql-connector, etc.)
- ✅ API ключи YandexGPT
- ✅ Подключение к MySQL/PostgreSQL
- ✅ Доступность Qdrant сервера

**Использование:**
```bash
python -m scripts.check_dependencies
```

---

## 🤖 AI/ML скрипты

### `generate_embeddings_qdrant.py`
**Назначение:** Генерация реальных AI эмбеддингов из MySQL в Qdrant

**Ресурсы:**
- 📊 **MySQL БД** - источник товаров
- 🤖 **YandexGPT** - генерация эмбеддингов (1536 размер)
- 🗄️ **Qdrant** - векторная БД для хранения

**Функции проверяет:**
- ✅ Подключение к MySQL
- ✅ Работу AI сервиса
- ✅ Создание коллекций в Qdrant
- ✅ Загрузку векторов

**Использование:**
```bash
python -m scripts.generate_embeddings_qdrant --limit 100
python -m scripts.generate_embeddings_qdrant --batch-size 50 --dry-run
python -m scripts.generate_embeddings_qdrant --qdrant-url http://localhost:6333
```

**Параметры:**
- `--limit N` - ограничить количество товаров
- `--batch-size N` - размер батча для обработки
- `--dry-run` - тестовый режим без сохранения
- `--qdrant-url URL` - URL Qdrant сервера

### `load_embeddings_to_mock.py`
**Назначение:** Загрузка эмбеддингов в mock Qdrant сервер

**Ресурсы:**
- 📄 **JSON файлы** - готовые эмбеддинги
- 🧪 **Mock Qdrant** - тестовый сервер

**Функции проверяет:**
- ✅ Чтение JSON файлов
- ✅ Подключение к mock серверу
- ✅ Загрузку данных в тестовую БД

**Использование:**
```bash
python -m scripts.load_embeddings_to_mock --file embeddings.json
python -m scripts.load_embeddings_to_mock --limit 100 --mock-url http://localhost:6334
```

**Параметры:**
- `--file FILE` - путь к JSON файлу с эмбеддингами
- `--limit N` - ограничить количество загружаемых записей
- `--mock-url URL` - URL mock сервера
- `--collection NAME` - имя коллекции

---

## 🔍 Поиск и векторные БД

### `search_products_qdrant.py`
**Назначение:** Поиск товаров через векторную БД

**Ресурсы:**
- 🔍 **Qdrant** - векторная БД (реальная или mock)
- 🤖 **AI сервис** - генерация эмбеддингов запросов

**Функции проверяет:**
- ✅ Подключение к Qdrant
- ✅ Поиск похожих векторов
- ✅ Парсинг результатов
- ✅ Статистику коллекций

**Использование:**
```bash
python -m scripts.search_products_qdrant "носок" --limit 5
python -m scripts.search_products_qdrant "теплые носки" --qdrant-url http://localhost:6333
python -m scripts.search_products_qdrant --stats-only
```

**Параметры:**
- `query` - текст для поиска (обязательный)
- `--limit N` - количество результатов
- `--qdrant-url URL` - URL Qdrant сервера
- `--stats-only` - показать только статистику коллекции

### `search_products_qdrant_batch.py` ⭐ **НОВЫЙ**
**Назначение:** Пакетный поиск товаров с оптимизациями для реального Qdrant

**Ресурсы:**
- 🔍 **Qdrant** - векторная БД (реальная или mock)
- 🤖 **AI сервис** - генерация эмбеддингов запросов
- 📄 **Файлы запросов** - JSON, CSV, TXT форматы
- 📊 **Детальные метрики** - производительность и статистика

**Функции проверяет:**
- ✅ Пакетный поиск множества запросов
- ✅ Параллельное выполнение с пулингом соединений
- ✅ Детальные метрики производительности
- ✅ Оптимизированную работу с реальным Qdrant
- ✅ Сохранение результатов в различных форматах

**Использование:**
```bash
# Пакетный поиск с файлом запросов
python -m scripts.search_products_qdrant_batch --queries-file queries.json --limit 10

# Параллельный поиск с оптимизацией
python -m scripts.search_products_qdrant_batch --max-workers 8 --parallel

# Сохранение в разных форматах
python -m scripts.search_products_qdrant_batch --format csv --output-file results.csv

# Только статистика коллекции
python -m scripts.search_products_qdrant_batch --stats-only
```

**Параметры:**
- `--queries-file FILE` - файл с запросами (JSON, CSV, TXT)
- `--output-file FILE` - файл для сохранения результатов
- `--format FORMAT` - формат вывода (json, csv, txt)
- `--limit N` - количество результатов на запрос
- `--max-workers N` - максимальное количество потоков
- `--parallel` - использовать параллельное выполнение
- `--score-threshold FLOAT` - минимальный порог схожести
- `--qdrant-url URL` - URL Qdrant сервера

### `performance_test_qdrant.py` ⭐ **НОВЫЙ**
**Назначение:** Комплексное тестирование производительности Qdrant

**Ресурсы:**
- 🔍 **Qdrant** - векторная БД для тестирования
- 📊 **Графики** - визуализация результатов (matplotlib)
- 📈 **Статистика** - детальный анализ производительности

**Функции проверяет:**
- ✅ Производительность с разным количеством потоков
- ✅ Влияние лимитов результатов на скорость
- ✅ Эффективность фильтров и порогов схожести
- ✅ Сравнение последовательного и параллельного выполнения
- ✅ Создание графиков и отчетов

**Использование:**
```bash
# Полный тест производительности
python -m scripts.performance_test_qdrant

# Тест с настройками
python -m scripts.performance_test_qdrant --queries-count 50 --iterations 3
```

**Параметры:**
- `--qdrant-url URL` - URL Qdrant сервера
- `--queries-count N` - количество тестовых запросов
- `--iterations N` - количество итераций для каждого теста

### `quick_performance_test.py` ⭐ **НОВЫЙ**
**Назначение:** Быстрый тест производительности Qdrant

**Ресурсы:**
- 🔍 **Qdrant** - векторная БД для быстрого тестирования
- ⚡ **Оптимизация** - быстрая проверка производительности

**Функции проверяет:**
- ✅ Быструю проверку производительности
- ✅ Базовые метрики времени выполнения
- ✅ Рекомендации по оптимизации
- ✅ Процентное распределение времени

**Использование:**
```bash
# Быстрый тест
python -m scripts.quick_performance_test

# Тест с настройками
python -m scripts.quick_performance_test --queries-count 20 --max-workers 6
```

**Параметры:**
- `--qdrant-url URL` - URL Qdrant сервера
- `--queries-count N` - количество тестовых запросов
- `--limit N` - лимит товаров на запрос
- `--max-workers N` - максимальное количество потоков

---

## 🧪 Тестирование

### `batch_test_queries.py`
**Назначение:** Пакетное тестирование запросов с AI классификацией

**Ресурсы:**
- 📝 **test_queries.py** - наборы тестовых запросов
- 🤖 **YandexGPT** - классификация запросов

**Функции проверяет:**
- ✅ Классификацию множества запросов
- ✅ Извлечение слотов
- ✅ Уверенность AI
- ✅ Сохранение результатов

**Использование:**
```bash
python -m scripts.batch_test_queries --save-results
python -m scripts.batch_test_queries --queries extended
```

**Параметры:**
- `--save-results` - сохранить результаты в файл
- `--queries TYPE` - тип запросов (basic/extended)

### `interactive_test.py`
**Назначение:** Интерактивное тестирование запросов

**Ресурсы:**
- 🤖 **YandexGPT** - классификация в реальном времени
- 👤 **Пользовательский ввод** - интерактивные запросы

**Функции проверяет:**
- ✅ Классификацию в реальном времени
- ✅ Интерактивный ввод/вывод
- ✅ Детальный анализ результатов

**Использование:**
```bash
python -m scripts.interactive_test
```

**Особенности:**
- Интерактивный режим с командной строкой
- Детальный анализ каждого запроса
- Возможность сохранения результатов
- Команды для управления (help, quit, save)

### `quick_test_query.py`
**Назначение:** Быстрое тестирование одного запроса

**Ресурсы:**
- 🤖 **YandexGPT** - классификация одного запроса
- 📝 **Командная строка** - передача запроса

**Функции проверяет:**
- ✅ Классификацию одиночного запроса
- ✅ Быстрый анализ результата
- ✅ Отображение слотов и уверенности

**Использование:**
```bash
python -m scripts.quick_test_query "найди красные кроссовки"
python -m scripts.quick_test_query "покажи раздел электроники"
```

---

## 🔄 Типичные рабочие процессы

### 1. Полный цикл работы с векторной БД
```bash
# 1. Проверка зависимостей
python -m scripts.check_dependencies

# 2. Генерация эмбеддингов
python -m scripts.generate_embeddings_qdrant --limit 1000

# 3. Поиск товаров
python -m scripts.search_products_qdrant "теплые носки" --limit 10

# 4. Пакетный поиск с оптимизацией
python -m scripts.search_products_qdrant_batch --queries-file queries.json --max-workers 8
```

### 2. Тестирование производительности
```bash
# Быстрый тест производительности
python -m scripts.quick_performance_test --queries-count 20

# Полный тест с графиками
python -m scripts.performance_test_qdrant --queries-count 50 --iterations 3
```

### 3. Тестирование с mock сервером
```bash
# 1. Загрузка в mock
python -m scripts.load_embeddings_to_mock --file database/embeddings_qdrant_20251020_190550.json

# 2. Поиск через mock
python -m scripts.search_products_qdrant "носок" --qdrant-url http://localhost:6334

# 3. Пакетный поиск через mock
python -m scripts.search_products_qdrant_batch --qdrant-url http://localhost:6334 --stats-only
```

### 3. Тестирование AI классификации
```bash
# Быстрый тест
python -m scripts.quick_test_query "найди тарелки"

# Пакетное тестирование
python -m scripts.batch_test_queries --save-results

# Интерактивное тестирование
python -m scripts.interactive_test
```

---

## 🎯 Основные ресурсы

| Ресурс | Скрипты | Назначение |
|--------|---------|------------|
| **MySQL** | `generate_embeddings_qdrant.py` | Источник товаров |
| **YandexGPT** | Все AI скрипты | Генерация эмбеддингов и классификация |
| **Qdrant** | `generate_embeddings_qdrant.py`, `search_products_qdrant.py` | Векторная БД |
| **Mock Qdrant** | `load_embeddings_to_mock.py`, `search_products_qdrant.py` | Тестирование |
| **JSON файлы** | `load_embeddings_to_mock.py`, `batch_test_queries.py` | Данные и результаты |
| **test_queries.py** | `batch_test_queries.py`, `interactive_test.py` | Тестовые запросы |

---

## 🚀 Быстрый старт

### Проверка системы
```bash
python -m scripts.check_dependencies
```

### Быстрое тестирование производительности
```bash
python -m scripts.quick_performance_test
```

### Быстрое тестирование поиска
```bash
python -m scripts.search_products_qdrant_batch --stats-only
```

### Полный цикл с векторной БД
```bash
python -m scripts.generate_embeddings_qdrant && python -m scripts.search_products_qdrant_batch --queries-file sample_queries.json
```

---

## 📋 Требования

- Python 3.8+
- Установленные зависимости (см. `requirements.txt`)
- Настроенные API ключи YandexGPT
- Доступ к MySQL БД (для генерации эмбеддингов)
- Qdrant сервер (реальный или mock)

---

## 🔧 Настройка

1. Установите зависимости:
```bash
pip install -r requirements.txt
```

2. Настройте переменные окружения в `.env`:
```bash
YANDEX_GPT_API_KEY=your_api_key
YANDEX_GPT_FOLDER_ID=your_folder_id
MYSQL_HOST=localhost
MYSQL_USER=your_user
MYSQL_PASSWORD=your_password
MYSQL_DB=your_database
```

3. Запустите проверку зависимостей:
```bash
python -m scripts.check_dependencies
```

---

## 📚 Дополнительная документация

- [QDRANT_GUIDE.md](../tests/QDRANT_GUIDE.md) - Руководство по Qdrant
- [EMBEDDINGS_GUIDE.md](../tests/EMBEDDINGS_GUIDE.md) - Руководство по эмбеддингам
- [TESTING_GUIDE.md](../tests/TESTING_GUIDE.md) - Руководство по тестированию
- [REAL_LLM_TESTING_README.md](../tests/REAL_LLM_TESTING_README.md) - Тестирование с реальным LLM
