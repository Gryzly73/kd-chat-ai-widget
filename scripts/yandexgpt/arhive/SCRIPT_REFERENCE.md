# 📚 Справочник скриптов yandexgpt

## 🎯 Генерация векторных баз данных

### 1. `generate_embeddings_yandex.py` - Полная база (name + short + text)
**Описание:** Генерирует эмбеддинги через YandexGPT API с использованием всех полей товара  
**Коллекция:** `product_embeddings_yandex`  
**Использует:** `name + short + text`  
**Размерность:** 256D (YandexGPT)

**Запуск:**
```bash
python -m scripts.yandexgpt.generate_embeddings_yandex
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 100
python -m scripts.yandexgpt.generate_embeddings_yandex --batch-size 20 --dry-run
```

**Функции:**
- Удаляет дубликаты по полю `name`
- Генерирует эмбеддинги через YandexGPT API
- Сохраняет в Qdrant коллекцию `product_embeddings_yandex`
- Логирует процесс в `embeddings_yandex_generation.log`

---

### 2. `generate_embeddings_name_short.py` - База name + short
**Описание:** Генерирует эмбеддинги только из названия и краткого описания  
**Коллекция:** `product_embeddings_name_short`  
**Использует:** `name + short`  
**Размерность:** 256D

**Запуск:**
```bash
python -m scripts.yandexgpt.generate_embeddings_name_short
```

**Применение:** Когда нужна точность по названию и краткому описанию, без полного текста

---

### 3. `generate_embeddings_name_only.py` - База только name
**Описание:** Генерирует эмбеддинги только из названия товара  
**Коллекция:** `product_embeddings_name_only`  
**Использует:** только `name`  
**Размерность:** 256D

**Запуск:**
```bash
python -m scripts.yandexgpt.generate_embeddings_name_only
```

**Применение:** Когда важны только точные названия товаров

---

## 🔍 Скрипты поиска

### 4. `search_products_hybrid.py` - Гибридный поиск (вектор + BM25)
**Описание:** Объединяет векторный поиск в Qdrant с BM25 поиском в MySQL  
**Особенности:**
- Векторный поиск в Qdrant (по умолчанию 70% веса)
- BM25 полнотекстовый поиск в MySQL (по умолчанию 30% веса)
- Дедупликация результатов
- Возможность выбрать коллекцию через `--collection`

**Запуск:**
```bash
# Одиночный поиск
python -m scripts.yandexgpt.search_products_hybrid "найди пижаму"

# Пакетный поиск
python -m scripts.yandexgpt.search_products_hybrid --batch

# С выбором коллекции
python -m scripts.yandexgpt.search_products_hybrid "найди пижаму" --collection name_short

# С изменением весов
python -m scripts.yandexgpt.search_products_hybrid "найди пижаму" --vector-weight 0.8 --bm25-weight 0.2
```

**Выводит:** JSON с `product_id`, `product_name`, `score` (combined)

---

### 5. `search_products_hybrid_with_extraction.py` - Гибридный поиск с извлечением
**Описание:** Сначала извлекает название товара через YandexGPT LLM, затем выполняет гибридный поиск  
**Особенности:**
- LLM извлекает `name` и `characteristics` из пользовательского запроса
- Выполняет векторный + BM25 поиск по извлеченному названию
- Показывает оригинальный запрос, извлеченное название и характеристики

**Запуск:**
```bash
# Одиночный поиск
python -m scripts.yandexgpt.search_products_hybrid_with_extraction "найди пижаму"

# Пакетный поиск
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch

# С выбором коллекции
python -m scripts.yandexgpt.search_products_hybrid_with_extraction "необычный носок" --collection name_short
```

**Выводит:** JSON с `original_query`, `extracted_name`, `characteristics`, `results`

**Пример работы:**
```
Оригинальный запрос: "найди пижаму"
Извлеченное название: "пижама"
Характеристики: ""
```

---

### 6. `search_products_yandex.py` - Векторный поиск (только Qdrant)
**Описание:** Простой векторный поиск только в Qdrant  
**Расположение:** `no_hibrid/search_products_yandex.py`

**Запуск:**
```bash
python -m scripts.yandexgpt.no_hibrid.search_products_yandex "найди пижаму"
```

**Применение:** Когда нужен только векторный поиск, без BM25

---

### 7. `search_products_yandex_with_preprocessing.py` - Векторный поиск с предобработкой
**Описание:** Векторный поиск с LLM-предобработкой запроса пользователя  
**Расположение:** `no_hibrid/search_products_yandex_with_preprocessing.py`

**Особенности:**
- Преобразует запрос пользователя через YandexGPT перед поиском
- Удаляет служебные слова ("найди", "покажи")
- Улучшает релевантность для коротких запросов

**Запуск:**
```bash
python -m scripts.yandexgpt.no_hibrid.search_products_yandex_with_preprocessing "найди пижаму"
```

---

## 🛠️ Утилиты

### 8. `list_collections.py` - Просмотр коллекций
**Описание:** Показывает все коллекции в Qdrant с их статистикой

**Запуск:**
```bash
python -m scripts.yandexgpt.list_collections
```

**Выводит:**
```
✅ Найдено коллекций: 3

📦 Коллекция: product_embeddings_yandex
   📊 Количество векторов: 344
   📏 Размерность: 256D
   📐 Метрика: Cosine
```

---

### 9. `export_vector_db.py` - Экспорт коллекции
**Описание:** Экспортирует ID и названия товаров из Qdrant в текстовый/CSV файл

**Запуск:**
```bash
# Экспорт в txt
python -m scripts.yandexgpt.export_vector_db

# Экспорт в CSV
python -m scripts.yandexgpt.export_vector_db --csv

# С выбором коллекции
python -m scripts.yandexgpt.export_vector_db --collection name_short

# С ограничением количества
python -m scripts.yandexgpt.export_vector_db --limit 100

# Только статистика
python -m scripts.yandexgpt.export_vector_db --stats-only
```

**Формат вывода:**
```
1, Товар 1
2, Товар 2
```

---

### 10. `setup_fulltext_index.py` - Настройка FULLTEXT индексов
**Описание:** Создает FULLTEXT индексы в MySQL для BM25 поиска

**Запуск:**
```bash
python -m scripts.yandexgpt.setup_fulltext_index
```

**Что делает:**
- Создает FULLTEXT индекс на полях `name`, `short`, `text`
- Необходимо для работы гибридного поиска с BM25

**Внимание:** Требуются права администратора MySQL

---

## 📋 Краткая таблица скриптов

| Скрипт | Тип | Коллекция | Поля | Вес поиска |
|--------|-----|-----------|------|------------|
| `generate_embeddings_yandex.py` | Генерация | `product_embeddings_yandex` | name + short + text | - |
| `generate_embeddings_name_short.py` | Генерация | `product_embeddings_name_short` | name + short | - |
| `generate_embeddings_name_only.py` | Генерация | `product_embeddings_name_only` | name | - |
| `search_products_hybrid.py` | Поиск | `yandex/name_short/name_only` | name + short + text | Вектор 70%, BM25 30% |
| `search_products_hybrid_with_extraction.py` | Поиск + LLM | `yandex/name_short/name_only` | name + short + text | Вектор 70%, BM25 30% |
| `search_products_yandex.py` | Поиск | `product_embeddings_yandex` | Все поля | 100% вектор |
| `search_products_yandex_with_preprocessing.py` | Поиск + LLM | `product_embeddings_yandex` | Все поля | 100% вектор |
| `list_collections.py` | Утилита | - | - | - |
| `export_vector_db.py` | Утилита | Любая | id, name | - |
| `setup_fulltext_index.py` | Утилита | MySQL | name, short, text | - |

---

## 🚀 Рекомендуемый workflow

### 1. Первичная настройка
```bash
# Создать FULLTEXT индексы
python -m scripts.yandexgpt.setup_fulltext_index

# Генерировать векторные базы
python -m scripts.yandexgpt.generate_embeddings_yandex
python -m scripts.yandexgpt.generate_embeddings_name_short
python -m scripts.yandexgpt.generate_embeddings_name_only
```

### 2. Проверка
```bash
# Посмотреть коллекции
python -m scripts.yandexgpt.list_collections

# Экспортировать для проверки
python -m scripts.yandexgpt.export_vector_db --stats-only
```

### 3. Тестирование поиска
```bash
# Простой гибридный поиск
python -m scripts.yandexgpt.search_products_hybrid "найди пижаму"

# С извлечением
python -m scripts.yandexgpt.search_products_hybrid_with_extraction "найди пижаму"

# Пакетное тестирование
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch
```

### 4. Сравнение коллекций
```bash
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch --collection yandex --output-file results/test_yandex.json
python -m scripts.yandexgpt.search_products_hybrid_with_extraction --batch --collection name_short --output-file results/test_name_short.json
```

---

## 📂 Структура папки yandexgpt

```
yandexgpt/
├── generate_embeddings_*.py          # Генерация векторных баз
├── search_products_*.py              # Скрипты поиска
├── list_collections.py               # Утилиты
├── export_vector_db.py
├── setup_fulltext_index.py
├── no_hibrid/                        # Негибридные поиски
│   ├── search_products_yandex.py
│   └── search_products_yandex_with_preprocessing.py
└── *.md                              # Документация
```

---

_Дата создания: 2024_

