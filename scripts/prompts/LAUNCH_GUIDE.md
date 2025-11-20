# Руководство по запуску test_dialog_extraction.py

> **📚 Индекс документации:** См. [INDEX.md](./INDEX.md) для полной навигации по всей документации.

Скрипт для тестирования диалогового извлечения характеристик товаров из запросов пользователя.

> **Краткое описание:** См. [README.md](./README.md) для общего обзора.  
> **Тестирование:** См. [TESTING_GUIDE.md](./TESTING_GUIDE.md) для подробного руководства по тестированию.

## Предварительные требования

1. Установлены зависимости проекта (см. `requirements.txt`)
2. Настроен `.env` файл с переменными:
   - `YANDEX_GPT_API_KEY` - API ключ YandexGPT
   - `YANDEX_GPT_FOLDER_ID` - ID папки YandexGPT

## Режимы запуска

### 1. Интерактивный режим (по умолчанию)

Запускается без аргументов. Позволяет вводить запросы вручную в консоли.

```bash
python scripts/prompts/extraction/test_dialog_extraction.py
```

**Команды в интерактивном режиме:**
- Введите запрос для тестирования
- `clear` - очистить контекст диалога
- `context` - показать текущий контекст
- `quit` или `exit` - выйти

### 2. Одиночный запрос

Тестирование одного запроса из командной строки.

```bash
python scripts/prompts/extraction/test_dialog_extraction.py --query "покажи красивые подарочные бокалы"
```

или короткая форма:

```bash
python scripts/prompts/extraction/test_dialog_extraction.py -q "нужна пижама"
```

### 3. Пакетный режим (без сохранения контекста)

Запуск списка запросов из файла. Каждый запрос обрабатывается независимо (контекст очищается между запросами).

```bash
python scripts/prompts/extraction/test_dialog_extraction.py --file scripts/prompts/scenarios/example_test_questions.json
```

или короткая форма:

```bash
python scripts/prompts/extraction/test_dialog_extraction.py -f scripts/prompts/scenarios/example_test_questions.json
```

**Формат входного файла:** JSON-массив строк (вопросов)
```json
[
  "первый запрос",
  "второй запрос",
  "третий запрос"
]
```

### 4. Пакетный режим с сохранением контекста

Запуск списка запросов с сохранением контекста между ними (эмуляция одного диалога).

```bash
python scripts/prompts/extraction/test_dialog_extraction.py --file scripts/prompts/scenarios/example_test_questions.json --keep-context
```

### 5. Пакетный режим с сохранением результатов

Запуск списка запросов с сохранением результатов в JSON-файл.

```bash
python scripts/prompts/extraction/test_dialog_extraction.py --file scripts/prompts/scenarios/example_test_questions.json --output results/dialog_test_report.json
```

или короткая форма:

```bash
python scripts/prompts/extraction/test_dialog_extraction.py -f scripts/prompts/scenarios/example_test_questions.json -o results/test_report.json
```

**Комбинация всех опций:**

```bash
python scripts/prompts/extraction/test_dialog_extraction.py \
  --file scripts/prompts/scenarios/example_test_questions.json \
  --keep-context \
  --output results/dialog_report.json
```

## Формат выходного файла результатов

При использовании `--output` создается JSON-файл со следующей структурой:

```json
[
  {
    "index": 1,
    "query": "покажи красивые подарочные бокалы",
    "result": {
      "type": "ready_for_search",
      "extracted_fields": {
        "name": "бокалы",
        "category": "посуда",
        "purpose": "подарочное",
        ...
      }
    },
    "context": {
      "name": "бокалы",
      "category": "посуда",
      ...
    },
    "last_intent_confidence": 0.95,
    "last_is_new_query": true
  },
  ...
]
```

## Примеры использования

### Пример 1: Быстрое тестирование одного запроса

```bash
python scripts/prompts/extraction/test_dialog_extraction.py -q "что-то красивое"
```

### Пример 2: Пакетное тестирование с примером файла

```bash
python scripts/prompts/extraction/test_dialog_extraction.py -f scripts/prompts/scenarios/example_test_questions.json -o results/batch_test.json
```

### Пример 3: Эмуляция полного диалога

```bash
python scripts/prompts/extraction/test_dialog_extraction.py -f scripts/prompts/scenarios/example_test_questions.json --keep-context -o results/dialog_test.json
```

### Пример 4: Интерактивное тестирование

```bash
python scripts/prompts/extraction/test_dialog_extraction.py
```

Затем вводите запросы:
```
🔤 Введите запрос: нужна пижама
🔤 Введите запрос: хлопок синяя
🔤 Введите запрос: context  # показать текущий контекст
🔤 Введите запрос: clear    # очистить контекст
🔤 Введите запрос: quit     # выйти
```

## Создание собственного файла с тестовыми вопросами

Создайте JSON-файл (например, `my_tests.json`):

```json
[
  "ваш первый запрос",
  "ваш второй запрос",
  "ваш третий запрос"
]
```

Затем запустите:

```bash
python scripts/prompts/extraction/test_dialog_extraction.py -f my_tests.json -o results/my_tests_report.json
```

## Примечания

- При использовании `--keep-context` контекст диалога сохраняется между запросами, что позволяет тестировать многошаговые диалоги
- Без `--keep-context` каждый запрос обрабатывается как новый (контекст очищается)
- Результаты в консоли всегда выводятся, независимо от использования `--output`
- При ошибке загрузки файла или неправильном формате JSON скрипт выведет сообщение об ошибке

