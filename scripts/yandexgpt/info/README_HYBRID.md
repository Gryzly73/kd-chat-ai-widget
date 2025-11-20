# 🔍 Гибридный поиск: Вектор + BM25

## 📋 Описание

Гибридный поиск объединяет два метода:
- **Векторный поиск** (YandexGPT Embeddings) - семантическое понимание
- **BM25 поиск** (MySQL FULLTEXT) - точные совпадения слов

### Преимущества гибридного подхода

✅ **Для нечетких запросов** - лучшая релевантность
✅ **Покрывает опечатки** - векторный поиск находит даже с ошибками
✅ **Точные совпадения** - BM25 находит точные слова
✅ **Гибкие веса** - настройка приоритета методов
✅ **Высокое качество** - объединение сильных сторон обоих методов

## 🚀 Быстрый старт (3 шага)

### Шаг 1: Создать FULLTEXT индексы (один раз)

```bash
# Из корня проекта
python -m scripts.yandexgpt.database.setup_fulltext_index

# С тестированием
python -m scripts.yandexgpt.database.setup_fulltext_index --test

# Пересоздать индекс
python -m scripts.yandexgpt.database.setup_fulltext_index --force
```

### Шаг 2: Извлечь характеристики и сгенерировать эмбеддинги

```bash
# Извлечь характеристики товаров (один раз)
python -m scripts.yandexgpt.extraction.extract_product_characteristics

# Тестовый запуск генерации базовой коллекции (100 товаров)
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --limit 100

# Генерация коллекции с полными характеристиками
python -m scripts.yandexgpt.embeddings.generate_embeddings_full_characteristics --limit 100
```

### Шаг 3: Использовать гибридный поиск

```bash
# Простой поиск
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid "салатник"

# С кастомными весами
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid "посуда" --vector-weight 0.8 --bm25-weight 0.2

# Пакетный режим
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid --batch
```

> **Примечание:** Актуальный production скрипт - `search/search_products_full_characteristics_hybrid.py`. Старый скрипт `search_products_hybrid.py` находится в архиве.

### 🎯 Когда использовать гибридный поиск?

| Тип запроса | Лучший метод |
|-------------|--------------|
| Нечеткий ("носки", "посуда") | ✅ Гибридный |
| Опечатка ("плеттт") | ✅ Гибридный |
| Точный ("Салатник большой Ботаника") | ✅ Гибридный или BM25 |
| Короткий (1-2 слова) | ✅ Гибридный с предобработкой |

### 📊 Что дает гибридный поиск?

- **70% векторный** - семантическое понимание
- **30% BM25** - точные совпадения слов
- **Лучшая релевантность** для нечетких запросов

> **Подробнее:** См. раздел "🎛️ Настройка весов" ниже для детальной информации.

## ⚙️ Как работает гибридный поиск

### Архитектура

```mermaid
graph TD
    A[Запрос пользователя] --> B[YandexGPT трансформация]
    B --> C[Очищенный запрос]
    C --> D[Параллельный поиск]
    D --> E[Векторный поиск в Qdrant]
    D --> F[BM25 поиск в MySQL]
    E --> G[Объединение с весами]
    F --> G
    G --> H[Взвешенное ранжирование]
    H --> I[Итоговые результаты]
```

### Шаг 1: Трансформация запроса (опционально)

Если запрос нечеткий, используйте предобработку:

```bash
# С предобработкой YandexGPT
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "носок"
```

### Шаг 2: Параллельный поиск

**Векторный поиск:**
- Генерирует эмбеддинг запроса
- Ищет в Qdrant по семантической близости
- Вес по умолчанию: **0.7 (70%)**

**BM25 поиск:**
- Ищет точные совпадения слов в MySQL
- Использует FULLTEXT индекс на name, short, text
- Вес по умолчанию: **0.3 (30%)**

### Шаг 3: Объединение результатов

```python
# Формула комбинированного score
combined_score = vector_weight * vector_score + bm25_weight * bm25_score

# По умолчанию:
combined_score = 0.7 * vector_score + 0.3 * bm25_score
```

### Шаг 4: Ранжирование

Результаты сортируются по `combined_score` в убывающем порядке.

## 📊 Примеры работы

### Пример 1: Точный запрос

**Запрос:** "Салатник большой Ботаника"

**Результат:**
```
Товар #1
  Название: Салатник большой Ботаника
  Векторный score: 0.9500  ← точное совпадение
  BM25 score: 0.8500        ← тоже найден
  Combined score: 0.9200
```

### Пример 2: Нечеткий запрос

**Запрос:** "носки"

**Результат:**
```
Товар #1
  Название: Теплые носки домашние
  Векторный score: 0.8200  ← семантически похоже
  BM25 score: 0.7200       ← точное совпадение
  Combined score: 0.7900

Товар #2
  Название: Носки шерстяные
  Векторный score: 0.7800
  BM25 score: 0.6800
  Combined score: 0.7500
```

### Пример 3: Запрос с опечаткой

**Запрос:** "плеттт" (опечатка)

**Результат:**
```
Товар #1
  Название: Плетеные корзины
  Векторный score: 0.7500  ← семантика поняла опечатку
  BM25 score: 0.0000        ← не нашло (нет слова "плеттт")
  Combined score: 0.5250   ← но все равно нашел!
```

## 🎛️ Настройка весов

### Когда увеличить vector_weight (векторный поиск)?

✅ Нечеткие запросы  
✅ Опечатки в запросах  
✅ Синонимы и контекстные запросы  
✅ Короткие общие запросы

```bash
# Больше приоритет векторному поиску
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid "что-то для кухни" --vector-weight 0.8 --bm25-weight 0.2
```

### Когда увеличить bm25_weight (BM25 поиск)?

✅ Точные названия товаров  
✅ Технические характеристики  
✅ Уникальные термины  
✅ Длинные конкретные запросы

```bash
# Больше приоритет точным совпадениям
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid "Салатник большой Ботаника" --vector-weight 0.4 --bm25-weight 0.6
```

## 📝 Структура результатов

```json
{
  "query": "салатник",
  "results": [
    {
      "product_id": 123,
      "vector_score": 0.85,
      "bm25_score": 0.72,
      "combined_score": 0.81,
      "payload": {
        "product_id": 123,
        "product_name": "Салатник большой Ботаника",
        "product_short": "Стеклянный салатник с орнаментом",
        "product_text": "Качественный салатник..."
      }
    }
  ],
  "search_time": 0.156,
  "results_count": 10
}
```

## 🔧 Технические детали

### MySQL FULLTEXT индекс

```sql
ALTER TABLE catalog 
ADD FULLTEXT INDEX idx_fulltext (name, short, text);
```

**Требования:**
- MySQL 5.6+ (для InnoDB FULLTEXT)
- InnoDB таблица `catalog`
- Колонки: `name`, `short`, `text`

### Структура эмбеддингов

Теперь в payload сохраняются все поля:

```json
{
  "id": "123000",
  "vector": [...],
  "payload": {
    "product_id": 123,
    "field_name": "combined",
    "product_name": "Салатник...",
    "product_short": "Стеклянный салатник...",
    "product_text": "Качественный салатник...",
    "hybrid_search_ready": true
  }
}
```

### Формат комбинированного текста

```
Наименование товара: {name}
Краткое описание: {short}
Полное описание: {text[:500]}
```

## 🧪 Тестирование

### Проверка FULLTEXT индекса

```bash
# Создать и протестировать
python -m scripts.yandexgpt.setup_fulltext_index --test
```

### Тестовый поиск

```bash
# Простой тест
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid "салатник" --limit 5

# Тест с разными весами
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid "посуда" --vector-weight 0.9 --bm25-weight 0.1
```

### Пакетное тестирование

```bash
# Использовать файл с запросами
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid --batch --queries-file scripts/yandexgpt/data/sample_queries.json
```

## 📈 Производительность

### Время поиска

- **Векторный поиск:** ~0.05-0.15s
- **BM25 поиск:** ~0.01-0.05s
- **Общее время:** ~0.08-0.20s

### Стоимость

- **Векторный поиск:** YandexGPT Embeddings - ~0.001-0.002 руб
- **BM25 поиск:** Бесплатно (локальный MySQL)
- **Общая стоимость:** ~0.001-0.002 руб на запрос

## 🆚 Сравнение методов

| Метод | Нечеткие запросы | Опечатки | Точные запросы | Скорость |
|-------|------------------|----------|---------------|----------|
| Векторный | ✅ Отлично | ✅ Хорошо | ✅ Хорошо | Медленно |
| BM25 | ⚠️ Средне | ❌ Плохо | ✅ Отлично | Быстро |
| **Гибридный** | **✅ Отлично** | **✅ Хорошо** | **✅ Отлично** | **Средне** |

## 🐛 Устранение неполадок

### Ошибка: "FULLTEXT index doesn't exist"

```bash
# Создайте индекс
python -m scripts.yandexgpt.database.setup_fulltext_index
```

### Ошибка: "No results from BM25"

```bash
# Проверьте, что MySQL имеет FULLTEXT индексы
mysql -u root -p kultura -e "SHOW INDEX FROM catalog WHERE Key_name = 'idx_fulltext'"

# Если нет - создайте
python -m scripts.yandexgpt.database.setup_fulltext_index
```

### Ошибка: "Empty payload in results"

```bash
# Перегенерируйте эмбеддинги для коллекций
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --limit 100
python -m scripts.yandexgpt.embeddings.generate_embeddings_full_characteristics --limit 100
```

## 📖 Дополнительная документация

- **[README.md](README.md)** - Основная документация по всем скриптам
- **[SEARCH_FULL_HYBRID_GUIDE.md](SEARCH_FULL_HYBRID_GUIDE.md)** - Подробное руководство по актуальному скрипту поиска
- **[GENERATE_COLLECTIONS_GUIDE.md](GENERATE_COLLECTIONS_GUIDE.md)** - Генерация коллекций эмбеддингов
- **[EXTRACT_CHARACTERISTICS_GUIDE.md](EXTRACT_CHARACTERISTICS_GUIDE.md)** - Извлечение характеристик товаров

