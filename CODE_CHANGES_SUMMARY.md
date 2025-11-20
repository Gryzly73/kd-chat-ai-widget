# Изменения в коде проекта (main → feature_mm_v5)

## 📋 Общая информация

**Период:** от `main` до `feature_mm_v5`

---

## 🔧 Скрипты (scripts/)

### Добавленные скрипты

#### Core модули
- `scripts/core/__init__.py`
- `scripts/core/product_text_structure.py`
- `scripts/core/universal_embedding_service.py`

#### Prompts скрипты
- `scripts/prompts/extraction/`:
  - `__init__.py`
  - `batch_test_scenarios.py`
  - `test_dialog_extraction.py`
  - `text_normalization.py`

#### Services скрипты
- `scripts/servies/`:
  - `batch_search_to_file.py`
  - `batch_search_yandex.py`
  - `export_chunks.py`

#### Test VB скрипты (скрипты тестрования векторных баз, не используются в проекте)
- `scripts/test_vb/` (все Python файлы)


#### Tests скрипты (скрипты тестрования сервисов, не используются в проекте)
- `scripts/tests_scripts/`:

#### Evaluation скрипты (анализ результата поиска, не используются в проекте)
- `scripts/evaluation/` (все файлы в папке):
  
 

#### Utils скрипты 

Назначение:
Экспорт данных — извлечение товаров из БД для генерации эмбеддингов
Загрузка эмбеддингов — загрузка готовых эмбеддингов в Qdrant
Преобразование данных — форматирование и структурирование данных
Трансформация запросов — преобразование пользовательских запросов в структурированный формат

- `scripts/utils/`:
  - `export_products_for_embeddings.py`
  - `improved_query_structure_transformer.py`
  - `reformat_products_json.py`
  - `upload_embeddings_to_qdrant.py`



#### YandexGPT скрипты
- `scripts/yandexgpt/arhive/` архивные файлы, не используемые в production. 
  - `generate_embeddings_name_only.py`
  - `generate_embeddings_yandex.py`
  - `search_products_hybrid.py`

- `scripts/yandexgpt/batch/`: утилиты для тестирования и разработки, не часть production-кода
  - `__init__.py`
  - `batch_test_with_external_characteristics.py`
- `scripts/yandexgpt/database/`:

   # Создать FULLTEXT индексы в MySQL
   python -m scripts.yandexgpt.database.setup_fulltext_index  

   # Проверить коллекции
   python -m scripts.yandexgpt.database.list_collections

   # Очистить старые коллекции перед пересозданием
   python -m scripts.yandexgpt.database.clear_qdrant_collections --all-product-collections   

   # Экспортировать данные для проверки
   python -m scripts.yandexgpt.database.export_vector_db --collection yandex --csv

  - `clear_qdrant_collections.py`
  - `export_vector_db.py`
  - `list_collections.py`
  - `setup_fulltext_index.py`

- `scripts/yandexgpt/embeddings/`:
основные скрипты для генерации эмбеддингов, критически важные для работы системы.
  - `__init__.py`
  - `generate_embeddings_comprehensive.py`
  - `generate_embeddings_context.py`
  - `generate_embeddings_extended.py`
  - `generate_embeddings_full_characteristics.py`
  - `generate_embeddings_name_category.py`
  - `generate_embeddings_name_category_features.py`
  - `generate_embeddings_name_short.py`

- `scripts/yandexgpt/extraction/`:
Это утилиты для подготовки данных, критически важные для создания векторных баз. Они:
Извлекают структурированные характеристики из неструктурированных описаний
Используются для подготовки данных перед генерацией эмбеддингов
Создают данные, которые используются скриптами генерации эмбеддингов
Не работают в реальном времени, запускаются периодически
Production использует уже созданные эмбеддинги в Qdrant, которые были сгенерированы на основе данных, извлеченных этими скриптами.
  - `__init__.py`
  - `analyze_extraction_quality.py`
  - `example_extract_characteristics.py`
  - `extract_product_characteristics.py`

- `scripts/yandexgpt/no_hibrid/`:
утилиты для тестирования и сравнения, которые:
Демонстрируют работу только векторного поиска не используются в проекте
  - `search_products_yandex.py`
  - `search_products_yandex_with_preprocessing.py`

- `scripts/yandexgpt/search/`:

 - `search_products_full_characteristics_hybrid.py` — используется в production через vector_product_service.py как основной механизм гибридного поиска (вектор + BM25) с извлечением полных характеристик товаров.
 Остальные — для тестирования, сравнения и экспериментов
  - `__init__.py`
  - `analyze_search_results.py` — утилита для анализа качества поиска
  - `search_products_full_characteristics.py`  
  - `search_products_hybrid_with_extraction.py`
  - `search_products_hybrid_with_extraction_enhanced.py`
  - `search_products_name_category.py`

- `scripts/yandexgpt/search_products_name_category.py` тестирование простого векторного поиска по name + category, не используется в проекте


#### OpenAI скрипты (не используются в проекте ММ)
- `scripts/openai/` (все Python файлы):
 

#### Other скрипты (не используются в проекте ММ)
- `scripts/others/` (все Python файлы):
  


### Модифицированные скрипты

Нет модифицированных скриптов (все скрипты добавлены)

---

## 📝 Markdown файлы (.md)

### Добавленные MD файлы

#### Документация в корне проекта
- `CHANGELOG.md`
- `PUSH_STRATEGY.md`
- `RELEASE_NOTES.md`

#### Документация в docs/
Документация по работе с проектом — как работает (теория, архитектура)
INDEX.md индекс документации


#### Документация в `scripts/yandexgpt/info/` (все MD файлы) — как использовать (практика, команды):
INDEX.md индекс документации


#### Документация в scripts/prompts/
описание разных тестовых сценариев
INDEX.md индекс документации


#### Документация в tests/
- `tests/EMBEDDINGS_GUIDE.md`
- `tests/QDRANT_GUIDE.md`
- `tests/QUICK_START.md`
- `tests/TESTING_GUIDE.md`

#### Документация в scripts/openai/ (не актуально для проекта)


### Модифицированные MD файлы

- `README.md` (корень проекта)

---

## 🐍 Python файлы (backend/, frontend/, tests/)

### Добавленные Python файлы

#### Backend сервисы
- `backend/app/api/v1/frontend_logs.py`
- `backend/app/services/dialog_extraction/__init__.py`
- `backend/app/services/dialog_extraction/dialog_context.py`
- `backend/app/services/dialog_extraction/dialog_extraction_service.py`
- `backend/app/services/vector_product_service.py`

#### Tests
- `tests/helpers/search_json_files.py`
- `tests/helpers/simple_qdrant_server.py`
- `tests/integration/detailed_test.py`
- `tests/integration/test_db_connection.py`
- `tests/runners/run_classification_with_file_output.py`

### Модифицированные Python файлы

#### Backend API
- `backend/app/api/utils.py`
- `backend/app/api/v1/health.py`
- `backend/app/api/websocket.py`
- `backend/app/api/ws_connection_manager.py`

#### Backend Core
- `backend/app/core/config.py`
- `backend/app/core/logging.py`

#### Backend Database
- `backend/app/database/mysql_connection.py`

#### Backend Main
- `backend/app/main.py`

#### Backend Schemas
- `backend/app/schemas/ai_response.py`
- `backend/app/schemas/chat.py`

#### Backend Services
- `backend/app/services/ai_providers.py`
- `backend/app/services/ai_service.py`
- `backend/app/services/ai_worker.py`

#### Backend Config
- `backend/Dockerfile`
- `backend/requirements.txt`
- `backend/startup.sh`

### Удаленные Python файлы

- `backend/pytest.ini` (перемещен в корень)
- `backend/tests/run_classification_with_file_output.py` (перемещен в tests/runners/)

---

## 💻 JavaScript файлы (frontend/)

### Добавленные JavaScript файлы

- `frontend/src/components/SearchButton.js`
- `frontend/src/utils/frontendLogger.js`

### Модифицированные JavaScript файлы

- `frontend/src/components/ChatWidget.js`
- `frontend/src/components/ChatWindow.js`
- `frontend/src/components/MessageList.js`
- `frontend/src/hooks/useWebSocket.js`
- `frontend/src/styles/theme.js`
- `frontend/src/widget.js`

---

## 📄 JSON файлы

### Добавленные JSON файлы

#### Database эмбеддинги
- `database/embeddings_name_short_20251028_002302.json`
- `database/embeddings_yandex_20251028_003013.json`
- `database/embeddings_yandex_20251029_004142.json`
- `database/embeddings_yandex_20251029_013550.json`
- `database/embeddings_yandex_20251029_014708.json`
- `database/embeddings_yandex_20251029_015641.json`

#### Scripts данные (данные для пакетных тестов)
- `scripts/my_chunks.csv`
- `scripts/openai/sample_queries.json`
- `scripts/prompts/scenarios/` (все JSON файлы в папке):
  - `advanced_test_scenarios.json`
  - `batch_test_dialog.json`
  - `batch_test_scenarios.json`
  - `complex_test_scenarios.json`
  - `example_test_questions.json`
  - `mixed_test_queries.json`
  - `test_exclusions.json`
  - `test_kitchen_decor.json`
  - `test_kitchen_decor_simple.json`
  - `test_negations.json`
  - `test_negations_scenarios.json`
  - `test_scenarios.json`
- `scripts/sample_queries.csv`
- `scripts/sample_queries.json`
- `scripts/test_vb/test_phrases.json`
- `scripts/upload/test_embeddings.json`
- `scripts/yandexgpt/batch/example_characteristics.json`
- `scripts/yandexgpt/data/batch_characteristics.json`
- `scripts/yandexgpt/data/batch_characteristics_from_sample.json`
- `scripts/yandexgpt/data/sample_queries.json`

#### Storage (Qdrant данные)
- `storage/` (вся папка - данные Qdrant коллекций)


## 🔨 Batch/Script файлы (.bat, .sh, .ps1)

### Добавленные Batch файлы

#### Корень проекта
- `QUICK_CHECK.bat`
- `START_PROJECT.bat`
- `check_batch_test_status.bat`
- `check_services.bat`
- `check_services_docker.bat`
- `setup_and_check.bat`
- `start_all_services.bat`
- `start_backend.bat`
- `start_mysql.bat`
- `start_nginx.bat`
- `start_postgresql.bat`
- `start_qdrant.bat`
- `start_simple_server.bat`
- `stop_backend.bat`
- `stop_nginx.bat`

#### Scripts
- `scripts/prompts/run_test_with_log.bat`
- `scripts/prompts/run_test_with_log.ps1`
- `scripts/test_vb/run_deep_pavlov_tests.bat` (неактуально для проекта)
- `scripts/test_vb/run_openai_tests.bat` (неактуально для проекта)
- `scripts/yandexgpt/create_batch_characteristics.bat`
- `scripts/yandexgpt/generate_all_embeddings.bat`
- `scripts/yandexgpt/run_batch_test.bat`

#### Nginx
- `nginx/run_nginx.bat`

### Модифицированные Batch файлы

- `backend/startup.sh`

---

## ⚙️ Конфигурационные файлы

### Добавленные конфигурационные файлы

#### Requirements
- `requirements_embeddings.txt`
- `requirements_qdrant.txt`

#### Nginx
- `nginx/logs/nginx.pid`
- `nginx/mime.types`
- `nginx/nginx.local.conf`

#### Прочие
- `pytest.ini` (перемещен из backend/)
- `query` (файл без расширения)
- `qdrant/qdrant.exe` (исполняемый файл Qdrant)

### Модифицированные конфигурационные файлы

- `.gitignore`
- `docker-compose.yml`
- `frontend/Dockerfile.prod`
- `pytest.ini`

---

## 🌐 HTML файлы

### Добавленные HTML файлы

- `frontend/public/ab-test-demo.html`

### Модифицированные HTML файлы

- `frontend/public/widget-demo.html`

---

## 📦 Прочие файлы

### Добавленные файлы
- `artifacts/` (папка с результатами тестирования)

### Перемещенные файлы (созданы и перенесены созданные тестовые файлы)

- `backend/tests/__init__.py` → `.qdrant-initialized`
- `backend/tests/services/__init__.py` → `qdrant/.qdrant-initialized`
- `backend/tests/conftest.py` → `tests/conftest.py`
- `backend/tests/test_classify_query_real_llm.py` → `tests/integration/test_classify_query_real_llm.py`
- `backend/tests/test_interactive_classification.py` → `tests/integration/test_interactive_classification.py`
- `backend/tests/test_llm_connection.py` → `tests/integration/test_llm_connection.py`
- `backend/tests/test_queries.py` → `tests/integration/test_queries.py`
- `backend/tests/test_single_llm_query.py` → `tests/integration/test_single_llm_query.py`
- `backend/tests/diagnose_api_keys.py` → `tests/runners/diagnose_api_keys.py`
- `backend/tests/run_classification_with_file_output.bat` → `tests/runners/run_classification_with_file_output.bat`
- `backend/tests/run_classify_query_test.py` → `tests/runners/run_classify_query_test.py`
- `backend/tests/validate_api_key.py` → `tests/runners/validate_api_key.py`
- `backend/tests/services/test_ai_service.py` → `tests/unit/test_ai_service.py`
- `backend/tests/test_simple.py` → `tests/unit/test_simple.py`
- `test_classify_query.py` → `tests/integration/test_classify_query.py`
- `run_test.py` → `tests/runners/run_test.py`
- `ENV_SETUP_INSTRUCTIONS.md` → `tests/ENV_SETUP_INSTRUCTIONS.md`
- `FILE_OUTPUT_README.md` → `tests/FILE_OUTPUT_README.md`
- `REAL_LLM_TESTING_README.md` → `tests/REAL_LLM_TESTING_README.md`

---

