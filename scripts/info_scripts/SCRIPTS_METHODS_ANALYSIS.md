# 📊 **АНАЛИЗ СКРИПТОВ: МЕТОДЫ ГЕНЕРАЦИИ И ПОИСКА**

## 🎯 **СКРИПТЫ ГЕНЕРАЦИИ ВЕКТОРНОЙ БАЗЫ**

### **1. `generate_embeddings_qdrant.py`** ⭐ **ОСНОВНОЙ**
- **Метод генерации:** `UniversalEmbeddingService` (приоритет: Sentence Transformers → OpenAI → YandexGPT → Hash Fallback)
- **Модель:** `cointegrated/rubert-tiny2` (312 измерений)
- **Векторная БД:** Qdrant (Cosine distance)
- **Источник данных:** MySQL (таблица `products`)
- **Особенности:** 
  - Автоматический выбор лучшего метода
  - Fallback на hash-based эмбеддинги
  - Параллельная обработка
  - Детальная статистика

### **2. `generate_embeddings_yandex.py`** 🔥 **YANDEXGPT**
- **Метод генерации:** YandexGPT Embeddings API (с fallback на UniversalEmbeddingService)
- **Модель:** `text-search-doc` (YandexGPT)
- **Векторная БД:** Qdrant (Cosine distance)
- **Источник данных:** MySQL (таблица `products`)
- **Особенности:**
  - Прямой вызов YandexGPT API
  - Fallback на Sentence Transformers при ошибках
  - Специальная коллекция `product_embeddings_yandex`

### **3. `generate_russian_embeddings.py`** 🇷🇺 **РУССКИЕ ЭМБЕДДИНГИ**
- **Метод генерации:** Sentence Transformers (специализированный для русского)
- **Модель:** `cointegrated/rubert-tiny2`
- **Векторная БД:** Только файлы JSON (без Qdrant)
- **Источник данных:** MySQL (таблица `products`)
- **Особенности:**
  - Оптимизирован для русского языка
  - Сохранение в JSON файлы
  - Детальная обработка текста

### **4. `generate_embeddings_v2.py`** 📁 **АЛЬТЕРНАТИВНЫЙ**
- **Метод генерации:** Hash-based псевдо-эмбеддинги
- **Модель:** SHA-256 hash → float conversion
- **Векторная БД:** Только файлы JSON
- **Источник данных:** MySQL (таблица `products`)
- **Особенности:**
  - Простой hash-based метод
  - Быстрая генерация
  - Низкое качество семантического поиска

---

## 🔍 **СКРИПТЫ ПОИСКА ПО ВЕКТОРНОЙ БАЗЕ**

### **1. `search_products_qdrant.py`** ⭐ **ОСНОВНОЙ**
- **Метод генерации запроса:** `UniversalEmbeddingService`
- **Модель:** `cointegrated/rubert-tiny2` (312 измерений)
- **Векторная БД:** Qdrant (Cosine similarity)
- **Коллекция:** `product_embeddings`
- **Особенности:**
  - Автоматический выбор метода эмбеддинга
  - Fallback на hash-based при ошибках
  - Детальная статистика поиска

### **2. `search_products_yandex.py`** 🔥 **YANDEXGPT**
- **Метод генерации запроса:** YandexGPT Embeddings API (с fallback)
- **Модель:** `text-search-doc` (YandexGPT)
- **Векторная БД:** Qdrant (Cosine similarity)
- **Коллекция:** `product_embeddings_yandex`
- **Особенности:**
  - Прямой вызов YandexGPT API
  - Fallback на UniversalEmbeddingService
  - Специализированная коллекция

### **3. `search_products_qdrant_batch.py`** 📦 **ПАКЕТНЫЙ**
- **Метод генерации запроса:** `AIService.generate_embedding()` (YandexGPT)
- **Модель:** YandexGPT (с fallback на hash-based)
- **Векторная БД:** Qdrant (Cosine similarity)
- **Коллекция:** `product_embeddings`
- **Особенности:**
  - Пакетная обработка запросов
  - Параллельное выполнение
  - Детальные метрики производительности

### **4. `precomputed_vector_search.py`** 📄 **ПРЕДВЫЧИСЛЕННЫЕ**
- **Метод генерации запроса:** Текстовое сходство (Jaccard coefficient)
- **Модель:** Поиск наиболее похожего предвычисленного эмбеддинга
- **Векторная БД:** Qdrant (Cosine similarity)
- **Коллекция:** `product_embeddings`
- **Особенности:**
  - Использует существующие эмбеддинги
  - Не требует AI сервиса для запросов
  - Быстрый поиск

### **5. `vector_search.py`** 🎯 **ПРЯМОЙ**
- **Метод генерации запроса:** `AIService.generate_embedding()` (YandexGPT)
- **Модель:** YandexGPT (с fallback на hash-based)
- **Векторная БД:** Qdrant (Cosine similarity)
- **Коллекция:** `product_embeddings`
- **Особенности:**
  - Прямое использование AI сервиса
  - Fallback на псевдо-эмбеддинги
  - Простая архитектура

### **6. `optimized_vector_search.py`** ⚡ **ОПТИМИЗИРОВАННЫЙ**
- **Метод генерации запроса:** `AIService.generate_embedding()` (YandexGPT)
- **Модель:** YandexGPT (с fallback на hash-based)
- **Векторная БД:** Qdrant (Cosine similarity)
- **Коллекция:** `product_embeddings`
- **Особенности:**
  - Оптимизированная производительность
  - Детальные метрики времени
  - Консистентность с генерацией

---

## 📦 **СКРИПТЫ ПАКЕТНОГО ПОИСКА**

### **1. `batch_search_to_file.py`** 📝 **ОСНОВНОЙ ПАКЕТНЫЙ**
- **Метод генерации запроса:** `UniversalEmbeddingService`
- **Модель:** `cointegrated/rubert-tiny2` (312 измерений)
- **Векторная БД:** Qdrant (Cosine similarity)
- **Коллекция:** `product_embeddings`
- **Особенности:**
  - Загрузка запросов из файлов (JSON/CSV/TXT)
  - Сохранение результатов в файлы
  - Детальная статистика

### **2. `batch_search_yandex.py`** 🔥 **YANDEXGPT ПАКЕТНЫЙ**
- **Метод генерации запроса:** YandexGPT Embeddings API (с fallback)
- **Модель:** `text-search-doc` (YandexGPT)
- **Векторная БД:** Qdrant (Cosine similarity)
- **Коллекция:** `product_embeddings_yandex`
- **Особенности:**
  - Специализирован для YandexGPT
  - Fallback на UniversalEmbeddingService
  - Пакетная обработка

---

## 🔄 **ГИБРИДНЫЕ И СПЕЦИАЛЬНЫЕ СКРИПТЫ**

### **1. `hybrid_semantic_search.py`** 🔀 **ГИБРИДНЫЙ**
- **Метод генерации запроса:** Sentence Transformers + Keyword matching
- **Модель:** `cointegrated/rubert-tiny2` + TF-IDF
- **Векторная БД:** Qdrant (Cosine similarity) + Text matching
- **Коллекция:** `product_embeddings`
- **Особенности:**
  - Комбинация семантического и ключевого поиска
  - Взвешенное ранжирование результатов
  - Высокое качество поиска

### **2. `simple_hybrid_search.py`** 🔀 **ПРОСТОЙ ГИБРИДНЫЙ**
- **Метод генерации запроса:** Sentence Transformers + Text similarity
- **Модель:** `cointegrated/rubert-tiny2` + Jaccard coefficient
- **Векторная БД:** Qdrant (Cosine similarity) + Text matching
- **Коллекция:** `product_embeddings`
- **Особенности:**
  - Упрощенная гибридная логика
  - Быстрое выполнение
  - Хорошее качество результатов

---

## 🧪 **ТЕСТОВЫЕ И УТИЛИТАРНЫЕ СКРИПТЫ**

### **1. `universal_embedding_service.py`** 🛠️ **УНИВЕРСАЛЬНЫЙ СЕРВИС**
- **Поддерживаемые методы:**
  - Sentence Transformers (`cointegrated/rubert-tiny2`)
  - OpenAI Embeddings (`text-embedding-ada-002`)
  - YandexGPT Embeddings (`text-search-doc`)
  - Hash Fallback (SHA-256 → float)
- **Особенности:**
  - Автоматический выбор лучшего метода
  - Fallback механизмы
  - Конфигурация для Qdrant

### **2. `export_chunks.py`** 📤 **ЭКСПОРТ**
- **Метод:** Только чтение из Qdrant
- **Векторная БД:** Qdrant (любая коллекция)
- **Особенности:**
  - Экспорт в JSON/CSV/TXT
  - Пагинация
  - Предпросмотр данных

### **3. `simple_qdrant_server.py`** 🖥️ **MOCK СЕРВЕР**
- **Метод:** Mock Qdrant API
- **Особенности:**
  - Локальный тестовый сервер
  - Простая реализация API
  - Для разработки и тестирования

### **4. `load_embeddings_to_mock.py`** 📥 **ЗАГРУЗКА В MOCK**
- **Метод:** Загрузка из JSON файлов
- **Векторная БД:** Mock Qdrant сервер
- **Особенности:**
  - Загрузка предвычисленных эмбеддингов
  - Тестирование без AI сервисов

---

## 📊 **ТЕСТЫ ПРОИЗВОДИТЕЛЬНОСТИ**

### **1. `performance_test_qdrant.py`** ⚡ **ПОЛНЫЙ ТЕСТ**
- **Метод:** Различные конфигурации поиска
- **Векторная БД:** Qdrant
- **Особенности:**
  - Тестирование разных параметров
  - Генерация графиков
  - Детальный анализ

### **2. `quick_performance_test.py`** ⚡ **БЫСТРЫЙ ТЕСТ**
- **Метод:** Базовые тесты производительности
- **Векторная БД:** Qdrant
- **Особенности:**
  - Быстрая проверка
  - Основные метрики

---

## 🎯 **РЕКОМЕНДАЦИИ ПО ИСПОЛЬЗОВАНИЮ**

### **Для генерации векторной базы:**
1. **Основной:** `generate_embeddings_qdrant.py` (Sentence Transformers)
2. **YandexGPT:** `generate_embeddings_yandex.py` (если есть API ключи)
3. **Русский текст:** `generate_russian_embeddings.py` (специализированный)

### **Для поиска:**
1. **Одиночный поиск:** `search_products_qdrant.py`
2. **Пакетный поиск:** `batch_search_to_file.py`
3. **YandexGPT поиск:** `search_products_yandex.py`
4. **Гибридный поиск:** `hybrid_semantic_search.py`

### **Для тестирования:**
1. **Производительность:** `quick_performance_test.py`
2. **API тесты:** `test_yandex_api.py`
3. **Интерактивное:** `interactive_test.py`

---

## 📈 **СРАВНЕНИЕ МЕТОДОВ**

| Метод | Качество | Скорость | Требования | Размер вектора |
|-------|----------|----------|------------|----------------|
| **Sentence Transformers** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | Локально | 312 |
| **YandexGPT** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | API ключи | 1536 |
| **OpenAI** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | API ключи | 1536 |
| **Hash Fallback** | ⭐⭐ | ⭐⭐⭐⭐⭐ | Нет | 1536 |

**Лучший выбор:** Sentence Transformers для русского языка (баланс качества и производительности)
