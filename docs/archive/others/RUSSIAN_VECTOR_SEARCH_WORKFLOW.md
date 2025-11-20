# 🔍 ОПИСАНИЕ РАБОТЫ СКРИПТА `russian_vector_search.py`

## 📋 **НАЗНАЧЕНИЕ СКРИПТА**

Скрипт `russian_vector_search.py` предназначен для **семантического поиска товаров** по векторной базе данных Qdrant, используя тот же метод векторизации, что и в `generate_russian_embeddings.py`.

---

## 🏗️ **АРХИТЕКТУРА СКРИПТА**

### **Основные компоненты:**

1. **`SearchResult`** - dataclass для результатов поиска
2. **`RussianEmbeddingService`** - сервис генерации эмбеддингов
3. **`YandexGPTQueryTransformer`** - трансформер запросов (отключен)
4. **`RussianVectorSearch`** - основной класс поиска

---

## 🔧 **КЛЮЧЕВЫЕ ИЗМЕНЕНИЯ В КОДЕ**

### **1. Упрощение шаблона запроса:**
```python
# БЫЛО:
self.template = "Наименование товара - {name}, описание товара - {description}"

# СТАЛО:
self.template = "{name}"
```

### **2. Отключение YandexGPT трансформера:**
```python
# БЫЛО:
self.yandex_transformer = YandexGPTQueryTransformer()

# СТАЛО:
# self.yandex_transformer = YandexGPTQueryTransformer()
```

---

## 🚀 **АЛГОРИТМ РАБОТЫ СКРИПТА**

### **Этап 1: Инициализация**
```python
def __init__(self, qdrant_url: str = "http://localhost:6333"):
    self.qdrant_url = qdrant_url.rstrip('/')
    self.collection_name = "product_embeddings"
    
    # Инициализируем сервисы
    self.embedding_service = RussianEmbeddingService()
    # self.yandex_transformer = YandexGPTQueryTransformer()  # ОТКЛЮЧЕН
```

**Что происходит:**
- Подключение к Qdrant серверу
- Инициализация сервиса эмбеддингов
- Загрузка модели `cointegrated/rubert-tiny2`
- Настройка статистики

### **Этап 2: Проверка подключений**
```python
def test_qdrant_connection(self) -> bool:
    response = requests.get(f"{self.qdrant_url}/collections", timeout=5)
    return response.status_code == 200
```

**Что происходит:**
- Проверка доступности Qdrant сервера
- Получение информации о коллекции
- Валидация размера вектора (312 для rubert-tiny2)

### **Этап 3: Преобразование запроса (УПРОЩЕНО)**
```python
async def transform_query(self, user_query: str, use_yandex: bool = True) -> str:
    # YandexGPT ОТКЛЮЧЕН, поэтому всегда используется fallback
    structured_query = self.yandex_transformer.template.format(
        name=user_query,  # Просто используем оригинальный запрос
        description=f"Товар по запросу: {user_query}"
    )
    return structured_query
```

**Что происходит:**
- **YandexGPT отключен**, поэтому запрос не обрабатывается
- Используется **упрощенный шаблон** `"{name}"`
- Запрос передается **как есть** без семантической обработки

### **Этап 4: Генерация эмбеддинга**
```python
async def generate_query_embedding(self, query_text: str) -> Optional[List[float]]:
    embedding_vector = self.embedding_service.generate_embedding(query_text)
    
    # Определяем тип эмбеддинга
    embedding_type = self.embedding_service.get_embedding_type(embedding_vector)
    
    return embedding_vector
```

**Что происходит:**
- Генерация эмбеддинга через **Sentence Transformers** (`rubert-tiny2`)
- Размер вектора: **312 измерений**
- Fallback на **Hash метод** при ошибках (1536 измерений)
- Определение типа эмбеддинга

### **Этап 5: Поиск в Qdrant**
```python
async def search_in_qdrant(self, query_embedding: List[float], limit: int = 5) -> List[SearchResult]:
    search_payload = {
        "vector": query_embedding,
        "limit": limit,
        "with_payload": True,
        "score_threshold": score_threshold
    }
    
    response = requests.post(
        f"{self.qdrant_url}/collections/{self.collection_name}/points/search",
        json=search_payload,
        timeout=10
    )
```

**Что происходит:**
- Отправка вектора запроса в Qdrant
- Поиск **наиболее похожих** векторов по **Cosine similarity**
- Получение результатов с **payload** (название, описание товара)
- Парсинг результатов и извлечение данных

### **Этап 6: Обработка результатов**
```python
def format_search_results(self, results: List[SearchResult], original_query: str) -> str:
    for i, result in enumerate(results, 1):
        output.append(f"\n{i}. 🏷️  {result.title}")
        output.append(f"   📝 Описание: {result.description[:200]}...")
        output.append(f"   📊 Релевантность: {result.score:.4f}")
```

**Что происходит:**
- Форматирование результатов для вывода
- Извлечение названия и описания из `chunk_text`
- Отображение релевантности (score)
- Сохранение в файл (опционально)

---

## 🔄 **ПОЛНЫЙ ЦИКЛ ПОИСКА**

### **Пример выполнения:**
```bash
python -m scripts.russian_vector_search "носок" --limit 3
```

### **Пошаговый процесс:**

1. **Инициализация:**
   ```
   🔄 Загружаем модель: cointegrated/rubert-tiny2
   ✅ Модель загружена: cointegrated/rubert-tiny2
   ✅ Подключение к Qdrant установлено: http://localhost:6333
   ```

2. **Преобразование запроса:**
   ```
   🔄 Преобразование запроса: 'носок'
   ⚠️ Используем fallback преобразование
   ```

3. **Генерация эмбеддинга:**
   ```
   ✅ Sentence Transformers эмбеддинг сгенерирован (размер: 312)
   ✅ Эмбеддинг запроса сгенерирован (тип: sentence_transformer, время: 0.020s)
   ```

4. **Поиск в Qdrant:**
   ```
   ✅ Найдено 3 результатов в Qdrant (время: 2.062s)
   ```

5. **Результаты:**
   ```
   1. 🏷️  Набор стопок Бистро
      📝 Описание: Смех, дружеские разговоры...
      📊 Релевантность: 0.8301
   ```

---

## 📊 **СТАТИСТИКА И МОНИТОРИНГ**

### **Собираемые метрики:**
```python
self.stats = {
    'total_searches': 0,           # Общее количество поисков
    'yandex_transformations': 0,   # YandexGPT преобразования (отключены)
    'fallback_transformations': 0, # Fallback преобразования
    'successful_searches': 0,      # Успешные поиски
    'failed_searches': 0,          # Неудачные поиски
    'total_time': 0,               # Общее время
    'yandex_time': 0,              # Время YandexGPT (не используется)
    'embedding_time': 0,           # Время генерации эмбеддинга
    'qdrant_time': 0               # Время поиска в Qdrant
}
```

### **Вывод статистики:**
```
📊 СТАТИСТИКА ПОИСКА
============================================================
🔍 Всего поисков: 1
✅ Успешных: 1
❌ Неудачных: 0
🤖 YandexGPT преобразований: 0
🔄 Fallback преобразований: 1
⏱️  Среднее время поиска: 8.010s
🧠 Среднее время эмбеддинга: 0.020s
🗄️  Среднее время Qdrant: 2.062s
```

---

## 🎯 **РЕЖИМЫ РАБОТЫ**

### **1. Одиночный поиск:**
```bash
python -m scripts.russian_vector_search "носок" --limit 5
```

### **2. Пакетный поиск:**
```bash
python -m scripts.russian_vector_search --batch --queries-file sample_queries.json
```

### **3. Сохранение результатов:**
```bash
python -m scripts.russian_vector_search "носок" --save-results --output-format json
```

---

## ⚙️ **ПАРАМЕТРЫ КОМАНДНОЙ СТРОКИ**

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `query` | Поисковый запрос | - |
| `--limit` | Количество результатов | 5 |
| `--score-threshold` | Минимальный порог релевантности | 0.0 |
| `--qdrant-url` | URL Qdrant сервера | http://localhost:6333 |
| `--batch` | Пакетный режим | False |
| `--queries-file` | Файл с запросами | sample_queries.json |
| `--output-file` | Файл для сохранения | - |
| `--output-format` | Формат вывода (json/csv/txt) | json |
| `--save-results` | Автосохранение результатов | False |

---

## 🔍 **ОСОБЕННОСТИ ПОСЛЕ ИЗМЕНЕНИЙ**

### **✅ Упрощения:**
1. **YandexGPT отключен** - нет семантической обработки запросов
2. **Шаблон упрощен** - используется только название товара
3. **Быстрее выполнение** - нет задержек на API вызовы

### **⚠️ Ограничения:**
1. **Меньше точность** - нет семантического понимания запросов
2. **Простой поиск** - только по названию товара
3. **Нет контекста** - не учитывается описание товара

### **🎯 Результат:**
- **Быстрый поиск** по векторной базе
- **Прямое сопоставление** запроса с названиями товаров
- **Высокая производительность** без внешних API

---

## 🎉 **ЗАКЛЮЧЕНИЕ**

**Скрипт `russian_vector_search.py` работает как упрощенная система семантического поиска:**

1. **Принимает** пользовательский запрос
2. **Генерирует** эмбеддинг через Sentence Transformers
3. **Ищет** похожие товары в Qdrant
4. **Возвращает** релевантные результаты с рейтингом

**После изменений система стала проще и быстрее, но потеряла в точности семантического понимания запросов.**
