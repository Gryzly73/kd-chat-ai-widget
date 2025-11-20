# 🚀 YandexGPT Scripts

Скрипты для работы с YandexGPT Embeddings.

> **Подробный справочник:** См. [EMBEDDINGS_SCRIPTS_REFERENCE.md](../../../docs/EMBEDDINGS_SCRIPTS_REFERENCE.md) для детального описания всех скриптов генерации эмбеддингов с параметрами.

## 📁 Файлы

- **`embeddings/generate_embeddings_*.py`** - Генерация эмбеддингов через YandexGPT (различные варианты)
- **`search/search_products_full_characteristics_hybrid.py`** - 🔥 Гибридный поиск: вектор + BM25 (production)
- **`database/setup_fulltext_index.py`** - Создание FULLTEXT индексов для BM25 поиска
- **`extraction/extract_product_characteristics.py`** - Извлечение характеристик товаров через YandexGPT LLM

> **Примечание:** Старые скрипты (`generate_embeddings_yandex.py`, `search_products_hybrid.py`) находятся в архиве (`arhive/`) и не используются в production.

---

## 🏗️ ГЕНЕРАЦИЯ ЭМБЕДДИНГОВ

### Генерация эмбеддингов

> **Актуальные скрипты:** `embeddings/generate_embeddings_*.py` (различные варианты для разных коллекций)

### Команды запуска:

```bash
# Из корневой директории проекта

# 1. Базовая коллекция (name + category)
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --limit 100

# 2. Полные характеристики (name, category, material, color, size, ...)
python -m scripts.yandexgpt.embeddings.generate_embeddings_full_characteristics --limit 100

# 3. Расширенная коллекция
python -m scripts.yandexgpt.embeddings.generate_embeddings_extended --limit 100

# 4. С кастомным размером батча
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --limit 50 --batch-size 5

# 5. С кастомным URL Qdrant
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --qdrant-url http://192.168.1.100:6333
```

> **Подробнее:** См. `GENERATE_COLLECTIONS_GUIDE.md` для полного руководства по генерации коллекций.

### Параметры:

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `--limit N` | Ограничить количество товаров | Все товары |
| `--batch-size N` | Размер батча | 10 |
| `--dry-run` | Анализ без генерации | False |
| `--qdrant-url URL` | URL Qdrant | http://localhost:6333 |
| `--no-qdrant` | Не использовать Qdrant | False |

### Примеры:

```bash
# Тест на 10 товарах
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 10

# Анализ на 100 товарах без генерации
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 100 --dry-run

# Быстрая генерация для 50 товаров
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 50 --batch-size 25
```

---

## 🔍 ПОИСК ТОВАРОВ

### search_products_yandex.py

### Команды запуска:

```bash
# Из корневой директории проекта

# 1. Одиночный поиск
python -m scripts.yandexgpt.search_products_yandex "салатник"

# 2. Одиночный поиск с ограничением результатов
python -m scripts.yandexgpt.search_products_yandex "носок" --limit 5

# 3. Пакетный поиск
python -m scripts.yandexgpt.search_products_yandex --batch

# 4. Пакетный поиск (использует scripts/yandexgpt/data/sample_queries.json по умолчанию)
python -m scripts.yandexgpt.search_products_yandex --batch

# 5. Пакетный поиск с выходным файлом
python -m scripts.yandexgpt.search_products_yandex --batch --output-file my_results.json

# 6. Статистика коллекции
python -m scripts.yandexgpt.search_products_yandex --stats-only

# 7. Поиск с кастомным URL Qdrant
python -m scripts.yandexgpt.search_products_yandex "салатник" --qdrant-url http://192.168.1.100:6333
```

### Параметры:

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `query` | Текст для поиска | Обязательно для одиночного |
| `--limit N` | Количество результатов | 10 |
| `--qdrant-url URL` | URL Qdrant | http://localhost:6333 |
| `--stats` | Показать статистику | False |
| `--stats-only` | Только статистика | False |
| `--batch` | Пакетный режим | False |
| `--queries-file FILE` | Файл с запросами | sample_queries.json |
| `--output-file FILE` | Выходной файл | auto (с timestamp) |

### Примеры:

```bash
# Поиск салатников
python -m scripts.yandexgpt.search_products_yandex "салатник" --limit 5

# Пакетный поиск по стандартному файлу
python -m scripts.yandexgpt.search_products_yandex --batch

# Статистика коллекции
python -m scripts.yandexgpt.search_products_yandex --stats-only
```

---

## 🔄 Полный цикл работы

### 1. Извлечение характеристик товаров

```bash
# Извлечь характеристики для всех товаров
python -m scripts.yandexgpt.extraction.extract_product_characteristics

# Результат: 
# - JSON файл в results/extracted_characteristics_*.json
# - Markdown отчет в results/
```

### 2. Генерация эмбеддингов

```bash
# Генерируем эмбеддинги для базовой коллекции (100 товаров)
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --limit 100

# Генерируем эмбеддинги для коллекции с полными характеристиками
python -m scripts.yandexgpt.embeddings.generate_embeddings_full_characteristics --limit 100

# Результат: 
# - Коллекции в Qdrant (product_embeddings_name_category, product_embeddings_full_characteristics)
```

### 3. Гибридный поиск товаров

```bash
# Одиночный поиск
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid "салатник" --limit 5

# Пакетный поиск
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid --batch --queries-file scripts/yandexgpt/data/sample_queries.json

# Результат: 
# - JSON файл в results/
```

---

## ⚙️ Настройка

### Переменные окружения (.env в корне проекта):

```env
# YandexGPT API
YANDEX_GPT_API_KEY=your_api_key_here
YANDEX_GPT_FOLDER_ID=your_folder_id_here

# База данных MySQL
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=kultura
```

### Зависимости:

```bash
pip install requests python-dotenv pymysql sentence-transformers
```

---

## 🎯 Особенности YandexGPT

### Преимущества:

- ✅ **Специализация для русского языка**
- ✅ **Низкая стоимость** (дешевле OpenAI)
- ✅ **Быстрая генерация** эмбеддингов
- ✅ **Размер вектора: 256 измерений** (компактно)

### Характеристики:

- **Размер вектора:** 256 измерений
- **Метрика расстояния:** Cosine similarity
- **Модель:** YandexGPT Embeddings
- **Fallback:** Universal Embedding Service

---

## 📝 Режимы работы

### generate_embeddings_yandex.py

#### 1. Генерация базовой коллекции (name + category)
```bash
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category
# Обрабатывает ВСЕ товары в базе
```

#### 2. Генерация коллекции с полными характеристиками
```bash
python -m scripts.yandexgpt.embeddings.generate_embeddings_full_characteristics --limit 100
# Генерирует эмбеддинги с учетом всех характеристик
```

#### 3. Тестовая генерация
```bash
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --limit 10
# Только 10 товаров для теста
```

#### 4. С большой батч-размером
```bash
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --limit 1000 --batch-size 50
# Быстрее обработка для больших объемов
```

> **Подробнее:** См. `GENERATE_COLLECTIONS_GUIDE.md` для полного руководства.

---

### search_products_yandex.py

#### 1. Одиночный поиск
```bash
python -m scripts.yandexgpt.search_products_yandex "салатник"
# Находит товары по запросу
```

#### 2. Одиночный поиск с лимитом
```bash
python -m scripts.yandexgpt.search_products_yandex "носок" --limit 3
# Только топ-3 результата
```

#### 3. Пакетный поиск
```bash
python -m scripts.yandexgpt.search_products_yandex --batch
# Обрабатывает все запросы из sample_queries.json
```

#### 4. Пакетный поиск с кастомным файлом
```bash
python -m scripts.yandexgpt.search_products_yandex --batch --queries-file my_queries.json
# Использует свой файл с запросами
```

#### 5. Статистика коллекции
```bash
python -m scripts.yandexgpt.search_products_yandex --stats-only
# Показывает информацию о коллекции
```

---

## 🚨 Устранение неполадок

### Ошибка: "Не удалось подключиться к Qdrant"

```bash
# Запустите Qdrant
docker run -p 6333:6333 qdrant/qdrant
```

### Ошибка: "YANDEX_GPT_API_KEY не настроен"

```bash
# Добавьте в .env
YANDEX_GPT_API_KEY=your_key
YANDEX_GPT_FOLDER_ID=your_folder
```

### Ошибка: "ModuleNotFoundError: universal_embedding_service"

```bash
# Запускайте из корневой директории проекта
cd C:\Users\Asus\Documents\Job\kd-chat-ai-widget
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category
```

---

## 📊 Примеры вывода

### Генерация эмбеддингов:

```
✅ Подключение к Qdrant установлено: http://localhost:6333
🔄 Загружено 100 товаров
📦 Генерируем YandexGPT эмбеддинг для товара: Салатник большой Ботаника
✅ Эмбединг сгенерирован (размер: 256)
📥 Загружено в Qdrant
```

### Гибридный поиск товаров:

```
🔍 Поиск товаров по запросу: 'салатник'
📊 Найдено 5 товаров

[PRODUCT] Товар #1
   ID товара: 1124
   Название: Салатник большой Ботаника
   Векторный score: 0.8520
   BM25 score: 0.7200
   Combined score: 0.8010
   ...
```

---

## 🔍 ПОИСК С ПРЕДОБРАБОТКОЙ ЗАПРОСА

### search_products_yandex_with_preprocessing.py

Новый скрипт объединяет трансформацию запроса через YandexGPT LLM с векторным поиском.

### Команды запуска:

```bash
# Из корневой директории проекта

# 1. Интерактивный поиск (короткий запрос с трансформацией)
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "носок"

# 2. С ограничением результатов
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "посуда" --limit 5

# 3. Пакетный режим
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing --batch

# 4. С сохранением результатов
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing --batch --output-file results.json
```

### Особенности:

- 🧠 Трансформация запроса через YandexGPT LLM
- 🔧 Исправление опечаток автоматически
- 📝 Расширение коротких запросов
- 🎯 Структурированный запрос для лучшего поиска

### Когда использовать:

| Скрипт | Когда использовать |
|--------|-------------------|
| `search_products_yandex.py` | Длинные конкретные запросы, точные названия |
| `search_products_yandex_with_preprocessing.py` | Короткие запросы, опечатки, расплывчатые формулировки |

Подробнее: [README_PREPROCESSING.md](README_PREPROCESSING.md)

---

---

## 🔥 ГИБРИДНЫЙ ПОИСК

### search_products_full_characteristics_hybrid.py

> **Актуальный production скрипт:** `search/search_products_full_characteristics_hybrid.py`

Объединяет векторный поиск (YandexGPT Embeddings) + BM25 (MySQL FULLTEXT) с извлечением полных характеристик товаров.

### Быстрый старт:

```bash
# 1. Создать FULLTEXT индексы (один раз)
python -m scripts.yandexgpt.database.setup_fulltext_index

# 2. Извлечь характеристики товаров (один раз)
python -m scripts.yandexgpt.extraction.extract_product_characteristics

# 3. Сгенерировать эмбеддинги для коллекций
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --limit 100
python -m scripts.yandexgpt.embeddings.generate_embeddings_full_characteristics --limit 100

# 4. Использовать гибридный поиск
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid "салатник"
```

### Особенности:

- 🎯 70% векторный поиск + 30% BM25
- ✅ Оптимально для нечетких запросов
- ✅ Покрывает опечатки и точные совпадения
- ⚙️ Настраиваемые веса поиска

### Когда использовать:

| Ситуация | Метод |
|----------|-------|
| Нечеткий запрос ("носки") | ✅ **Гибридный** |
| Опечатка ("плеттт") | ✅ **Гибридный** |
| Точный запрос | ✅ Гибридный или базовый |
| Короткий запрос (1-2 слова) | ✅ Гибридный + предобработка |

Подробнее: [README_HYBRID.md](README_HYBRID.md) | [SEARCH_FULL_HYBRID_GUIDE.md](SEARCH_FULL_HYBRID_GUIDE.md)

---

## 🎯 Готово к использованию!

Теперь у вас есть полный набор скриптов для работы с YandexGPT:

- ✅ Извлечение характеристик товаров через LLM
- ✅ Генерация эмбеддингов для различных коллекций
- ✅ 🔥 Гибридный поиск с полными характеристиками (вектор + BM25) - production
- ✅ Пакетная обработка и тестирование

**Все команды запускаются из корневой директории проекта!**

> **Актуальная документация:** См. `SEARCH_FULL_HYBRID_GUIDE.md` и `GENERATE_COLLECTIONS_GUIDE.md` для подробных инструкций.

