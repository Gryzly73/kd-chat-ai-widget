# 🚀 Варианты запуска YandexGPT скриптов

## 📍 Расположение скриптов

Все скрипты находятся в: `scripts/yandexgpt/`

---

## 🏗️ 1. ГЕНЕРАЦИЯ ЭМБЕДДИНГОВ

### generate_embeddings_yandex.py

### Команды запуска (из корня проекта):

```bash
# === ТЕСТОВЫЕ ВАРИАНТЫ ===

# 1. Минимальный тест (5 товаров)
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 5

# 2. Тест с анализом (без генерации)
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 10 --dry-run

# 3. Тест с большим батчем
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 20 --batch-size 10

# === ПРОИЗВОДСТВЕННЫЕ ВАРИАНТЫ ===

# 4. Полная генерация для всех товаров
python -m scripts.yandexgpt.generate_embeddings_yandex

# 5. Генерация с большим батчем (быстрее)
python -m scripts.yandexgpt.generate_embeddings_yandex --batch-size 50

# 6. Генерация для 100 товаров с оптимизацией
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 100 --batch-size 25

# === СПЕЦИАЛЬНЫЕ ВАРИАНТЫ ===

# 7. Без загрузки в Qdrant (только файлы)
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 50 --no-qdrant

# 8. С кастомным URL Qdrant
python -m scripts.yandexgpt.generate_embeddings_yandex --qdrant-url http://192.168.1.100:6333

# 9. Комбинация параметров
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 200 --batch-size 20 --qdrant-url http://localhost:6333
```

### Примеры вывода:

#### Dry run (анализ без генерации):
```
📊 АНАЛИЗ РЕЖИМ - БЕЗ ГЕНЕРАЦИИ ЭМБЕДДИНГОВ
Товары для обработки: 10
Будут созданы чанки: 10 (по 1 на товар)
Примерное время: 30-60 секунд
```

#### Генерация:
```
🔄 Обработка товара 1/10
📦 Текст: Салатник большой Ботаника
🔧 Генерируем YandexGPT эмбединг...
✅ Размер: 256 измерений
📥 Загружено в Qdrant

✅ Генерация завершена!
📊 Товаров обработано: 10
📊 Эмбеддингов создано: 10
⏱️ Время: 45.2 секунды
```

---

## 🔍 2. ПОИСК ТОВАРОВ

### search_products_yandex.py

### Команды запуска (из корня проекта):

```bash
# === ОДИНОЧНЫЙ ПОИСК ===

# 1. Базовый поиск
python -m scripts.yandexgpt.search_products_yandex "салатник"

# 2. Поиск с ограничением результатов
python -m scripts.yandexgpt.search_products_yandex "носок" --limit 5

# 3. Поиск с топ-3 результата
python -m scripts.yandexgpt.search_products_yandex "тарелка" --limit 3

# 4. Поиск сложного запроса
python -m scripts.yandexgpt.search_products_yandex "детская посуда для кухни" --limit 10

# === ПАКЕТНЫЙ ПОИСК ===

# 5. Пакетный поиск (использует scripts/sample_queries.json по умолчанию)
python -m scripts.yandexgpt.search_products_yandex --batch

# 7. Пакетный поиск с кастомным количеством результатов
python -m scripts.yandexgpt.search_products_yandex --batch --limit 5

# 8. Пакетный поиск с выходным файлом
python -m scripts.yandexgpt.search_products_yandex --batch --output-file my_results.json

# 9. Полная комбинация для пакетного поиска
python -m scripts.yandexgpt.search_products_yandex --batch --queries-file scripts/sample_queries.json --limit 3 --output-file results/custom_search.json

# === СТАТИСТИКА ===

# 10. Информация о коллекции
python -m scripts.yandexgpt.search_products_yandex --stats-only

# 11. Статистика + поиск
python -m scripts.yandexgpt.search_products_yandex "салатник" --stats --limit 5

# === СПЕЦИАЛЬНЫЕ ВАРИАНТЫ ===

# 12. Поиск с кастомным URL Qdrant
python -m scripts.yandexgpt.search_products_yandex "посуда" --qdrant-url http://192.168.1.100:6333

# 13. Пакетный поиск с разными параметрами
python -m scripts.yandexgpt.search_products_yandex --batch --queries-file my_queries.txt --limit 7 --output-file test_results.json
```

### Примеры вывода:

#### Одиночный поиск:
```
🔍 Поиск товаров по запросу: 'салатник'
📊 Эмбединг запроса размером 256
✅ Найдено 5 товаров

================================================================================
РЕЗУЛЬТАТЫ ПОИСКА YANDEXGPT
================================================================================

[PRODUCT] Товар #1
   ID товара: 1124
   Название: Салатник большой Ботаника
   Поле: name
   Схожесть: 0.8520
   Текст: Салатник большой Ботаника...
   Тип эмбединга: yandex_gpt
```

#### Пакетный поиск:
```
📦 Пакетный режим YandexGPT: загружаем запросы из sample_queries.json
✅ Загружено 22 запросов

🚀 Начинаем пакетный поиск через YandexGPT для 22 запросов...

[1/22] Поиск: 'салатник'
✅ Найдено 5 результатов

[2/22] Поиск: 'носок'
✅ Найдено 5 результатов

...

🎯 Пакетный поиск через YandexGPT завершен!
Всего запросов: 22
Успешных: 22
С ошибками: 0

✅ Результаты сохранены в файл: results/yandex_batch_results_20250124_123456.json
```

#### Статистика:
```
================================================================================
ИНФОРМАЦИЯ О КОЛЛЕКЦИИ YANDEXGPT
================================================================================
Название: product_embeddings_yandex
Количество точек (чанков): 1500
Размер вектора: 256
Метрика расстояния: Cosine
Статус: green
================================================================================
```

---

## 📊 Параметры командной строки

### generate_embeddings_yandex.py

| Параметр | Описание | Пример |
|----------|----------|--------|
| `--limit N` | Ограничить количество товаров | `--limit 10` |
| `--batch-size N` | Размер батча для обработки | `--batch-size 20` |
| `--dry-run` | Анализ без генерации | `--dry-run` |
| `--qdrant-url URL` | URL Qdrant сервера | `--qdrant-url http://192.168.1.100:6333` |
| `--no-qdrant` | Без загрузки в Qdrant | `--no-qdrant` |

### search_products_yandex.py

| Параметр | Описание | Пример |
|----------|----------|--------|
| `query` | Текст для поиска | `"салатник"` |
| `--limit N` | Количество результатов | `--limit 5` |
| `--qdrant-url URL` | URL Qdrant | `--qdrant-url http://192.168.1.100:6333` |
| `--stats` | Показать статистику | `--stats` |
| `--stats-only` | Только статистика | `--stats-only` |
| `--batch` | Пакетный режим | `--batch` |
| `--queries-file FILE` | Файл с запросами | `--queries-file my_queries.json` |
| `--output-file FILE` | Выходной файл | `--output-file results.json` |

---

## 🔍 3. ПОИСК С ПРЕДОБРАБОТКОЙ ЗАПРОСА

### search_products_yandex_with_preprocessing.py

Скрипт с трансформацией запроса через YandexGPT LLM для лучшего поиска.

### Команды запуска (из корня проекта):

```bash
# === ИНТЕРАКТИВНЫЙ РЕЖИМ ===

# 1. Простой поиск (короткий запрос)
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "носок"

# 2. Поиск с ограничением результатов
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "посуда" --limit 5

# 3. Запрос с опечаткой (будет исправлен)
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "плеттт"

# 4. Расплывчатый запрос (будет уточнен)
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "посуда для ужина"

# === ПАКЕТНЫЙ РЕЖИМ ===

# 5. Пакетная обработка из стандартного файла
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing --batch

# 6. Пакетная обработка с кастомным файлом
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing --batch --queries-file scripts/sample_queries.json

# 7. С сохранением результатов
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing --batch --output-file preprocessing_results.json

# 8. Полная команда
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "сковорода" --limit 10 --qdrant-url http://localhost:6333
```

### Примеры вывода:

```bash
# Запрос: "носок"
[TRANSFORM] Используем YandexGPT для трансформации запроса
[TRANSFORM] Структурированный запрос: 'Наименование товара - носки, описание товара - теплые домашние носки для комфорта и уюта'
[EMBEDDING] Генерируем YandexGPT эмбединг...
[SUCCESS] Найдено 10 товаров

📊 Найдено товаров: 10
[ТОВАР] #1
   ID: 1124
   Название: Теплые носки домашние
   Схожесть: 0.8520
```

### Параметры:

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `query` | Текст для поиска | - |
| `--limit N` | Количество результатов | `10` |
| `--qdrant-url URL` | URL Qdrant | `http://localhost:6333` |
| `--batch` | Пакетный режим | `false` |
| `--queries-file FILE` | Файл с запросами | `sample_queries.json` |
| `--output-file FILE` | Файл для сохранения | Автогенерируется |

### Когда использовать:

| Ситуация | Скрипт |
|----------|--------|
| Короткие запросы ("носок") | ✅ `search_products_yandex_with_preprocessing.py` |
| Опечатки ("плеттт") | ✅ `search_products_yandex_with_preprocessing.py` |
| Расплывчатые запросы | ✅ `search_products_yandex_with_preprocessing.py` |
| Длинные конкретные запросы | ✅ `search_products_yandex.py` |
| Точные названия товаров | ✅ `search_products_yandex.py` |

---

## 🎯 Полный цикл работы

### Шаг 1: Генерация эмбеддингов

```bash
# Генерируем для теста (10 товаров)
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 10

# Результат:
# - Коллекция product_embeddings_yandex создана в Qdrant
# - 10 эмбеддингов загружено
```

### Шаг 2: Проверка коллекции

```bash
# Посмотрим статистику
python -m scripts.yandexgpt.search_products_yandex --stats-only

# Результат:
# - Количество точек: 10
# - Размер вектора: 256
```

### Шаг 3: Поиск товаров

```bash
# Ищем салатники
python -m scripts.yandexgpt.search_products_yandex "салатник" --limit 3

# Результат:
# - Найдено до 3 товаров по запросу
```

### Шаг 4: Пакетный поиск

```bash
# Запускаем пакетный поиск
python -m scripts.yandexgpt.search_products_yandex --batch

# Результат:
# - Обработано 22 запроса
# - Результаты в results/yandex_batch_results_TIMESTAMP.json
```

---

## 🚨 Устранение неполадок

### Ошибка: "Не удалось подключиться к Qdrant"

```bash
# Запустите Qdrant
docker run -p 6333:6333 qdrant/qdrant

# Или используйте без Qdrant
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 10 --no-qdrant
```

### Ошибка: "YANDEX_GPT_API_KEY не настроен"

```bash
# Добавьте в .env (корневая директория проекта)
YANDEX_GPT_API_KEY=your_key_here
YANDEX_GPT_FOLDER_ID=your_folder_id_here

# Или используйте fallback
# Universal Embedding Service используется автоматически
```

### Ошибка: "ModuleNotFoundError"

```bash
# Убедитесь, что запускаете из корня проекта
cd C:\Users\Asus\Documents\Job\kd-chat-ai-widget
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 10
```

---

## 📂 Структура проекта

```
kd-chat-ai-widget/
├── .env                     ← Настройки API ключей
├── scripts/
│   ├── yandexgpt/
│   │   ├── generate_embeddings_yandex.py     ← Генерация
│   │   ├── search_products_yandex.py         ← Поиск
│   │   ├── README.md                          ← Документация
│   │   ├── QUICK_START.md                     ← Быстрый старт
│   │   └── RUN_EXAMPLES.md                    ← Этот файл
│   ├── sample_queries.json                    ← Файл с запросами
│   └── universal_embedding_service.py          ← Универсальный сервис
└── results/                                    ← Результаты поиска
```

---

## ✅ Готово к использованию!

Теперь вы знаете все варианты запуска YandexGPT скриптов:

- ✅ Генерация эмбеддингов (9 вариантов)
- ✅ Поиск товаров (13 вариантов)
- ✅ Полный цикл работы
- ✅ Устранение неполадок

**Все команды запускаются из корневой директории проекта!**

