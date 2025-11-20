# Руководство по запуску extract_product_characteristics.py

## Описание

Скрипт извлекает характеристики товаров из базы данных MySQL через YandexGPT LLM и сохраняет результаты в JSON файл и читаемый Markdown отчет.

> **Промпт для извлечения:** См. [ENHANCED_EXTRACTION_PROMPT.md](ENHANCED_EXTRACTION_PROMPT.md) для полной версии промпта с правилами извлечения всех 13 полей.

---

## Базовый запуск

### Минимальная команда (все товары)

```bash
python -m scripts.yandexgpt.extract_product_characteristics
```

**Результат:**
- JSON файл: `results/extracted_characteristics_YYYYMMDD_HHMMSS.json`
- Markdown отчет: `results/extracted_characteristics_YYYYMMDD_HHMMSS_readable_report.md`
- Кэш: `results/extracted_characteristics_cache.json`

---

## Параметры командной строки

### `--limit N`

Ограничить количество товаров для обработки (полезно для тестирования):

```bash
python -m scripts.yandexgpt.extract_product_characteristics --limit 100
```

**Пример:** Обработает только первые 100 товаров из базы данных.

---

### `--output-file PATH`

Указать путь к выходному JSON файлу:

```bash
python -m scripts.yandexgpt.extract_product_characteristics --output-file results/my_characteristics.json
```

**Результат:**
- JSON файл: `results/my_characteristics.json`
- Markdown отчет: `results/my_characteristics_readable_report.md`

---

### `--no-cache`

Отключить использование кэша (все товары будут обработаны заново):

```bash
python -m scripts.yandexgpt.extract_product_characteristics --no-cache
```

**Когда использовать:**
- Если нужно переизвлечь все характеристики
- Если данные в БД изменились и нужно обновить кэш

---

### `--no-readable-report`

Отключить создание читаемого Markdown отчета:

```bash
python -m scripts.yandexgpt.extract_product_characteristics --no-readable-report
```

**Результат:** Создаст только JSON файл, без Markdown отчета.

---

## Примеры использования

### Пример 1: Тестовая обработка (10 товаров)

```bash
python -m scripts.yandexgpt.extract_product_characteristics --limit 10
```

**Результат:**
- `results/extracted_characteristics_20241106_102420.json` (10 товаров)
- `results/extracted_characteristics_20241106_102420_readable_report.md`
- Время выполнения: ~1-2 минуты

---

### Пример 2: Полная обработка с указанием файла

```bash
python -m scripts.yandexgpt.extract_product_characteristics \
  --output-file results/full_extraction_20241106.json
```

**Результат:**
- `results/full_extraction_20241106.json`
- `results/full_extraction_20241106_readable_report.md`
- Время выполнения: зависит от количества товаров (~6-9 секунд на товар)

---

### Пример 3: Переизвлечение без кэша

```bash
python -m scripts.yandexgpt.extract_product_characteristics \
  --no-cache \
  --output-file results/fresh_extraction.json
```

**Когда использовать:**
- После изменения промпта извлечения
- После обновления данных в БД
- Для полной переобработки всех товаров

---

### Пример 4: Только JSON без отчета

```bash
python -m scripts.yandexgpt.extract_product_characteristics \
  --no-readable-report \
  --limit 50
```

**Результат:** Только JSON файл, без Markdown отчета.

---

## Требования перед запуском

### 1. Переменные окружения (.env)

Убедитесь, что в `.env` файле указаны:

```env
# YandexGPT API
YANDEX_GPT_API_KEY=your_api_key
YANDEX_GPT_FOLDER_ID=your_folder_id

# MySQL Database
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=kultura
```

---

### 2. Запущенные сервисы

- **MySQL** должен быть запущен и доступен
- **YandexGPT API** должен быть доступен (интернет соединение)

---

## Процесс работы

### Этап 1: Подключение к БД

```
[INFO] Подключение к базе данных...
[SUCCESS] Подключение к MySQL установлено
```

---

### Этап 2: Загрузка товаров

```
[INFO] Загружено 1000 товаров из базы данных
[INFO] Фильтрация дубликатов по полю name...
[INFO] После фильтрации: 850 уникальных товаров
[INFO] Отфильтровано дубликатов: 150
```

---

### Этап 3: Извлечение характеристик

```
[EXTRACTION] Извлекаем характеристики для товара 123: 'Пижама женская...'
[EXTRACTION] Извлечено для 123: category='Текстиль', material='хлопок', color='красный'...
[PROGRESS] Обработано 10/850 товаров
[PROGRESS] Обработано 20/850 товаров
...
```

---

### Этап 4: Сохранение результатов

```
[OUTPUT] Результаты сохранены в файл: results/extracted_characteristics_20241106_102420.json
[CACHE] Кэш сохранен в файл: results/extracted_characteristics_cache.json
[REPORT] Читаемый отчет сохранен в файл: results/extracted_characteristics_20241106_102420_readable_report.md
```

---

### Этап 5: Статистика

```
================================================================================
СТАТИСТИКА ИЗВЛЕЧЕНИЯ
================================================================================
Всего товаров в базе: 1000
Уникальных товаров (после дедупликации): 850
Отфильтровано дубликатов: 150
Обработано товаров: 850
Успешных извлечений: 820
Неудачных извлечений: 30
Использовано из кэша: 0
Время выполнения: 1:23:45
================================================================================
```

---

## Ожидаемое время выполнения

| Количество товаров | Время выполнения | Примечание |
|-------------------|------------------|------------|
| 10 | ~1-2 минуты | Тестирование |
| 100 | ~10-15 минут | Небольшая выборка |
| 500 | ~50-75 минут | Средняя выборка |
| 1000+ | ~2-3 часа | Полная обработка |

**Скорость:** ~6-9 секунд на товар (зависит от скорости YandexGPT API)

---

## Использование кэша

### Как работает кэш

1. При первом запуске создается `extracted_characteristics_cache.json`
2. При повторном запуске:
   - Вычисляется `source_hash` для каждого товара (на основе `name + short + text`)
   - Если `source_hash` совпадает с кэшем → используется кэш (не вызывается LLM)
   - Если `source_hash` отличается → товар обрабатывается заново

### Преимущества кэша

- **Экономия времени:** Не нужно повторно обрабатывать неизмененные товары
- **Экономия API запросов:** Меньше вызовов YandexGPT
- **Экономия денег:** Меньше расходов на API

### Когда использовать `--no-cache`

- После изменения промпта извлечения
- После обновления данных в БД
- Для полной переобработки

---

## Формат выходных файлов

### JSON файл

```json
{
  "metadata": {
    "extraction_date": "2024-11-06T10:24:20",
    "total_products": 850,
    "successful_extractions": 820,
    "failed_extractions": 30,
    "cached_products": 0,
    "stats": {...}
  },
  "products": {
    "123": {
      "product_id": 123,
      "product_name": "Пижама женская",
      "original_category": "Текстиль",
      "category": "Текстиль",
      "name": "пижама",
      "material": "хлопок",
      "color": "красный",
      "size": "S, M, L",
      ...
    }
  }
}
```

### Markdown отчет

См. пример в описании функции `save_readable_report()`.

---

## Устранение проблем

### Ошибка подключения к MySQL

```
[ERROR] Ошибка подключения к базе данных
```

**Решение:**
1. Проверьте, что MySQL запущен
2. Проверьте настройки в `.env` файле
3. Проверьте доступность хоста и порта

---

### Ошибка YandexGPT API

```
[ERROR] Ошибка YandexGPT для 123: 401 - Unauthorized
```

**Решение:**
1. Проверьте `YANDEX_GPT_API_KEY` в `.env`
2. Проверьте `YANDEX_GPT_FOLDER_ID` в `.env`
3. Убедитесь, что API ключ активен и имеет достаточный баланс

---

### Ошибка создания файла

```
[ERROR] Ошибка создания читаемого отчета: Permission denied
```

**Решение:**
1. Проверьте права на запись в папку `results/`
2. Убедитесь, что папка `results/` существует

---

## Следующие шаги после извлечения

После успешного извлечения характеристик можно:

1. **Сгенерировать эмбеддинги:**
   ```bash
   python -m scripts.yandexgpt.generate_embeddings_name_category
   python -m scripts.yandexgpt.generate_embeddings_extended
   python -m scripts.yandexgpt.generate_embeddings_comprehensive
   ```

2. **Проверить результаты:**
   - Открыть Markdown отчет для визуального просмотра
   - Проверить JSON файл на наличие ошибок

3. **Использовать для поиска:**
   - Файл будет автоматически использован скриптами генерации эмбеддингов

---

## Рекомендации

1. **Начните с малого:** Используйте `--limit 10` для тестирования
2. **Используйте кэш:** Не отключайте кэш без необходимости
3. **Проверяйте отчет:** Просматривайте Markdown отчет для контроля качества
4. **Сохраняйте версии:** Используйте `--output-file` для создания именованных версий

