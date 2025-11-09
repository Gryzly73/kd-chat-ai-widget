# Отчет о реорганизации структуры папок scripts/

## Выполненные задачи

### ✅ 1. Создание структуры папок
Создана новая структура папок внутри `scripts/`:
- `core/` - основные сервисы и утилиты
- `yandexgpt/extraction/` - извлечение характеристик
- `yandexgpt/embeddings/` - генерация эмбеддингов
- `yandexgpt/search/` - поиск товаров
- `yandexgpt/batch/` - пакетная обработка
- `yandexgpt/database/` - работа с БД и Qdrant
- `yandexgpt/data/` - данные для тестирования
- `yandexgpt/docs/` - документация
- `prompts/extraction/` - извлечение из диалога
- `prompts/prompts/` - текстовые промпты
- `prompts/scenarios/` - тестовые сценарии
- `prompts/docs/` - документация промптов
- `evaluation/` - оценка результатов
- `utils/` - вспомогательные утилиты
- `archive/` - архивные файлы

### ✅ 2. Перемещение файлов
Перемещено **59 файлов** по категориям:
- **YandexGPT - Extraction**: 1 файл (2 уже были перемещены ранее)
- **YandexGPT - Embeddings**: 7 файлов
- **YandexGPT - Search**: 6 файлов
- **YandexGPT - Batch**: 2 файла
- **YandexGPT - Database**: 4 файла
- **YandexGPT - Data**: 2 файла
- **Prompts - Extraction**: 3 файла
- **Prompts - Prompts**: 8 файлов
- **Prompts - Scenarios**: 12 файлов
- **Evaluation**: 10 файлов
- **Utils**: 4 файла

### ✅ 3. Обновление импортов
Обновлены импорты в **38 файлах** (71 изменение):
- Импорты `universal_embedding_service` → `scripts.core.universal_embedding_service`
- Импорты `product_text_structure` → `scripts.core.product_text_structure`
- Импорты модулей поиска → новые пути
- Импорты модулей извлечения → новые пути
- Пути к промптам обновлены

### ✅ 4. Обновление BAT скриптов
Обновлены пути в **2 BAT файлах**:
- `yandexgpt/create_batch_characteristics.bat`
- `yandexgpt/run_batch_test.bat`

### ✅ 5. Создание __init__.py
Созданы `__init__.py` файлы для новых пакетов:
- `core/__init__.py`
- `yandexgpt/extraction/__init__.py`
- `yandexgpt/embeddings/__init__.py`
- `yandexgpt/search/__init__.py`
- `yandexgpt/batch/__init__.py`
- `prompts/extraction/__init__.py`

## Новая структура

```
scripts/
├── core/                          # Основные сервисы
│   ├── universal_embedding_service.py
│   └── product_text_structure.py
│
├── yandexgpt/
│   ├── extraction/               # Извлечение характеристик
│   ├── embeddings/               # Генерация эмбеддингов
│   ├── search/                   # Поиск товаров
│   ├── batch/                    # Пакетная обработка
│   ├── database/                 # Работа с БД
│   ├── data/                     # Данные
│   └── docs/                     # Документация
│
├── prompts/
│   ├── extraction/               # Извлечение из диалога
│   ├── prompts/                  # Текстовые промпты
│   ├── scenarios/               # Тестовые сценарии
│   └── docs/                    # Документация
│
├── evaluation/                   # Оценка результатов
├── utils/                        # Утилиты
└── archive/                      # Архивные файлы
```

## Использованные скрипты

1. **reorganize_files.py** - автоматическое перемещение файлов
2. **update_imports.py** - обновление импортов в Python файлах
3. **update_bat_scripts.py** - обновление путей в BAT/SH скриптах

## Следующие шаги

1. ✅ Проверить работу основных скриптов
2. ⏳ Переместить документацию в соответствующие папки `docs/`
3. ⏳ Обновить README файлы с новыми путями
4. ⏳ Протестировать импорты в основных скриптах

## Примечания

- Все изменения выполнены только внутри папки `scripts/`
- Внешние файлы и структура проекта не изменялись
- Старые файлы перемещены, не удалены
- Импорты обновлены автоматически, но могут потребоваться ручные правки для специфичных случаев

