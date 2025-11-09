# Поиск с предобработкой запроса (YandexGPT LLM + Embeddings)

## 📋 Описание

Скрипт `search_products_yandex_with_preprocessing.py` объединяет в себе два этапа:

1. **Трансформация запроса** через YandexGPT LLM
   - Анализирует запрос пользователя
   - Извлекает название товара и описание
   - Исправляет опечатки и расширяет короткие запросы
   - Использует fallback-маппинги при недоступности API

2. **Векторный поиск** через YandexGPT Embeddings
   - Генерирует эмбеддинг для структурированного запроса
   - Ищет похожие товары в коллекции `product_embeddings_yandex`
   - Использует YandexGPT Embeddings (256 измерений) или fallback на Universal Embedding Service

## 🔄 Отличия от базового поиска

| Аспект | Базовый поиск | Поиск с предобработкой |
|--------|---------------|------------------------|
| **Трансформация запроса** | ❌ Нет | ✅ Через YandexGPT LLM |
| **Исправление опечаток** | ❌ Нет | ✅ Автоматическое |
| **Расширение коротких запросов** | ❌ Нет | ✅ Автоматическое |
| **Структурированный запрос** | Оригинальный текст | "Наименование - X, описание - Y" |
| **Эмбеддинг** | Прямо с запроса | Со структурированного запроса |
| **Качество для коротких запросов** | ⚠️ Низкое | ✅ Высокое |
| **Качество для опечаток** | ❌ Плохое | ✅ Хорошее |

## 🚀 Быстрый старт

### 1. Интерактивный поиск

```bash
# Запуск из корня проекта
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "носок"

# С ограничением результатов
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "посуда для ужина" --limit 5
```

### 2. Пакетный режим

```bash
# Использование файла scripts/sample_queries.json
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing --batch

# С указанием файла с запросами
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing --batch --queries-file scripts/sample_queries.json

# Сохранение в файл
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing --batch --output-file my_results.json
```

## 📊 Примеры работы

### Пример 1: Короткий запрос

**Запрос:** "носок"

**Трансформация:**
- `product_name`: "носки"
- `description`: "теплые домашние носки для комфорта и уюта"
- `structured_query`: "Наименование товара - носки, описание товара - теплые домашние носки для комфорта и уюта"

**Результат:** Находит товары категории "носки" даже с опечаткой в запросе.

### Пример 2: Расплывчатый запрос

**Запрос:** "посуда для ужина"

**Трансформация:**
- `product_name`: "столовая посуда"
- `description`: "сервиз для семейных трапез и торжественных ужинов"

**Результат:** Уточняет категорию товара.

### Пример 3: Опечатка

**Запрос:** "плеттт"

**Трансформация:**
- `product_name`: "плетеные изделия"
- `description`: "декоративные корзины и изделия из натуральных материалов"

**Результат:** Исправляет опечатку автоматически.

## ⚙️ Архитектура

```mermaid
graph TD
    A[Запрос пользователя] --> B{YandexGPT LLM доступен?}
    B -->|Да| C[Трансформация через YandexGPT LLM]
    B -->|Нет| D[Fallback маппинги]
    C --> E[Структурированный запрос]
    D --> E
    E --> F[Генерация эмбеддинга YandexGPT]
    F --> G{Успешно?}
    G -->|Да| H[Поиск в Qdrant]
    G -->|Нет| I[Fallback на Universal Embedding Service]
    I --> H
    H --> J[Результаты поиска]
```

## 🔧 Параметры запуска

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `query` | Текст для поиска (интерактивный режим) | - |
| `--limit` | Количество результатов | `10` |
| `--qdrant-url` | URL Qdrant сервера | `http://localhost:6333` |
| `--batch` | Пакетный режим обработки | `false` |
| `--queries-file` | Файл с запросами | `sample_queries.json` |
| `--output-file` | Файл для сохранения результатов | Автогенерируется |

## 🎯 Кейсы использования

### Когда использовать поиск с предобработкой

✅ **Хорошо подходит для:**
- Короткие запросы (1-2 слова)
- Запросы с опечатками
- Расплывчатые формулировки
- Неконкретные категории товаров
- Поиск с неоднозначными терминами

### Когда использовать базовый поиск

✅ **Хорошо подходит для:**
- Длинные конкретные запросы
- Точные названия товаров
- Технические характеристики
- Известные бренды и модели

## 📈 Производительность

### Время обработки

- **Трансформация запроса:** 0.5-2.0 секунды (YandexGPT LLM)
- **Генерация эмбеддинга:** 0.2-0.5 секунды (YandexGPT Embeddings)
- **Поиск в Qdrant:** 0.01-0.1 секунды
- **Общее время:** 0.8-2.6 секунды на запрос

### Стоимость

- **YandexGPT LLM:** ~0.01-0.02 руб за запрос
- **YandexGPT Embeddings:** ~0.001-0.002 руб за запрос
- **Общая стоимость:** ~0.01-0.02 руб на запрос

## 🔄 Fallback механизмы

### 1. Трансформация запроса

```
YandexGPT LLM (основной метод)
    ↓
Fallback маппинги (автоматический словарь)
    ↓
Общий fallback (оригинальный запрос)
```

### 2. Генерация эмбеддинга

```
YandexGPT Embeddings (основной метод)
    ↓
Universal Embedding Service (Sentence Transformers)
```

## 🧪 Тестирование

```bash
# Тест 1: Короткий запрос
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "носок"

# Тест 2: С опечаткой
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "плеттт"

# Тест 3: Пакетная обработка
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing --batch

# Тест 4: С указанием файла
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing --batch --queries-file scripts/test_queries.txt
```

## 📝 Примечания

1. **Зависимость от API:** Скрипт использует YandexGPT LLM для трансформации запроса. При недоступности API используется fallback.

2. **Коллекция:** Использует коллекцию `product_embeddings_yandex`, которая должна быть создана через `generate_embeddings_yandex.py`.

3. **Размерность векторов:** YandexGPT Embeddings генерирует векторы размером 256 измерений.

4. **Fallback:** При ошибках генерации эмбеддинга используется Universal Embedding Service, который автоматически выбирает доступный метод.

## 🆚 Сравнение скриптов

| Скрипт | Трансформация | Эмбеддинги | Коллекция |
|--------|---------------|------------|-----------|
| `search_products_yandex.py` | ❌ Нет | YandexGPT Embeddings | `product_embeddings_yandex` |
| `search_products_yandex_with_preprocessing.py` | ✅ YandexGPT LLM | YandexGPT Embeddings | `product_embeddings_yandex` |

