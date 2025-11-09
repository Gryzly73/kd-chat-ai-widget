# 📦 Пакетный режим поиска OpenAI

## ✅ Да, пакетный режим есть!

Скрипт `search_products_openai.py` поддерживает обработку множества запросов одновременно.

---

## 🚀 Как использовать

### Команда запуска:

```bash
# Из корневой директории проекта
python -m scripts.openai.search_products_openai --batch
```

### С параметрами:

```bash
# Указать файл с запросами
python -m scripts.openai.search_products_openai --batch --queries-file scripts/sample_queries.json

# Указать количество результатов для каждого запроса
python -m scripts.openai.search_products_openai --batch --limit 5

# Указать выходной файл
python -m scripts.openai.search_products_openai --batch --output-file results/my_results.json

# Все параметры вместе
python -m scripts.openai.search_products_openai --batch --queries-file scripts/sample_queries.json --limit 3 --output-file results/batch_test.json
```

---

## 📝 Поддерживаемые форматы файлов с запросами

### 1. **JSON** (массив строк)

**Файл:** `scripts/sample_queries.json`

```json
[
  "салатник",
  "теплые носки",
  "детская одежда",
  "посуда для кухни",
  "зимняя обувь"
]
```

### 2. **TXT** (по одной строке)

**Файл:** `queries.txt`

```
салатник
теплые носки
детская одежда
посуда для кухни
зимняя обувь
```

### 3. **CSV** (первая колонка)

**Файл:** `queries.csv`

```csv
салатник
теплые носки
детская одежда
посуда для кухни
зимняя обувь
```

---

## 📊 Параметры командной строки

| Параметр | Описание | По умолчанию | Пример |
|----------|----------|--------------|--------|
| `--batch` | Включить пакетный режим | - | `--batch` |
| `--queries-file` | Файл с запросами | `scripts/sample_queries.json` | `--queries-file my_queries.txt` |
| `--limit` | Количество результатов | `10` | `--limit 5` |
| `--output-file` | Выходной файл | `results/openai_batch_results_TIMESTAMP.json` | `--output-file my_file.json` |
| `--qdrant-url` | URL Qdrant | `http://localhost:6333` | `--qdrant-url http://192.168.1.100:6333` |
| `--collection-name` | Коллекция | `product_embeddings_openai` | `--collection-name my_collection` |

---

## 📋 Пример работы

### 1. Создайте файл с запросами:

**Файл:** `scripts/my_queries.json`

```json
[
  "салатник",
  "носки мужские",
  "тарелка глубокая"
]
```

### 2. Запустите пакетный поиск:

```bash
python -m scripts.openai.search_products_openai --batch --queries-file scripts/my_queries.json --limit 3
```

Или используйте дефолтный файл:

```bash
python -m scripts.openai.search_products_openai --batch --limit 3
```

### 3. Результат в консоли:

```
📦 Пакетный режим OpenAI: загружаем запросы из scripts/my_queries.json
✅ Загружено 3 запросов

🚀 Начинаем пакетный поиск через OpenAI для 3 запросов...

[1/3] Поиск: 'салатник'
[EMBEDDING] Генерируем OpenAI эмбединг для запроса: 'салатник'
✅ Найдено 3 результатов

[2/3] Поиск: 'носки мужские'
[EMBEDDING] Генерируем OpenAI эмбединг для запроса: 'носки мужские'
✅ Найдено 3 результатов

[3/3] Поиск: 'тарелка глубокая'
[EMBEDDING] Генерируем OpenAI эмбединг для запроса: 'тарелка глубокая'
✅ Найдено 3 результатов

🎯 Пакетный поиск через OpenAI завершен!
Всего запросов: 3
Успешных: 3
С ошибками: 0
```

### 4. Результаты сохраняются:

**Файл:** `results/openai_batch_results_20250124_123456.json`

```json
{
  "metadata": {
    "exported_at": "2025-01-24T12:34:56.789012",
    "total_queries": 3,
    "total_results": 9,
    "collection_name": "product_embeddings_openai",
    "method": "openai_text_embedding_ada_002"
  },
  "queries": ["салатник", "носки мужские", "тарелка глубокая"],
  "results": [
    {
      "query": "салатник",
      "query_index": 1,
      "results_count": 3,
      "results": [
        {
          "id": 1124000,
          "score": 0.8670,
          "payload": {
            "product_id": 1124,
            "product_name": "Салатник большой Ботаника",
            ...
          }
        }
      ]
    }
  ],
  "simplified_results": [...]
}
```

---

## 🔍 Что делает пакетный режим?

### 1. **Загружает запросы** из файла

```python
# Строки 196-223
def load_queries_from_file(self, file_path: str) -> List[str]:
    """Загрузить запросы из файла"""
    # Поддержка: JSON, TXT, CSV
```

### 2. **Обрабатывает каждый запрос**

```python
# Строки 321-361
async def run_batch_search(self, queries: List[str], limit: int = 10):
    """Выполнить пакетный поиск"""
    for i, query in enumerate(queries, 1):
        results = await self.search_similar_products(query, limit)
        # Сохраняет результаты для каждого запроса
```

### 3. **Сохраняет результаты**

```python
# Строки 225-269
def save_results_to_file(self, results, output_file, queries):
    """Сохранить результаты в файл"""
    # Создает два файла:
    # 1. Полный JSON с метаданными
    # 2. Упрощенный JSON для чтения
```

---

## ⚡ Преимущества пакетного режима

### ✅ Эффективность
- Обрабатывает **множество запросов** за один запуск
- Не нужно запускать скрипт для каждого запроса

### ✅ Автоматизация
- Можно запускать из **cron** или **планировщика задач**
- Подходит для **нагрузочного тестирования**

### ✅ Сравнение результатов
- Все результаты в **одном файле**
- Легко **сравнивать** результаты разных запросов

### ✅ Статистика
- Автоматическая **статистика** успешных/неуспешных запросов
- Отслеживание **ошибок**

---

## 🎯 Практические примеры

### Пример 1: Тестирование поиска

```bash
# Создайте файл с тестовыми запросами
echo '["салатник", "носки", "посуда"]' > scripts/test_queries.json

# Запустите поиск
python -m scripts.openai.search_products_openai --batch --queries-file scripts/test_queries.json --limit 5

# Результаты в: results/openai_batch_results_TIMESTAMP.json
```

### Пример 2: Массовое тестирование

```bash
# Создайте файл с большим количеством запросов
python -c "
import json
queries = [f'запрос {i}' for i in range(100)]
json.dump(queries, open('scripts/mass_test.json', 'w', encoding='utf-8'))
"

# Запустите массовое тестирование
python -m scripts.openai.search_products_openai --batch --queries-file scripts/mass_test.json --limit 10
```

### Пример 3: С собственным выходным файлом

```bash
python -m scripts.openai.search_products_openai --batch \
  --queries-file scripts/sample_queries.json \
  --limit 3 \
  --output-file results/custom_test_results.json
```

---

## 📈 Производительность

### Время выполнения:

- **1 запрос:** ~0.5 секунды
- **10 запросов:** ~5-7 секунд
- **50 запросов:** ~25-35 секунд
- **100 запросов:** ~50-70 секунд

### Использование ресурсов:

- **Память:** ~100-200 MB
- **Сеть:** зависит от количества запросов
- **CPU:** минимальное (основной bottleneck - сеть)

---

## 🚨 Возможные проблемы

### 1. Файл не найден

```
[ERROR] Файл не найден: ../sample_queries.json
```

**Решение:** Проверьте путь к файлу. По умолчанию ищет `scripts/sample_queries.json`

### 2. Неверный формат JSON

```
[ERROR] JSON файл должен содержать массив строк
```

**Решение:** Убедитесь, что JSON файл содержит массив:
```json
["строка1", "строка2"]
```

### 3. Ошибка OpenAI API

```
[ERROR] OPENAI_API_KEY не настроен
```

**Решение:** Добавьте `OPENAI_API_KEY` в файл `.env`

---

## ✅ Готово!

Теперь вы знаете, как использовать пакетный режим!

**Следующие шаги:**
1. Создайте файл с запросами
2. Запустите поиск: `python -m scripts.openai.search_products_openai --batch`
3. Проверьте результаты в `results/`

