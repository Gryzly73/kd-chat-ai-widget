
# Руководство по использованию внешних источников характеристик

## Обзор

Скрипт `search_products_full_characteristics_hybrid.py` теперь поддерживает загрузку характеристик из внешних источников вместо LLM извлечения. Это позволяет использовать предварительно извлеченные характеристики из файлов или других скриптов.

## Варианты использования

### 1. Загрузка из JSON файла

**Формат JSON файла:**
```json
{
  "name": "",
  "category": "",
  "material": "",
  "color": "",
  "size": "",
  "purpose": "подарочное",
  "style": "",
  "room": "",
  "occasion": "подарок",
  "design_details": "",
  "features": "",
  "collection": "",
  "quantity": ""
}
```

**Или массив объектов:**
```json
[
  {
    "name": "ваза",
    "category": "Вазы",
    "features": "красивая"
  }
]
```

**Команда запуска:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics_hybrid \
  "Нужен подарок" \
  --characteristics-file scripts/yandexgpt/example_characteristics.json \
  --limit 5
```

**Без указания query (только характеристики):**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics_hybrid \
  --characteristics-file scripts/yandexgpt/example_characteristics.json \
  --limit 5
```

---

### 2. Загрузка из внешнего скрипта

**Требования к скрипту:**
1. Должен принимать запрос как аргумент командной строки
2. Должен выводить JSON в stdout в формате:
   ```json
   {
     "name": "...",
     "category": "...",
     "material": "...",
     ...
   }
   ```
3. Может выводить markdown блоки (```json ... ```), они будут автоматически удалены

**Пример скрипта:**
См. `scripts/yandexgpt/example_extract_characteristics.py`

**Команда запуска:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics_hybrid \
  "Нужен подарок женщине — что-то для дома." \
  --characteristics-script scripts/yandexgpt/example_extract_characteristics.py \
  --limit 5
```

---

## Процесс работы

### Этап 1: Загрузка характеристик

1. **Если указан `--characteristics-file`:**
   - Загружается JSON файл
   - Извлекаются все 13 полей
   - Пустые поля нормализуются в `""`

2. **Если указан `--characteristics-script`:**
   - Запускается внешний скрипт с query как аргументом
   - Парсится JSON из stdout
   - Извлекаются все 13 полей

3. **Если не указан внешний источник:**
   - Используется LLM извлечение (как раньше)

### Этап 2: Валидация категории

**ВАЖНО:** Валидация категории выполняется **ВСЕГДА**, независимо от источника характеристик.

Процесс:
1. Если категория извлечена, она валидируется через векторы
2. Если категория пустая, она предсказывается через векторы
3. Категория корректируется в соответствии с БД

### Этап 3: Остальная логика

После валидации категории работа скрипта продолжается как обычно:
- Выбор коллекции
- Структурирование запроса
- Векторный поиск
- BM25 поиск
- Объединение результатов

---

## Примеры использования

### Пример 1: JSON файл с частичными полями

**Файл `characteristics.json`:**
```json
{
  "purpose": "подарочное",
  "occasion": "подарок"
}
```

**Запуск:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics_hybrid \
  --characteristics-file characteristics.json \
  --limit 5
```

**Результат:**
- Характеристики загружены из файла
- Категория предсказана через векторы (например, "Офисные аксессуары и сувениры")
- Поиск выполнен с использованием `purpose` и `occasion`

---

### Пример 2: Внешний скрипт с LLM извлечением

**Скрипт `my_extract.py`:**
```python
#!/usr/bin/env python3
import sys
import json
import requests
from dotenv import load_dotenv
import os

load_dotenv()

def extract(query):
    # Ваша логика извлечения через LLM
    # ...
    return {
        "name": "ваза",
        "category": "декор",
        "features": "красивая"
    }

if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else ""
    result = extract(query)
    print(json.dumps(result, ensure_ascii=False))
```

**Запуск:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics_hybrid \
  "хочу красивую вазу" \
  --characteristics-script my_extract.py \
  --limit 5
```

---

## Пакетный режим

В пакетном режиме внешние характеристики применяются ко всем запросам:

```bash
python -m scripts.yandexgpt.search_products_full_characteristics_hybrid \
  --batch \
  --queries-file queries.json \
  --characteristics-file characteristics.json \
  --output-file results.json
```

**⚠️ Внимание:** В batch режиме одна структура характеристик применяется ко всем запросам. Для индивидуальных характеристик на запрос используйте отдельные запуски или модифицируйте скрипт.

---

## Формат характеристик

Все поля опциональны и могут быть пустыми строками:

```json
{
  "name": "string",           // Название товара
  "category": "string",       // Категория (будет валидирована)
  "material": "string",       // Материал
  "color": "string",          // Цвет
  "size": "string",           // Размер
  "purpose": "string",        // Назначение
  "style": "string",          // Стиль
  "room": "string",           // Помещение
  "occasion": "string",       // Повод/событие
  "design_details": "string", // Детали дизайна
  "features": "string",       // Особые свойства
  "collection": "string",    // Коллекция
  "quantity": "string"        // Комплектность
}
```

---

## Логирование

При использовании внешних источников в логах появляются сообщения:

```
[EXTERNAL] Загружены характеристики из файла: characteristics.json
[EXTERNAL] Используются характеристики из внешнего источника
[CATEGORY] Категория скорректирована: 'декор' -> 'Вазы'
```

---

## Обработка ошибок

- Если файл не найден → ошибка, скрипт завершается
- Если скрипт завершился с ошибкой → ошибка, скрипт завершается
- Если JSON невалидный → ошибка, скрипт завершается
- Если скрипт превысил таймаут (60 сек) → ошибка, скрипт завершается

---

## Совместимость

- Все существующие способы использования остаются без изменений
- Если не указан внешний источник, используется LLM извлечение (как раньше)
- Валидация категории работает для всех источников

