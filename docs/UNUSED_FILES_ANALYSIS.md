# 📊 Анализ неиспользуемых файлов проекта

## 📋 Цель анализа

Выявление файлов и папок, которые не используются в production коде проекта и могут быть удалены или перемещены в архив.

**Дата анализа:** 2025-01-XX  
**Версия проекта:** feature_mm_v5

---

## 🔍 Методология анализа

1. **Анализ точек входа:**
   - `backend/app/main.py` - основной FastAPI сервер
   - `backend/launch.py` - точка запуска backend
   - `frontend/src/index.js` - точка входа React приложения
   - `frontend/src/widget.js` - standalone виджет

2. **Анализ импортов:**
   - Проверка всех `import` и `from` в Python файлах
   - Проверка всех `import` и `require` в JavaScript файлах
   - Проверка использования скриптов в production коде

3. **Анализ конфигураций:**
   - `docker-compose.yml` - используемые сервисы
   - `package.json` - зависимости frontend
   - `requirements.txt` - зависимости backend

---

## ❌ Категория 1: Архивные файлы (можно удалить)

### 1.1. `scripts/archive/`

**Статус:** ⚠️ Архивные файлы, не используются в production

**Содержимое:**
- `scripts/archive/openai/` - старые скрипты OpenAI
- `scripts/archive/others/` - старые скрипты других методов
- `scripts/archive/yandexgpt/` - старые скрипты YandexGPT

**Рекомендация:** 
- ✅ **Удалить** - это явно архивные файлы
- Или переместить в отдельный архивный репозиторий

**Команда для удаления:**
```bash
rm -rf scripts/archive
```

---

## 🧪 Категория 2: Тестовые/экспериментальные файлы

### 2.1. `scripts/test_vb/`

**Статус:** ⚠️ Тестовые скрипты для экспериментов с эмбеддингами

**Содержимое:**
- 31 Python файл для тестирования различных моделей эмбеддингов
- 25 Markdown файлов (инструкции + результаты тестирования)
- 2 .bat файла для запуска тестов

**Использование:**
- ❌ Не используются в production коде
- ✅ Используются только для экспериментов и тестирования

**Классификация файлов:**

#### ✅ Оставить (инструкции по запуску):
- `README.md` - основная инструкция
- `COLLECTION_DETECTION_GUIDE.md` - инструкция по определению коллекций
- `DEEPPAVLOV_SCRIPTS_GUIDE.md` - инструкция по DeepPavlov
- `GOOGLE_AI_EMBEDDING_GUIDE.md` - инструкция по Google AI
- `OPENAI_COMPLETE_GUIDE.md` - полная инструкция по OpenAI
- `OPENAI_EMBEDDING_MODELS_GUIDE.md` - инструкция по моделям OpenAI
- `OPENAI_README.md` - README по OpenAI
- `TEXT_EMBEDDING_3_SMALL_GUIDE.md` - инструкция по text-embedding-3-small
- `TEXT_EMBEDDING_3_SMALL_CHEATSHEET.md` - шпаргалка
- `VECTOR_DATABASE_CHECK_GUIDE.md` - инструкция по проверке БД
- `IMPROVED_README.md` - улучшенный README (проверить содержание)

#### ❌ Удалить (результаты тестирования и диагностики - 13 файлов):

**Отчеты (REPORT):**
- `OPENAI_CREATION_REPORT.md` - отчет о создании
- `PROBLEM_SOLVED_REPORT.md` - отчет о решении проблемы
- `TESTING_REPORT.md` - отчет о тестировании
- `TESTING_SUCCESS_REPORT.md` - отчет об успешном тестировании

**Диагностика (DIAGNOSIS):**
- `YANDEX_API_DIAGNOSIS.md` - диагностика API
- `YANDEX_FINAL_DIAGNOSIS.md` - окончательная диагностика

**Анализ (ANALYSIS):**
- `OPENAI_MODELS_ANALYSIS.md` - анализ моделей
- `OPENAI_MODELS_COMPLETE_ANALYSIS.md` - полный анализ моделей

**Отчеты о готовности/исправлениях (READY, FIXED, SOLUTION):**
- `DEEPPAVLOV_FIXED_GUIDE.md` - отчет об исправлениях
- `FIXED_SCRIPTS_GUIDE.md` - отчет об исправлениях
- `GOOGLE_AI_READY.md` - отчет о готовности
- `TEXT_EMBEDDING_3_SMALL_READY.md` - отчет о готовности
- `YANDEX_FINAL_SOLUTION.md` - решение проблемы

**Итого:** 13 файлов для удаления

**Рекомендация:**
- ✅ **Оставить Python скрипты** - используются для экспериментов
- ✅ **Оставить инструкции** (GUIDE, README, CHEATSHEET) - полезны для работы
- ❌ **Удалить отчеты и диагностику** (REPORT, DIAGNOSIS, ANALYSIS, SUCCESS, SOLUTION, FIXED, READY) - это результаты тестирования, не инструкции
- ⚠️ Или переместить отчеты в `scripts/archive/test_reports/`

**Команда для удаления отчетов (Linux/Mac):**
```bash
cd scripts/test_vb
rm -f *_REPORT.md *_DIAGNOSIS.md *_ANALYSIS.md *_SUCCESS.md *_SOLUTION.md *_FIXED.md *_READY.md
cd ../..
```

**Команда для удаления отчетов (Windows PowerShell):**
```powershell
cd scripts/test_vb
Remove-Item -Path "*_REPORT.md", "*_DIAGNOSIS.md", "*_ANALYSIS.md", "*_SUCCESS.md", "*_SOLUTION.md", "*_FIXED.md", "*_READY.md" -ErrorAction SilentlyContinue
cd ../..
```

**Или переместить в архив (Windows PowerShell):**
```powershell
New-Item -ItemType Directory -Force -Path "scripts/archive/test_reports" | Out-Null
cd scripts/test_vb
Move-Item -Path "*_REPORT.md", "*_DIAGNOSIS.md", "*_ANALYSIS.md", "*_SUCCESS.md", "*_SOLUTION.md", "*_FIXED.md", "*_READY.md" -Destination "../archive/test_reports/" -ErrorAction SilentlyContinue
cd ../..
```

---

### 2.2. `scripts/servies/` (возможно опечатка: "services"?)

**Статус:** ⚠️ Возможно неиспользуемые скрипты

**Содержимое:**
- `batch_search_to_file.py`
- `batch_search_yandex.py`
- `export_chunks.py`

**Проверка использования:**
- ❌ Не найдено импортов в production коде
- ❌ Не используются в `backend/app/`

**Рекомендация:**
- ⚠️ **Проверить вручную** - возможно используются как standalone скрипты
- Если не используются - переместить в `scripts/archive/` или удалить

---

## 📝 Категория 3: Документация и отчеты

### 3.1. Документация в корне проекта

**Статус:** ⚠️ Часть документации может быть устаревшей или дублирующейся

**Файлы для проверки:**

#### Возможно устаревшие:
- `AB_TEST_GUIDE.md` - проверить актуальность
- `BUILD_WIDGET_SIMPLE.md` - проверить актуальность
- `BUILD_WIDGET.md` - проверить актуальность
- `CHECK_MYSQL_WIDGET_LOGS.md` - проверить актуальность
- `CHECK_STATUS.md` - проверить актуальность
- `FIX_CURSOR_TERMINAL_PATH.md` - возможно устарело
- `FIX_NODEJS_INSTALL_ERROR.md` - возможно устарело
- `FIX_NODEJS_PATH.md` - возможно устарело
- `FIX_WHITE_SCREEN.md` - возможно устарело
- `HOW_TO_CHECK_STATUS.md` - проверить актуальность
- `INSTALL_NODEJS_PORTABLE.md` - проверить актуальность
- `INSTALL_NODEJS.md` - проверить актуальность
- `LOCAL_STARTUP_GUIDE.md` - проверить актуальность
- `NGINX_SETUP.md` - проверить актуальность
- `QUICK_START_AB_TEST.md` - проверить актуальность
- `QUICK_START_NO_DOCKER.md` - проверить актуальность
- `QUICK_START.md` - проверить актуальность
- `RESTART_GUIDE.md` - проверить актуальность
- `SETUP_GUIDE.md` - проверить актуальность
- `STARTUP_GUIDE_NO_DOCKER.md` - проверить актуальность

**Рекомендация:**
- ⚠️ **Проверить вручную** - многие могут быть устаревшими
- Объединить дублирующуюся документацию
- Переместить в `docs/` для структурирования

---

### 3.2. Отчеты в `scripts/`

**Статус:** ⚠️ Отчеты о реорганизации и обновлениях

**Файлы:**
- `scripts/FINAL_PATHS_REPORT.md`
- `scripts/PATHS_UPDATE_REPORT.md`
- `scripts/REORGANIZATION_REPORT.md`
- `scripts/SUMMARY_PATHS_UPDATE.md`

**Рекомендация:**
- ⚠️ **Переместить в архив** - это исторические отчеты
- Или удалить, если информация не актуальна

---

### 3.3. Документация в `scripts/info_scripts/`

**Статус:** ⚠️ 33 Markdown файла с документацией скриптов

**Содержимое:**
- Различные гайды и отчеты о скриптах
- Анализы методов эмбеддингов
- Отчеты о тестировании

**Рекомендация:**
- ⚠️ **Оставить** - может быть полезно для разработчиков
- Или переместить в `docs/scripts/` для структурирования

---

## 🔧 Категория 4: Скрипты реорганизации

### 4.1. Утилиты реорганизации

**Статус:** ⚠️ Скрипты для одноразового использования

**Файлы:**
- `scripts/reorganize_files.py` - реорганизация файлов
- `scripts/update_bat_scripts.py` - обновление .bat скриптов
- `scripts/update_imports.py` - обновление импортов
- `scripts/update_output_paths.py` - обновление путей
- `scripts/verify_paths.py` - проверка путей

**Рекомендация:**
- ⚠️ **Переместить в `scripts/archive/`** - одноразовые скрипты
- Или удалить, если реорганизация уже завершена

---

## 🗂️ Категория 5: Временные и артефакты

### 5.1. Временные файлы

**Статус:** ⚠️ Должны быть в .gitignore

**Файлы/папки:**
- `artifacts/` - результаты тестов (должно быть в .gitignore)
- `results/` - результаты скриптов (уже в .gitignore)
- `scripts/results/` - результаты скриптов (уже в .gitignore)
- `qdrant/` - данные Qdrant (частично в .gitignore)
- `storage/` - данные Qdrant (в .gitignore)
- `snapshots/` - снимки Qdrant (в .gitignore)
- `temp_full_data.json` - временный файл
- `test_new_fields.json` - тестовый файл
- `test_semantic_output.txt` - тестовый файл
- `query` - возможно временный файл

**Рекомендация:**
- ✅ **Добавить в .gitignore** если еще не добавлены
- ✅ **Удалить** из репозитория, если уже закоммичены

---

### 5.2. Кэш и скомпилированные файлы

**Статус:** ⚠️ Должны быть в .gitignore

**Файлы/папки:**
- `__pycache__/` - Python кэш (должно быть в .gitignore)
- `*.pyc` - скомпилированные Python файлы
- `node_modules/` - зависимости Node.js (должно быть в .gitignore)
- `venv/` - виртуальное окружение (должно быть в .gitignore)
- `build/` - собранные файлы frontend (должно быть в .gitignore)
- `dist/` - дистрибутивы (частично может быть в репозитории)

**Рекомендация:**
- ✅ **Проверить .gitignore** - убедиться, что все добавлено
- ✅ **Удалить из репозитория** если уже закоммичены

---

## 📦 Категория 6: Данные и конфигурации

### 6.1. Данные базы данных

**Статус:** ⚠️ Проверить необходимость в репозитории

**Файлы/папки:**
- `database/` - 52 файла (51 JSON, 1 SQL)
  - Проверить, нужны ли эти данные в репозитории
  - Возможно, это тестовые данные или дампы

**Рекомендация:**
- ⚠️ **Проверить вручную** - возможно это тестовые данные
- Если тестовые - оставить
- Если production данные - удалить из репозитория

---

### 6.2. Конфигурационные файлы

**Статус:** ✅ Используются

**Файлы:**
- `docker-compose.yml` - используется
- `docker-compose.dev.yml` - используется для разработки
- `env.example` - используется как шаблон
- `pytest.ini` - используется для тестов
- `alembic.ini` - используется для миграций
- `nginx.conf`, `nginx.local.conf` - используются

**Рекомендация:**
- ✅ **Оставить** - все используются

---

## 🚀 Категория 7: Скрипты запуска

### 7.1. .bat скрипты (Windows)

**Статус:** ⚠️ Много дублирующихся скриптов

**Активные скрипты (используются):**
- ✅ `START_PROJECT.bat` - основной скрипт запуска
- ✅ `start_backend.bat` - запуск backend
- ✅ `start_mysql.bat` - запуск MySQL
- ✅ `start_postgresql.bat` - запуск PostgreSQL
- ✅ `start_nginx.bat` - запуск Nginx
- ✅ `start_qdrant.bat` - запуск Qdrant
- ✅ `start_all_services.bat` - запуск всех сервисов
- ✅ `stop_backend.bat` - остановка backend
- ✅ `stop_nginx.bat` - остановка Nginx
- ✅ `check_services.bat` - проверка сервисов
- ✅ `check_services_docker.bat` - проверка Docker сервисов
- ✅ `setup_and_check.bat` - настройка и проверка
- ✅ `QUICK_CHECK.bat` - быстрая проверка

**Возможно неиспользуемые:**
- ⚠️ `check_batch_test_status.bat` - проверить использование
- ⚠️ `backend/run_tests.bat` - проверить использование
- ⚠️ `backend/fix_dependencies.bat` - проверить использование
- ⚠️ `scripts/yandexgpt/run_batch_test.bat` - проверить использование
- ⚠️ `scripts/yandexgpt/generate_all_embeddings.bat` - проверить использование
- ⚠️ `scripts/yandexgpt/create_batch_characteristics.bat` - проверить использование
- ⚠️ `scripts/prompts/run_test_with_log.bat` - проверить использование
- ⚠️ `scripts/test_vb/run_openai_tests.bat` - тестовый скрипт
- ⚠️ `scripts/test_vb/run_deep_pavlov_tests.bat` - тестовый скрипт
- ⚠️ `tests/runners/run_classification_with_file_output.bat` - тестовый скрипт

**Рекомендация:**
- ✅ **Оставить основные** скрипты запуска
- ⚠️ **Проверить** скрипты в подпапках - возможно не используются

---

### 7.2. .sh скрипты (Linux/Mac)

**Статус:** ⚠️ Проверить использование

**Файлы:**
- `backend/startup.sh` - запуск backend
- `x-start.sh` - запуск (возможно устарел)
- `x-stop.sh` - остановка (возможно устарел)
- `x-restart.sh` - перезапуск (возможно устарел)

**Примечание:** В .gitignore есть `xt-*.sh`, но файлы называются `x-*.sh`

**Рекомендация:**
- ⚠️ **Проверить использование** - возможно устарели
- Если не используются - удалить или переместить в архив

---

## 📚 Категория 8: Документация в scripts/

### 8.1. Документация в `scripts/openai/`

**Статус:** ⚠️ 13 файлов (9 .md, 3 .py, 1 .json)

**Содержимое:**
- Документация по OpenAI эмбеддингам
- Скрипты для работы с OpenAI

**Рекомендация:**
- ⚠️ **Проверить использование** - возможно устарели
- Если не используются - переместить в `scripts/archive/`

---

### 8.2. Документация в `scripts/yandexgpt/`

**Статус:** ⚠️ 75 файлов (37 .md, 31 .py, 4 .json)

**Содержимое:**
- Документация по YandexGPT
- Скрипты для работы с YandexGPT
- Гайды и отчеты

**Рекомендация:**
- ⚠️ **Оставить** - активно используется в production
- Но проверить, не устарела ли часть документации

---

## 🔍 Категория 9: Файлы с подозрительными именами

### 9.1. Файлы без расширения или с опечатками

**Статус:** ⚠️ Проверить назначение

**Файлы:**
- `backend/requi` - возможно незавершенный файл (должен быть `requirements.txt`?)
- `query` - возможно временный файл
- `scripts/servies/` - возможно опечатка (должно быть `services`?)

**Рекомендация:**
- ⚠️ **Проверить вручную** - возможно это ошибки или временные файлы

---

## 📊 Сводная таблица

| Категория | Количество | Статус | Рекомендация |
|-----------|------------|--------|--------------|
| **Архивные файлы** | `scripts/archive/` | ❌ Не используются | Удалить |
| **Тестовые скрипты** | `scripts/test_vb/` (59 файлов) | ⚠️ Только для экспериментов | Оставить скрипты и инструкции, удалить отчеты (13 .md файлов) |
| **Скрипты реорганизации** | 5 файлов | ⚠️ Одноразовые | Переместить в архив |
| **Отчеты** | 4 файла | ⚠️ Исторические | Переместить в архив |
| **Временные файлы** | Несколько | ❌ Не должны быть в репо | Удалить/добавить в .gitignore |
| **Документация (корень)** | ~20 файлов | ⚠️ Проверить актуальность | Проверить вручную |
| **.bat скрипты** | 25 файлов | ⚠️ Часть не используется | Проверить использование |
| **.sh скрипты** | 4 файла | ⚠️ Проверить использование | Проверить вручную |

---

## ✅ Рекомендации по действиям

### Немедленно удалить:

1. **`scripts/archive/`** - явно архивные файлы
   ```bash
   rm -rf scripts/archive
   ```

2. **Временные файлы в корне:**
   ```bash
   rm -f temp_full_data.json test_new_fields.json test_semantic_output.txt query
   ```

3. **Подозрительные файлы:**
   ```bash
   # Проверить и удалить если не нужны:
   rm -f backend/requi
   ```

4. **Отчеты тестирования из `scripts/test_vb/`:**
   
   **Linux/Mac:**
   ```bash
   cd scripts/test_vb
   rm -f *_REPORT.md *_DIAGNOSIS.md *_ANALYSIS.md *_SUCCESS.md *_SOLUTION.md *_FIXED.md *_READY.md
   cd ../..
   ```
   
   **Windows PowerShell:**
   ```powershell
   cd scripts/test_vb
   Remove-Item -Path "*_REPORT.md", "*_DIAGNOSIS.md", "*_ANALYSIS.md", "*_SUCCESS.md", "*_SOLUTION.md", "*_FIXED.md", "*_READY.md" -ErrorAction SilentlyContinue
   cd ../..
   ```
   
   **Или переместить в архив (Windows PowerShell):**
   ```powershell
   New-Item -ItemType Directory -Force -Path "scripts/archive/test_reports" | Out-Null
   cd scripts/test_vb
   Move-Item -Path "*_REPORT.md", "*_DIAGNOSIS.md", "*_ANALYSIS.md", "*_SUCCESS.md", "*_SOLUTION.md", "*_FIXED.md", "*_READY.md" -Destination "../archive/test_reports/" -ErrorAction SilentlyContinue
   cd ../..
   ```

### Переместить в архив:

1. **Скрипты реорганизации:**
   ```bash
   mkdir -p scripts/archive/one_time_scripts
   mv scripts/reorganize_files.py scripts/archive/one_time_scripts/
   mv scripts/update_*.py scripts/archive/one_time_scripts/
   mv scripts/verify_paths.py scripts/archive/one_time_scripts/
   ```

2. **Отчеты:**
   ```bash
   mkdir -p scripts/archive/reports
   mv scripts/*_REPORT.md scripts/archive/reports/
   mv scripts/*_PATHS_*.md scripts/archive/reports/
   ```

3. **Устаревшие .sh скрипты (если не используются):**
   ```bash
   # После проверки:
   mv x-*.sh scripts/archive/
   ```

### Проверить вручную:

1. **Документация в корне проекта** - проверить актуальность каждого файла
2. **Скрипты в `scripts/servies/`** - проверить, используются ли как standalone
3. **.bat скрипты в подпапках** - проверить использование
4. **Данные в `database/`** - проверить, нужны ли в репозитории

### Обновить .gitignore:

```gitignore
# Добавить если еще нет:
artifacts/
temp_*.json
test_*.json
test_*.txt
query
backend/requi
```

---

## 📈 Ожидаемый результат

После очистки:
- ✅ Удалено: ~100+ файлов (архивные, временные, отчеты)
- ✅ Улучшена структура проекта
- ✅ Упрощена навигация
- ✅ Уменьшен размер репозитория

---

## ⚠️ Важные предупреждения

1. **Перед удалением:**
   - Создать backup: `git bundle create backup.bundle --all`
   - Проверить, что важные данные сохранены
   - Убедиться, что удаляемые файлы действительно не используются

2. **Проверка использования:**
   - Использовать `grep` для поиска ссылок на файлы
   - Проверить документацию на упоминания файлов
   - Проверить скрипты запуска

3. **Постепенное удаление:**
   - Не удалять все сразу
   - Удалять по категориям
   - Тестировать после каждого удаления

---

## 🔗 Связанные документы

- [README.md](../README.md) - основная документация проекта
- [docs/README.md](./README.md) - индекс документации

---

**Дата создания:** 2025-01-XX  
**Версия:** 1.0

