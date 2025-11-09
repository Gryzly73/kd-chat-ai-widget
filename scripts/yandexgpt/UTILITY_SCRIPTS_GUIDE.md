# 🛠️ Руководство по служебным скриптам проекта YandexGPT

## 📋 Обзор

Этот документ описывает служебные скрипты, которые не выполняют основную работу проекта, но обеспечивают тестирование, проверку и обслуживание сервисов.

**Назначение:** Диагностика, тестирование, обслуживание и проверка работоспособности системы.

---

## 🔍 1. Проверка зависимостей и окружения

### `check_dependencies.py`

**Назначение:** Комплексная проверка всех зависимостей и настроек проекта.

**Расположение:** `scripts/tests_scripts/check_dependencies.py`

**Что проверяет:**
- ✅ Версию Python (требуется 3.8+)
- ✅ Установленные модули из requirements файлов
- ✅ Структуру backend проекта
- ✅ Наличие и корректность файла `.env`
- ✅ Подключение к MySQL
- ✅ Доступность Qdrant сервера

**Использование:**

```bash
# Базовая проверка
python -m scripts.tests_scripts.check_dependencies
```

**Пример вывода:**

```
🔧 ПРОВЕРКА ЗАВИСИМОСТЕЙ ДЛЯ YANDEXGPT И QDRANT
============================================================
🐍 Проверка версии Python...
✅ Python 3.11.3 - OK

📦 Проверка модулей...
✅ requests - HTTP клиент для YandexGPT API и Qdrant
✅ pymysql - MySQL клиент
...

🗄️ Проверка подключения к MySQL...
✅ MySQL подключение - OK
   Хост: localhost:3306
   База данных: kultura
   Найдено товаров: 1234

🔍 Проверка подключения к Qdrant...
✅ Qdrant доступен: http://localhost:6333
   Найдено коллекций: 5
   Наши коллекции: product_embeddings_name_category, product_embeddings_extended

📊 ИТОГОВЫЙ РЕЗУЛЬТАТ
============================================================
🎉 ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ! Система готова к работе.
```

**Когда использовать:**
- Перед началом работы с проектом
- После установки новых зависимостей
- При возникновении ошибок подключения
- После обновления окружения

---

## 🔍 2. Проверка сервисов (BAT скрипт)

### `check_services.bat`

**Назначение:** Быстрая проверка работы основных сервисов через командную строку.

**Расположение:** `check_services.bat` (корень проекта)

**Что проверяет:**
- ✅ Qdrant (доступность на порту 6333)
- ✅ MySQL (подключение к базе данных)
- ✅ Переменные окружения (YANDEX_GPT_API_KEY, YANDEX_GPT_FOLDER_ID)

**Использование:**

```batch
# В терминале Cursor или командной строке Windows
check_services.bat
```

**Пример вывода:**

```
========================================
Проверка сервисов проекта YandexGPT
========================================

[1/3] Проверка Qdrant...
[OK] Qdrant работает на http://localhost:6333

[2/3] Проверка MySQL...
[OK] MySQL работает на localhost:3306

[3/3] Проверка переменных окружения...
[OK] YANDEX_GPT_API_KEY установлен
[OK] YANDEX_GPT_FOLDER_ID установлен

========================================
Все сервисы работают!
========================================
```

**Когда использовать:**
- Быстрая проверка перед запуском скриптов
- После перезапуска сервисов
- При диагностике проблем подключения

---

## 📦 3. Управление коллекциями Qdrant

### 3.1. `list_collections.py` - Просмотр коллекций

**Назначение:** Просмотр всех коллекций в Qdrant с информацией о количестве векторов.

**Расположение:** `scripts/yandexgpt/database/list_collections.py`

**Использование:**

```bash
# Показать все коллекции
python -m scripts.yandexgpt.database.list_collections

# С указанием URL Qdrant
python -m scripts.yandexgpt.database.list_collections --qdrant-url http://localhost:6333
```

**Пример вывода:**

```
🔍 Проверка коллекций в Qdrant...

✅ Найдено коллекций: 5

================================================================================

📦 Коллекция: product_embeddings_name_category
   📊 Количество векторов: 1234
   📏 Размерность: 256D
   📐 Метрика: Cosine

📦 Коллекция: product_embeddings_extended
   📊 Количество векторов: 1234
   📏 Размерность: 256D
   📐 Метрика: Cosine
...
```

**Когда использовать:**
- Проверка наличия коллекций после генерации эмбеддингов
- Диагностика проблем с Qdrant
- Мониторинг количества векторов

---

### 3.2. `clear_qdrant_collections.py` - Управление коллекциями

**Назначение:** Удаление коллекций в Qdrant (для очистки и пересоздания).

**Расположение:** `scripts/yandexgpt/database/clear_qdrant_collections.py`

**Использование:**

```bash
# Показать список всех коллекций
python -m scripts.yandexgpt.database.clear_qdrant_collections --list

# Удалить конкретную коллекцию
python -m scripts.yandexgpt.database.clear_qdrant_collections --collection product_embeddings_name_category

# Удалить все наши коллекции товаров
python -m scripts.yandexgpt.database.clear_qdrant_collections --all-product-collections

# Удалить ВСЕ коллекции (ОПАСНО!)
python -m scripts.yandexgpt.database.clear_qdrant_collections --all --confirm
```

**Пример вывода:**

```
📋 Найдено коллекций: 5

Коллекция                                          Точек      Размер вектора
---------------------------------------------------------------------------
⭐ product_embeddings_name_category                1234       256
⭐ product_embeddings_extended                      1234       256
⭐ product_embeddings_comprehensive                 1234       256
   product_embeddings_yandex                       5678       256
   product_embeddings_openai                        8901       256

⭐ - наши коллекции (product_embeddings_*)
```

**Когда использовать:**
- Перед пересозданием коллекций с новыми параметрами
- Очистка старых данных
- Освобождение места в Qdrant

**⚠️ Внимание:** Удаление коллекций необратимо! Все векторы будут потеряны.

---

## 💾 4. Экспорт данных из Qdrant

### `export_vector_db.py`

**Назначение:** Экспорт содержимого векторной базы данных в текстовый или CSV файл.

**Расположение:** `scripts/yandexgpt/database/export_vector_db.py`

**Использование:**

```bash
# Экспорт всех данных из коллекции по умолчанию (yandex)
python -m scripts.yandexgpt.database.export_vector_db

# Экспорт конкретной коллекции
python -m scripts.yandexgpt.database.export_vector_db --collection name_category

# Экспорт с ограничением количества
python -m scripts.yandexgpt.database.export_vector_db --limit 100

# Экспорт в CSV формат
python -m scripts.yandexgpt.database.export_vector_db --csv

# Экспорт в указанный файл
python -m scripts.yandexgpt.database.export_vector_db --output-file products_export.txt

# Экспорт без дедупликации (все точки, включая дубликаты)
python -m scripts.yandexgpt.database.export_vector_db --no-deduplicate
```

**Доступные коллекции:**
- `yandex` → `product_embeddings_yandex`
- `name_short` → `product_embeddings_name_short`
- `name_only` → `product_embeddings_name_only`
- `name_category` → `product_embeddings_name_category`

**Пример вывода:**

```
[EXPORT] Экспортируем точки из коллекции 'product_embeddings_name_category'...
[INFO] Всего точек в коллекции: 1234
[EXPORT] Получено точек: 1234
[DEDUPLICATE] Уникальных товаров: 1200
[EXPORT] Экспорт завершен: 1200 товаров
[OUTPUT] Данные сохранены в: scripts/results/qdrant_export_20241106_143022.txt
```

**Когда использовать:**
- Резервное копирование данных
- Анализ содержимого векторной БД
- Экспорт для внешнего анализа
- Проверка качества данных

---

## 🔍 5. Настройка FULLTEXT индексов MySQL

### `setup_fulltext_index.py`

**Назначение:** Создание FULLTEXT индексов в MySQL для оптимизации BM25 поиска.

**Расположение:** `scripts/yandexgpt/database/setup_fulltext_index.py`

**Использование:**

```bash
# Проверка и создание индекса (без пересоздания, если уже существует)
python -m scripts.yandexgpt.database.setup_fulltext_index

# Принудительное пересоздание индекса
python -m scripts.yandexgpt.database.setup_fulltext_index --force

# Только проверка (без создания)
python -m scripts.yandexgpt.database.setup_fulltext_index --test
```

**Что делает:**
- Проверяет наличие колонок `name`, `short`, `text` в таблице `catalog`
- Создает FULLTEXT индекс на эти колонки
- Тестирует работу индекса

**Пример вывода:**

```
[SUCCESS] Подключение к MySQL установлено
[SUCCESS] Все необходимые колонки найдены
   - name (varchar(255))
   - short (text)
   - text (text)
[INFO] FULLTEXT индекс не найден
[INFO] Создание FULLTEXT индекса...
[SUCCESS] FULLTEXT индекс успешно создан
[TEST] Тестирование FULLTEXT поиска...
[SUCCESS] FULLTEXT поиск работает корректно
```

**Когда использовать:**
- После первого запуска проекта
- При проблемах с производительностью BM25 поиска
- После изменений структуры таблицы `catalog`

**⚠️ Внимание:** Создание индекса может занять время на больших таблицах.

---

## 📊 6. Анализ качества извлечения характеристик

### `analyze_extraction_quality.py`

**Назначение:** Анализ качества извлечения характеристик товаров из читаемого Markdown отчета.

**Расположение:** `scripts/yandexgpt/extraction/analyze_extraction_quality.py`

**Использование:**

```bash
# Анализ отчета с ограничением количества товаров
python -m scripts.yandexgpt.extraction.analyze_extraction_quality \
  scripts/results/extracted_characteristics_20241106_114409_readable_report.md \
  --limit 40

# Анализ с сохранением результатов в JSON
python -m scripts.yandexgpt.extraction.analyze_extraction_quality \
  scripts/results/extracted_characteristics_20241106_114409_readable_report.md \
  --limit 40 \
  --output scripts/results/extraction_quality_analysis.json

# Анализ всех товаров в отчете
python -m scripts.yandexgpt.extraction.analyze_extraction_quality \
  scripts/results/extracted_characteristics_20241106_114409_readable_report.md
```

**Что анализирует:**
- Адекватность заполнения полей (оценка 0-2):
  - `2` - адекватное заполнение
  - `1` - сомнительно
  - `0` - неверно или не заполнено
- Полноту извлечения характеристик
- Соответствие извлеченных данных исходным

**Пример вывода:**

```
[ANALYSIS] Анализ качества извлечения характеристик...
[INFO] Обработано товаров: 40

Статистика по полям:
  name: 2.0 (40/40) - отлично
  category: 1.8 (36/40) - хорошо
  material: 1.5 (30/40) - удовлетворительно
  color: 1.2 (24/40) - требует улучшения
  ...

Общая оценка качества: 1.6 / 2.0
```

**Когда использовать:**
- Оценка качества работы скрипта извлечения характеристик
- Поиск проблем в извлечении данных
- Оптимизация промптов для YandexGPT
- Контроль качества данных

---

## 📝 Резюме: Когда использовать какой скрипт

| Задача | Скрипт | Команда |
|--------|--------|---------|
| **Проверка готовности системы** | `check_dependencies.py` | `python -m scripts.tests_scripts.check_dependencies` |
| **Быстрая проверка сервисов** | `check_services.bat` | `check_services.bat` |
| **Просмотр коллекций Qdrant** | `list_collections.py` | `python -m scripts.yandexgpt.database.list_collections` |
| **Удаление коллекций** | `clear_qdrant_collections.py` | `python -m scripts.yandexgpt.database.clear_qdrant_collections --list` |
| **Экспорт данных из Qdrant** | `export_vector_db.py` | `python -m scripts.yandexgpt.database.export_vector_db` |
| **Настройка FULLTEXT индексов** | `setup_fulltext_index.py` | `python -m scripts.yandexgpt.database.setup_fulltext_index` |
| **Анализ качества извлечения** | `analyze_extraction_quality.py` | `python -m scripts.yandexgpt.extraction.analyze_extraction_quality <файл>` |

---

## 🔄 Типичные сценарии использования

### Сценарий 1: Первый запуск проекта

```bash
# 1. Проверка зависимостей
python -m scripts.tests_scripts.check_dependencies

# 2. Настройка FULLTEXT индексов
python -m scripts.yandexgpt.database.setup_fulltext_index

# 3. Проверка коллекций (должны быть пусты)
python -m scripts.yandexgpt.database.list_collections
```

### Сценарий 2: Диагностика проблем

```bash
# 1. Быстрая проверка сервисов
check_services.bat

# 2. Полная проверка зависимостей
python -m scripts.tests_scripts.check_dependencies

# 3. Проверка коллекций Qdrant
python -m scripts.yandexgpt.database.list_collections
```

### Сценарий 3: Очистка и пересоздание коллекций

```bash
# 1. Просмотр существующих коллекций
python -m scripts.yandexgpt.database.clear_qdrant_collections --list

# 2. Удаление всех коллекций товаров
python -m scripts.yandexgpt.database.clear_qdrant_collections --all-product-collections

# 3. Проверка (должны быть удалены)
python -m scripts.yandexgpt.database.list_collections

# 4. Запуск генерации эмбеддингов заново
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category
```

### Сценарий 4: Резервное копирование данных

```bash
# Экспорт всех коллекций
python -m scripts.yandexgpt.database.export_vector_db --collection name_category --output-file backup_name_category.txt
python -m scripts.yandexgpt.database.export_vector_db --collection extended --output-file backup_extended.txt
python -m scripts.yandexgpt.database.export_vector_db --collection comprehensive --output-file backup_comprehensive.txt
```

---

## 📚 Связанные документы

- **SERVICES_STARTUP_GUIDE.md** - руководство по запуску сервисов
- **FINAL_PATHS_REPORT.md** - описание структуры проекта и путей
- **EXTRACT_CHARACTERISTICS_GUIDE.md** - руководство по извлечению характеристик
- **GENERATE_COLLECTIONS_GUIDE.md** - руководство по генерации эмбеддингов

---

## ⚠️ Важные замечания

1. **Удаление коллекций необратимо** - всегда делайте резервную копию перед удалением
2. **FULLTEXT индексы** создаются только один раз, повторное создание требует `--force`
3. **Экспорт данных** может занять время на больших коллекциях
4. **Анализ качества** работает только с читаемыми Markdown отчетами

---

## 🐛 Решение проблем

### Скрипт не запускается

- Проверьте, что Python установлен и доступен в PATH
- Убедитесь, что все зависимости установлены: `pip install -r requirements_qdrant.txt`
- Проверьте, что вы находитесь в корне проекта

### Ошибки подключения к сервисам

- Запустите `check_services.bat` для быстрой диагностики
- Используйте `check_dependencies.py` для детальной проверки
- Убедитесь, что сервисы запущены (см. SERVICES_STARTUP_GUIDE.md)

### Коллекции не найдены

- Убедитесь, что Qdrant запущен
- Проверьте URL Qdrant (по умолчанию `http://localhost:6333`)
- Запустите генерацию эмбеддингов для создания коллекций

