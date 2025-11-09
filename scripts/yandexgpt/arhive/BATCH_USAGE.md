# 📋 Пакетный поиск с файлом запросов

## 🎯 Как использовать внешний файл со списком запросов

### Скрипты с поддержкой batch режима:

✅ `search_products_hybrid.py`  
✅ `search_products_hybrid_with_extraction.py`  
✅ `search_products_yandex.py` (в папке no_hibrid)  
✅ `search_products_yandex_with_preprocessing.py` (в папке no_hibrid)

---

## 📝 Формат файла с запросами

### JSON формат (рекомендуется):
```json
[
  "Хочу красивую вазу, но чтобы не банальная.",
  "Ищу набор посуды в спокойных тонах.",
  "Что у вас есть для украшения обеденного стола?",
  "Нужен подарок женщине — что-то для дома."
]
```

### Текстовый формат:
```
Хочу красивую вазу, но чтобы не банальная.
Ищу набор посуды в спокойных тонах.
Что у вас есть для украшения обеденного стола?
Нужен подарок женщине — что-то для дома.
```

---

## 🚀 Примеры использования

### 1. Базовый пакетный поиск (использует дефолтный файл)

```bash
python -m scripts.yandexgpt.search_products_hybrid --batch
```

Использует файл: `scripts/sample_queries.json`

---

### 2. С указанием своего файла

```bash
# JSON файл
python -m scripts.yandexgpt.search_products_hybrid --batch --queries-file scripts/yandexgpt/sample_queries_100.json

# Текстовый файл
python -m scripts.yandexgpt.search_products_hybrid --batch --queries-file my_queries.txt
```

---

### 3. С указанием файла для результатов

```bash
python -m scripts.yandexgpt.search_products_hybrid --batch \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --output-file results/my_batch_results.json
```

Если `--output-file` не указан, создастся автоматическое имя:
```
results/hybrid_search_results_20250101_123456.json
```

---

### 4. С выбором коллекции

```bash
# База name + short
python -m scripts.yandexgpt.search_products_hybrid --batch \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --collection name_short \
  --output-file results/batch_name_short.json

# База name_only
python -m scripts.yandexgpt.search_products_hybrid --batch \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --collection name_only \
  --output-file results/batch_name_only.json
```

---

### 5. С изменением весов гибридного поиска

```bash
python -m scripts.yandexgpt.search_products_hybrid --batch \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --vector-weight 0.8 \
  --bm25-weight 0.2 \
  --output-file results/batch_custom_weights.json
```

---

### 6. С limit результатов

```bash
python -m scripts.yandexgpt.search_products_hybrid --batch \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --limit 10 \
  --output-file results/batch_top10.json
```

---

## 📂 Где искать файлы с запросами

### Доступные файлы в проекте:

```
scripts/yandexgpt/
├── sample_queries.json          # 10 запросов (дефолтный)
└── sample_queries_100.json      # 100 запросов
```

### Создать свой файл:

```bash
# Создайте файл my_queries.json
cat > scripts/my_queries.json << 'EOF'
[
  "найди пижаму",
  "костюм мужской",
  "постельное белье детское"
]
EOF

# Используйте
python -m scripts.yandexgpt.search_products_hybrid --batch \
  --queries-file scripts/my_queries.json
```

---

## 📊 Формат вывода

### Результаты сохраняются в JSON:

```json
[
  {
    "query": "Хочу красивую вазу, но чтобы не банальная.",
    "results_count": 4,
    "results": [
      {
        "score": 0.8567,
        "payload": {
          "product_id": 123,
          "product_name": "Ваза декоративная"
        }
      },
      {
        "score": 0.8123,
        "payload": {
          "product_id": 456,
          "product_name": "Ваза керамическая"
        }
      }
    ]
  },
  {
    "query": "Ищу набор посуды в спокойных тонах.",
    "results_count": 4,
    "results": [...]
  }
]
```

---

## 🎯 Для search_products_hybrid_with_extraction.py

Дополнительно показывает извлеченные данные:

```json
[
  {
    "original_query": "найди пижаму",
    "extracted_name": "пижама",
    "characteristics": "",
    "results_count": 4,
    "results": [...]
  }
]
```

---

## 📝 Полный пример команды

```bash
python -m scripts.yandexgpt.search_products_hybrid --batch \
  --queries-file scripts/yandexgpt/sample_queries_100.json \
  --collection yandex \
  --limit 4 \
  --vector-weight 0.7 \
  --bm25-weight 0.3 \
  --output-file results/batch_full_yandex_$(date +%Y%m%d_%H%M%S).json
```

---

## ⚙️ Все параметры

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `--batch` | Включить пакетный режим | False |
| `--queries-file` | Файл с запросами | `scripts/sample_queries.json` |
| `--output-file` | Файл для результатов | Автоимя с timestamp |
| `--collection` | Коллекция: yandex/name_short/name_only | `yandex` |
| `--limit` | Количество результатов на запрос | `4` |
| `--vector-weight` | Вес векторного поиска | `0.7` |
| `--bm25-weight` | Вес BM25 поиска | `0.3` |

---

## 🔍 Где сохраняются результаты

Все результаты сохраняются в папку: `results/`

```bash
# Посмотреть все результаты
ls -lh results/

# Последние результаты
ls -t results/ | head -5
```

---

_Дата: 2024_

