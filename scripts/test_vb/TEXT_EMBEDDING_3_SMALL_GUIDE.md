# Инструкция по работе с text-embedding-3-small

## 🎯 **Обзор**

`text-embedding-3-small` - это экономичная модель OpenAI с хорошим качеством:
- **Размер вектора:** 1536
- **Стоимость:** $0.00002 за 1K токенов (в 5 раз дешевле ada-002!)
- **Качество:** Хорошее для большинства задач
- **Скорость:** Приемлемая

---

## 🚀 **Быстрый старт**

### **1. Настройка окружения**

Убедитесь, что у вас есть файл `.env` с API ключом:
```env
OPENAI_API_KEY=sk-your-api-key-here
```

### **2. Генерация векторной базы данных**

```bash
# Генерация с загрузкой в Qdrant
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small

# Только файл, без Qdrant
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small --no-qdrant
```

### **3. Поиск в векторной базе**

```bash
# Поиск по запросу (НОВЫЙ СКРИПТ с поддержкой выбора модели)
python scripts/test_vb/search_improved_openai_vectors.py "кот" --model text-embedding-3-small --limit 5

# Интерактивный поиск
python scripts/test_vb/search_improved_openai_vectors.py --model text-embedding-3-small
```

---

## 📋 **Детальная инструкция**

### **Шаг 1: Генерация векторной базы данных**

#### **1.1. Полная генерация (с Qdrant)**
```bash
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small
```

**Что происходит:**
- Генерируются эмбеддинги для 30 русских фраз
- Создается коллекция `openai_vectors_1536` в Qdrant
- Загружаются векторы в Qdrant
- Сохраняется файл `openai_chunks_3_small_YYYYMMDD_HHMMSS.json`

**Пример вывода:**
```
УЛУЧШЕННАЯ ГЕНЕРАЦИЯ ВЕКТОРОВ С OPENAI EMBEDDINGS
============================================================
Модель: text-embedding-3-small
============================================================

[SUCCESS] OpenAI API настроен: text-embedding-3-small (размер вектора: 1536)
[INFO] Загружено фраз: 30
[INFO] Примерная стоимость: $0.0000
[INFO] Генерируем эмбеддинги через OpenAI API (text-embedding-3-small)...

Обрабатываем фразу 1/30: 'Привет, как дела?'
[SUCCESS] Эмбеддинг сгенерирован (размер: 1536)

ФИНАЛЬНАЯ СТАТИСТИКА
==================================================
Модель: text-embedding-3-small
Размер вектора: 1536
Стоимость за 1K токенов: $0.00002
Коллекция: openai_vectors_1536
Всего фраз: 30
Успешных эмбеддингов: 30
Время генерации: 95.67s
Скорость: 0.3 фраз/сек
Точки в Qdrant: 30
Примерная стоимость: $0.0000

[SUCCESS] Генерация завершена!
Файл с чанками: openai_chunks_3_small_20251023_174832.json
Коллекция в Qdrant: openai_vectors_1536
```

#### **1.2. Только файл (без Qdrant)**
```bash
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small --no-qdrant
```

**Используйте когда:**
- Qdrant не запущен
- Нужно только сохранить эмбеддинги в файл
- Тестируете без векторной базы

#### **1.3. Указание URL Qdrant**
```bash
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small --qdrant-url http://localhost:6333
```

#### **1.4. Указание названия коллекции**
```bash
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small --collection my_custom_collection
```

---

### **Шаг 2: Поиск в векторной базе**

#### **2.1. Одиночный поиск**
```bash
python scripts/test_vb/search_openai_vectors.py "кот" --limit 5
```

**Параметры:**
- `"кот"` - запрос для поиска
- `--limit 5` - количество результатов (по умолчанию: 5)

**Пример вывода:**
```
ПОИСК В ТЕСТОВЫХ ВЕКТОРАХ С OPENAI EMBEDDINGS
============================================================
text-embedding-ada-002
============================================================

[INFO] Найдена подходящая коллекция: openai_vectors_1536 (размер: 1536)
[INFO] Поиск похожих фраз для: 'кот'
[SUCCESS] Эмбеддинг сгенерирован (время: 3.512s, размер: 1536)
[SUCCESS] Найдено результатов: 5 (время: 0.023s)

🔍 Результаты поиска для: 'кот'
⏱️ Время: 3.535s (эмбеддинг: 3.512s, Qdrant: 0.023s)
📊 Найдено результатов: 5

1. Кот спит на диване
   Сходство: 0.8234 (отличное)

2. Собака играет во дворе
   Сходство: 0.4567 (среднее)

3. Птица поет в лесу
   Сходство: 0.3456 (низкое)
```

#### **2.2. Поиск с параметрами**
```bash
# Больше результатов
python scripts/test_vb/search_openai_vectors.py "погода" --limit 10

# Минимальный порог сходства
python scripts/test_vb/search_openai_vectors.py "машина" --score-threshold 0.5

# Сохранение результатов
python scripts/test_vb/search_openai_vectors.py "солнце" --save-results

# Указание файла для сохранения
python scripts/test_vb/search_openai_vectors.py "книга" --output-file my_results.json
```

#### **2.3. Интерактивный поиск**
```bash
python scripts/test_vb/search_openai_vectors.py
```

**Режим работы:**
- Вводите запросы для поиска
- Получаете результаты в реальном времени
- Пустая строка для выхода

**Пример сессии:**
```
ПОИСК В ТЕСТОВЫХ ВЕКТОРАХ С OPENAI EMBEDDINGS
============================================================
text-embedding-ada-002
============================================================

Интерактивный режим поиска:
Введите запросы для поиска (пустая строка для выхода)

Запрос: кот
🔍 Результаты поиска для: 'кот'
1. Кот спит на диване
   Сходство: 0.8234 (отличное)

Запрос: погода
🔍 Результаты поиска для: 'погода'
1. Сегодня хорошая погода
   Сходство: 0.8754 (отличное)

Запрос: 
```

---

## 🔧 **Дополнительные команды**

### **Сравнение моделей**
```bash
# Сравнить все модели OpenAI
python scripts/test_vb/compare_openai_models.py --compare

# Тестировать только text-embedding-3-small
python scripts/test_vb/compare_openai_models.py --model text-embedding-3-small
```

### **Быстрый тест**
```bash
# Быстрый тест всех функций
python scripts/test_vb/quick_openai.py quick

# Только генерация
python scripts/test_vb/quick_openai.py generate

# Только поиск
python scripts/test_vb/quick_openai.py search --query "кот"
```

### **Интерактивный режим**
```bash
# Полное интерактивное меню
python scripts/test_vb/run_openai_tests.py
```

---

## 📊 **Параметры командной строки**

### **Генерация векторов:**
```bash
python scripts/test_vb/generate_improved_openai_vectors.py [ОПЦИИ]

ОПЦИИ:
  --model MODEL              Модель OpenAI (по умолчанию: text-embedding-3-small)
  --qdrant-url URL          URL Qdrant сервера (по умолчанию: http://localhost:6333)
  --collection NAME         Название коллекции (автоопределение по умолчанию)
  --no-qdrant              Не загружать в Qdrant, только файл
```

### **Поиск в векторах:**
```bash
python scripts/test_vb/search_openai_vectors.py [ЗАПРОС] [ОПЦИИ]

ОПЦИИ:
  --qdrant-url URL          URL Qdrant сервера
  --collection NAME         Название коллекции
  --limit N                 Количество результатов (по умолчанию: 5)
  --score-threshold FLOAT   Минимальный порог сходства (по умолчанию: 0.0)
  --output-file FILE        Файл для сохранения результатов
  --save-results            Сохранить результаты в файл
```

---

## 💰 **Экономические аспекты**

### **Стоимость text-embedding-3-small:**
- **$0.00002 за 1K токенов**
- **В 5 раз дешевле** text-embedding-ada-002
- **В 6.5 раз дешевле** text-embedding-3-large

### **Примерные расходы:**
- **30 тестовых фраз:** ~$0.0002-0.001
- **1000 запросов:** ~$0.01-0.05
- **10000 запросов:** ~$0.1-0.5

### **Расчет токенов:**
- Примерно 1 токен = 4 символа для русского текста
- Короткие фразы: 5-15 токенов
- Средние фразы: 15-50 токенов

---

## 🐛 **Устранение неполадок**

### **1. Ошибка API ключа**
```
❌ OPENAI_API_KEY не найден в переменных окружения
```
**Решение:** Проверьте файл `.env` и переменную `OPENAI_API_KEY`

### **2. Ошибка подключения к Qdrant**
```
❌ Ошибка подключения к Qdrant: HTTPConnectionPool
```
**Решение:**
- Убедитесь, что Qdrant запущен: `qdrant.exe`
- Проверьте порт: `netstat -an | findstr 6333`
- Используйте `--no-qdrant` для работы только с файлами

### **3. Коллекция не найдена**
```
❌ Ошибка поиска в Qdrant: 404
```
**Решение:**
- Сначала сгенерируйте векторы: `generate_improved_openai_vectors.py`
- Проверьте название коллекции: `--collection openai_vectors_1536`

### **4. Превышение лимитов API**
```
❌ Rate limit exceeded
```
**Решение:**
- Подождите несколько минут
- Увеличьте лимиты в аккаунте OpenAI
- Используйте более дешевую модель

---

## 📁 **Структура файлов**

### **Выходные файлы генерации:**
```
openai_chunks_3_small_20251023_174832.json
├── model_name: "text-embedding-3-small"
├── vector_size: 1536
├── cost_per_1k_tokens: 0.00002
├── collection_name: "openai_vectors_1536"
├── total_chunks: 30
├── estimated_cost: 0.0002
├── generated_at: "2025-10-23T17:48:32"
└── chunks: [
    {
        "id": 0,
        "text": "Привет, как дела?",
        "embedding": [0.1, -0.2, ...],
        "model_name": "text-embedding-3-small",
        "vector_size": 1536,
        "generated_at": "2025-10-23T17:48:32"
    }
]
```

### **Выходные файлы поиска:**
```
openai_search_results_20251023_174832.json
├── model_name: "text-embedding-ada-002"
├── collection_name: "openai_vectors_1536"
├── search_timestamp: "2025-10-23T17:48:32"
├── query: "кот"
├── query_embedding: [0.1, -0.2, ...]
├── success: true
├── total_time: 3.535
├── embedding_time: 3.512
├── qdrant_time: 0.023
└── results: [
    {
        "id": 1,
        "score": 0.8234,
        "payload": {
            "text": "Кот спит на диване",
            "model_name": "text-embedding-3-small",
            "generated_at": "2025-10-23T17:48:32"
        }
    }
]
```

---

## 🎯 **Типичные сценарии использования**

### **Сценарий 1: Быстрый старт**
```bash
# 1. Генерация векторной базы
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small

# 2. Тест поиска
python scripts/test_vb/search_openai_vectors.py "кот"

# 3. Интерактивный поиск
python scripts/test_vb/search_openai_vectors.py
```

### **Сценарий 2: Экономичная работа**
```bash
# 1. Только файл (без Qdrant)
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small --no-qdrant

# 2. Поиск с сохранением результатов
python scripts/test_vb/search_openai_vectors.py "погода" --save-results --limit 10
```

### **Сценарий 3: Производственное использование**
```bash
# 1. Генерация с кастомной коллекцией
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small --collection production_vectors

# 2. Поиск с высоким порогом сходства
python scripts/test_vb/search_openai_vectors.py "машина" --score-threshold 0.7 --limit 5
```

---

## 📈 **Мониторинг и оптимизация**

### **Отслеживание метрик:**
- **Время генерации** эмбеддингов
- **Качество сходства** результатов поиска
- **Стоимость** API запросов
- **Производительность** Qdrant

### **Оптимизация:**
- **Кэширование** часто используемых эмбеддингов
- **Батчевая обработка** запросов
- **Настройка лимитов** расходов
- **Мониторинг** использования API

---

## 🎉 **Заключение**

**`text-embedding-3-small` - отличный выбор для экономичной работы с высоким качеством!**

**Преимущества:**
- ✅ **В 5 раз дешевле** ada-002
- ✅ **Хорошее качество** для большинства задач
- ✅ **Стабильная работа** с русскими текстами
- ✅ **Простая интеграция** в существующие системы

**Готово к использованию!** 🚀
