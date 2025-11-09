# 🚀 Быстрый старт с гибридным поиском

## ⚡ 3 шага для запуска гибридного поиска

### Шаг 1: Создать FULLTEXT индексы (один раз)

```bash
python -m scripts.yandexgpt.setup_fulltext_index
```

### Шаг 2: Перегенерировать эмбеддинги с полями short и text

```bash
# Тестовый запуск на 100 товарах
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 100

# Полная генерация
python -m scripts.yandexgpt.generate_embeddings_yandex
```

### Шаг 3: Использовать гибридный поиск

```bash
# Простой поиск
python -m scripts.yandexgpt.search_products_hybrid "салатник"

# С кастомными весами
python -m scripts.yandexgpt.search_products_hybrid "посуда" --vector-weight 0.8 --bm25-weight 0.2

# Пакетный режим
python -m scripts.yandexgpt.search_products_hybrid --batch
```

## 🎯 Когда использовать гибридный поиск?

| Тип запроса | Лучший метод |
|-------------|--------------|
| Нечеткий ("носки", "посуда") | ✅ Гибридный |
| Опечатка ("плеттт") | ✅ Гибридный |
| Точный ("Салатник большой Ботаника") | ✅ Гибридный или BM25 |
| Короткий (1-2 слова) | ✅ Гибридный с предобработкой |

## 📊 Что дает гибридный поиск?

- **70% векторный** - семантическое понимание
- **30% BM25** - точные совпадения слов
- **Лучшая релевантность** для нечетких запросов

## 🔧 Настройка весов

```bash
# Больше приоритет семантике (для нечетких запросов)
--vector-weight 0.8 --bm25-weight 0.2

# Больше приоритет точным совпадениям (для конкретных запросов)
--vector-weight 0.4 --bm25-weight 0.6
```

## 📖 Полная документация

- [README_HYBRID.md](README_HYBRID.md) - Подробное описание гибридного поиска
- [README.md](README.md) - Основная документация
- [README_PREPROCESSING.md](README_PREPROCESSING.md) - Поиск с предобработкой

