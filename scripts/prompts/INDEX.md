# 📚 Индекс документации scripts/prompts/

## 🎯 Навигация по документации

### 🚀 Запуск скриптов

#### Основные руководства
- **[README.md](./README.md)** - Краткое описание и базовые команды запуска
- **[LAUNCH_GUIDE.md](./LAUNCH_GUIDE.md)** - Подробное руководство по запуску всех режимов (интерактивный, одиночный, пакетный, с контекстом, с выводом)
- **[LAUNCH_WITH_LOG.md](./LAUNCH_WITH_LOG.md)** - Запуск тестов с сохранением вывода в файл

> **Рекомендация:** Начните с [LAUNCH_GUIDE.md](./LAUNCH_GUIDE.md) для полного понимания всех режимов запуска.

---

### 🧪 Тестирование

#### Основные руководства
- **[TESTING_GUIDE.md](./TESTING_GUIDE.md)** - Подробное руководство по тестированию функциональности (интерактивное, пакетное, все аспекты)
- **[BATCH_TESTING_GUIDE.md](./BATCH_TESTING_GUIDE.md)** - Детальное руководство по пакетному тестированию (структурированные сценарии, простые списки)

> **Рекомендация:** [TESTING_GUIDE.md](./TESTING_GUIDE.md) содержит всю информацию о тестировании, включая пакетное. [BATCH_TESTING_GUIDE.md](./BATCH_TESTING_GUIDE.md) - расширенная версия для пакетного тестирования.

---

### 📋 Тестовые сценарии

#### Описание сценариев
- **[test_scenarios.md](./test_scenarios.md)** - Подробное описание базовых тестовых сценариев (9 сценариев)
- **[SCENARIOS_COMPARISON.md](./SCENARIOS_COMPARISON.md)** - Сравнение файлов со сценариями (test_scenarios.json, complex_test_scenarios.json)
- **[ADVANCED_SCENARIOS_README.md](./ADVANCED_SCENARIOS_README.md)** - Описание расширенных сценариев (advanced_test_scenarios.json, 14 сценариев)
- **[COMPLEX_SCENARIOS_README.md](./COMPLEX_SCENARIOS_README.md)** - Описание сложных сценариев (complex_test_scenarios.json)

---

### 🛠️ Утилиты

- **[NORMALIZATION_README.md](./NORMALIZATION_README.md)** - Модуль нормализации текста и обработки синонимов

---

## 📁 Структура папок

```
scripts/prompts/
├── extraction/          # Python скрипты
│   ├── test_dialog_extraction.py
│   ├── batch_test_scenarios.py
│   └── text_normalization.py
├── prompts/             # Промпты для LLM
│   ├── classification_prompt.txt
│   ├── dialog_extraction_prompt.txt
│   └── ...
├── scenarios/          # JSON файлы со сценариями
│   ├── test_scenarios.json
│   ├── advanced_test_scenarios.json
│   ├── complex_test_scenarios.json
│   └── ...
└── [MD файлы]         # Документация
```

---

## 🔗 Связи между документами

### Запуск скриптов

```
README.md (краткое описание)
  └─→ LAUNCH_GUIDE.md (подробное руководство)
      └─→ LAUNCH_WITH_LOG.md (специфичный: запуск с логами)
```

### Тестирование

```
TESTING_GUIDE.md (полное руководство)
  └─→ BATCH_TESTING_GUIDE.md (расширенное: пакетное тестирование)
```

### Сценарии

```
test_scenarios.md (базовые сценарии)
  ├─→ SCENARIOS_COMPARISON.md (сравнение файлов)
  ├─→ ADVANCED_SCENARIOS_README.md (расширенные)
  └─→ COMPLEX_SCENARIOS_README.md (сложные)
```

---

## 🚀 Быстрый старт

### Для новых пользователей:

1. **Начните с:** [LAUNCH_GUIDE.md](./LAUNCH_GUIDE.md) - изучите все режимы запуска
2. **Затем:** [TESTING_GUIDE.md](./TESTING_GUIDE.md) - изучите тестирование
3. **Для пакетного тестирования:** [BATCH_TESTING_GUIDE.md](./BATCH_TESTING_GUIDE.md)

### Для разработчиков:

1. [README.md](./README.md) - краткий обзор
2. [test_scenarios.md](./test_scenarios.md) - описание базовых сценариев
3. [ADVANCED_SCENARIOS_README.md](./ADVANCED_SCENARIOS_README.md) - расширенные сценарии

### Для тестировщиков:

1. [BATCH_TESTING_GUIDE.md](./BATCH_TESTING_GUIDE.md) - пакетное тестирование
2. [SCENARIOS_COMPARISON.md](./SCENARIOS_COMPARISON.md) - сравнение файлов со сценариями
3. [LAUNCH_WITH_LOG.md](./LAUNCH_WITH_LOG.md) - запуск с сохранением логов

---

## 📊 Категории документации

| Категория | Файлы |
|-----------|-------|
| **Запуск** | README.md, LAUNCH_GUIDE.md, LAUNCH_WITH_LOG.md |
| **Тестирование** | TESTING_GUIDE.md, BATCH_TESTING_GUIDE.md |
| **Сценарии** | test_scenarios.md, SCENARIOS_COMPARISON.md, ADVANCED_SCENARIOS_README.md, COMPLEX_SCENARIOS_README.md |
| **Утилиты** | NORMALIZATION_README.md |

---

## 📝 Примечания

- **Пути к скриптам:** Все скрипты находятся в `extraction/` подпапке
- **Актуальные пути:**
  - `scripts/prompts/extraction/test_dialog_extraction.py`
  - `scripts/prompts/extraction/batch_test_scenarios.py`
- **Промпты:** Находятся в `prompts/` подпапке
- **Сценарии:** Находятся в `scenarios/` подпапке

---

## 🔗 Связанные документы проекта

- **[docs/RIGHT_WIDGET_ALGORITHM.md](../../docs/RIGHT_WIDGET_ALGORITHM.md)** - алгоритм работы правого виджета (production реализация)
- **[docs/DIALOG_EXTRACTION_CLASSIFICATION_STAGE.md](../../docs/DIALOG_EXTRACTION_CLASSIFICATION_STAGE.md)** - детали этапа классификации намерений

