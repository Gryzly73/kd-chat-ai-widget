# Итоговый отчет: Обновление путей сохранения и загрузки

## ✅ Выполнено

### 1. Создана структура папок для результатов
- `scripts/results/` - для всех результатов выполнения скриптов
- `scripts/yandexgpt/data/` - для тестовых данных (sample_queries.json, batch_characteristics_from_sample.json)

### 2. Обновлены пути RESULTS_DIR
**16 файлов обновлено:**
- Все скрипты генерации эмбеддингов (5 файлов)
- Скрипт извлечения характеристик (1 файл)
- Скрипты поиска (3 файла)
- Другие скрипты (7 файлов)

**Путь для файлов в подпапках:**
```python
# Из scripts/yandexgpt/extraction/file.py:
RESULTS_DIR = Path(__file__).parent.parent.parent / 'results'
# Результат: scripts/results/
```

### 3. Обновлены пути загрузки extracted_characteristics
Все скрипты генерации эмбеддингов теперь загружают из `scripts/results/`:
- `extracted_characteristics_*.json` - последний файл автоматически
- `extracted_characteristics_cache.json` - кэш файл

### 4. Обновлены пути по умолчанию
- `search_products_full_characteristics_hybrid.py`: `scripts/yandexgpt/data/sample_queries.json`
- `search_products_full_characteristics.py`: `scripts/yandexgpt/data/sample_queries.json`

### 5. Обновлены BAT скрипты
- `run_batch_test.bat`: пути к data/ и results/
- `create_batch_characteristics.bat`: пути к data/

### 6. Обновлены примеры в документации
- Комментарии в `batch_test_with_external_characteristics.py`

## 📁 Новая структура путей

### Сохранение:
```
scripts/results/
├── extracted_characteristics_YYYYMMDD_HHMMSS.json
├── extracted_characteristics_cache.json
├── search_full_characteristics_hybrid_*.json
├── batch_search_results_*.json
└── ...
```

### Загрузка:
```
scripts/yandexgpt/data/
├── sample_queries.json                    # Тестовые запросы
└── batch_characteristics_from_sample.json # Характеристики для пакетного тестирования

scripts/results/
├── extracted_characteristics_*.json       # Для генерации эмбеддингов
└── extracted_characteristics_cache.json   # Кэш
```

## 🔄 Цепочка работы скриптов

1. **Извлечение характеристик**:
   ```
   extract_product_characteristics.py
   → Сохраняет в: scripts/results/extracted_characteristics_*.json
   ```

2. **Генерация эмбеддингов**:
   ```
   generate_embeddings_*.py
   → Загружает из: scripts/results/extracted_characteristics_*.json (последний)
   → Сохраняет в: Qdrant (векторная БД)
   ```

3. **Поиск товаров**:
   ```
   search_products_*.py
   → Загружает из: scripts/results/extracted_characteristics_*.json (для BM25)
   → Сохраняет результаты в: scripts/results/search_*.json
   ```

4. **Пакетное тестирование**:
   ```
   batch_test_with_external_characteristics.py
   → Загружает запросы из: scripts/yandexgpt/data/sample_queries.json
   → Сохраняет характеристики в: scripts/yandexgpt/data/batch_characteristics_from_sample.json
   → Сохраняет результаты в: scripts/results/batch_search_results_*.json
   ```

## ✅ Все готово!

Все пути обновлены, скрипты будут работать с новой структурой папок.

