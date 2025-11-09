# Пакетный запуск search_products_hybrid_with_extraction.py

## 🚀 Основные варианты запуска

### 1. Поиск по коллекции `yandex` (name + short + text)

Ищет по полям: `name`, `short`, `text`

```bash
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch \
  --collection yandex \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --limit 4 \
  --output-file results/extraction_yandex_$(date +%Y%m%d_%H%M%S).json
```

---

### 2. Поиск по коллекции `name_short` (name + short)

Ищет только по полям: `name`, `short` (без полного текста)

```bash
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch \
  --collection name_short \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --limit 4 \
  --output-file results/extraction_name_short_$(date +%Y%m%d_%H%M%S).json
```

---

### 3. Поиск по коллекции `name_only` (только name)

Ищет только по полю: `name` (без описаний)

```bash
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch \
  --collection name_only \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --limit 4 \
  --output-file results/extraction_name_only_$(date +%Y%m%d_%H%M%S).json
```

---

## 📊 Сравнительный запуск всех коллекций

### Последовательный запуск всех коллекций:

```bash
# 1. Полная коллекция (name + short + text)
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch \
  --collection yandex \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --output-file results/compare_extraction_yandex.json

# 2. Коллекция name + short
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch \
  --collection name_short \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --output-file results/compare_extraction_name_short.json

# 3. Коллекция name_only
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch \
  --collection name_only \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --output-file results/compare_extraction_name_only.json
```

---

## ⚙️ Варианты с кастомными весами

### Больше внимание векторному поиску (80/20):

```bash
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch \
  --collection yandex \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --vector-weight 0.8 \
  --bm25-weight 0.2 \
  --output-file results/extraction_vector80.json
```

### Больше внимание BM25 поиску (40/60):

```bash
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch \
  --collection yandex \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --vector-weight 0.4 \
  --bm25-weight 0.6 \
  --output-file results/extraction_bm25_60.json
```

---

## 🎯 Увеличенное количество результатов

### Получить топ-10 результатов для каждого запроса:

```bash
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch \
  --collection yandex \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --limit 10 \
  --output-file results/extraction_top10.json
```

---

## 📝 Формат выходных данных

Все команды сохраняют результаты в следующем формате:

```json
[
  {
    "original_query": "найди пижаму",
    "extracted_name": "пижама",
    "characteristics": "",
    "results_count": 4,
    "results": [
      {
        "score": 2.45,
        "payload": {
          "product_id": 902,
          "product_name": "Пижама женская Елена",
          "description": "Комплект пижамы из мягкого хлопка..."
        }
      }
    ]
  }
]
```

---

## 🔍 Что показывает LLM извлечение

Перед поиском скрипт извлекает из запроса пользователя:

| Запрос пользователя | Извлеченное название | Характеристики |
|---------------------|----------------------|----------------|
| "найди пижаму" | "пижама" | "" |
| "покажи мне красный костюм" | "костюм" | "красный" |
| "где постельное белье для детской" | "постельное белье" | "для детской" |
| "хочу подушку размера 50х70" | "подушка" | "50х70" |

---

## 📋 Параметры командной строки

| Параметр | Значение по умолчанию | Описание |
|----------|----------------------|----------|
| `--batch` | False | Включить пакетный режим |
| `--collection` | `yandex` | Коллекция: `yandex`, `name_short`, `name_only` |
| `--queries-file` | `scripts/sample_queries.json` | Файл с запросами |
| `--output-file` | Автоматически | Файл для результатов |
| `--limit` | `4` | Количество результатов на запрос |
| `--vector-weight` | `0.7` | Вес векторного поиска (0-1) |
| `--bm25-weight` | `0.3` | Вес BM25 поиска (0-1) |

---

## 💡 Рекомендации по использованию

### Когда использовать каждую коллекцию:

1. **`yandex`** (name + short + text):
   - Для общих запросов
   - Когда важны детальные описания
   - Когда пользователь описывает желаемый товар

2. **`name_short`** (name + short):
   - Для быстрого поиска
   - Когда описания могут давать шум
   - Для точного поиска по названию с кратким описанием

3. **`name_only`** (только name):
   - Для поиска конкретных названий
   - Когда пользователь точно знает, что ищет
   - Для максимальной производительности

---

## 🚀 Быстрый старт

Самый простой запуск с дефолтными параметрами:

```bash
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch
```

Это использует:
- Коллекцию: `yandex` (name + short + text)
- Файл запросов: `scripts/sample_queries.json`
- Лимит: 4 результата
- Веса: вектор 70%, BM25 30%

---

_Дата создания: 2024_

