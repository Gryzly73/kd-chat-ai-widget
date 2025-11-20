## Гибридный поиск: search_products_full_characteristics_hybrid.py

Краткая инструкция по подготовке и запуску скрипта гибридного поиска (векторный поиск по Qdrant + BM25 по MySQL) с автоматическим выбором коллекции эмбеддингов по извлеченным полям запроса.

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
   - База данных:
     - `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`

3. Инфраструктура
   - Qdrant: доступен локально или в Docker (проверьте `http://localhost:6333/collections`)
   - MySQL: доступен; таблица `category` содержит список категорий (`SELECT DISTINCT name FROM category`)

4. Коллекции Qdrant (минимум)
   - `product_embeddings_name_category`
   - `product_embeddings_full_characteristics`
   - (опционально для контекстных полей) `product_embeddings_context`

5. Данные для BM25
   - В `results/` должен быть файл вида `extracted_characteristics_*.json` (скрипт возьмет самый свежий).
   - Если файла нет — предварительно выполните ваш скрипт извлечения характеристик каталога, чтобы сформировать `products -> {product_id: {...}}` и сохранить JSON в `results/`.

---

### 2) Проверки перед запуском

- Qdrant отвечает (GET `http://localhost:6333/collections` → 200) и нужные коллекции существуют
- `.env` корректен (API/БД)
- В `results/` есть `extracted_characteristics_*.json`

---

### 3) Как работает выбор коллекции

Скрипт извлекает поля из запроса (name, category, material, color, size, purpose, style, room) и выбирает коллекцию автоматически:
- Только name/category → `product_embeddings_name_category`
- Есть material/color/size → `product_embeddings_full_characteristics`
- Есть purpose/style/room → `product_embeddings_context`

Если выбранная коллекция недоступна, есть fallback на более общую:
- context → full_characteristics → name_category
- full_characteristics → name_category

Структурирование текста запроса также зависит от выбранной коллекции.

---

### 4) Запуск (одиночный запрос)

```bash
python -m scripts.yandexgpt.search_products_full_characteristics_hybrid "хочу белую посуду в классическом стиле для кухни" --limit 5
```

Полезные опции:
- `--vector-weight 0.7 --bm25-weight 0.3` — веса при объединении
- `--semantic-threshold 0.6` — порог семантической фильтрации BM25
- `--qdrant-url http://localhost:6333` — адрес Qdrant

---

### 5) Запуск (пакетный режим)

- Файл запросов по умолчанию: `scripts/yandexgpt/data/sample_queries.json`
- Пример запуска:

```bash
python -m scripts.yandexgpt.search_products_full_characteristics_hybrid \
  --batch \
  --queries-file scripts/yandexgpt/data/sample_queries.json \
  --output-file search_full_hybrid_results.json \
  --limit 5
```

---

### 6) Частые причины ошибок и советы

- Нет `extracted_characteristics_*.json` в `results/` → сначала сформируйте файл (скрипт извлечения характеристик каталога).
- Qdrant 404 по коллекции → проверьте, что коллекция реально создана и имя полностью совпадает.
- Ошибки YandexGPT (таймаут/сеть) → повторите запрос; при необходимости увеличьте timeout в коде.
- Категории не валидируются → убедитесь, что MySQL доступен и таблица `category` заполнена.

---

### 7) Быстрая памятка по командам

- Активировать окружение (PowerShell):
  - `./venv/Scripts/Activate.ps1`
- Запустить одиночный поиск:
  - `python -m scripts.yandexgpt.search_products_full_characteristics_hybrid "запрос" --limit 5`
- Запустить пакетный поиск:
  - `python -m scripts.yandexgpt.search_products_full_characteristics_hybrid --batch --queries-file scripts/yandexgpt/data/sample_queries.json --output-file search_full_hybrid_results.json`
