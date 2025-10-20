# 🚀 Интеграция с Qdrant векторной базой данных

## 📋 Обзор

Этот набор скриптов обеспечивает полную интеграцию с **Qdrant** - реальной векторной базой данных для работы с эмбедингами товаров каталога.

## 🛠️ Установка и настройка

### 1. Установка зависимостей

```bash
pip install -r requirements_qdrant.txt
```

### 2. Установка и запуск Qdrant

#### **Вариант A: Docker (рекомендуется)**
```bash
# Запуск Qdrant через Docker
docker run -p 6333:6333 qdrant/qdrant
```

#### **Вариант B: Локальная установка**
```bash
# Скачать Qdrant
curl -L https://github.com/qdrant/qdrant/releases/latest/download/qdrant-x86_64-unknown-linux-gnu.tar.gz | tar xz

# Запуск
./qdrant
```

#### **Вариант C: Python клиент**
```bash
pip install qdrant-client
```

### 3. Проверка подключения

```bash
curl http://localhost:6333/collections
```

## 📁 Файлы системы

| Файл | Описание |
|------|----------|
| `generate_embeddings_qdrant.py` | Генерация эмбедингов с сохранением в Qdrant |
| `search_products_qdrant.py` | Поиск похожих товаров через Qdrant |
| `search_json_files.py` | Поиск по JSON файлам (без векторной БД) |
| `requirements_qdrant.txt` | Зависимости для работы с Qdrant |

## 🚀 Использование

### Генерация эмбедингов

```bash
# Генерация для всех товаров с сохранением в Qdrant
python generate_embeddings_qdrant.py

# Генерация для ограниченного количества товаров
python generate_embeddings_qdrant.py --limit 100

# Генерация с кастомным URL Qdrant
python generate_embeddings_qdrant.py --qdrant-url http://qdrant.example.com:6333

# Только анализ без генерации
python generate_embeddings_qdrant.py --dry-run --limit 10

# Работа только с файлами (без Qdrant)
python generate_embeddings_qdrant.py --no-qdrant --limit 50
```

### Поиск товаров

```bash
# Поиск похожих товаров
python search_products_qdrant.py "красивая тарелка"

# Поиск с ограничением результатов
python search_products_qdrant.py "фарфоровая посуда" --limit 5

# Показать статистику коллекции
python search_products_qdrant.py "тест" --stats

# Поиск с кастомным URL Qdrant
python search_products_qdrant.py "салатник" --qdrant-url http://qdrant.example.com:6333
```

### Поиск по JSON файлам (без Qdrant)

```bash
# Поиск по всем JSON файлам
python search_json_files.py "красивая посуда" --limit 5

# Поиск по конкретному файлу
python search_json_files.py "фарфоровая посуда" --file database/embeddings_qdrant_20251019_140000.json --limit 3

# Статистика загруженных данных
python search_json_files.py "test" --stats
```

## 📊 Структура данных в Qdrant

### Коллекция: `product_embeddings`

```json
{
  "vectors": {
    "size": 1536,
    "distance": "Cosine"
  }
}
```

### Структура точки данных

```json
{
  "id": "12_combined_0",
  "vector": [0.3937, -0.2073, -0.0747, ...], // 1536 элементов
  "payload": {
    "product_id": 12,
    "field_name": "combined",
    "chunk_index": 0,
    "chunk_text": "Наименование товара - Салатник...",
    "generated_at": "2025-10-19T13:20:45.442399",
    "embedding_type": "hash_based"
  }
}
```

## 🔧 API методы

### QdrantClient

| Метод | Описание |
|-------|----------|
| `test_connection()` | Проверка подключения к Qdrant |
| `create_collection()` | Создание коллекции |
| `insert_embeddings(embeddings)` | Вставка эмбедингов |
| `search_similar(query_vector, limit)` | Поиск похожих |
| `get_collection_info()` | Информация о коллекции |

### ProductSearchQdrant

| Метод | Описание |
|-------|----------|
| `generate_query_embedding(text)` | Генерация эмбединга запроса |
| `search_similar_products(query, limit)` | Поиск товаров |
| `format_search_results(results)` | Форматирование результатов |
| `get_collection_stats()` | Статистика коллекции |

## 📈 Примеры использования

### 1. Полная генерация эмбедингов

```bash
# Генерация для всех товаров
python generate_embeddings_qdrant.py

# Результат:
# ✅ Подключение к Qdrant установлено: http://localhost:6333
# ✅ Коллекция 'product_embeddings' создана
# 📦 Получено 705 товаров из базы данных
# 🔄 Обработка товара ID: 12 - Салатник Облачные фантазии...
# ✅ Вставлено 705 эмбедингов в Qdrant
# 📊 Статистика коллекции Qdrant: 705 точек
```

### 2. Поиск товаров

```bash
python search_products_qdrant.py "красивая посуда" --limit 5

# Результат:
# 🔍 Поиск товаров по запросу: 'красивая посуда'
# ✅ Сгенерирован эмбединг запроса размером 1536
# 🎯 Найдено 5 похожих товаров
# 
# 📦 Товар #1
#    ID товара: 12
#    Схожесть: 0.8543
#    Текст: Наименование товара - Салатник Облачные фантазии...
```

### 3. Статистика коллекции

```bash
python search_products_qdrant.py "test" --stats

# Результат:
# 📊 ИНФОРМАЦИЯ О КОЛЛЕКЦИИ
# Название: product_embeddings
# Размер вектора: 1536
# Метрика расстояния: Cosine
# Количество точек: 705
# Статус: green
```

## ⚙️ Конфигурация

### Параметры командной строки

#### generate_embeddings_qdrant.py

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `--limit` | Ограничение количества товаров | Все |
| `--batch-size` | Размер батча | 10 |
| `--dry-run` | Только анализ | False |
| `--qdrant-url` | URL Qdrant сервера | http://localhost:6333 |
| `--no-qdrant` | Не использовать Qdrant | False |

#### search_products_qdrant.py

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `query` | Текст для поиска | Обязательный |
| `--limit` | Количество результатов | 10 |
| `--qdrant-url` | URL Qdrant сервера | http://localhost:6333 |
| `--stats` | Показать статистику | False |

#### search_json_files.py

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `query` | Текст для поиска | Обязательный |
| `--limit` | Количество результатов | 10 |
| `--file` | Конкретный файл | Все файлы |
| `--database-dir` | Каталог с файлами | database |
| `--stats` | Показать статистику | False |

## 🔍 Типы эмбедингов

### Hash-based эмбединги

- **Размер:** 1536 элементов
- **Диапазон:** [-1, 1]
- **Основа:** SHA-256 хеш текста
- **Детерминированность:** Да (одинаковый текст = одинаковый эмбединг)
- **Скорость:** Очень быстро
- **Качество:** Базовое семантическое представление

## 📊 Мониторинг и отладка

### Логи

```bash
# Логи генерации эмбедингов
tail -f embeddings_qdrant_generation.log

# Логи поиска (в консоли)
python search_products_qdrant.py "запрос" --limit 5
```

### Проверка состояния Qdrant

```bash
# Проверка здоровья
curl http://localhost:6333/health

# Список коллекций
curl http://localhost:6333/collections

# Информация о коллекции
curl http://localhost:6333/collections/product_embeddings
```

## 🚨 Устранение неполадок

### Проблема: Qdrant недоступен

```bash
# Проверка статуса сервера
curl http://localhost:6333/health

# Перезапуск через Docker
docker restart qdrant-container

# Перезапуск локально
pkill qdrant
./qdrant
```

### Проблема: Коллекция не создается

```bash
# Проверка существующих коллекций
curl http://localhost:6333/collections

# Удаление коллекции (если нужно)
curl -X DELETE http://localhost:6333/collections/product_embeddings
```

### Проблема: Медленный поиск

```bash
# Проверка количества точек
curl http://localhost:6333/collections/product_embeddings

# Ограничение результатов поиска
python search_products_qdrant.py "запрос" --limit 5
```

## 🎯 Преимущества Qdrant

1. **⚡ Быстрый поиск** - оптимизированные алгоритмы поиска
2. **📈 Масштабируемость** - поддержка миллионов векторов
3. **🔍 Семантический поиск** - поиск по смыслу
4. **🛠️ Гибкость** - различные метрики расстояния
5. **💾 Персистентность** - данные сохраняются на диск
6. **🔌 REST API** - простое взаимодействие
7. **🐳 Docker поддержка** - легкое развертывание
8. **🔧 Фильтрация** - поиск с условиями

## 📚 Дополнительные ресурсы

- [Документация Qdrant](https://qdrant.tech/documentation/)
- [API Reference](https://qdrant.github.io/qdrant/redoc/index.html)
- [Примеры использования](https://github.com/qdrant/qdrant)
- [Docker Hub](https://hub.docker.com/r/qdrant/qdrant)

## 🔄 Миграция с Orbant

Если вы использовали Orbant (который оказался несуществующим), просто замените:

```bash
# Было (не работает)
python generate_embeddings_orbant.py --limit 100
python search_products_orbant.py "запрос"

# Стало (работает)
python generate_embeddings_qdrant.py --limit 100
python search_products_qdrant.py "запрос"
```

**Qdrant - это реальная, проверенная векторная база данных!** 🎯
