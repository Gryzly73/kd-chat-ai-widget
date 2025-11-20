# 📚 Индекс документации проекта kd-chat-ai-widget

## 🎯 Навигация по документации

Этот документ служит центральным индексом всей документации проекта. Документация разделена на две основные категории:

1. **`docs/`** - Документация проекта (архитектура, алгоритмы, интеграция)
2. **`scripts/yandexgpt/info/`** - Документация скриптов (практические инструкции, использование)

---

## 📖 Документация проекта (docs/)

### 🎯 Основные документы

#### Архитектура и алгоритмы
- **[RIGHT_WIDGET_ALGORITHM.md](./RIGHT_WIDGET_ALGORITHM.md)** - Полное описание алгоритма работы правого виджета в режиме Dialog Extraction
- **[COMPARISON_VECTOR_VS_DIALOG.md](./COMPARISON_VECTOR_VS_DIALOG.md)** - Сравнение двух режимов работы виджетов
- **[MESSAGE_FLOW.md](./MESSAGE_FLOW.md)** - Полный поток обработки сообщения от пользователя до ответа AI
- **[DIALOG_EXTRACTION_CLASSIFICATION_STAGE.md](./DIALOG_EXTRACTION_CLASSIFICATION_STAGE.md)** - Детальное описание этапа классификации намерений

#### Генерация эмбеддингов
- **[EMBEDDINGS_GENERATION_GUIDE.md](./EMBEDDINGS_GENERATION_GUIDE.md)** - Подробное руководство по генерации эмбеддингов (архитектура, процесс, структурирование)
- **[EMBEDDINGS_SCRIPTS_REFERENCE.md](./EMBEDDINGS_SCRIPTS_REFERENCE.md)** - Краткий справочник всех скриптов генерации эмбеддингов
- **[script_launch_order.md](./script_launch_order.md)** - Порядок запуска скриптов для первоначальной настройки

> **Практические инструкции:** См. [scripts/yandexgpt/info/GENERATE_COLLECTIONS_GUIDE.md](../scripts/yandexgpt/info/GENERATE_COLLECTIONS_GUIDE.md) для пошаговых команд запуска скриптов.

#### Запуск и настройка
- **[QUICK_START_NO_DOCKER.md](./QUICK_START_NO_DOCKER.md)** - Быстрый запуск проекта без Docker
- **[CHECK_STATUS.md](./CHECK_STATUS.md)** - Проверка статуса всех сервисов проекта

#### A/B тестирование
- **[AB_TEST_GUIDE.md](./AB_TEST_GUIDE.md)** - Полное руководство по A/B тестированию MySQL vs Vector Search

#### Устаревшая документация
- **[VECTOR_SEARCH_ALGORITHM.md](./VECTOR_SEARCH_ALGORITHM.md)** - ⚠️ Устаревший документ (для исторической справки)

---

## 🛠️ Документация скриптов (scripts/yandexgpt/info/)

### 📋 Основные руководства

#### Генерация данных
- **[GENERATE_COLLECTIONS_GUIDE.md](../scripts/yandexgpt/info/GENERATE_COLLECTIONS_GUIDE.md)** - Практическое руководство по генерации коллекций эмбеддингов (команды запуска)
- **[EXTRACT_CHARACTERISTICS_GUIDE.md](../scripts/yandexgpt/info/EXTRACT_CHARACTERISTICS_GUIDE.md)** - Извлечение характеристик товаров
- **[EXTERNAL_CHARACTERISTICS_GUIDE.md](../scripts/yandexgpt/info/EXTERNAL_CHARACTERISTICS_GUIDE.md)** - Использование внешних источников характеристик

> **Теоретическая база:** См. [EMBEDDINGS_GENERATION_GUIDE.md](./EMBEDDINGS_GENERATION_GUIDE.md) для понимания архитектуры и процесса генерации.

#### Поиск
- **[SEARCH_FULL_HYBRID_GUIDE.md](../scripts/yandexgpt/info/SEARCH_FULL_HYBRID_GUIDE.md)** - Подробное руководство по актуальному скрипту гибридного поиска
- **[README_HYBRID.md](../scripts/yandexgpt/info/README_HYBRID.md)** - Подробное описание гибридного поиска (включает быстрый старт)

#### Утилиты
- **[SERVICES_STARTUP_GUIDE.md](../scripts/yandexgpt/info/SERVICES_STARTUP_GUIDE.md)** - Запуск сервисов (Qdrant, MySQL, YandexGPT API)
- **[UTILITY_SCRIPTS_GUIDE.md](../scripts/yandexgpt/info/UTILITY_SCRIPTS_GUIDE.md)** - Служебные скрипты для диагностики и тестирования
- **[EXPORT_GUIDE.md](../scripts/yandexgpt/info/EXPORT_GUIDE.md)** - Экспорт данных из Qdrant
- **[DUPLICATES_GUIDE.md](../scripts/yandexgpt/info/DUPLICATES_GUIDE.md)** - Фильтрация дубликатов при генерации эмбеддингов

#### Тестирование
- **[BATCH_TEST_GUIDE.md](../scripts/yandexgpt/info/BATCH_TEST_GUIDE.md)** - Пакетное тестирование с внешними характеристиками
- **[TESTING.md](../scripts/yandexgpt/info/TESTING.md)** - Общее руководство по тестированию скриптов

#### Теория
- **[VECTOR_SEARCH_ROLE.md](../scripts/yandexgpt/info/VECTOR_SEARCH_ROLE.md)** - Роль векторного поиска в гибридной системе
- **[DIALOG_EXTRACTION_STRATEGY.md](../scripts/yandexgpt/info/DIALOG_EXTRACTION_STRATEGY.md)** - Стратегия извлечения характеристик из диалога
- **[ENHANCED_EXTRACTION_PROMPT.md](../scripts/yandexgpt/info/ENHANCED_EXTRACTION_PROMPT.md)** - Расширенный промпт для извлечения характеристик

#### Общие справочники
- **[README.md](../scripts/yandexgpt/info/README.md)** - Общий обзор всех скриптов YandexGPT
- **[INDEX.md](../scripts/yandexgpt/info/INDEX.md)** - Полный индекс документации YandexGPT

---

## 🔗 Связи между документацией

### Генерация эмбеддингов

```
docs/EMBEDDINGS_GENERATION_GUIDE.md (архитектура, процесс)
  ├─→ scripts/yandexgpt/info/GENERATE_COLLECTIONS_GUIDE.md (практические команды)
  ├─→ docs/EMBEDDINGS_SCRIPTS_REFERENCE.md (справочник скриптов)
  └─→ docs/script_launch_order.md (порядок запуска)
```

### Гибридный поиск

```
docs/RIGHT_WIDGET_ALGORITHM.md (архитектура виджета)
  ├─→ scripts/yandexgpt/info/SEARCH_FULL_HYBRID_GUIDE.md (практическое руководство)
  ├─→ scripts/yandexgpt/info/README_HYBRID.md (теория гибридного поиска)
  └─→ docs/COMPARISON_VECTOR_VS_DIALOG.md (сравнение режимов)
```

### Извлечение характеристик

```
docs/RIGHT_WIDGET_ALGORITHM.md (использование в виджете)
  ├─→ scripts/yandexgpt/info/EXTRACT_CHARACTERISTICS_GUIDE.md (практическое руководство)
  ├─→ scripts/yandexgpt/info/ENHANCED_EXTRACTION_PROMPT.md (промпт)
  └─→ scripts/yandexgpt/info/DIALOG_EXTRACTION_STRATEGY.md (стратегия)
```

---

## 🚀 Быстрый старт

### Для новых разработчиков:

1. **Начало работы:**
   - [COMPARISON_VECTOR_VS_DIALOG.md](./COMPARISON_VECTOR_VS_DIALOG.md) - понять различия режимов
   - [RIGHT_WIDGET_ALGORITHM.md](./RIGHT_WIDGET_ALGORITHM.md) - изучить основной алгоритм

2. **Работа с эмбеддингами:**
   - [EMBEDDINGS_GENERATION_GUIDE.md](./EMBEDDINGS_GENERATION_GUIDE.md) - изучить процесс генерации
   - [scripts/yandexgpt/info/GENERATE_COLLECTIONS_GUIDE.md](../scripts/yandexgpt/info/GENERATE_COLLECTIONS_GUIDE.md) - запустить скрипты
   - [script_launch_order.md](./script_launch_order.md) - порядок запуска

3. **Запуск проекта:**
   - [QUICK_START_NO_DOCKER.md](./QUICK_START_NO_DOCKER.md) - быстрый запуск
   - [CHECK_STATUS.md](./CHECK_STATUS.md) - проверка статуса

### Для DevOps:

1. [script_launch_order.md](./script_launch_order.md) - порядок запуска скриптов
2. [scripts/yandexgpt/info/GENERATE_COLLECTIONS_GUIDE.md](../scripts/yandexgpt/info/GENERATE_COLLECTIONS_GUIDE.md) - настройка генерации эмбеддингов
3. [scripts/yandexgpt/info/SERVICES_STARTUP_GUIDE.md](../scripts/yandexgpt/info/SERVICES_STARTUP_GUIDE.md) - запуск сервисов

### Для тестировщиков:

1. [COMPARISON_VECTOR_VS_DIALOG.md](./COMPARISON_VECTOR_VS_DIALOG.md) - понять различия режимов
2. [AB_TEST_GUIDE.md](./AB_TEST_GUIDE.md) - A/B тестирование
3. [scripts/yandexgpt/info/BATCH_TEST_GUIDE.md](../scripts/yandexgpt/info/BATCH_TEST_GUIDE.md) - пакетное тестирование

---

## 📊 Структура документации

### По уровню детализации:

| Уровень | Расположение | Примеры |
|---------|--------------|---------|
| **Высокий (архитектура)** | `docs/` | RIGHT_WIDGET_ALGORITHM.md, EMBEDDINGS_GENERATION_GUIDE.md |
| **Средний (практика)** | `scripts/yandexgpt/info/` | GENERATE_COLLECTIONS_GUIDE.md, SEARCH_FULL_HYBRID_GUIDE.md |
| **Низкий (справочник)** | Обе папки | EMBEDDINGS_SCRIPTS_REFERENCE.md, README.md |

### По назначению:

| Назначение | Файлы |
|------------|-------|
| **Архитектура** | RIGHT_WIDGET_ALGORITHM.md, MESSAGE_FLOW.md, COMPARISON_VECTOR_VS_DIALOG.md |
| **Генерация эмбеддингов** | EMBEDDINGS_GENERATION_GUIDE.md, GENERATE_COLLECTIONS_GUIDE.md, EMBEDDINGS_SCRIPTS_REFERENCE.md |
| **Поиск** | SEARCH_FULL_HYBRID_GUIDE.md, README_HYBRID.md, RIGHT_WIDGET_ALGORITHM.md |
| **Извлечение характеристик** | EXTRACT_CHARACTERISTICS_GUIDE.md, ENHANCED_EXTRACTION_PROMPT.md, DIALOG_EXTRACTION_STRATEGY.md |
| **Запуск и настройка** | QUICK_START_NO_DOCKER.md, CHECK_STATUS.md, SERVICES_STARTUP_GUIDE.md, script_launch_order.md |
| **Тестирование** | AB_TEST_GUIDE.md, BATCH_TEST_GUIDE.md, TESTING.md |

---

## 📝 Примечания

- **Разделение документации:** `docs/` содержит документацию проекта (как работает), `scripts/yandexgpt/info/` содержит документацию скриптов (как использовать)
- **Перекрестные ссылки:** Между связанными файлами добавлены ссылки для лучшей навигации
- **Актуальность:** Все ссылки проверены и актуальны
- **Устаревшие документы:** Помечены как ⚠️ и содержат ссылки на актуальные замены

---

## 🔍 Поиск документации

### По теме:

- **Эмбеддинги:** EMBEDDINGS_GENERATION_GUIDE.md, GENERATE_COLLECTIONS_GUIDE.md, EMBEDDINGS_SCRIPTS_REFERENCE.md
- **Поиск:** SEARCH_FULL_HYBRID_GUIDE.md, README_HYBRID.md, RIGHT_WIDGET_ALGORITHM.md
- **Извлечение:** EXTRACT_CHARACTERISTICS_GUIDE.md, ENHANCED_EXTRACTION_PROMPT.md
- **Запуск:** QUICK_START_NO_DOCKER.md, SERVICES_STARTUP_GUIDE.md, script_launch_order.md
- **Тестирование:** AB_TEST_GUIDE.md, BATCH_TEST_GUIDE.md, TESTING.md

### По роли:

- **Разработчик:** RIGHT_WIDGET_ALGORITHM.md, MESSAGE_FLOW.md, EMBEDDINGS_GENERATION_GUIDE.md
- **DevOps:** script_launch_order.md, SERVICES_STARTUP_GUIDE.md, GENERATE_COLLECTIONS_GUIDE.md
- **Тестировщик:** AB_TEST_GUIDE.md, BATCH_TEST_GUIDE.md, COMPARISON_VECTOR_VS_DIALOG.md

---

## 📚 Связанные индексы

- **[README.md](./README.md)** - Подробный индекс документации с описанием каждого файла
- **[scripts/yandexgpt/info/INDEX.md](../scripts/yandexgpt/info/INDEX.md)** - Индекс документации YandexGPT скриптов

