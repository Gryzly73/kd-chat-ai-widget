## Генерация коллекций для гибридного поиска

Руководство по подготовке и запуску скриптов генерации эмбеддингов для трех коллекций Qdrant, используемых в гибридном поиске (`search_products_full_characteristics_hybrid.py`).

> **Теоретическая база:** См. [EMBEDDINGS_GENERATION_GUIDE.md](../../../docs/EMBEDDINGS_GENERATION_GUIDE.md) для понимания архитектуры и процесса генерации эмбеддингов.

Коллекции:
- `product_embeddings_name_category` — базовая (name + category)
- `product_embeddings_full_characteristics` — полные характеристики (name, category, material, color, size, + контекст)
- `product_embeddings_context` — контекстные поля (purpose, style, room)

---

### 1) Подготовка окружения (один раз)

1. Виртуальное окружение и зависимости
   - Windows PowerShell:
     - `python -m venv venv`
     - `./venv/Scripts/Activate.ps1`
     - `pip install -r requirements_qdrant.txt`

2. Настройте `.env` (в корне проекта):
   - YandexGPT:
     - `YANDEX_GPT_API_KEY`
     - `YANDEX_GPT_FOLDER_ID`
   - База данных (для `name_category`):
     - `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`

3. Инфраструктура
   - Qdrant: доступен (проверьте `http://localhost:6333/collections`)
   - MySQL: используется только скриптом `generate_embeddings_name_category.py` (берет `catalog` и `category`)

4. Данные для `full_characteristics` и `context`
   - В папке `results/` должен быть файл вида `extracted_characteristics_*.json`, созданный скриптом:
     - `python -m scripts.yandexgpt.extract_product_characteristics`
   - Файл содержит структуру `products -> { product_id -> { name, category, material, color, size, purpose, style, room, ... } }`

---

### 2) Скрипты генерации и входные данные

#### A. Базовая коллекция: name + category
- Скрипт: `scripts/yandexgpt/generate_embeddings_name_category.py`
- Источник данных: MySQL (`catalog` + `category`)
- Создает коллекцию: `product_embeddings_name_category`
- Текст чанка: "Категория: {category}\nНаименование товара: {name}"

Запуск:
```bash
# Полная генерация
python -m scripts.yandexgpt.generate_embeddings_name_category --qdrant-url http://localhost:6333 --batch-size 50

# Ограничить кол-во товаров (отладка)
python -m scripts.yandexgpt.generate_embeddings_name_category --limit 200 --batch-size 50

# Тестовый прогон без вставки в Qdrant
python -m scripts.yandexgpt.generate_embeddings_name_category --dry-run
```

Параметры:
- `--limit` — ограничение количества товаров
- `--batch-size` — размер батча при вставке
- `--qdrant-url` — адрес Qdrant
- `--dry-run` — анализ без генерации эмбеддингов

Требования:
- Доступ к MySQL (`.env`)
- Таблицы: `catalog`, `category`

---

#### B. Полные характеристики
- Скрипт: `scripts/yandexgpt/generate_embeddings_full_characteristics.py`
- Источник данных: `results/extracted_characteristics_*.json`
- Создает коллекцию: `product_embeddings_full_characteristics`
- Текст чанка: формируется через `product_text_structure.structure_product_text()` — включает name, category, material, color, size и др.

Запуск:
```bash
# Использует последний файл extracted_characteristics_*.json автоматически
python -m scripts.yandexgpt.generate_embeddings_full_characteristics --qdrant-url http://localhost:6333 --batch-size 50

# Явно указать файл
python -m scripts.yandexgpt.generate_embeddings_full_characteristics --input-file results/extracted_characteristics_2025....json

# Ограничить кол-во
python -m scripts.yandexgpt.generate_embeddings_full_characteristics --limit 500

# Тестовый прогон
python -m scripts.yandexgpt.generate_embeddings_full_characteristics --dry-run
```

Параметры:
- `--input-file` — файл с извлеченными характеристиками (JSON)
- `--limit`, `--batch-size`, `--qdrant-url`, `--dry-run`

Требования:
- Наличие `results/extracted_characteristics_*.json` (или кэша `results/extracted_characteristics_cache.json`)

---

#### C. Контекстные характеристики (purpose, style, room)
- Скрипт: `scripts/yandexgpt/generate_embeddings_context.py`
- Источник данных: `results/extracted_characteristics_*.json`
- Создает коллекцию: `product_embeddings_context`
- Текст чанка: через `product_text_structure.structure_product_text_context()` — упор на контекстные поля

Запуск:
```bash
# Использует последний файл extracted_characteristics_*.json автоматически
python -m scripts.yandexgpt.generate_embeddings_context --qdrant-url http://localhost:6333 --batch-size 50

# Явно указать файл
python -m scripts.yandexgpt.generate_embeddings_context --input-file results/extracted_characteristics_2025....json

# Ограничить кол-во
python -m scripts.yandexgpt.generate_embeddings_context --limit 500

# Тестовый прогон
python -m scripts.yandexgpt.generate_embeddings_context --dry-run
```

Параметры и требования аналогичны пункту B.

---

### 3) Проверки после генерации

- Список коллекций: `GET http://localhost:6333/collections`
- Размер вектора: 256, метрика: Cosine
- Случайная проверка вставленных точек: `GET /collections/{collection}/points/scroll`
- В логах генерации должно быть `[QDRANT] Вставлено N точек`

---

### 4) Типичные проблемы и решения

- Qdrant 404 при поиске: коллекция не создана → переcоздайте коллекцию соответствующим скриптом
- Нет `extracted_characteristics_*.json`: сначала запустите `extract_product_characteristics.py`
- Ошибки MySQL: проверьте `.env` и доступность БД
- Ошибки YandexGPT (Timeout/401): обновите токен/проверьте сеть; при необходимости увеличьте `timeout` в коде

---

### 5) Рекомендованный порядок генерации

1. Извлечь характеристики каталога:
   - `python -m scripts.yandexgpt.extract_product_characteristics`
2. Сформировать коллекции:
   - `name_category` → `python -m scripts.yandexgpt.generate_embeddings_name_category`
   - `full_characteristics` → `python -m scripts.yandexgpt.generate_embeddings_full_characteristics`
   - `context` → `python -m scripts.yandexgpt.generate_embeddings_context`
3. Выполнить гибридный поиск:
   - `python -m scripts.yandexgpt.search_products_full_characteristics_hybrid "запрос" --limit 5`
