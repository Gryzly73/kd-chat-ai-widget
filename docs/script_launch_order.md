# Порядок запуска скриптов

**Связанные документы:**
- [EMBEDDINGS_GENERATION_GUIDE.md](./EMBEDDINGS_GENERATION_GUIDE.md) - подробное руководство по генерации эмбеддингов
- [EMBEDDINGS_SCRIPTS_REFERENCE.md](./EMBEDDINGS_SCRIPTS_REFERENCE.md) - справочник всех скриптов с параметрами

## Первоначальная настройка (один раз)

### 1. Извлечение характеристик из базы данных

**Обязательный первый шаг** - извлечение структурированных характеристик из полей `shorts` и `text`:

```bash
python -m scripts.yandexgpt.extract_product_characteristics
```

**Опции:**
- `--limit N` - ограничить количество товаров (для тестирования)
- `--output-file FILE` - указать имя выходного файла
- `--use-cache false` - отключить использование кэша

**Результат:**
- `results/extracted_characteristics_YYYYMMDD_HHMMSS.json` - полный файл с метаданными
- `results/extracted_characteristics_cache.json` - кэш для последующих запусков

**Что извлекается:**
- `category` - категория товара
- `name` - название товара
- `material` - материал
- `color` - цвет
- `size` - размер
- `purpose` - назначение (для сервировки, декоративное и т.д.)
- `style` - стиль (классический, современный и т.д.)
- `room` - помещение (кухня, гостиная и т.д.)

---

### 2. Генерация эмбеддингов для базовой коллекции

Создает коллекцию `product_embeddings_name_category` (name + category):

```bash
python -m scripts.yandexgpt.generate_embeddings_name_category
```

**Опции:**
- `--limit N` - ограничить количество товаров
- `--batch-size N` - размер батча (по умолчанию 10)
- `--dry-run` - тестовый запуск без генерации
- `--qdrant-url URL` - URL Qdrant (по умолчанию http://localhost:6333)

**Результат:** Коллекция `product_embeddings_name_category` в Qdrant

**Примечание:** Этот скрипт работает напрямую с MySQL, не требует JSON файла с характеристиками.

---

### 3. Генерация эмбеддингов для полной коллекции

Создает коллекцию `product_embeddings_full_characteristics` (name + category + material + color + size):

```bash
python -m scripts.yandexgpt.generate_embeddings_full_characteristics
```

**Опции:**
- `--input-file FILE` - указать файл с характеристиками (по умолчанию используется последний `extracted_characteristics_*.json` или кэш)
- `--limit N` - ограничить количество товаров
- `--batch-size N` - размер батча (по умолчанию 10)
- `--dry-run` - тестовый запуск без генерации
- `--qdrant-url URL` - URL Qdrant

**Результат:** Коллекция `product_embeddings_full_characteristics` в Qdrant

---

### 4. Генерация эмбеддингов для контекстной коллекции

Создает коллекцию `product_embeddings_context` (name + category + purpose + style + room):

```bash
python -m scripts.yandexgpt.generate_embeddings_context
```

**Опции:**
- `--input-file FILE` - указать файл с характеристиками (по умолчанию используется последний `extracted_characteristics_*.json` или кэш)
- `--limit N` - ограничить количество товаров
- `--batch-size N` - размер батча (по умолчанию 10)
- `--dry-run` - тестовый запуск без генерации
- `--qdrant-url URL` - URL Qdrant

**Результат:** Коллекция `product_embeddings_context` в Qdrant

---

## Регулярные обновления

### Обновление характеристик при изменении данных в БД

Если в базе данных изменились товары:

```bash
# 1. Повторное извлечение (использует кэш для неизмененных товаров)
python -m scripts.yandexgpt.extract_product_characteristics

# 2. Обновление коллекций (опционально, если нужно)
python -m scripts.yandexgpt.generate_embeddings_name_category
python -m scripts.yandexgpt.generate_embeddings_full_characteristics
python -m scripts.yandexgpt.generate_embeddings_context
```

**Примечание:** Скрипт `extract_product_characteristics` автоматически использует кэш для товаров, которые не изменились, что экономит время и деньги на LLM-вызовах.

---

## Использование поиска

После создания коллекций можно использовать поиск:

### Одиночный запрос

```bash
python -m scripts.yandexgpt.search_products_full_characteristics_hybrid "красная пижама" --limit 5
```

### Пакетная обработка

```bash
python -m scripts.yandexgpt.search_products_full_characteristics_hybrid --batch --queries-file sample_queries.json --output-file search_results.json
```

**Опции:**
- `--limit N` - количество результатов (по умолчанию 10)
- `--vector-weight W` - вес векторного поиска (по умолчанию 0.7)
- `--bm25-weight W` - вес BM25 поиска (по умолчанию 0.3)
- `--semantic-threshold T` - порог семантической фильтрации (по умолчанию 0.6)
- `--qdrant-url URL` - URL Qdrant
- `--batch` - режим пакетной обработки
- `--queries-file FILE` - файл с запросами (по умолчанию `scripts/yandexgpt/sample_queries.json`)
- `--output-file FILE` - файл для сохранения результатов

**Как работает выбор коллекции:**

Система автоматически выбирает коллекцию на основе извлеченных полей:
- Только name/category → `product_embeddings_name_category`
- Есть material/color/size → `product_embeddings_full_characteristics`
- Есть purpose/style/room → `product_embeddings_context`
- При отсутствии нужной коллекции используется fallback на более общую

---

## Полный пример запуска с нуля

```bash
# 1. Извлечение характеристик
python -m scripts.yandexgpt.extract_product_characteristics

# 2. Генерация всех коллекций
python -m scripts.yandexgpt.generate_embeddings_name_category
python -m scripts.yandexgpt.generate_embeddings_full_characteristics
python -m scripts.yandexgpt.generate_embeddings_context

# 3. Использование поиска
python -m scripts.yandexgpt.search_products_full_characteristics_hybrid "декоративная ваза в скандинавском стиле для гостиной" --limit 5
```

---

## Проверка коллекций в Qdrant

Можно проверить наличие коллекций через API:

```bash
curl http://localhost:6333/collections
```

Или через веб-интерфейс Qdrant: http://localhost:6333/dashboard

---

## Важные замечания

1. **Обязательный порядок:** Сначала `extract_product_characteristics`, потом генерация эмбеддингов
2. **Кэш:** Файл `extracted_characteristics_cache.json` создается автоматически и используется для последующих запусков
3. **Fallback:** Если выбранная коллекция не найдена, система автоматически пробует более общие коллекции
4. **Обновления:** При обновлении данных в БД достаточно перезапустить `extract_product_characteristics` - он обновит только измененные товары

