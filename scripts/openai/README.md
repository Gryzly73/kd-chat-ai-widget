# 🚀 OpenAI Embeddings Scripts

Скрипты для генерации эмбеддингов и векторного поиска через OpenAI API.

## 📁 Файлы в этой папке

- **`generate_embeddings_openai.py`** - Генерация эмбеддингов товаров через OpenAI
- **`search_products_openai.py`** - Поиск товаров по эмбеддингам OpenAI
- **`test_openai_api.py`** - Тестирование подключения к OpenAI API

## 🔧 Настройка

### 1. Установка зависимостей

```bash
pip install requests python-dotenv mysql-connector-python sentence-transformers
```

### 2. Настройка переменных окружения

Создайте файл `.env` в **корне проекта** (не в папке openai):

```env
# OpenAI API
OPENAI_API_KEY=your_openai_api_key_here

# База данных MySQL
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=kultura
```

### 3. Запуск Qdrant

```bash
# Запустите Qdrant сервер
docker run -p 6333:6333 qdrant/qdrant
```

## 🧪 Тестирование

### Проверка подключения к OpenAI

Из корневой директории проекта:

```bash
python -m scripts.openai.test_openai_api
```

**Ожидаемый результат:**
```
✅ Подключение к OpenAI API успешно!
📊 Размер эмбединга: 1536 измерений
📈 Первые 5 значений: [0.001234, -0.005678, ...]
💰 Использовано токенов: 8
```

## 🏗️ Генерация эмбеддингов

### Базовое использование

Из корневой директории проекта:

```bash
python -m scripts.openai.generate_embeddings_openai --limit 10
```

### Параметры

- `--limit N` - Ограничить количество товаров для обработки (по умолчанию: все)
- `--qdrant-url URL` - URL Qdrant сервера (по умолчанию: http://localhost:6333)
- `--collection-name NAME` - Название коллекции (по умолчанию: product_embeddings_openai)
- `--dry-run` - Только анализ без генерации эмбеддингов
- `--output-file FILE` - Файл для сохранения результатов

### Примеры

```bash
# Генерация для 50 товаров
python -m scripts.openai.generate_embeddings_openai --limit 50

# Анализ без генерации
python -m scripts.openai.generate_embeddings_openai --dry-run --limit 100

# Сохранение в конкретный файл
python -m scripts.openai.generate_embeddings_openai --limit 20 --output-file ../database/my_embeddings.json
```

## 🔍 Поиск товаров

### Одиночный поиск

Из корневой директории проекта:

```bash
python -m scripts.openai.search_products_openai "салатник" --limit 5
```

### Пакетный поиск

```bash
python -m scripts.openai.search_products_openai --batch --queries-file ../sample_queries.json --limit 3
```

### Параметры

- `query` - Текст для поиска
- `--limit N` - Количество результатов (по умолчанию: 10)
- `--qdrant-url URL` - URL Qdrant сервера
- `--collection-name NAME` - Название коллекции
- `--stats` - Показать статистику коллекции
- `--stats-only` - Только статистика без поиска
- `--batch` - Пакетный режим
- `--queries-file FILE` - Файл с запросами (по умолчанию: ../sample_queries.json)
- `--output-file FILE` - Файл для сохранения результатов

### Примеры

```bash
# Поиск салатников
python -m scripts.openai.search_products_openai "салатник" --limit 5

# Пакетный поиск
python -m scripts.openai.search_products_openai --batch --queries-file ../sample_queries.json --limit 2

# Статистика коллекции
python -m scripts.openai.search_products_openai --stats-only

# Поиск с сохранением результатов
python -m scripts.openai.search_products_openai "посуда" --limit 10 --output-file ../results/search_results.json
```

## 📊 Результаты

### Консольный вывод

```
================================================================================
РЕЗУЛЬТАТЫ ПОИСКА OPENAI
================================================================================

[PRODUCT] Товар #1
   ID товара: 1124
   Название: Салатник большой Ботаника
   Поле: name
   Чанк: 0
   Схожесть: 0.8670
   Текст: Салатник большой Ботаника...
   Тип эмбединга: openai_ada002
   Создан: 2025-10-24T01:17:19.027573
```

### Статистика генерации

```
================================================================================
ФИНАЛЬНАЯ СТАТИСТИКА OPENAI
================================================================================
Всего товаров: 100
Обработано товаров: 100
Всего чанков: 100
Успешных эмбеддингов: 100
Неудачных эмбеддингов: 0
Вставлено в Qdrant: 100

Время выполнения: 120.45 секунд

OpenAI эмбеддинги: 100
Fallback эмбеддинги: 0

Процент успеха: 100.0%
================================================================================
```

## 🔄 Полный цикл работы

### 1. Генерация эмбеддингов

```bash
# Генерируем эмбеддинги для всех товаров
python -m scripts.openai.generate_embeddings_openai

# Результат: коллекция product_embeddings_openai в Qdrant
# + файл ../database/embeddings_openai_TIMESTAMP.json
```

### 2. Поиск товаров

```bash
# Одиночный поиск
python -m scripts.openai.search_products_openai "салатник" --limit 5

# Пакетный поиск
python -m scripts.openai.search_products_openai --batch --queries-file ../sample_queries.json --limit 3
```

### 3. Анализ результатов

```bash
# Статистика коллекции
python -m scripts.openai.search_products_openai --stats-only

# Результат:
# Название: product_embeddings_openai
# Количество точек (чанков): 1500
# Размер вектора: 1536
# Метрика расстояния: Cosine
```

## 🎯 Особенности OpenAI Embeddings

### Преимущества

- ✅ **Высокое качество** - OpenAI использует продвинутые модели
- ✅ **Семантическое понимание** - понимает контекст и смысл
- ✅ **Многоязычность** - работает с русским и другими языками
- ✅ **Стабильность** - надежный API от OpenAI
- ✅ **Fallback механизм** - автоматически переключается на альтернативные методы при ошибке

### Характеристики

- **Размер вектора:** 1536 измерений
- **Метрика расстояния:** Cosine similarity
- **Модель:** text-embedding-ada-002
- **Стоимость:** ~$0.0001 за 1K токенов

### Fallback механизм

При ошибке OpenAI API автоматически используется универсальный сервис эмбеддингов:

1. **OpenAI** (основной) - 1536 измерений
2. **Sentence Transformers** (fallback) - 312 измерений
3. **Hash Fallback** (последний fallback) - 1536 измерений

## 🚨 Устранение неполадок

### Ошибка API ключа

```
❌ OPENAI_API_KEY не настроен
```

**Решение:** Добавьте `OPENAI_API_KEY=your_key` в файл `.env` в корне проекта

### Ошибка подключения к Qdrant

```
❌ Не удалось подключиться к Qdrant
```

**Решение:** Запустите Qdrant сервер:
```bash
docker run -p 6333:6333 qdrant/qdrant
```

### Ошибка базы данных

```
❌ Ошибка подключения к базе данных
```

**Решение:** Проверьте настройки MySQL в файле `.env` в корне проекта

### Ошибка импорта

```
❌ ModuleNotFoundError: No module named 'scripts.universal_embedding_service'
```

**Решение:** Убедитесь, что запускаете скрипты из корневой директории проекта:
```bash
python -m scripts.openai.test_openai_api
```

### Ошибка размера вектора

```
❌ Vector dimension error: expected dim: 1536, got 256
```

**Решение:** Удалите старую коллекцию и создайте новую:
```bash
curl -X DELETE http://localhost:6333/collections/product_embeddings_openai
```

## 📈 Производительность

### Время генерации

- **1 товар:** ~0.5-1 секунда
- **100 товаров:** ~1-2 минуты
- **1000 товаров:** ~10-15 минут

### Время поиска

- **Одиночный запрос:** ~0.1-0.3 секунды
- **Пакетный поиск (20 запросов):** ~2-5 секунд

### Использование памяти

- **Генерация:** ~100-200 MB
- **Поиск:** ~50-100 MB

## 🎉 Готово к использованию!

Теперь у вас есть полный набор скриптов для работы с OpenAI эмбеддингами:

- ✅ Генерация эмбеддингов товаров
- ✅ Поиск по эмбеддингам
- ✅ Пакетная обработка
- ✅ Сохранение результатов
- ✅ Fallback механизм
- ✅ Подробное логирование

## 📝 Примечания

### Рабочая директория

**Всегда запускайте скрипты из корневой директории проекта:**
```bash
cd C:\Users\Asus\Documents\Job\kd-chat-ai-widget
python -m scripts.openai.test_openai_api
```

### Относительные пути

- `.env` файл должен быть в корне проекта
- `sample_queries.json` должен быть в `scripts/`
- Результаты сохраняются в `database/` и `results/`

### Зависимости

Все скрипты используют общий модуль `scripts.universal_embedding_service`, который предоставляет fallback механизм для генерации эмбеддингов.

