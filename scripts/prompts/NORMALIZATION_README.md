# Модуль нормализации текста и обработки синонимов

## Описание

Модуль `text_normalization.py` предоставляет функциональность для:
- Нормализации текста (ё→е, пробелы, регистр)
- Обработки синонимов (словарь + нечеткое сравнение)
- Обработки опечаток (нечеткое сравнение)

## Зависимости

### Обязательные
- `difflib` (встроенная библиотека Python)

### Опциональные (рекомендуется)
- `pymorphy2` - для морфологической нормализации русского языка
- `pymorphy2-dicts-ru` - словари для русского языка

## Установка pymorphy2 (опционально)

```bash
pip install pymorphy2 pymorphy2-dicts-ru
```

**Примечание:** Если `pymorphy2` не установлен, модуль будет работать с простой нормализацией (замена ё→е, пробелы, регистр).

## Использование

### Простая нормализация
```python
from scripts.prompts.text_normalization import normalize_text

normalized = normalize_text("мужскя")  # "мужскя" (если pymorphy2 не установлен)
```

### Поиск синонимов
```python
from scripts.prompts.text_normalization import find_synonym

synonym = find_synonym("мужской")  # "мужская"
synonym = find_synonym("хлопковый")  # "хлопок"
```

### Нечеткое сравнение ключевых слов
```python
from scripts.prompts.text_normalization import check_keywords_fuzzy

keywords = ['мужская', 'красный', 'хлопок']
has_match = check_keywords_fuzzy("мужскя", keywords)  # True (с опечаткой)
```

## Расширение словаря синонимов

Для добавления новых синонимов отредактируйте файл `text_normalization.py`:

```python
SYNONYMS_DICT: Dict[str, List[str]] = {
    'новое_слово': ['синоним1', 'синоним2', 'синоним3'],
    # ...
}
```

Синонимы автоматически используются в нечетком сравнении ключевых слов.

