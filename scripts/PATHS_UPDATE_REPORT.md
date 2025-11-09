# Отчет об обновлении путей сохранения и загрузки файлов

## Выполненные изменения

### ✅ 1. Создана папка scripts/results/
Все результаты выполнения скриптов теперь сохраняются в `scripts/results/` вместо корневой папки `results/`.

### ✅ 2. Обновлены пути RESULTS_DIR
Обновлено **16 файлов** с определением `RESULTS_DIR`:
- **Скрипты генерации эмбеддингов** (5 файлов):
  - `yandexgpt/embeddings/generate_embeddings_name_category.py`
  - `yandexgpt/embeddings/generate_embeddings_extended.py`
  - `yandexgpt/embeddings/generate_embeddings_comprehensive.py`
  - `yandexgpt/embeddings/generate_embeddings_context.py`
  - `yandexgpt/embeddings/generate_embeddings_full_characteristics.py`
  
- **Скрипты извлечения** (1 файл):
  - `yandexgpt/extraction/extract_product_characteristics.py`
  
- **Скрипты поиска** (3 файла):
  - `yandexgpt/search/search_products_full_characteristics_hybrid.py`
  - `yandexgpt/search/search_products_full_characteristics.py`
  - `yandexgpt/search/analyze_search_results.py`

**Изменение:**
```python
# Было (из корня проекта):
RESULTS_DIR = Path(__file__).parent.parent.parent / 'results'

# Стало (из scripts/):
RESULTS_DIR = Path(__file__).parent.parent.parent / 'results'
# Для файлов в подпапках: scripts/yandexgpt/extraction/ → scripts/results/
```

### ✅ 3. Обновлены пути загрузки extracted_characteristics
Все скрипты генерации эмбеддингов теперь загружают `extracted_characteristics_*.json` из `scripts/results/`:
- Автоматически ищут последний файл `extracted_characteristics_*.json`
- Используют кэш `extracted_characteristics_cache.json` из `scripts/results/`

### ✅ 4. Обновлены пути в BAT скриптах
- **run_batch_test.bat**:
  - `QUERIES_FILE`: `scripts\yandexgpt\data\sample_queries.json`
  - `CHARACTERISTICS_FILE`: `scripts\yandexgpt\data\batch_characteristics_from_sample.json`
  - `RESULTS_FILE`: `scripts\results\batch_search_results_*.json`
  
- **create_batch_characteristics.bat**:
  - `QUERIES_FILE`: `scripts\yandexgpt\data\sample_queries.json`
  - `OUTPUT_FILE`: `scripts\yandexgpt\data\batch_characteristics_from_sample.json`

### ✅ 5. Обновлены пути по умолчанию
- **search_products_full_characteristics_hybrid.py**:
  ```python
  # Было:
  default_queries_file = str(Path(__file__).parent / 'sample_queries.json')
  
  # Стало:
  default_queries_file = str(Path(__file__).parent.parent / 'data' / 'sample_queries.json')
  ```

- **search_products_full_characteristics.py**:
  ```python
  # Было:
  default_queries_file = str(script_dir / 'sample_queries.json')
  
  # Стало:
  default_queries_file = str(script_dir.parent / 'data' / 'sample_queries.json')
  ```

### ✅ 6. Обновлены примеры в документации
Обновлены примеры путей в комментариях `batch_test_with_external_characteristics.py`.

## Новая структура путей

### Сохранение результатов:
- **Извлечение характеристик**: `scripts/results/extracted_characteristics_*.json`
- **Кэш**: `scripts/results/extracted_characteristics_cache.json`
- **Результаты поиска**: `scripts/results/search_*.json`
- **Пакетные результаты**: `scripts/results/batch_search_results_*.json`

### Загрузка данных:
- **Запросы для тестирования**: `scripts/yandexgpt/data/sample_queries.json`
- **Характеристики для пакетного тестирования**: `scripts/yandexgpt/data/batch_characteristics_from_sample.json`
- **Извлеченные характеристики** (для генерации эмбеддингов): `scripts/results/extracted_characteristics_*.json`

## Важные замечания

1. **Скрипты генерации эмбеддингов** автоматически ищут последний файл `extracted_characteristics_*.json` в `scripts/results/`
2. **Скрипт извлечения** (`extract_product_characteristics.py`) сохраняет результаты в `scripts/results/`
3. **Все результаты поиска** сохраняются в `scripts/results/`
4. **Тестовые данные** находятся в `scripts/yandexgpt/data/`

## Миграция существующих файлов

Если у вас есть существующие файлы в корневой папке `results/`, их можно переместить:
```bash
# Переместить extracted_characteristics файлы
move results\extracted_characteristics_*.json scripts\results\

# Переместить кэш
move results\extracted_characteristics_cache.json scripts\results\
```

