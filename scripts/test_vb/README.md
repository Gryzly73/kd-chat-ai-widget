# Тестирование Sentence Transformers для русского языка

Этот набор скриптов предназначен для тестирования работы Sentence Transformers с русским языком в изолированной среде.

## 📁 Структура файлов

```
scripts/test_vb/
├── generate_test_vectors.py    # Генератор тестовой векторной базы
├── search_test_vectors.py       # Поиск по векторной базе
├── test_phrases.json           # Набор тестовых русских фраз
└── README.md                   # Этот файл
```

## 🚀 Быстрый старт

### 1. Генерация тестовой векторной базы

```bash
# Запуск генератора (требует запущенный Qdrant)
python scripts/test_vb/generate_test_vectors.py

# Без сохранения в Qdrant (только файл)
python scripts/test_vb/generate_test_vectors.py --no-qdrant

# С указанием URL Qdrant
python scripts/test_vb/generate_test_vectors.py --qdrant-url http://localhost:6333
```

### 2. Поиск по векторной базе

```bash
# Простой поиск
python scripts/test_vb/search_test_vectors.py "привет"

# Поиск с ограничением результатов
python scripts/test_vb/search_test_vectors.py "погода" --limit 3

# Поиск с порогом релевантности
python scripts/test_vb/search_test_vectors.py "машина" --score-threshold 0.5

# Поиск с сохранением результатов
python scripts/test_vb/search_test_vectors.py "кот" --save-results

# Поиск с указанием файла для сохранения
python scripts/test_vb/search_test_vectors.py "солнце" --output-file my_results
```

## 📊 Что создается

### Файлы генератора (`generate_test_vectors.py`)

**Выходной файл:** `test_chunks_YYYYMMDD_HHMMSS.json`

```json
{
  "metadata": {
    "generated_at": "2025-01-23T12:00:00",
    "total_chunks": 30,
    "model_name": "cointegrated/rubert-tiny2",
    "vector_size": 312,
    "stats": {
      "total_phrases": 30,
      "successful_embeddings": 30,
      "failed_embeddings": 0,
      "qdrant_inserted": 30
    }
  },
  "chunks": [
    {
      "chunk_id": 1,
      "text": "Привет, как дела?",
      "embedding": [0.123, -0.456, 0.789, ...],
      "model_name": "cointegrated/rubert-tiny2",
      "generated_at": "2025-01-23T12:00:00",
      "embedding_time": 0.045
    }
  ]
}
```

### Файлы поиска (`search_test_vectors.py`)

**Выходной файл:** `test_search_results_YYYYMMDD_HHMMSS.json`

```json
{
  "metadata": {
    "query": "привет",
    "query_vector": [0.123, -0.456, 0.789, ...],
    "vector_size": 312,
    "model_name": "cointegrated/rubert-tiny2",
    "search_timestamp": "2025-01-23T12:00:00",
    "total_results": 5,
    "collection_name": "test_russian_vectors"
  },
  "results": [
    {
      "chunk_id": 1,
      "text": "Привет, как дела?",
      "score": 0.9234,
      "model_name": "cointegrated/rubert-tiny2",
      "generated_at": "2025-01-23T12:00:00"
    }
  ]
}
```

## 🧠 Используемые модели

Скрипты автоматически выбирают лучшую доступную модель из списка:

1. **`cointegrated/rubert-tiny2`** - основная модель для русского языка (312 измерений)
2. **`DeepPavlov/rubert-base-cased`** - качественная модель для русского (768 измерений)
3. **`paraphrase-multilingual-MiniLM-L12-v2`** - многоязычная модель (384 измерения)
4. **`all-MiniLM-L6-v2`** - универсальная модель (384 измерения)

## 🎯 Тестовые сценарии

### Сценарий 1: Базовое тестирование
```bash
# 1. Создаем векторную базу
python scripts/test_vb/generate_test_vectors.py

# 2. Тестируем поиск
python scripts/test_vb/search_test_vectors.py "привет"
python scripts/test_vb/search_test_vectors.py "погода"
python scripts/test_vb/search_test_vectors.py "машина"
```

### Сценарий 2: Тестирование релевантности
```bash
# Поиск с разными порогами
python scripts/test_vb/search_test_vectors.py "кот" --score-threshold 0.0
python scripts/test_vb/search_test_vectors.py "кот" --score-threshold 0.5
python scripts/test_vb/search_test_vectors.py "кот" --score-threshold 0.8
```

### Сценарий 3: Тестирование производительности
```bash
# Поиск с сохранением результатов для анализа
python scripts/test_vb/search_test_vectors.py "солнце" --save-results
python scripts/test_vb/search_test_vectors.py "дождь" --save-results
python scripts/test_vb/search_test_vectors.py "самолет" --save-results
```

## 📈 Анализ результатов

### Метрики качества поиска

1. **Score (релевантность)** - косинусное сходство между векторами (0-1)
2. **Время генерации эмбеддинга** - скорость работы Sentence Transformers
3. **Время поиска в Qdrant** - скорость векторного поиска

### Интерпретация результатов

- **Score > 0.8** - очень высокая релевантность
- **Score 0.6-0.8** - высокая релевантность  
- **Score 0.4-0.6** - средняя релевантность
- **Score < 0.4** - низкая релевантность

## 🔧 Требования

- Python 3.8+
- sentence-transformers
- requests
- Qdrant (опционально)

## 📝 Особенности

- ✅ Чистое тестирование Sentence Transformers
- ✅ Без использования LLM
- ✅ Без данных проекта
- ✅ Изолированная среда
- ✅ Детальная статистика
- ✅ Сохранение результатов в JSON
- ✅ Поддержка русского языка
