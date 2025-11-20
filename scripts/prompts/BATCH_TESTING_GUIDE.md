# Руководство по пакетному тестированию

> **📚 Индекс документации:** См. [INDEX.md](./INDEX.md) для полной навигации по всей документации.

> **Общее тестирование:** См. [TESTING_GUIDE.md](./TESTING_GUIDE.md) для полного руководства по тестированию, включая интерактивное и пакетное.

## Типы тестовых файлов

В проекте есть два типа файлов для пакетного тестирования:

### 1. Структурированные сценарии (для `batch_test_scenarios.py`)

Формат: JSON с полной структурой ожиданий для каждого шага диалога.

**Файлы:**
- `test_scenarios.json` - базовые сценарии (9 сценариев)
- `advanced_test_scenarios.json` - сложные/неоднозначные сценарии (14 сценариев)
- `test_negations_scenarios.json` - тесты отрицаний через exclude_* поля (10 сценариев)

**Структура:**
```json
{
  "description": "...",
  "scenarios": [
    {
      "id": "1.1",
      "category": "Категория",
      "description": "Описание сценария",
      "dialog": ["запрос 1", "запрос 2"],
      "expected": [
        {
          "step": 1,
          "intent": "search_products",
          "context_after": {"name": "...", "color": "..."},
          "should_clear": false,
          "confidence_min": 0.7,
          "is_new_query": false
        }
      ]
    }
  ]
}
```

**Что проверяет:**
- ✅ Intent (search_products, navigate, text_only, list_sections)
- ✅ Контекст после каждого шага (extracted_fields)
- ✅ Новый запрос vs уточнение (is_new_query)
- ✅ Уверенность (confidence_min, confidence_range)
- ✅ Задание вопросов (should_ask_question)
- ✅ Очистка контекста (should_clear)
- ✅ Поля исключений (exclude_*)

### 2. Простые списки запросов (для `test_dialog_extraction.py --file`)

Формат: Простой массив строк запросов.

**Файлы:**
- `example_test_questions.json` - примеры запросов (14 запросов)
- `mixed_test_queries.json` - смешанные запросы разных типов (40 запросов)
- `batch_test_dialog.json` - последовательность запросов с контекстом
- `test_negations.json` - тесты отрицаний (простой формат)
- `test_kitchen_decor_simple.json` - тест "кухня" → "украшение"
- `test_exclusions.json` - быстрые тесты исключений

**Структура:**
```json
[
  "нужна пижама",
  "хлопок синяя",
  "да, все верно"
]
```

**Что проверяет:**
- ✅ Извлечение полей из каждого запроса
- ✅ Сохранение контекста между запросами (с флагом `--keep-context`)
- ✅ Обработка различных типов запросов

## Запуск пакетного тестирования

### Вариант 1: Структурированные сценарии (`batch_test_scenarios.py`)

#### Все сценарии из файла по умолчанию:
```bash
python scripts/prompts/extraction/batch_test_scenarios.py
```
Запускает все сценарии из `scenarios/test_scenarios.json`

#### Выбрать файл со сценариями:
```bash
# Базовые сценарии
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/test_scenarios.json

# Сложные/неоднозначные сценарии
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/advanced_test_scenarios.json

# Тесты отрицаний
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/test_negations_scenarios.json
```

#### Фильтрация по категории:
```bash
# Только сценарии категории "Отрицания"
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/test_negations_scenarios.json --category "Отрицания"

# Только "Сложные расплывчатые запросы"
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/advanced_test_scenarios.json --category "Сложные"
```

#### Конкретный сценарий:
```bash
# Запустить только сценарий N1
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/test_negations_scenarios.json --scenario N1

# Запустить сценарий 1.1
python scripts/prompts/extraction/batch_test_scenarios.py --scenario "1.1"
```

#### Сохранение отчета:
```bash
# Сохранить отчет в JSON
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/test_negations_scenarios.json --output results/negations_report.json

# С выводом в консоль (по умолчанию)
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/test_negations_scenarios.json
```

### Вариант 2: Простые списки запросов (`test_dialog_extraction.py --file`)

#### Без сохранения контекста (каждый запрос независимо):
```bash
python scripts/prompts/extraction/test_dialog_extraction.py -f scripts/prompts/scenarios/example_test_questions.json
```

#### С сохранением контекста между запросами:
```bash
python scripts/prompts/extraction/test_dialog_extraction.py -f scripts/prompts/scenarios/mixed_test_queries.json --keep-context
```

#### С сохранением результатов:
```bash
python scripts/prompts/extraction/test_dialog_extraction.py -f scripts/prompts/scenarios/mixed_test_queries.json --keep-context -o results/mixed_test_report.json
```

## Описание файлов со сценариями

### test_scenarios.json (9 сценариев)

**Категории:**
1. **Переход от поиска к новому товару** (2 сценария)
   - Явный переход с маркером "еще"
   - Переход без маркера

2. **Уточнения характеристик товара** (2 сценария)
   - Уточнение материала
   - Уточнение цвета после материала

3. **Наследование характеристик** (1 сценарий)
   - "такой же поднос" с наследованием цвета

4. **Расплывчатые запросы** (2 сценария)
   - "что-то красивое"
   - "что-то для кухни"

5. **Подарочные запросы** (1 сценарий)
   - "что подарить на свадьбу"

6. **Контекстные уточнения** (1 сценарий)
   - "производство кижи" (уточнение товара)

**Ситуации:**
- ✅ Различение нового запроса и уточнения
- ✅ Наследование характеристик
- ✅ Обработка расплывчатых запросов
- ✅ Извлечение характеристик из контекста

### advanced_test_scenarios.json (14 сценариев)

**Категории:**
1. **Сложные расплывчатые запросы** (2 сценария)
   - Множественные расплывчатые запросы подряд
   - Расплывчатый запрос с контекстом категории

2. **Неоднозначность нового товара vs уточнение** (3 сценария)
   - Маркер "еще", но семантически связанный
   - Новый товар с наследованием характеристик
   - Уточнение без явных маркеров

3. **Многошаговые изменения** (2 сценария)
   - Изменение цвета после материала
   - Полный сброс контекста

4. **Семантическое наследование** (2 сценария)
   - "такой же поднос" с наследованием
   - "в том же стиле" с наследованием

5. **Сложные контекстные запросы** (5 сценариев)
   - "кухня" → "украшение" (уточнение)
   - Множественные уточнения
   - Комплексные запросы

**Ситуации:**
- ✅ Обработка неоднозначных запросов
- ✅ Многошаговые диалоги
- ✅ Семантическое наследование
- ✅ Генерация уточняющих вопросов

### test_negations_scenarios.json (10 сценариев)

**Категории:**
1. **Отрицания** (10 сценариев)
   - Явные отрицания ("не белая")
   - Контекстные отрицания ("а красную")
   - Сравнительные отрицания ("лучше синяя")
   - Отрицания разных полей (материал, помещение)
   - Альтернативные отрицания ("вместо белых")
   - Множественные отрицания
   - Комплексные отрицания (несколько полей)
   - Накопление исключений

**Ситуации:**
- ✅ Извлечение в exclude_* поля
- ✅ Накопление исключений (например, "белый, красный")
- ✅ Обработка разных типов отрицаний
- ✅ Комплексные отрицания (несколько полей одновременно)

### mixed_test_queries.json (40 запросов)

**Типы запросов:**
- `search_products` - поиск товаров
- `navigate` - навигация по сайту
- `list_sections` - список разделов
- `text_only` - текстовые вопросы

**Ситуации:**
- ✅ Различные типы намерений
- ✅ Многошаговые диалоги
- ✅ Контекстные уточнения
- ✅ Отрицания и изменения

### example_test_questions.json (14 запросов)

**Ситуации:**
- ✅ Базовое извлечение полей
- ✅ Уточнения характеристик
- ✅ Подтверждения
- ✅ Различные типы запросов

## Рекомендуемый порядок тестирования

### 1. Быстрая проверка после изменений:
```bash
# Простой тест отрицаний
python scripts/prompts/extraction/test_dialog_extraction.py -f scripts/prompts/scenarios/test_negations.json --keep-context
```

### 2. Полное тестирование базовых сценариев:
```bash
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/test_scenarios.json --output results/base_test_report.json
```

### 3. Тестирование отрицаний:
```bash
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/test_negations_scenarios.json --output results/negations_report.json
```

### 4. Тестирование сложных сценариев:
```bash
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/advanced_test_scenarios.json --output results/advanced_test_report.json
```

### 5. Комплексное тестирование смешанных запросов:
```bash
python scripts/prompts/extraction/test_dialog_extraction.py -f scripts/prompts/scenarios/mixed_test_queries.json --keep-context -o results/mixed_test_report.json
```

## Анализ результатов

### Структурированные сценарии (batch_test_scenarios.py)

Отчет содержит:
- ✅ Статус каждого сценария (PASSED, FAILED, PASSED WITH WARNINGS)
- ✅ Проверки для каждого шага (passed, failed, warnings)
- ✅ Фактические результаты (extracted_fields, confidence, intent)
- ✅ Ожидаемые результаты
- ✅ Итоговую статистику

**Пример анализа:**
```json
{
  "scenario_id": "N1",
  "status": "⚠️ PASSED WITH WARNINGS",
  "total_passed": 8,
  "total_failed": 0,
  "total_warnings": 1,
  "step_results": [...],
  "step_checks": [...]
}
```

### Простые списки (test_dialog_extraction.py)

Результаты содержат:
- ✅ Извлеченные поля для каждого запроса
- ✅ Контекст после каждого шага
- ✅ Тип результата (name_confirmation, ready_for_search и т.д.)
- ✅ Confidence значения

## Полезные команды

### Показать только проваленные тесты:
```bash
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/test_scenarios.json | grep "❌ FAILED"
```

### Запустить тесты определенной категории:
```bash
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/test_negations_scenarios.json --category "Отрицания"
```

### Быстрый тест одного сценария:
```bash
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/test_scenarios.json --scenario "1.1"
```

### Тестирование с сохранением контекста:
```bash
python scripts/prompts/extraction/test_dialog_extraction.py -f scripts/prompts/scenarios/test_kitchen_decor_simple.json --keep-context -o results/kitchen_test.json
```

## Частые проблемы

### Проблема: Тесты падают из-за различий в тексте (ё/е)
**Решение:** Система автоматически нормализует текст при проверке

### Проблема: Несоответствие контекста
**Решение:** Проверьте, что `should_clear` правильно установлен в сценарии

### Проблема: Низкая уверенность (confidence)
**Решение:** Проверьте ожидаемые значения `confidence_min` или `confidence_range` в сценарии

### Проблема: Неправильное распознавание is_new_query
**Решение:** Проверьте маркеры нового запроса и контекст в сценарии

