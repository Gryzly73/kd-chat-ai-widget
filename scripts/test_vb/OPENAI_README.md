# OpenAI Embeddings - Тестовые скрипты

Набор скриптов для тестирования OpenAI Embeddings API с русскими фразами.

## 📋 Обзор

Эти скрипты позволяют:
- **Тестировать** OpenAI Embeddings API
- **Генерировать** векторы для русских фраз
- **Создавать** коллекции в Qdrant
- **Выполнять** семантический поиск
- **Сравнивать** качество с другими моделями

## 🚀 Быстрый старт

### 1. Настройка окружения

Создайте файл `.env` в корне проекта:
```env
OPENAI_API_KEY=sk-your-api-key-here
```

### 2. Установка зависимостей

```bash
pip install openai numpy requests python-dotenv
```

### 3. Запуск тестов

```bash
# Интерактивный режим
python scripts/test_vb/run_openai_tests.py

# Быстрый тест
python scripts/test_vb/quick_openai.py quick

# Отдельные тесты
python scripts/test_vb/quick_openai.py test
python scripts/test_vb/quick_openai.py generate
python scripts/test_vb/quick_openai.py search --query "кот"
```

## 📁 Структура файлов

```
scripts/test_vb/
├── test_openai_model.py          # Тестирование модели
├── generate_openai_vectors.py     # Генерация векторов
├── search_openai_vectors.py      # Поиск в векторах
├── run_openai_tests.py          # Интерактивный запуск
├── quick_openai.py              # Быстрый запуск
└── README.md                    # Этот файл
```

## 🔧 Детальное описание

### 1. `test_openai_model.py`

**Назначение:** Тестирование OpenAI Embeddings API

**Функции:**
- Проверка доступности API
- Генерация эмбеддингов для тестовых фраз
- Тест семантического сходства
- Измерение производительности
- Генерация отчета

**Запуск:**
```bash
python scripts/test_vb/test_openai_model.py
```

**Выходные файлы:**
- `openai_test_report_YYYYMMDD_HHMMSS.json` - детальный отчет

### 2. `generate_openai_vectors.py`

**Назначение:** Генерация тестовых векторов и загрузка в Qdrant

**Функции:**
- Генерация эмбеддингов для 30 русских фраз
- Автоматическое определение коллекции Qdrant
- Создание коллекции с правильными параметрами
- Загрузка векторов в Qdrant
- Сохранение чанков в JSON файл
- Оценка стоимости API

**Запуск:**
```bash
# С загрузкой в Qdrant
python scripts/test_vb/generate_openai_vectors.py

# Только файл, без Qdrant
python scripts/test_vb/generate_openai_vectors.py --no-qdrant

# Указать URL Qdrant
python scripts/test_vb/generate_openai_vectors.py --qdrant-url http://localhost:6333
```

**Параметры:**
- `--qdrant-url` - URL Qdrant сервера (по умолчанию: http://localhost:6333)
- `--collection` - название коллекции (автоопределение по умолчанию)
- `--no-qdrant` - не загружать в Qdrant, только файл

**Выходные файлы:**
- `openai_chunks_YYYYMMDD_HHMMSS.json` - файл с чанками

### 3. `search_openai_vectors.py`

**Назначение:** Поиск в сгенерированных векторах

**Функции:**
- Автоматическое определение коллекции
- Генерация эмбеддинга для запроса
- Поиск в Qdrant с настраиваемыми параметрами
- Форматирование результатов с оценкой качества
- Сохранение результатов в JSON
- Интерактивный режим

**Запуск:**
```bash
# Одиночный поиск
python scripts/test_vb/search_openai_vectors.py "кот"

# С параметрами
python scripts/test_vb/search_openai_vectors.py "погода" --limit 10 --score-threshold 0.5

# Интерактивный режим
python scripts/test_vb/search_openai_vectors.py

# С сохранением результатов
python scripts/test_vb/search_openai_vectors.py "машина" --save-results
```

**Параметры:**
- `query` - запрос для поиска
- `--qdrant-url` - URL Qdrant сервера
- `--collection` - название коллекции
- `--limit` - количество результатов (по умолчанию: 5)
- `--score-threshold` - минимальный порог сходства (по умолчанию: 0.0)
- `--output-file` - файл для сохранения результатов
- `--save-results` - сохранить результаты в файл

**Выходные файлы:**
- `openai_search_results_YYYYMMDD_HHMMSS.json` - результаты поиска

### 4. `run_openai_tests.py`

**Назначение:** Интерактивный запуск всех тестов

**Функции:**
- Проверка окружения
- Меню выбора тестов
- Последовательный запуск тестов
- Интерактивный поиск

**Запуск:**
```bash
python scripts/test_vb/run_openai_tests.py
```

**Меню:**
1. Тест модели
2. Генерация векторов
3. Тест поиска
4. Интерактивный поиск
5. Полный тест

### 5. `quick_openai.py`

**Назначение:** Быстрый запуск через командную строку

**Запуск:**
```bash
# Быстрый тест (все по порядку)
python scripts/test_vb/quick_openai.py quick

# Отдельные действия
python scripts/test_vb/quick_openai.py test
python scripts/test_vb/quick_openai.py generate
python scripts/test_vb/quick_openai.py search --query "кот" --limit 3
```

## 📊 Характеристики модели

### OpenAI text-embedding-ada-002

- **Размер вектора:** 1536
- **Расстояние:** Cosine
- **Языки:** Многоязычная поддержка
- **Стоимость:** $0.0001 за 1K токенов
- **Качество:** Высокое для английского, хорошее для русского

## 💰 Оценка стоимости

### Примерные расходы:

- **30 тестовых фраз:** ~$0.001-0.005
- **1000 запросов:** ~$0.10-0.50
- **10000 запросов:** ~$1-5

### Расчет токенов:
- Примерно 1 токен = 4 символа для русского текста
- Короткие фразы: 5-15 токенов
- Средние фразы: 15-50 токенов

## 🔍 Примеры использования

### 1. Полный цикл тестирования

```bash
# 1. Тест модели
python scripts/test_vb/test_openai_model.py

# 2. Генерация векторов
python scripts/test_vb/generate_openai_vectors.py

# 3. Тест поиска
python scripts/test_vb/search_openai_vectors.py "кот"
python scripts/test_vb/search_openai_vectors.py "погода"
python scripts/test_vb/search_openai_vectors.py "машина"
```

### 2. Интерактивное тестирование

```bash
python scripts/test_vb/run_openai_tests.py
# Выберите пункт 5 для полного теста
```

### 3. Быстрое тестирование

```bash
python scripts/test_vb/quick_openai.py quick
```

## 📈 Интерпретация результатов

### Оценка качества сходства:

- **> 0.9:** Отличное сходство
- **0.7-0.9:** Хорошее сходство  
- **0.5-0.7:** Среднее сходство
- **< 0.5:** Низкое сходство

### Производительность:

- **> 10 фраз/сек:** Высокая скорость
- **5-10 фраз/сек:** Приемлемая скорость
- **< 5 фраз/сек:** Низкая скорость

## ⚠️ Требования

### Системные требования:
- Python 3.7+
- Интернет соединение
- Qdrant сервер (опционально)

### Python пакеты:
```
openai>=1.0.0
numpy>=1.20.0
requests>=2.25.0
python-dotenv>=0.19.0
```

### Переменные окружения:
```env
OPENAI_API_KEY=sk-your-api-key-here
```

## 🐛 Устранение неполадок

### 1. Ошибка API ключа
```
❌ OPENAI_API_KEY не найден в переменных окружения
```
**Решение:** Проверьте файл `.env` и переменную `OPENAI_API_KEY`

### 2. Ошибка подключения к Qdrant
```
❌ Ошибка подключения к Qdrant: HTTPConnectionPool
```
**Решение:** Убедитесь, что Qdrant запущен на `http://localhost:6333`

### 3. Превышение лимитов API
```
❌ Rate limit exceeded
```
**Решение:** Подождите или увеличьте лимиты в аккаунте OpenAI

### 4. Неверный размер вектора
```
❌ Vector size mismatch
```
**Решение:** Убедитесь, что коллекция создана с размером 1536

## 📝 Логи и отчеты

### Файлы отчетов:
- `openai_test_report_*.json` - результаты тестирования модели
- `openai_chunks_*.json` - сгенерированные чанки
- `openai_search_results_*.json` - результаты поиска

### Структура отчетов:
```json
{
  "model_name": "text-embedding-ada-002",
  "test_timestamp": "2024-01-01T12:00:00",
  "summary": {
    "avg_similarity": 0.85,
    "avg_generation_time": 0.5,
    "phrases_per_second": 8.2,
    "vector_size": 1536
  }
}
```

## 🔄 Интеграция с другими скриптами

### Сравнение с DeepPavlov:

```bash
# Тест DeepPavlov
python scripts/test_vb/test_deep_pavlov_model.py

# Тест OpenAI
python scripts/test_vb/test_openai_model.py

# Сравнение результатов
```

### Использование в основном проекте:

```python
from scripts.test_vb.test_openai_model import OpenAIEmbeddingService

service = OpenAIEmbeddingService()
embedding = service.generate_embedding("Привет, мир!")
```

## 📚 Дополнительные ресурсы

- [OpenAI Embeddings API](https://platform.openai.com/docs/guides/embeddings)
- [Qdrant Documentation](https://qdrant.tech/documentation/)
- [Sentence Transformers](https://www.sbert.net/)

## 🎯 Рекомендации

### Для продакшена:
1. **Используйте** `text-embedding-3-small` (дешевле) или `text-embedding-3-large` (лучше качество)
2. **Настройте** лимиты расходов в аккаунте OpenAI
3. **Кэшируйте** эмбеддинги для повторных запросов
4. **Мониторьте** использование API

### Для разработки:
1. **Начните** с `text-embedding-ada-002` для тестирования
2. **Сравните** качество с локальными моделями
3. **Используйте** интерактивные скрипты для экспериментов
4. **Сохраняйте** отчеты для анализа

---

**Готово к тестированию OpenAI Embeddings!** 🚀
