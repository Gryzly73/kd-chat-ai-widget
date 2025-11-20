# 🔧 Генерация эмбеддингов для векторного поиска

## 📋 Обзор

Этот документ описывает скрипты генерации эмбеддингов для векторного поиска в правом виджете. Эмбеддинги используются для семантического поиска товаров в Qdrant.

**Связанные документы:**
- [RIGHT_WIDGET_ALGORITHM.md](./RIGHT_WIDGET_ALGORITHM.md) - общий алгоритм работы правого виджета (актуальная реализация)
- [EMBEDDINGS_SCRIPTS_REFERENCE.md](./EMBEDDINGS_SCRIPTS_REFERENCE.md) - краткий справочник всех скриптов генерации эмбеддингов
- [script_launch_order.md](./script_launch_order.md) - порядок запуска скриптов для первоначальной настройки

> **Практические инструкции:** См. [GENERATE_COLLECTIONS_GUIDE.md](../scripts/yandexgpt/info/GENERATE_COLLECTIONS_GUIDE.md) для пошаговых команд запуска скриптов генерации коллекций.

---

## 📊 Обзор скриптов генерации

Система использует **три основные коллекции** в Qdrant, каждая из которых генерируется отдельным скриптом:

| Скрипт | Коллекция | Поля | Размерность | Назначение |
|--------|-----------|------|-------------|------------|
| `generate_embeddings_name_category.py` | `product_embeddings_name_category` | `name`, `category` | 256D | Базовая коллекция для простых запросов |
| `generate_embeddings_extended.py` | `product_embeddings_extended` | `name`, `category`, `material`, `color`, `size`, `purpose`, `style`, `room` | 256D | Промежуточная коллекция для запросов с основными характеристиками |
| `generate_embeddings_comprehensive.py` | `product_embeddings_comprehensive` | Все 13 полей | 256D | Комплексная коллекция для полных запросов |

**Дополнительные скрипты:**
- `generate_embeddings_context.py` - контекстная коллекция (`purpose`, `style`, `room`)
- `generate_embeddings_full_characteristics.py` - полная коллекция (устаревшая, используйте `comprehensive`)

---

## 🎯 Архитектура генерации

### Общий процесс

1. **Извлечение характеристик** → `extract_product_characteristics.py`
   - Загрузка товаров из MySQL
   - Извлечение характеристик через YandexGPT API
   - Сохранение в JSON файл

2. **Структурирование текста** → функции из `product_text_structure.py`
   - Формирование структурированного текста из характеристик
   - Разные форматы для разных коллекций

3. **Генерация эмбеддингов** → YandexGPT Embeddings API
   - Вызов API для каждого товара
   - Получение вектора размерностью 256D

4. **Загрузка в Qdrant** → создание/обновление коллекций
   - Создание коллекции (если не существует)
   - Вставка точек с эмбеддингами и метаданными

### Метод генерации

- **API:** YandexGPT Embeddings API
- **Модель:** `text-search-doc/latest`
- **Размерность:** **256D**
- **Метрика расстояния:** **Cosine similarity**

---

## 📝 Подготовка данных

### Шаг 1: Извлечение характеристик товаров

Перед генерацией эмбеддингов необходимо извлечь характеристики товаров из MySQL:

```bash
python -m scripts.yandexgpt.extraction.extract_product_characteristics
```

**Что делает скрипт:**
- Подключается к MySQL и загружает товары из таблицы `catalog`
- Для каждого товара извлекает характеристики через YandexGPT API:
  - `name`, `category`, `material`, `color`, `size`
  - `purpose`, `style`, `room`, `occasion`
  - `design_details`, `features`, `collection`, `quantity`
- Сохраняет результаты в `results/extracted_characteristics_YYYYMMDD_HHMMSS.json`
- Создает кэш-файл `results/extracted_characteristics_cache.json`

**Параметры:**
- `--limit N` - ограничить количество товаров (для тестирования)
- `--output-file FILE` - указать имя выходного файла

**Требования:**
- Доступ к MySQL (настройки в `.env`)
- `YANDEX_GPT_API_KEY` и `YANDEX_GPT_FOLDER_ID` в `.env`

**Пример:**
```bash
# Полное извлечение
python -m scripts.yandexgpt.extraction.extract_product_characteristics

# Тестирование на 100 товарах
python -m scripts.yandexgpt.extraction.extract_product_characteristics --limit 100
```

---

## 🚀 Генерация эмбеддингов

### 1. Базовая коллекция (name + category)

**Скрипт:** `scripts/yandexgpt/embeddings/generate_embeddings_name_category.py`

**Источник данных:** JSON файл с извлеченными характеристиками (`extracted_characteristics_*.json`)

**Структурирование:**
```
Категория: {category}
Наименование товара: {name}
```

**Запуск:**
```bash
# Полная генерация
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category

# С ограничением количества товаров
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --limit 1000

# Тестовый прогон без генерации
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --dry-run

# Указать входной файл явно
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --input-file results/extracted_characteristics_20250101_120000.json

# Настроить размер батча
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --batch-size 50
```

**Параметры:**
- `--input-file FILE` - файл с извлеченными характеристиками (по умолчанию используется последний `extracted_characteristics_*.json` или кэш)
- `--limit N` - ограничить количество товаров
- `--batch-size N` - размер батча при вставке в Qdrant (по умолчанию 10)
- `--dry-run` - тестовый прогон без генерации эмбеддингов
- `--qdrant-url URL` - URL Qdrant (по умолчанию `http://localhost:6333`)

**Результат:**
- Коллекция `product_embeddings_name_category` в Qdrant
- Лог-файл: `embeddings_name_category_generation.log`

---

### 2. Промежуточная коллекция (extended)

**Скрипт:** `scripts/yandexgpt/embeddings/generate_embeddings_extended.py`

**Структурирование:**
```
Категория: {category}
Наименование товара: {name}
Основные характеристики:
- Материал: {material}
- Цвет: {color}
- Размер: {size}
Контекстные характеристики:
- Назначение: {purpose}
- Стиль: {style}
- Помещение: {room}
```

**Запуск:**
```bash
# Полная генерация
python -m scripts.yandexgpt.embeddings.generate_embeddings_extended

# С параметрами
python -m scripts.yandexgpt.embeddings.generate_embeddings_extended --limit 1000 --batch-size 50

# Тестовый прогон
python -m scripts.yandexgpt.embeddings.generate_embeddings_extended --dry-run
```

**Параметры:** аналогичны базовой коллекции

**Результат:**
- Коллекция `product_embeddings_extended` в Qdrant
- Лог-файл: `embeddings_extended_generation.log`

---

### 3. Комплексная коллекция (comprehensive)

**Скрипт:** `scripts/yandexgpt/embeddings/generate_embeddings_comprehensive.py`

**Структурирование:** включает все 13 полей:
```
Категория: {category}
Наименование товара: {name}
Основные характеристики:
- Материал: {material}
- Цвет: {color}
- Размер: {size}
Контекстные характеристики:
- Назначение: {purpose}
- Стиль: {style}
- Помещение: {room}
Повод/событие: {occasion}
Детали дизайна: {design_details}
Особые свойства: {features}
Коллекция: {collection}
Комплектность: {quantity}
```

**Запуск:**
```bash
# Полная генерация
python -m scripts.yandexgpt.embeddings.generate_embeddings_comprehensive

# С параметрами
python -m scripts.yandexgpt.embeddings.generate_embeddings_comprehensive --limit 1000 --batch-size 50

# Тестовый прогон
python -m scripts.yandexgpt.embeddings.generate_embeddings_comprehensive --dry-run
```

**Параметры:** аналогичны базовой коллекции

**Результат:**
- Коллекция `product_embeddings_comprehensive` в Qdrant
- Лог-файл: `embeddings_comprehensive_generation.log`

---

## 🔄 Автоматическая генерация всех коллекций

**Скрипт:** `scripts/yandexgpt/generate_all_embeddings.bat` (Windows)

**Что делает:**
1. Проверяет доступность Qdrant и MySQL
2. Проверяет наличие файла с извлеченными характеристиками
3. Последовательно генерирует все три коллекции:
   - `product_embeddings_name_category`
   - `product_embeddings_extended`
   - `product_embeddings_comprehensive`

**Запуск:**
```bash
# Windows
scripts\yandexgpt\generate_all_embeddings.bat

# Или вручную последовательно:
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category
python -m scripts.yandexgpt.embeddings.generate_embeddings_extended
python -m scripts.yandexgpt.embeddings.generate_embeddings_comprehensive
```

---

## 📋 Политика использования и периодичность обновления

### Когда обновлять эмбеддинги

#### 1. Первоначальная генерация
- При первом развертывании системы
- После очистки Qdrant коллекций
- После изменения структуры данных товаров

#### 2. Регулярное обновление
- **Рекомендуемая периодичность:** раз в **неделю** или при добавлении **>100 новых товаров**
- При массовом обновлении характеристик товаров в MySQL
- При изменении логики структурирования текста (`product_text_structure.py`)

#### 3. Экстренное обновление
- При обнаружении проблем с качеством поиска
- После исправления ошибок в извлечении характеристик
- При изменении метода генерации эмбеддингов (YandexGPT → другой)

### Порядок обновления

**Важно:** Всегда обновляйте коллекции в следующем порядке:

1. **Извлечение характеристик:**
   ```bash
   python -m scripts.yandexgpt.extraction.extract_product_characteristics
   ```
   - Время выполнения: ~10-30 минут (зависит от количества товаров)
   - Результат: файл `extracted_characteristics_*.json` в `results/`

2. **Генерация базовой коллекции:**
   ```bash
   python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category
   ```
   - Время выполнения: ~5-15 минут
   - Используется для простых запросов

3. **Генерация промежуточной коллекции:**
   ```bash
   python -m scripts.yandexgpt.embeddings.generate_embeddings_extended
   ```
   - Время выполнения: ~5-15 минут
   - Используется для запросов с основными характеристиками

4. **Генерация комплексной коллекции:**
   ```bash
   python -m scripts.yandexgpt.embeddings.generate_embeddings_comprehensive
   ```
   - Время выполнения: ~5-15 минут
   - Используется для полных запросов со всеми характеристиками

**Общее время:** ~25-75 минут для всех коллекций

### Рекомендации

#### Оптимизация времени
- Используйте `--limit` для тестирования на небольшом наборе товаров
- Увеличьте `--batch-size` до 50-100 для ускорения (если позволяет память)
- Запускайте генерацию в нерабочее время (ночью)

#### Мониторинг
- Проверяйте лог-файлы после генерации на наличие ошибок
- Используйте `--dry-run` для проверки перед реальной генерацией
- Проверяйте количество точек в коллекциях через Qdrant API

#### Безопасность
- Делайте резервные копии коллекций перед обновлением (если возможно)
- Тестируйте на небольшом наборе товаров перед полной генерацией
- Сохраняйте старые файлы `extracted_characteristics_*.json` для отката

### Проверка после генерации

```bash
# Проверить список коллекций
curl http://localhost:6333/collections

# Проверить количество точек в коллекции
curl http://localhost:6333/collections/product_embeddings_name_category

# Просмотреть точки (первые 10)
curl -X POST http://localhost:6333/collections/product_embeddings_name_category/points/scroll \
  -H "Content-Type: application/json" \
  -d '{"limit": 10}'
```

**Или через Python:**
```python
import requests

# Список коллекций
response = requests.get("http://localhost:6333/collections")
print(response.json())

# Информация о коллекции
response = requests.get("http://localhost:6333/collections/product_embeddings_name_category")
print(response.json())
```

---

## 🔍 Устранение неполадок

### Проблема: Файл extracted_characteristics не найден

**Решение:**
```bash
# Сначала извлеките характеристики
python -m scripts.yandexgpt.extraction.extract_product_characteristics
```

### Проблема: Ошибка подключения к Qdrant

**Решение:**
- Проверьте, что Qdrant запущен: `curl http://localhost:6333/health`
- Проверьте URL в параметре `--qdrant-url`
- Убедитесь, что порт 6333 не занят другим процессом

### Проблема: Ошибка YandexGPT API (401, 403, timeout)

**Решение:**
- Проверьте `YANDEX_GPT_API_KEY` и `YANDEX_GPT_FOLDER_ID` в `.env`
- Убедитесь, что API ключ действителен и не истек
- Проверьте лимиты API (количество запросов в секунду)
- Увеличьте timeout в коде скрипта при необходимости

### Проблема: Коллекция не создается

**Решение:**
- Проверьте логи скрипта на наличие ошибок
- Убедитесь, что размерность вектора соответствует ожидаемой (256D)
- Попробуйте удалить коллекцию вручную и создать заново:
  ```bash
  curl -X DELETE http://localhost:6333/collections/product_embeddings_name_category
  ```

### Проблема: Медленная генерация

**Решение:**
- Увеличьте `--batch-size` до 50-100
- Проверьте скорость сети к YandexGPT API
- Используйте `--limit` для тестирования на небольшом наборе
- Запускайте генерацию в нерабочее время

---

## 📚 Дополнительные ресурсы

- **Структурирование текста:** `scripts/core/product_text_structure.py`
- **Универсальный сервис эмбеддингов:** `scripts/core/universal_embedding_service.py`
- **Гибридный поиск:** `scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`
- **Документация Qdrant:** https://qdrant.tech/documentation/

---

## 📝 Чеклист для генерации эмбеддингов

- [ ] Проверено подключение к MySQL
- [ ] Проверено подключение к Qdrant
- [ ] Проверены переменные окружения (`.env`)
- [ ] Выполнено извлечение характеристик (`extract_product_characteristics.py`)
- [ ] Проверен файл `extracted_characteristics_*.json`
- [ ] Выполнена генерация базовой коллекции
- [ ] Выполнена генерация промежуточной коллекции
- [ ] Выполнена генерация комплексной коллекции
- [ ] Проверены лог-файлы на наличие ошибок
- [ ] Проверено количество точек в коллекциях через Qdrant API
- [ ] Протестирован поиск с новыми эмбеддингами

