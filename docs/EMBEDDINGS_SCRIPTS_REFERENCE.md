# 📚 Справочник скриптов генерации эмбеддингов

## 📋 Обзор

Этот документ содержит краткое описание всех актуальных скриптов генерации эмбеддингов для векторного поиска в проекте.

**Связанные документы:**
- [EMBEDDINGS_GENERATION_GUIDE.md](./EMBEDDINGS_GENERATION_GUIDE.md) - подробное руководство по генерации эмбеддингов
- [script_launch_order.md](./script_launch_order.md) - порядок запуска скриптов для первоначальной настройки
- [RIGHT_WIDGET_ALGORITHM.md](./RIGHT_WIDGET_ALGORITHM.md) - алгоритм работы правого виджета

> **Практические инструкции:** См. [README.md](../scripts/yandexgpt/info/README.md) для кратких команд запуска всех скриптов YandexGPT.

---

## ✅ Актуальные скрипты (используются в проекте)

### 1. `generate_embeddings_name_category.py`

**Путь:** `scripts/yandexgpt/embeddings/generate_embeddings_name_category.py`

**Назначение:** Базовая коллекция для простых запросов с минимальными характеристиками

**Источник данных:** JSON файл `extracted_characteristics_*.json` (создается через `extract_product_characteristics.py`)

**Поля:**
- `name` - Название товара
- `category` - Категория товара

**Структурирование:**
```
Категория: {category}
Наименование товара: {name}
```

**Метод генерации:** YandexGPT Embeddings API (`text-search-doc/latest`)

**Коллекция Qdrant:** `product_embeddings_name_category`

**Размерность:** 256D

**Запуск:**
```bash
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --limit 1000 --batch-size 50
```

**Параметры:**
- `--input-file FILE` - файл с извлеченными характеристиками
- `--limit N` - ограничить количество товаров
- `--batch-size N` - размер батча (по умолчанию 10)
- `--dry-run` - тестовый прогон
- `--qdrant-url URL` - URL Qdrant (по умолчанию `http://localhost:6333`)

**Лог-файл:** `embeddings_name_category_generation.log`

---

### 2. `generate_embeddings_extended.py`

**Путь:** `scripts/yandexgpt/embeddings/generate_embeddings_extended.py`

**Назначение:** Промежуточная коллекция для запросов с основными характеристиками

**Источник данных:** JSON файл `extracted_characteristics_*.json`

**Поля:**
- `name`, `category`
- `material`, `color`, `size` (основные характеристики)
- `purpose`, `style`, `room` (контекстные характеристики)

**Структурирование:**
```
Категория: {category}
Наименование товара: {name}
Основные характеристики:
- Материал: {material}
- Цвет: {color}
- Размер: {size}
Контекстные характеристики:
- Назначение: {purpose}
- Стиль: {style}
- Помещение: {room}
```

**Метод генерации:** YandexGPT Embeddings API

**Коллекция Qdrant:** `product_embeddings_extended`

**Размерность:** 256D

**Запуск:**
```bash
python -m scripts.yandexgpt.embeddings.generate_embeddings_extended
python -m scripts.yandexgpt.embeddings.generate_embeddings_extended --limit 1000 --batch-size 50
```

**Параметры:** аналогичны `generate_embeddings_name_category.py`

**Лог-файл:** `embeddings_extended_generation.log`

---

### 3. `generate_embeddings_comprehensive.py`

**Путь:** `scripts/yandexgpt/embeddings/generate_embeddings_comprehensive.py`

**Назначение:** Комплексная коллекция для полных запросов со всеми характеристиками

**Источник данных:** JSON файл `extracted_characteristics_*.json`

**Поля:** Все 13 полей:
- `name`, `category`
- `material`, `color`, `size`
- `purpose`, `style`, `room`
- `occasion`, `design_details`, `features`, `collection`, `quantity`

**Структурирование:**
```
Категория: {category}
Наименование товара: {name}
Основные характеристики:
- Материал: {material}
- Цвет: {color}
- Размер: {size}
Контекстные характеристики:
- Назначение: {purpose}
- Стиль: {style}
- Помещение: {room}
Повод/событие: {occasion}
Детали дизайна: {design_details}
Особые свойства: {features}
Коллекция: {collection}
Комплектность: {quantity}
```

**Метод генерации:** YandexGPT Embeddings API

**Коллекция Qdrant:** `product_embeddings_comprehensive`

**Размерность:** 256D

**Запуск:**
```bash
python -m scripts.yandexgpt.embeddings.generate_embeddings_comprehensive
python -m scripts.yandexgpt.embeddings.generate_embeddings_comprehensive --limit 1000 --batch-size 50
```

**Параметры:** аналогичны `generate_embeddings_name_category.py`

**Лог-файл:** `embeddings_comprehensive_generation.log`

---

### 4. `generate_embeddings_context.py`

**Путь:** `scripts/yandexgpt/embeddings/generate_embeddings_context.py`

**Назначение:** Контекстная коллекция для запросов с контекстными характеристиками

**Источник данных:** JSON файл `extracted_characteristics_*.json`

**Поля:**
- `name`, `category`
- `purpose`, `style`, `room` (контекстные характеристики)

**Структурирование:**
```
Категория: {category}
Наименование товара: {name}
Контекстные характеристики:
- Назначение: {purpose}
- Стиль: {style}
- Помещение: {room}
```

**Метод генерации:** YandexGPT Embeddings API

**Коллекция Qdrant:** `product_embeddings_context`

**Размерность:** 256D

**Запуск:**
```bash
python -m scripts.yandexgpt.embeddings.generate_embeddings_context
python -m scripts.yandexgpt.embeddings.generate_embeddings_context --limit 1000 --batch-size 50
```

**Параметры:** аналогичны `generate_embeddings_name_category.py`

**Лог-файл:** `embeddings_context_generation.log`

---

## 🔄 Дополнительные скрипты

### 5. `generate_embeddings_name_short.py`

**Путь:** `scripts/yandexgpt/embeddings/generate_embeddings_name_short.py`

**Назначение:** Генерация эмбеддингов из полей MySQL без предварительного извлечения характеристик

**Источник данных:** MySQL напрямую (таблица `catalog`)

**Поля:**
- `name` - Название товара
- `short` - Краткое описание

**Структурирование:**
```
Наименование товара: {name}
Краткое описание: {short}
```

**Метод генерации:** YandexGPT Embeddings API (через `AIService`)

**Коллекция Qdrant:** `product_embeddings_name_short`

**Размерность:** 256D

**Особенности:**
- Не требует предварительного извлечения характеристик
- Работает напрямую с MySQL
- Удаляет дубликаты по полю `name`
- Поддерживает чанкинг для длинных описаний

**Запуск:**
```bash
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_short
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_short --limit 1000 --batch-size 50
```

**Параметры:**
- `--limit N` - ограничить количество товаров
- `--batch-size N` - размер батча
- `--dry-run` - тестовый прогон
- `--qdrant-url URL` - URL Qdrant

**Лог-файл:** `embeddings_name_short_generation.log`

---

### 6. `generate_embeddings_name_category_features.py`

**Путь:** `scripts/yandexgpt/embeddings/generate_embeddings_name_category_features.py`

**Назначение:** Коллекция с основными характеристиками (материал, цвет, размер)

**Источник данных:** MySQL напрямую + опциональное извлечение features через LLM

**Поля:**
- `name`, `category`
- `material`, `color`, `size` (основные характеристики)
- `features` (опционально, если `--extract-features`)

**Метод генерации:** UniversalEmbeddingService (приоритет: YandexGPT → Sentence Transformers → OpenAI → Hash)

**Коллекция Qdrant:** `product_embeddings_name_category_features`

**Размерность:** Динамическая (256D для YandexGPT, 312D для Sentence Transformers, 1536D для OpenAI/Hash)

**Особенности:**
- Использует UniversalEmbeddingService для автоматического выбора метода
- Опциональное извлечение features через LLM
- Удаляет дубликаты по полю `name`
- Работает напрямую с MySQL

**Запуск:**
```bash
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category_features
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category_features --extract-features
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category_features --limit 1000
```

**Параметры:**
- `--extract-features` - извлекать features через LLM
- `--limit N` - ограничить количество товаров
- `--qdrant-url URL` - URL Qdrant

---

## 🔬 Альтернативные методы генерации

### 7. `generate_embeddings_qdrant.py`

**Путь:** `scripts/others/generate_embeddings_qdrant.py`

**Назначение:** Универсальный генератор с автоматическим выбором метода эмбеддингов

**Источник данных:** MySQL напрямую (таблица `catalog`)

**Поля:**
- `name` - Название товара
- `short` - Краткое описание
- `text` - Полное описание (первые 500 символов)

**Структурирование:**
```
Наименование товара: {name}
Краткое описание: {short}
Полное описание: {text[:500]}
```

**Метод генерации:** UniversalEmbeddingService
- Приоритет: YandexGPT → Sentence Transformers → OpenAI → Hash Fallback
- Автоматический выбор лучшего доступного метода

**Коллекция Qdrant:** `product_embeddings`

**Размерность:** Динамическая
- 256D (YandexGPT)
- 312D (Sentence Transformers)
- 1536D (OpenAI или Hash Fallback)

**Особенности:**
- Автоматический выбор метода генерации
- Fallback на hash-based эмбеддинги при недоступности API
- Параллельная обработка товаров
- Детальная статистика по методам генерации
- Поддержка чанкинга для длинных текстов

**Запуск:**
```bash
python -m scripts.others.generate_embeddings_qdrant
python -m scripts.others.generate_embeddings_qdrant --limit 1000 --batch-size 50
```

**Параметры:**
- `--limit N` - ограничить количество товаров
- `--batch-size N` - размер батча
- `--dry-run` - тестовый прогон
- `--qdrant-url URL` - URL Qdrant

**Лог-файл:** `embeddings_qdrant_generation.log`

---

### 8. `generate_russian_embeddings.py`

**Путь:** `scripts/others/generate_russian_embeddings.py`

**Назначение:** Генерация эмбеддингов оптимизированных для русского языка

**Источник данных:** MySQL напрямую (таблица `catalog`)

**Поля:**
- `name` - Название товара
- `short` - Краткое описание
- `text` - Полное описание

**Структурирование:**
```
Наименование товара: {name}
Краткое описание: {short}
Полное описание: {text[:500]}
```

**Метод генерации:** Sentence Transformers
- Приоритет моделей:
  1. `cointegrated/rubert-tiny2` (312D) - быстрая, хорошая для русского
  2. `DeepPavlov/rubert-base-cased` (768D) - качественная для русского
  3. `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (384D) - многоязычная
  4. `sentence-transformers/all-MiniLM-L6-v2` (384D) - универсальная
- Fallback: Hash-based эмбеддинги (1536D)

**Коллекция Qdrant:** `product_embeddings` (или только JSON файлы, если `use_qdrant=False`)

**Размерность:** 312D (для rubert-tiny2) или 1536D (для hash fallback)

**Особенности:**
- Специализирован для русского языка
- Может работать без Qdrant (только JSON файлы)
- Автоматический выбор лучшей доступной модели
- Fallback на hash-метод при недоступности моделей

**Запуск:**
```bash
python -m scripts.others.generate_russian_embeddings
python -m scripts.others.generate_russian_embeddings --limit 1000 --no-qdrant
```

**Параметры:**
- `--limit N` - ограничить количество товаров
- `--no-qdrant` - не загружать в Qdrant (только JSON файлы)
- `--qdrant-url URL` - URL Qdrant

**Лог-файл:** `embeddings_russian_generation.log`

---

### 9. `generate_embeddings_openai.py`

**Путь:** `scripts/openai/generate_embeddings_openai.py`

**Назначение:** Генерация эмбеддингов через OpenAI Embeddings API

**Источник данных:** MySQL напрямую (таблица `catalog`)

**Поля:**
- `name` - Название товара
- `short` - Краткое описание
- `text` - Полное описание

**Структурирование:**
```
Наименование товара: {name}
Краткое описание: {short}
Полное описание: {text[:500]}
```

**Метод генерации:** OpenAI Embeddings API (`text-embedding-ada-002`)
- Через UniversalEmbeddingService с приоритетом OpenAI
- Fallback: Hash-based эмбеддинги

**Коллекция Qdrant:** `product_embeddings_openai`

**Размерность:** 1536D

**Особенности:**
- Использует OpenAI API для генерации эмбеддингов
- Высокая размерность векторов (1536D)
- Требует `OPENAI_API_KEY` в `.env`
- Fallback на hash-метод при недоступности API

**Запуск:**
```bash
python -m scripts.openai.generate_embeddings_openai
python -m scripts.openai.generate_embeddings_openai --limit 1000 --batch-size 50
```

**Параметры:**
- `--limit N` - ограничить количество товаров
- `--batch-size N` - размер батча
- `--dry-run` - тестовый прогон
- `--qdrant-url URL` - URL Qdrant

**Требования:**
- `OPENAI_API_KEY` в `.env`

---

## 📊 Сводная таблица

| Скрипт | Коллекция | Источник данных | Метод | Размерность | Статус |
|--------|-----------|----------------|-------|-------------|--------|
| `generate_embeddings_name_category.py` | `product_embeddings_name_category` | JSON (extracted) | YandexGPT | 256D | ✅ Актуальный |
| `generate_embeddings_extended.py` | `product_embeddings_extended` | JSON (extracted) | YandexGPT | 256D | ✅ Актуальный |
| `generate_embeddings_comprehensive.py` | `product_embeddings_comprehensive` | JSON (extracted) | YandexGPT | 256D | ✅ Актуальный |
| `generate_embeddings_context.py` | `product_embeddings_context` | JSON (extracted) | YandexGPT | 256D | ✅ Актуальный |
| `generate_embeddings_name_short.py` | `product_embeddings_name_short` | MySQL напрямую | YandexGPT | 256D | 🔄 Дополнительный |
| `generate_embeddings_name_category_features.py` | `product_embeddings_name_category_features` | MySQL + LLM | UniversalEmbeddingService | Динамическая | 🔄 Дополнительный |
| `generate_embeddings_qdrant.py` | `product_embeddings` | MySQL напрямую | UniversalEmbeddingService | Динамическая | 🔬 Альтернативный |
| `generate_russian_embeddings.py` | `product_embeddings` | MySQL напрямую | Sentence Transformers | 312D/1536D | 🔬 Альтернативный |
| `generate_embeddings_openai.py` | `product_embeddings_openai` | MySQL напрямую | OpenAI | 1536D | 🔬 Альтернативный |

---

## 🎯 Рекомендации по выбору скрипта

### Для продакшена (правый виджет):
Используйте актуальные скрипты:
1. `generate_embeddings_name_category.py` - базовая коллекция
2. `generate_embeddings_extended.py` - промежуточная коллекция
3. `generate_embeddings_comprehensive.py` - комплексная коллекция

**Порядок генерации:**
1. Извлечение характеристик: `extract_product_characteristics.py`
2. Генерация всех трех коллекций (см. [EMBEDDINGS_GENERATION_GUIDE.md](./EMBEDDINGS_GENERATION_GUIDE.md))

### Для экспериментов:
- `generate_embeddings_qdrant.py` - для тестирования разных методов генерации
- `generate_russian_embeddings.py` - для оптимизации под русский язык
- `generate_embeddings_openai.py` - для сравнения с OpenAI эмбеддингами

### Для быстрого старта без извлечения характеристик:
- `generate_embeddings_name_short.py` - работает напрямую с MySQL

---

## 📝 Общие требования

### Для всех скриптов:
- Python 3.8+
- Установленные зависимости из `requirements.txt`
- Доступ к Qdrant (по умолчанию `http://localhost:6333`)

### Для скриптов с YandexGPT:
- `YANDEX_GPT_API_KEY` в `.env`
- `YANDEX_GPT_FOLDER_ID` в `.env`

### Для скриптов с MySQL:
- Настройки БД в `.env`:
  - `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`

### Для скриптов с OpenAI:
- `OPENAI_API_KEY` в `.env`

### Для скриптов с Sentence Transformers:
- Установленная библиотека: `pip install sentence-transformers`

---

## 🔗 Связанные файлы

- **Извлечение характеристик:** `scripts/yandexgpt/extraction/extract_product_characteristics.py`
- **Структурирование текста:** `scripts/core/product_text_structure.py`
- **Универсальный сервис эмбеддингов:** `scripts/core/universal_embedding_service.py`
- **Автоматическая генерация:** `scripts/yandexgpt/generate_all_embeddings.bat`

---

## 📚 Дополнительная информация

Подробные инструкции по использованию см. в [EMBEDDINGS_GENERATION_GUIDE.md](./EMBEDDINGS_GENERATION_GUIDE.md)

