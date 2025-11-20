# Руководство по пакетному тестированию с внешними характеристиками

## Обзор

Скрипт `batch_test_with_external_characteristics.py` позволяет выполнить пакетное тестирование в два этапа:

1. **Этап 1: Извлечение характеристик** — извлекает характеристики из запросов через LLM и сохраняет в JSON файл
2. **Этап 2: Поиск** — загружает характеристики из файла и выполняет поиск

Это позволяет:
- Разделить процесс извлечения и поиска
- Переиспользовать извлеченные характеристики
- Сравнивать результаты поиска с разными параметрами на одних и тех же характеристиках
- Отлаживать каждый этап отдельно

---

## ⚡ Быстрый старт

### Вариант 1: Использование готовых BAT-скриптов (Windows)

#### Шаг 1: Извлечение характеристик

Запустите:
```cmd
scripts\yandexgpt\create_batch_characteristics.bat
```

Это создаст файл `scripts/yandexgpt/data/batch_characteristics_from_sample.json` с характеристиками для всех запросов.

#### Шаг 2: Полный цикл (извлечение + поиск)

Запустите:
```cmd
scripts\yandexgpt\run_batch_test.bat
```

Это выполнит оба этапа подряд и сохранит результаты в `results/`.

### Вариант 2: Ручной запуск через командную строку

#### Этап 1: Извлечение характеристик

```bash
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
  --extract \
  --queries-file scripts/yandexgpt/data/sample_queries.json \
  --output-characteristics scripts/yandexgpt/data/batch_characteristics_from_sample.json
```

**Ожидаемое время:** ~10-15 минут (101 запрос × ~6-9 секунд на запрос)

#### Этап 2: Поиск с загруженными характеристиками

```bash
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
  --search \
  --characteristics-file scripts/yandexgpt/data/batch_characteristics_from_sample.json \
  --output-results results/batch_search_results.json
```

**Ожидаемое время:** ~2-3 минуты (101 запрос × ~1-2 секунды на запрос)

---

## Режимы работы

### 1. Только извлечение (`--extract`)

Извлекает характеристики для всех запросов и сохраняет в файл.

```bash
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
  --extract \
  --queries-file scripts/yandexgpt/data/sample_queries.json \
  --output-characteristics results/batch_characteristics.json
```

**Результат:** Файл `results/batch_characteristics.json` с характеристиками для каждого запроса.

**Формат выходного файла:**
```json
[
  {
    "original_query": "Хочу красивую вазу, но чтобы не банальная.",
    "name": "ваза",
    "category": "Вазы",
    "material": "",
    "color": "",
    "size": "",
    "purpose": "",
    "style": "",
    "room": "",
    "occasion": "",
    "design_details": "",
    "features": "красивая, не банальная",
    "collection": "",
    "quantity": "",
    "extracted_at": "2024-11-06T12:00:00"
  },
  ...
]
```

---

### 2. Только поиск (`--search`)

Загружает характеристики из файла и выполняет поиск для каждого запроса.

```bash
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
  --search \
  --characteristics-file results/batch_characteristics.json \
  --output-results results/batch_search_results.json \
  --limit 5
```

**Результат:** Файл `results/batch_search_results.json` с результатами поиска.

**Формат выходного файла:**
```json
[
  {
    "original_query": "Хочу красивую вазу, но чтобы не банальная.",
    "extracted_name": "ваза",
    "extracted_category": "Вазы",
    ...
    "original_characteristics": {
      "name": "ваза",
      "category": "Вазы",
      ...
    },
    "characteristics_source": "external_file",
    "results": [...],
    "results_count": 4,
    ...
  },
  ...
]
```

---

### 3. Полный цикл (`--full`)

Выполняет оба этапа подряд: извлечение → поиск.

```bash
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
  --full \
  --queries-file scripts/yandexgpt/data/sample_queries.json \
  --output-characteristics results/batch_characteristics.json \
  --output-results results/batch_search_results.json \
  --limit 5
```

**Результат:** Два файла:
- `results/batch_characteristics.json` — извлеченные характеристики
- `results/batch_search_results.json` — результаты поиска

---

## Параметры командной строки

### Обязательные параметры

| Параметр | Режимы | Описание |
|----------|--------|----------|
| `--extract` | extract, full | Только извлечение характеристик |
| `--search` | search, full | Только поиск с загруженными характеристиками |
| `--full` | full | Полный цикл: извлечение + поиск |

### Файлы

| Параметр | Режимы | Описание |
|----------|--------|----------|
| `--queries-file` | extract, full | Файл с запросами (JSON массив строк) |
| `--characteristics-file` | search, full | Файл с характеристиками (JSON массив объектов) |
| `--output-characteristics` | extract, full | Выходной файл для характеристик |
| `--output-results` | search, full | Выходной файл для результатов поиска |

### Параметры поиска

| Параметр | По умолчанию | Описание |
|----------|--------------|----------|
| `--limit` | 4 | Количество результатов для каждого запроса |
| `--vector-weight` | 0.7 | Вес векторов (0-1) |
| `--bm25-weight` | 0.3 | Вес BM25 (0-1) |
| `--semantic-threshold` | 0.6 | Порог семантической близости |
| `--qdrant-url` | http://localhost:6333 | URL Qdrant |

---

## Примеры использования

### Пример 1: Извлечение характеристик для всех запросов

```bash
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
  --extract \
  --queries-file scripts/yandexgpt/data/sample_queries.json \
  --output-characteristics results/characteristics_20241106.json
```

**Вывод:**
```
✅ Загружено 101 запросов из scripts/yandexgpt/data/sample_queries.json
============================================================
ЭТАП 1: Извлечение характеристик
============================================================
Всего запросов: 101

[1/101] Обработка: 'Хочу красивую вазу, но чтобы не банальная.'
  ✓ Извлечено: name='ваза', category='Вазы', purpose='', room=''
[2/101] Обработка: 'Ищу набор посуды в спокойных тонах.'
  ✓ Извлечено: name='набор посуды', category='Посуда и сервировка', purpose='', room=''
...
✅ Извлечение завершено: 101 запросов обработано

✅ Характеристики сохранены: results/characteristics_20241106.json
   Всего записей: 101
```

---

### Пример 2: Поиск с загруженными характеристиками

```bash
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
  --search \
  --characteristics-file results/characteristics_20241106.json \
  --output-results results/search_results_20241106.json \
  --limit 5 \
  --vector-weight 0.8 \
  --bm25-weight 0.2
```

**Вывод:**
```
✅ Загружено 101 записей из файла: results/characteristics_20241106.json
============================================================
ЭТАП 2: Поиск с использованием характеристик
============================================================
Всего запросов: 101

[1/101] Поиск: 'Хочу красивую вазу, но чтобы не банальная.'
  ✓ Найдено результатов: 5, коллекция: product_embeddings_comprehensive
[2/101] Поиск: 'Ищу набор посуды в спокойных тонах.'
  ✓ Найдено результатов: 5, коллекция: product_embeddings_extended
...
✅ Поиск завершен: 101 запросов обработано

✅ Результаты поиска сохранены: results/search_results_20241106.json
   Всего запросов: 101
   Успешных: 98, с ошибками: 3
```

---

### Пример 3: Полный цикл с настройками

```bash
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
  --full \
  --queries-file scripts/yandexgpt/data/sample_queries.json \
  --output-characteristics results/char_full.json \
  --output-results results/results_full.json \
  --limit 10 \
  --semantic-threshold 0.7
```

---

## Сравнение результатов

После выполнения поиска можно сравнить результаты с разными параметрами:

```bash
# Вариант 1: vector_weight=0.7, bm25_weight=0.3
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
  --search \
  --characteristics-file results/characteristics.json \
  --output-results results/results_70_30.json \
  --vector-weight 0.7 \
  --bm25-weight 0.3

# Вариант 2: vector_weight=0.8, bm25_weight=0.2
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
  --search \
  --characteristics-file results/characteristics.json \
  --output-results results/results_80_20.json \
  --vector-weight 0.8 \
  --bm25-weight 0.2
```

Оба варианта используют **одинаковые характеристики**, что позволяет объективно сравнивать влияние весов на результаты поиска.

---

## Обработка ошибок

- Если запрос не удалось обработать на этапе извлечения, добавляется запись с полем `"error"` и пустыми характеристиками
- Если поиск не удался, добавляется результат с полем `"error"` и `"results_count": 0`
- Скрипт продолжает работу даже при ошибках отдельных запросов

---

## Формат файлов

### Файл характеристик (`--output-characteristics`)

```json
[
  {
    "original_query": "строка запроса",
    "name": "string",
    "category": "string",
    "material": "string",
    "color": "string",
    "size": "string",
    "purpose": "string",
    "style": "string",
    "room": "string",
    "occasion": "string",
    "design_details": "string",
    "features": "string",
    "collection": "string",
    "quantity": "string",
    "extracted_at": "ISO timestamp",
    "error": "string (опционально, только при ошибке)"
  }
]
```

### Файл результатов (`--output-results`)

Формат идентичен результатам `search_products_full_characteristics_hybrid.py`, но с дополнительными полями:

```json
[
  {
    "original_query": "строка запроса",
    "extracted_name": "string",
    "extracted_category": "string",
    ...
    "original_characteristics": {
      "name": "string",
      "category": "string",
      ...
    },
    "characteristics_source": "external_file",
    "results": [...],
    "results_count": 4,
    ...
  }
]
```

---

## Преимущества двухэтапного подхода

1. **Разделение ответственности:** Извлечение и поиск выполняются независимо
2. **Переиспользование:** Можно использовать одни характеристики для разных экспериментов
3. **Отладка:** Легче найти проблему на конкретном этапе
4. **Сравнение:** Можно сравнивать результаты поиска с разными параметрами на одних характеристиках
5. **Экономия времени:** Не нужно повторно извлекать характеристики при изменении параметров поиска

---

## Интеграция с другими скриптами

Результаты можно использовать с `analyze_search_results.py`:

```bash
# Сначала выполняем полный цикл
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
  --full \
  --queries-file scripts/yandexgpt/data/sample_queries.json \
  --output-characteristics results/char.json \
  --output-results results/results.json

# Затем анализируем результаты
python -m scripts.yandexgpt.analyze_search_results results/results.json
```

