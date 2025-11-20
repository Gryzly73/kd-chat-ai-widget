# 🧪 Тестирование YandexGPT скриптов

## ✅ Рекомендуемый порядок тестирования

### 1️⃣ Проверка синтаксиса

```bash
# Компиляция без ошибок
python -m py_compile scripts/yandexgpt/embeddings/generate_embeddings_name_category.py
python -m py_compile scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py
```

---

### 2️⃣ Проверка подключения к Qdrant

```bash
# Запустите Qdrant
docker run -p 6333:6333 qdrant/qdrant

# Или проверьте, что уже запущен
curl http://localhost:6333/health
```

---

### 3️⃣ Генерация эмбеддингов (тест)

```bash
# Минимальный тест - 5 товаров
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --limit 5

# Ожидаемый результат:
# ✅ Подключение к Qdrant установлено
# 🔄 Загружено 5 товаров
# 📦 Генерируем YandexGPT эмбединг...
# ✅ Эмбединг сгенерирован (размер: 256)
# 📥 Загружено в Qdrant
# ✅ Генерация завершена!
```

---

### 4️⃣ Проверка статистики коллекции

```bash
# Смотрим статистику коллекции
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid --stats-only

# Ожидаемый результат:
# ============================================================
# ИНФОРМАЦИЯ О КОЛЛЕКЦИИ YANDEXGPT
# ============================================================
# Название: product_embeddings_yandex
# Количество точек (чанков): 5
# Размер вектора: 256
# Метрика расстояния: Cosine
# Статус: green
```

---

### 5️⃣ Одиночный поиск

```bash
# Поиск товара
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid "салатник" --limit 3

# Ожидаемый результат:
# 🔍 Поиск товаров по запросу: 'салатник'
# 📊 Эмбединг запроса размером 256
# ✅ Найдено 3 товаров
# [PRODUCT] Товар #1 ...
```

---

### 6️⃣ Пакетный поиск

```bash
# Запуск пакетного поиска
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid --batch

# Ожидаемый результат:
# 📦 Пакетный режим YandexGPT: загружаем запросы из scripts/yandexgpt/data/sample_queries.json
# ✅ Загружено 22 запросов
# 🚀 Начинаем пакетный поиск через YandexGPT для 22 запросов...
# [1/22] Поиск: 'запрос1'
# ✅ Найдено X результатов
# ...
# ✅ Результаты сохранены в файл: results/yandex_batch_results_TIMESTAMP.json
```

---

## 🚨 Возможные проблемы и решения

### Проблема 1: "Файл не найден: scripts/yandexgpt/data/sample_queries.json"

**Решение:**
```bash
# Убедитесь, что запускаете из корня проекта
cd C:\Users\Asus\Documents\Job\kd-chat-ai-widget
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid --batch

# Или укажите полный путь
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid --batch --queries-file scripts/yandexgpt/data/sample_queries.json
```

---

### Проблема 2: "Не удалось подключиться к Qdrant"

**Решение:**
```bash
# Запустите Qdrant
docker run -p 6333:6333 qdrant/qdrant

# Или используйте без Qdrant (если поддерживается скриптом)
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category --limit 10
```

---

### Проблема 3: "YANDEX_GPT_API_KEY не настроен"

**Решение:**
```bash
# Добавьте в .env (корневая директория проекта)
YANDEX_GPT_API_KEY=your_key
YANDEX_GPT_FOLDER_ID=your_folder

# Или используйте fallback (Universal Embedding Service)
# Работает автоматически, но с другими размерами векторов
```

---

### Проблема 4: "ModuleNotFoundError: universal_embedding_service"

**Решение:**
```bash
# Путь исправлен автоматически
# Просто запускайте из корня:
python -m scripts.yandexgpt.search.search_products_full_characteristics_hybrid "тест"
```

---

## ✅ Чек-лист тестирования

- [ ] Qdrant запущен (docker run -p 6333:6333 qdrant/qdrant)
- [ ] .env файл настроен (YANDEX_GPT_API_KEY, YANDEX_GPT_FOLDER_ID)
- [ ] Синтаксис файлов корректен (no errors)
- [ ] Тестовая генерация работает (--limit 5)
- [ ] Статистика коллекции отображается (--stats-only)
- [ ] Одиночный поиск работает ("тест")
- [ ] Пакетный поиск работает (--batch)

---

## 📊 Ожидаемые результаты

### После тестовой генерации (5 товаров):

```
✅ Подключение к Qdrant установлено: http://localhost:6333
📊 Найдено 5 товаров в базе данных
📦 Генерируем YandexGPT эмбединг для товара: ...
✅ Эмбединг сгенерирован (размер: 256)
📥 Загружено в Qdrant
✅ Генерация завершена!
📊 Товаров обработано: 5
📊 Чанков создано: 5
⏱️ Время: ~15-30 секунд
```

### После одиночного поиска:

```
🔍 Поиск товаров по запросу: 'тест'
📊 Эмбединг запроса размером 256
✅ Найдено 3 товаров

================================================================================
РЕЗУЛЬТАТЫ ПОИСКА YANDEXGPT
================================================================================
[PRODUCT] Товар #1
   ID товара: 1124
   Название: [название товара]
   Схожесть: 0.85
   ...
```

---

## 🎯 Готово к работе!

После прохождения всех тестов скрипты готовы к production использованию!

