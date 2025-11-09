# 📖 Руководство: search_products_full_characteristics.py

## 🎯 Назначение

Скрипт для **векторного поиска товаров** с учетом:
- ✅ Категории товара
- ✅ Наименования товара
- ✅ **Материала** (материал изготовления)
- ✅ **Цвета**
- ✅ **Размера**

Использует коллекцию Qdrant: `product_embeddings_full_characteristics`

---

## 🔄 Процесс работы

### Основной алгоритм поиска:

```
Запрос пользователя
    ↓
[1] Извлечение информации через YandexGPT
    - Название товара
    - Категория
    - Материал
    - Цвет
    - Размер
    ↓
[2] Векторная валидация категории
    - Сравнение эмбеддингов с категориями из БД
    - Корректировка категории при необходимости
    ↓
[3] Структурирование запроса
    - Формирование текста в формате коллекции
    ↓
[4] Генерация эмбеддинга запроса
    - Использует UniversalEmbeddingService
    - Метод: YANDEX_GPT
    ↓
[5] Векторный поиск в Qdrant
    - Поиск по косинусному сходству
    - Дедупликация по product_id
    ↓
[6] Форматирование результатов
    - Возврат товаров с характеристиками
```

---

## 📝 Детальное описание этапов

### Этап 1: Извлечение информации из запроса

**Метод:** `extract_product_info(query)`

**Что делает:**
- Использует YandexGPT для извлечения структурированных данных
- Промпт настроен на извлечение только явно указанных характеристик
- Нормализует категорию через БД

**Примеры извлечения:**
```
"найди пижаму" 
→ name="пижама", category="текстиль", material="", color="", size=""

"красная пижама из хлопка размера L"
→ name="пижама", category="текстиль", material="хлопок", color="красный", size="L"

"красный"
→ name="", category="", material="", color="красный", size=""
```

### Этап 2: Векторная валидация категории

**Метод:** `_validate_category_with_vectors()`

**Что делает:**
- Сравнивает эмбеддинг запроса/названия с эмбеддингами категорий из БД
- Использует косинусное сходство
- Пороги: `min_conf = 0.30`, `margin = 0.07`
- Корректирует категорию, если векторное предсказание более точное

**Цель:** Улучшить точность категории, определенной LLM

### Этап 3: Структурирование запроса

**Метод:** `structure_query(name, category, material, color, size)`

**Что делает:**
- Формирует текст в том же формате, что используется в коллекции Qdrant

**Формат структурированного запроса:**
```
Категория: {category}

Наименование товара: {name}

Основные характеристики:

- Материал: {material}

- Цвет: {color}

- Размер: {size}
```

**Важно:** Характеристики добавляются только если они извлечены из запроса

### Этап 4-5: Векторный поиск

**Метод:** `vector_search(structured_query, limit)`

**Что делает:**
1. Генерирует эмбеддинг структурированного запроса
2. Выполняет поиск в Qdrant через API `/points/search`
3. Дедупликация по `product_id` (берет больше результатов, затем фильтрует)
4. Возвращает топ-N результатов по score (косинусное сходство)

**Результат:** Список товаров с характеристиками и score

### Этап 6: Форматирование результатов

**Что возвращается:**
```python
{
    'original_query': "красная пижама",
    'extracted_name': "пижама",
    'extracted_category': "текстиль",
    'extracted_material': "",
    'extracted_color': "красный",
    'extracted_size': "",
    'structured_query': "Категория: текстиль\n\nНаименование товара: пижама\n\nОсновные характеристики:\n- Цвет: красный",
    'results': [
        {
            'score': 0.89,
            'payload': {
                'product_id': 123,
                'product_name': 'Пижама красная детская',
                'category_name': 'текстиль',
                'material': 'хлопок',
                'color': 'красный',
                'size': 'M'
            }
        },
        ...
    ],
    'results_count': 4,
    'search_time': 1.234,
    'collection_name': 'product_embeddings_full_characteristics'
}
```

---

## 🚀 Варианты запуска

### 1. Одиночный поиск

**Базовый запуск:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics "красная пижама"
```

**С указанием количества результатов:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics "красная пижама" --limit 10
```

**С сохранением результатов в файл:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics "красная пижама" --output-file results/my_search.json
```

**С указанием URL Qdrant:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics "красная пижама" --qdrant-url http://localhost:6333
```

**Полный пример:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics "хлопковая пижама размера M" --limit 5 --output-file results/pyjama_search.json
```

### 2. Пакетный поиск

**Базовый запуск (использует sample_queries.json):**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics --batch
```

**С указанием файла запросов:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics --batch --queries-file queries.json
```

**С указанием выходного файла:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics --batch --queries-file queries.json --output-file results/batch_results.json
```

**С ограничением количества результатов:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics --batch --limit 10
```

**Полный пример:**
```bash
python -m scripts.yandexgpt.search_products_full_characteristics --batch --queries-file scripts/yandexgpt/sample_queries.json --limit 5 --output-file results/batch_search_results.json
```

---

## 📋 Параметры командной строки

| Параметр | Описание | Обязательный | По умолчанию |
|----------|----------|--------------|--------------|
| `query` | Текст запроса для поиска | Да (если не `--batch`) | - |
| `--limit N` | Количество результатов | Нет | 4 |
| `--qdrant-url URL` | URL сервера Qdrant | Нет | `http://localhost:6333` |
| `--batch` | Пакетный режим | Нет | `False` |
| `--queries-file FILE` | Файл с запросами (для batch) | Нет | `sample_queries.json` |
| `--output-file FILE` | Файл для сохранения результатов | Нет | - |

---

## 📁 Формат файлов

### Входной файл для batch (JSON)

**Формат 1: Список строк**
```json
[
  "красная пижама",
  "хлопковая пижама размера M",
  "чашки"
]
```

**Формат 2: Объект с полем queries**
```json
{
  "queries": [
    "красная пижама",
    "хлопковая пижама размера M",
    "чашки"
  ]
}
```

**Пример файла:** `scripts/yandexgpt/sample_queries.json`

### Выходной файл (JSON)

**Формат для одиночного поиска:**
```json
{
  "query": "красная пижама",
  "extracted_name": "пижама",
  "extracted_category": "текстиль",
  "extracted_material": "",
  "extracted_color": "красный",
  "extracted_size": "",
  "structured_query": "...",
  "results_count": 4,
  "results": [
    {
      "score": 0.89,
      "payload": {
        "product_id": 123,
        "product_name": "...",
        "category_name": "...",
        "material": "...",
        "color": "...",
        "size": "..."
      }
    }
  ]
}
```

**Формат для пакетного поиска:**
```json
[
  {
    "original_query": "запрос 1",
    "results": [...]
  },
  {
    "original_query": "запрос 2",
    "results": [...]
  }
]
```

---

## 💡 Примеры запросов

### Простые запросы:
```bash
# Поиск по названию
python -m scripts.yandexgpt.search_products_full_characteristics "пижама"

# Поиск по цвету
python -m scripts.yandexgpt.search_products_full_characteristics "красный"

# Поиск по категории
python -m scripts.yandexgpt.search_products_full_characteristics "текстиль"
```

### Запросы с характеристиками:
```bash
# Материал
python -m scripts.yandexgpt.search_products_full_characteristics "хлопок"

# Цвет
python -m scripts.yandexgpt.search_products_full_characteristics "красная пижама"

# Размер
python -m scripts.yandexgpt.search_products_full_characteristics "пижама размера M"

# Комбинация
python -m scripts.yandexgpt.search_products_full_characteristics "красная пижама из хлопка размера L"
```

### Естественный язык:
```bash
python -m scripts.yandexgpt.search_products_full_characteristics "найди мне пижаму"
python -m scripts.yandexgpt.search_products_full_characteristics "покажи красные костюмы"
python -m scripts.yandexgpt.search_products_full_characteristics "где постельное белье"
```

---

## ⚙️ Требования

### Зависимости:
- ✅ Qdrant запущен и доступен
- ✅ Коллекция `product_embeddings_full_characteristics` создана и заполнена
- ✅ MySQL доступна (для загрузки категорий)
- ✅ YandexGPT API ключи настроены в `.env`

### Файлы коллекции:
Коллекция должна быть создана через скрипт:
```bash
python -m scripts.yandexgpt.generate_embeddings_full_characteristics
```

---

## 🎯 Особенности поиска

### 1. Семантический поиск
- Поиск работает на уровне смысла, а не точного совпадения
- Запрос "красный" найдет товары с цветами: "красный", "бордовый", "алый"

### 2. Гибкость запросов
- Можно указывать только часть характеристик
- Например, только цвет или только размер
- Скрипт извлечет то, что указано явно

### 3. Валидация категории
- Категория проверяется через векторное сравнение
- Корректируется, если векторное предсказание более точное

### 4. Дедупликация
- Автоматически убираются дубликаты по `product_id`
- Возвращаются только уникальные товары

---

## 📊 Вывод результатов

### Консольный вывод:
```
================================================================================
РЕЗУЛЬТАТЫ ПОИСКА (С КАТЕГОРИЯМИ И ХАРАКТЕРИСТИКАМИ)
================================================================================
Оригинальный запрос: красная пижама
Извлеченное название: пижама
Извлеченная категория: текстиль
Извлеченный материал: 
Извлеченный цвет: красный
Извлеченный размер: 
Структурированный запрос: Категория: текстиль
...
Найдено товаров: 4
Время поиска: 1.234 сек
================================================================================

[#1] Score: 0.8900
   ID: 123
   Название: Пижама красная детская
   Категория: текстиль
   Цвет: красный

[#2] Score: 0.8500
   ...
```

### Логирование:
- Все этапы обработки логируются
- Можно отследить извлечение, валидацию, поиск
- Полезно для отладки

---

## 🔧 Устранение проблем

### Ошибка: "Не удалось подключиться к Qdrant"
**Решение:** Проверьте, что Qdrant запущен и доступен по указанному URL

### Ошибка: "Коллекция не найдена"
**Решение:** Убедитесь, что коллекция `product_embeddings_full_characteristics` создана и заполнена

### Нет результатов
**Возможные причины:**
- Коллекция пустая (нужно запустить генерацию эмбеддингов)
- Запрос слишком специфичный (попробуйте упростить)
- Несоответствие формата запроса формату коллекции

### Медленный поиск
**Оптимизация:**
- Уменьшите `--limit` для меньшего количества результатов
- Проверьте производительность Qdrant
- Проверьте сетевую задержку

---

## 📚 Связанные скрипты

1. **extract_product_characteristics.py** - Извлечение характеристик из БД
2. **generate_embeddings_full_characteristics.py** - Генерация эмбеддингов
3. **search_products_name_category.py** - Поиск без характеристик (старая версия)

---

## 🎓 Полный рабочий цикл

```bash
# 1. Извлечь характеристики из БД
python -m scripts.yandexgpt.extract_product_characteristics --limit 1000

# 2. Сгенерировать эмбеддинги
python -m scripts.yandexgpt.generate_embeddings_full_characteristics --limit 1000

# 3. Выполнить поиск
python -m scripts.yandexgpt.search_products_full_characteristics "красная пижама"
```

---

## 📝 Заключение

Скрипт `search_products_full_characteristics.py` предоставляет **расширенный поиск товаров** с учетом характеристик (материал, цвет, размер). 

**Преимущества:**
- ✅ Семантический поиск (понимает смысл, а не только слова)
- ✅ Гибкость запросов (можно указать любую комбинацию характеристик)
- ✅ Валидация и корректировка категорий
- ✅ Поддержка пакетного режима

**Используйте для:**
- Поиска товаров по характеристикам
- Тестирования качества эмбеддингов
- Анализа работы системы поиска

