# Итоговый отчет: Обновление путей сохранения и загрузки файлов

## ✅ Выполнено

### 1. Создана структура папок
- ✅ `scripts/results/` - для всех результатов выполнения скриптов
- ✅ `scripts/yandexgpt/data/` - для тестовых данных

### 2. Обновлены пути RESULTS_DIR
**16 файлов обновлено** с правильными путями:
```python
# Для файлов в подпапках (yandexgpt/extraction/, yandexgpt/embeddings/, yandexgpt/search/)
RESULTS_DIR = Path(__file__).parent.parent.parent / 'results'
# Результат: scripts/results/
```

**Обновленные файлы:**
- ✅ `yandexgpt/extraction/extract_product_characteristics.py`
- ✅ `yandexgpt/embeddings/generate_embeddings_name_category.py`
- ✅ `yandexgpt/embeddings/generate_embeddings_extended.py`
- ✅ `yandexgpt/embeddings/generate_embeddings_comprehensive.py`
- ✅ `yandexgpt/embeddings/generate_embeddings_context.py`
- ✅ `yandexgpt/embeddings/generate_embeddings_full_characteristics.py`
- ✅ `yandexgpt/search/search_products_full_characteristics_hybrid.py`
- ✅ `yandexgpt/search/search_products_full_characteristics.py`
- ✅ `yandexgpt/search/analyze_search_results.py`
- ✅ И другие скрипты (7 файлов)

### 3. Обновлены пути загрузки extracted_characteristics
Все скрипты генерации эмбеддингов загружают из `scripts/results/`:
- ✅ Автоматический поиск последнего файла `extracted_characteristics_*.json`
- ✅ Использование кэша `extracted_characteristics_cache.json`

**Цепочка работы:**
```
1. extract_product_characteristics.py
   → Сохраняет: scripts/results/extracted_characteristics_YYYYMMDD_HHMMSS.json
   → Сохраняет кэш: scripts/results/extracted_characteristics_cache.json

2. generate_embeddings_*.py
   → Загружает из: scripts/results/extracted_characteristics_*.json (последний)
   → Или из кэша: scripts/results/extracted_characteristics_cache.json
```

### 4. Обновлены пути по умолчанию для sample_queries.json
- ✅ `search_products_full_characteristics_hybrid.py`: 
  ```python
  default_queries_file = str(Path(__file__).parent.parent / 'data' / 'sample_queries.json')
  # Результат: scripts/yandexgpt/data/sample_queries.json
  ```
  
- ✅ `search_products_full_characteristics.py`: 
  ```python
  default_queries_file = str(script_dir.parent / 'data' / 'sample_queries.json')
  # Результат: scripts/yandexgpt/data/sample_queries.json
  ```

### 5. Обновлены BAT скрипты
- ✅ `run_batch_test.bat`:
  - `QUERIES_FILE`: `scripts\yandexgpt\data\sample_queries.json`
  - `CHARACTERISTICS_FILE`: `scripts\yandexgpt\data\batch_characteristics_from_sample.json`
  - `RESULTS_FILE`: `scripts\results\batch_search_results_*.json`
  
- ✅ `create_batch_characteristics.bat`:
  - `QUERIES_FILE`: `scripts\yandexgpt\data\sample_queries.json`
  - `OUTPUT_FILE`: `scripts\yandexgpt\data\batch_characteristics_from_sample.json`

### 6. Обновлены примеры в документации
- ✅ Комментарии в `batch_test_with_external_characteristics.py`

## 📁 Итоговая структура путей

### Сохранение результатов:
```
scripts/results/
├── extracted_characteristics_YYYYMMDD_HHMMSS.json  # Извлеченные характеристики
├── extracted_characteristics_cache.json              # Кэш характеристик
├── extracted_characteristics_*_readable_report.md    # Читаемые отчеты
├── search_full_characteristics_hybrid_*.json        # Результаты поиска
├── batch_search_results_*.json                       # Пакетные результаты
└── ...
```

### Загрузка данных:
```
scripts/yandexgpt/data/
├── sample_queries.json                              # Тестовые запросы
└── batch_characteristics_from_sample.json           # Характеристики для пакетного тестирования

scripts/results/
├── extracted_characteristics_*.json                 # Для генерации эмбеддингов (автозагрузка)
└── extracted_characteristics_cache.json             # Кэш (приоритет при загрузке)
```

## 🔄 Полная цепочка работы скриптов

### Этап 1: Извлечение характеристик
```bash
python -m scripts.yandexgpt.extraction.extract_product_characteristics
```
**Результат:**
- `scripts/results/extracted_characteristics_YYYYMMDD_HHMMSS.json`
- `scripts/results/extracted_characteristics_cache.json`
- `scripts/results/extracted_characteristics_*_readable_report.md`

### Этап 2: Генерация эмбеддингов

#### Вариант A: Единый скрипт запуска (рекомендуется)
```bash
# Запуск всех скриптов генерации эмбеддингов последовательно
scripts\yandexgpt\generate_all_embeddings.bat
```

**Что делает скрипт:**
- Запускает все три скрипта генерации эмбеддингов последовательно:
  1. `generate_embeddings_name_category` → коллекция `product_embeddings_name_category`
  2. `generate_embeddings_extended` → коллекция `product_embeddings_extended`
  3. `generate_embeddings_comprehensive` → коллекция `product_embeddings_comprehensive`
- Проверяет успешность выполнения каждого скрипта
- Выводит итоговый отчет о результатах

**Расположение:** `scripts/yandexgpt/generate_all_embeddings.bat`

#### Вариант B: Ручной запуск отдельных скриптов
```bash
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category
python -m scripts.yandexgpt.embeddings.generate_embeddings_extended
python -m scripts.yandexgpt.embeddings.generate_embeddings_comprehensive
```

**Загрузка:**
- Автоматически ищет последний `extracted_characteristics_*.json` в `scripts/results/`
- Или использует кэш `extracted_characteristics_cache.json`

**Сохранение:**
- Векторы сохраняются в Qdrant (не в файлы)
- Создаются коллекции:
  - `product_embeddings_name_category` (256D векторы)
  - `product_embeddings_extended` (256D векторы)
  - `product_embeddings_comprehensive` (256D векторы)

### Этап 3: Поиск товаров
```bash
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid "запрос"
```
**Загрузка:**
- `extracted_characteristics_*.json` из `scripts/results/` (для BM25 поиска)

**Сохранение:**
- Результаты поиска в `scripts/results/search_*.json` (если указан `--output-file`)

### Этап 4: Пакетное тестирование
```bash
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics --full
```
**Загрузка:**
- Запросы из `scripts/yandexgpt/data/sample_queries.json`

**Сохранение:**
- Характеристики в `scripts/yandexgpt/data/batch_characteristics_from_sample.json`
- Результаты в `scripts/results/batch_search_results_*.json`

## ✅ Проверка выполнена

Все пути обновлены и проверены:
- ✅ Папки созданы
- ✅ Файлы данных на месте
- ✅ Пути в скриптах правильные
- ✅ BAT скрипты обновлены
- ✅ Создан единый скрипт запуска генерации эмбеддингов (`generate_all_embeddings.bat`)

## 📝 Примечания

1. **Скрипты генерации эмбеддингов** автоматически находят последний файл `extracted_characteristics_*.json` в `scripts/results/`
2. **Если нужно указать конкретный файл**, используйте параметр `--input-file`:
   ```bash
   python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --input-file scripts/results/extracted_characteristics_20251106_114409.json
   ```
3. **Все результаты** теперь сохраняются внутри `scripts/`, что упрощает организацию проекта
4. **Единый скрипт запуска** `generate_all_embeddings.bat` упрощает генерацию всех эмбеддингов одной командой
5. **Перед запуском генерации эмбеддингов** убедитесь, что:
   - Qdrant запущен (`start_qdrant.bat`)
   - MySQL запущен (`start_mysql.bat`)
   - Выполнен этап 1 (извлечение характеристик)

