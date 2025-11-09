# Быстрый старт: Пакетное тестирование с sample_queries.json

## Обзор

Это руководство поможет быстро запустить пакетное тестирование для всех 101 запроса из `sample_queries.json`.

---

## Вариант 1: Использование готовых BAT-скриптов (Windows)

### Шаг 1: Извлечение характеристик

Запустите:
```cmd
scripts\yandexgpt\create_batch_characteristics.bat
```

Это создаст файл `scripts/yandexgpt/batch_characteristics_from_sample.json` с характеристиками для всех запросов.

### Шаг 2: Полный цикл (извлечение + поиск)

Запустите:
```cmd
scripts\yandexgpt\run_batch_test.bat
```

Это выполнит оба этапа подряд и сохранит результаты в `results/`.

---

## Вариант 2: Ручной запуск через командную строку

### Этап 1: Извлечение характеристик

```bash
python -m scripts.yandexgpt.batch_test_with_external_characteristics \
  --extract \
  --queries-file scripts/yandexgpt/sample_queries.json \
  --output-characteristics scripts/yandexgpt/batch_characteristics_from_sample.json
```

**Ожидаемое время:** ~10-15 минут (101 запрос × ~6-9 секунд на запрос)

**Результат:** Файл `scripts/yandexgpt/batch_characteristics_from_sample.json` с характеристиками для всех запросов.

---

### Этап 2: Поиск с загруженными характеристиками

```bash
python -m scripts.yandexgpt.batch_test_with_external_characteristics \
  --search \
  --characteristics-file scripts/yandexgpt/batch_characteristics_from_sample.json \
  --output-results results/batch_search_results.json \
  --limit 5
```

**Ожидаемое время:** ~5-10 минут (101 запрос × ~3-6 секунд на запрос)

**Результат:** Файл `results/batch_search_results.json` с результатами поиска.

---

### Полный цикл (оба этапа подряд)

```bash
python -m scripts.yandexgpt.batch_test_with_external_characteristics \
  --full \
  --queries-file scripts/yandexgpt/sample_queries.json \
  --output-characteristics scripts/yandexgpt/batch_characteristics_from_sample.json \
  --output-results results/batch_search_results.json \
  --limit 5
```

**Ожидаемое время:** ~15-25 минут (оба этапа)

---

## Вариант 3: PowerShell (Windows)

### Извлечение характеристик

```powershell
python -m scripts.yandexgpt.batch_test_with_external_characteristics `
  --extract `
  --queries-file scripts/yandexgpt/sample_queries.json `
  --output-characteristics scripts/yandexgpt/batch_characteristics_from_sample.json
```

### Поиск

```powershell
python -m scripts.yandexgpt.batch_test_with_external_characteristics `
  --search `
  --characteristics-file scripts/yandexgpt/batch_characteristics_from_sample.json `
  --output-results results/batch_search_results.json `
  --limit 5
```

### Полный цикл

```powershell
python -m scripts.yandexgpt.batch_test_with_external_characteristics `
  --full `
  --queries-file scripts/yandexgpt/sample_queries.json `
  --output-characteristics scripts/yandexgpt/batch_characteristics_from_sample.json `
  --output-results results/batch_search_results.json `
  --limit 5
```

---

## Структура файлов

### Входной файл: `sample_queries.json`

```json
[
  "Хочу красивую вазу, но чтобы не банальная.",
  "Ищу набор посуды в спокойных тонах.",
  ...
]
```

**Всего запросов:** 101

---

### Промежуточный файл: `batch_characteristics_from_sample.json`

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

**Всего записей:** 101 (по одной на каждый запрос)

---

### Выходной файл: `results/batch_search_results.json`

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
    "results_count": 5,
    ...
  },
  ...
]
```

**Всего записей:** 101 (по одной на каждый запрос)

---

## Параметры настройки

### Количество результатов

```bash
--limit 10  # Получить 10 результатов для каждого запроса
```

### Веса поиска

```bash
--vector-weight 0.8 --bm25-weight 0.2  # Больше внимания векторному поиску
```

### Порог семантической близости

```bash
--semantic-threshold 0.7  # Более строгая фильтрация BM25 результатов
```

---

## Примеры использования результатов

### Анализ результатов

После выполнения поиска можно проанализировать результаты:

```bash
python -m scripts.yandexgpt.analyze_search_results results/batch_search_results.json
```

### Сравнение с разными параметрами

```bash
# Вариант 1: vector_weight=0.7, bm25_weight=0.3
python -m scripts.yandexgpt.batch_test_with_external_characteristics \
  --search \
  --characteristics-file scripts/yandexgpt/batch_characteristics_from_sample.json \
  --output-results results/results_70_30.json \
  --vector-weight 0.7 --bm25-weight 0.3

# Вариант 2: vector_weight=0.8, bm25_weight=0.2
python -m scripts.yandexgpt.batch_test_with_external_characteristics \
  --search \
  --characteristics-file scripts/yandexgpt/batch_characteristics_from_sample.json \
  --output-results results/results_80_20.json \
  --vector-weight 0.8 --bm25-weight 0.2
```

Оба варианта используют **одинаковые характеристики**, что позволяет объективно сравнивать влияние параметров.

---

## Ожидаемые результаты

### Статистика извлечения

- **Всего запросов:** 101
- **Успешных извлечений:** ~95-100 (зависит от качества LLM)
- **С ошибками:** ~1-6

### Статистика поиска

- **Всего запросов:** 101
- **Успешных поисков:** ~95-100
- **С ошибками:** ~1-6
- **Среднее время на запрос:** ~3-6 секунд

---

## Устранение проблем

### Ошибка подключения к Qdrant

```
[ERROR] Не удалось подключиться к Qdrant
```

**Решение:** Убедитесь, что Qdrant запущен на `localhost:6333`

### Ошибка подключения к MySQL

```
[ERROR] Ошибка подключения к базе данных
```

**Решение:** Убедитесь, что MySQL запущен и настройки в `.env` корректны

### Ошибка YandexGPT API

```
[ERROR] HTTP 401: Unauthorized
```

**Решение:** Проверьте `YANDEX_GPT_API_KEY` и `YANDEX_GPT_FOLDER_ID` в `.env`

---

## Следующие шаги

1. ✅ Запустите извлечение характеристик
2. ✅ Запустите поиск с извлеченными характеристиками
3. ✅ Проанализируйте результаты через `analyze_search_results.py`
4. ✅ Сравните результаты с разными параметрами
5. ✅ Оптимизируйте параметры на основе результатов

---

## Полезные команды

### Проверка файла характеристик

```bash
# Посмотреть количество записей
python -c "import json; data = json.load(open('scripts/yandexgpt/batch_characteristics_from_sample.json')); print(f'Записей: {len(data)}')"

# Посмотреть первую запись
python -c "import json; data = json.load(open('scripts/yandexgpt/batch_characteristics_from_sample.json')); print(json.dumps(data[0], indent=2, ensure_ascii=False))"
```

### Проверка файла результатов

```bash
# Посмотреть статистику
python -c "import json; data = json.load(open('results/batch_search_results.json')); successful = sum(1 for r in data if r.get('results_count', 0) > 0); print(f'Успешных: {successful}/{len(data)}')"
```

