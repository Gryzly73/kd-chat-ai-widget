# 🚀 OpenAI Embeddings Scripts

Скрипты для генерации эмбеддингов и поиска товаров через OpenAI `text-embedding-ada-002`.

## 📁 Файлы

- `generate_embeddings_openai.py` - Генерация эмбеддингов товаров
- `search_products_openai.py` - Поиск товаров по эмбеддингам
- `test_openai_api.py` - Тестирование подключения к OpenAI API

## 🔧 Настройка

### 1. Установка зависимостей
```bash
pip install openai requests python-dotenv mysql-connector-python
```

### 2. Настройка переменных окружения
Создайте файл `.env` в корне проекта:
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
```bash
python scripts/test_openai_api.py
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
```bash
python scripts/generate_embeddings_openai.py --limit 10
```

### Параметры
- `--limit N` - Ограничить количество товаров (по умолчанию: все)
- `--qdrant-url URL` - URL Qdrant сервера (по умолчанию: http://localhost:6333)
- `--collection-name NAME` - Название коллекции (по умолчанию: product_embeddings_openai)
- `--dry-run` - Только анализ без генерации
- `--output-file FILE` - Файл для сохранения результатов

### Примеры
```bash
# Генерация для 50 товаров
python scripts/generate_embeddings_openai.py --limit 50

# Анализ без генерации
python scripts/generate_embeddings_openai.py --dry-run --limit 100

# Сохранение в конкретный файл
python scripts/generate_embeddings_openai.py --limit 20 --output-file my_embeddings.json
```

## 🔍 Поиск товаров

### Одиночный поиск
```bash
python scripts/search_products_openai.py "салатник" --limit 5
```

### Пакетный поиск
```bash
python scripts/search_products_openai.py --batch --queries-file scripts/sample_queries.json --limit 3
```

### Параметры
- `query` - Текст для поиска
- `--limit N` - Количество результатов (по умолчанию: 10)
- `--qdrant-url URL` - URL Qdrant сервера
- `--collection-name NAME` - Название коллекции
- `--stats` - Показать статистику коллекции
- `--stats-only` - Только статистика без поиска
- `--batch` - Пакетный режим
- `--queries-file FILE` - Файл с запросами
- `--output-file FILE` - Файл для сохранения результатов

### Примеры
```bash
# Поиск салатников
python scripts/search_products_openai.py "салатник" --limit 5

# Пакетный поиск
python scripts/search_products_openai.py --batch --queries-file scripts/sample_queries.json --limit 2

# Статистика коллекции
python scripts/search_products_openai.py --stats-only

# Поиск с сохранением результатов
python scripts/search_products_openai.py "посуда" --limit 10 --output-file search_results.json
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

### JSON файл результатов
```json
{
  "metadata": {
    "exported_at": "2025-10-24T01:34:32.835666",
    "total_queries": 20,
    "total_results": 20,
    "collection_name": "product_embeddings_openai",
    "qdrant_url": "http://localhost:6333",
    "method": "openai_text_embedding_ada_002"
  },
  "queries": ["носок", "необычный носок", ...],
  "results": [
    {
      "query": "носок",
      "query_index": 1,
      "results_count": 2,
      "results": [
        {
          "id": 1139000,
          "score": 0.74758947,
          "payload": {
            "product_id": 1139,
            "product_name": "Тапочки  Мягкое утро",
            "field_name": "name",
            "chunk_index": 0,
            "embedding_type": "openai_ada002",
            "generated_at": "2025-10-24T01:24:36.561733"
          }
        }
      ]
    }
  ]
}
```

## 🔄 Полный цикл работы

### 1. Генерация эмбеддингов
```bash
# Генерируем эмбеддинги для всех товаров
python scripts/generate_embeddings_openai.py

# Результат: коллекция product_embeddings_openai в Qdrant
# + файл database/embeddings_openai_TIMESTAMP.json
```

### 2. Поиск товаров
```bash
# Одиночный поиск
python scripts/search_products_openai.py "салатник" --limit 5

# Пакетный поиск
python scripts/search_products_openai.py --batch --queries-file scripts/sample_queries.json --limit 3
```

### 3. Анализ результатов
```bash
# Статистика коллекции
python scripts/search_products_openai.py --stats-only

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

### Характеристики
- **Размер вектора:** 1536 измерений
- **Метрика расстояния:** Cosine similarity
- **Модель:** text-embedding-ada-002
- **Стоимость:** ~$0.0001 за 1K токенов

### Fallback механизм
При ошибке OpenAI API автоматически используется универсальный сервис эмбеддингов:
1. **OpenAI** (основной)
2. **Sentence Transformers** (fallback)
3. **Hash Fallback** (последний fallback)

## 🚨 Устранение неполадок

### Ошибка API ключа
```
❌ OPENAI_API_KEY не настроен
```
**Решение:** Добавьте `OPENAI_API_KEY=your_key` в файл `.env`

### Ошибка подключения к Qdrant
```
❌ Не удалось подключиться к Qdrant
```
**Решение:** Запустите Qdrant сервер: `docker run -p 6333:6333 qdrant/qdrant`

### Ошибка базы данных
```
❌ Ошибка подключения к базе данных
```
**Решение:** Проверьте настройки MySQL в файле `.env`

### Ошибка размера вектора
```
❌ Vector dimension error: expected dim: 1536, got 256
```
**Решение:** Удалите старую коллекцию и создайте новую:
```bash
# Удаление коллекции через API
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
