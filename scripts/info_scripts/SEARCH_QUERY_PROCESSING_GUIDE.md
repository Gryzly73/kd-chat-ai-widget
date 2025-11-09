# 🔍 Как `scripts/search_products_yandex.py` обрабатывает запрос пользователя

## 📋 **Общая схема обработки:**

```
Пользовательский запрос → Генерация эмбеддинга → Поиск в Qdrant → Форматирование результатов
```

---

## 🎯 **Детальная обработка запроса:**

### **1. Парсинг аргументов командной строки:**
```python
parser = argparse.ArgumentParser(description='Поиск товаров через YandexGPT Embeddings')
parser.add_argument('query', nargs='?', help='Текст для поиска')
parser.add_argument('--limit', type=int, default=10, help='Количество результатов')
parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
parser.add_argument('--stats', action='store_true', help='Показать статистику коллекции')
parser.add_argument('--stats-only', action='store_true', help='Показать только статистику без поиска')
parser.add_argument('--batch', action='store_true', help='Пакетный режим обработки')
parser.add_argument('--queries-file', default='sample_queries.json', help='Файл с запросами для пакетной обработки')
parser.add_argument('--output-file', help='Файл для сохранения результатов')
```

### **2. Инициализация поисковика:**
```python
searcher = YandexGPTProductSearch(qdrant_url=args.qdrant_url)
```

### **3. Проверка подключения к Qdrant:**
```python
if not searcher.test_connection():
    print("[ERROR] Не удалось подключиться к Qdrant")
    return
```

---

## 🔄 **Два режима работы:**

### **A. Одиночный поиск:**
```python
# Проверяем наличие запроса для поиска
if not args.query:
    print("[ERROR] Необходимо указать текст для поиска")
    return

# Выполняем поиск
results = await searcher.search_similar_products(args.query, args.limit)
searcher.format_search_results(results)
```

### **B. Пакетный поиск:**
```python
if args.batch:
    queries = searcher.load_queries_from_file(args.queries_file)
    results = await searcher.run_batch_search(queries, args.limit)
    searcher.save_results_to_file(results, output_file, queries)
```

---

## 🧠 **Генерация эмбеддинга запроса:**

### **Метод `generate_yandex_query_embedding`:**
```python
async def generate_yandex_query_embedding(self, query_text: str) -> List[float]:
    """Генерирует эмбединг для поискового запроса через YandexGPT"""
    
    # 1. Проверяем API ключи
    api_key = os.getenv("YANDEX_GPT_API_KEY")
    folder_id = os.getenv("YANDEX_GPT_FOLDER_ID")
    
    # 2. Формируем запрос к YandexGPT
    model_uri = f"emb://{folder_id}/text-search-doc/latest"
    response = requests.post(
        "https://llm.api.cloud.yandex.net/foundationModels/v1/textEmbedding",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "modelUri": model_uri,
            "text": query_text  # ← ЗДЕСЬ ОБРАБАТЫВАЕТСЯ ЗАПРОС ПОЛЬЗОВАТЕЛЯ
        },
        timeout=30,
        proxies={"http": None, "https": None}
    )
    
    # 3. Извлекаем эмбединг из ответа
    if response.status_code == 200:
        data = response.json()
        embedding_vector = data.get("embedding", [])
        return embedding_vector
    else:
        # 4. Fallback на универсальный сервис
        embedding_result = await self.universal_embedding_service.generate_embedding(query_text)
        return embedding_result.embedding
```

---

## 🔍 **Поиск в векторной базе:**

### **Метод `search_similar_products`:**
```python
async def search_similar_products(self, query_text: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Поиск похожих товаров"""
    
    # 1. Генерируем эмбединг для запроса
    query_embedding = await self.generate_yandex_query_embedding(query_text)
    
    # 2. Формируем запрос к Qdrant
    search_data = {
        "vector": query_embedding,  # ← Эмбединг запроса пользователя
        "limit": limit,
        "with_payload": True
    }
    
    # 3. Выполняем поиск в Qdrant
    response = requests.post(
        f"{self.qdrant_url}/collections/{self.collection_name}/points/search",
        json=search_data,
        timeout=10
    )
    
    # 4. Возвращаем результаты
    if response.status_code == 200:
        response_data = response.json()
        results = response_data.get('result', [])
        return results
    else:
        return []
```

---

## 📊 **Форматирование результатов:**

### **Метод `format_search_results`:**
```python
def format_search_results(self, results: List[Dict[str, Any]]) -> None:
    """Форматированный вывод результатов поиска"""
    
    for i, result in enumerate(results, 1):
        payload = result.get('payload', {})
        score = result.get('score', 0)
        
        print(f"\n[PRODUCT] Товар #{i}")
        print(f"   ID товара: {payload.get('product_id', 'N/A')}")
        print(f"   Поле: {payload.get('field_name', 'N/A')}")
        print(f"   Чанк: {payload.get('chunk_index', 'N/A')}")
        print(f"   Схожесть: {score:.4f}")
        print(f"   Текст: {payload.get('chunk_text', 'N/A')[:100]}...")
        print(f"   Тип эмбединга: {payload.get('embedding_type', 'N/A')}")
        print(f"   Создан: {payload.get('generated_at', 'N/A')}")
```

---

## 🔄 **Полный цикл обработки:**

### **Пример: запрос "салатник"**

1. **Вход:** `python scripts/search_products_yandex.py "салатник" --limit 3`

2. **Парсинг:** `args.query = "салатник"`, `args.limit = 3`

3. **Генерация эмбеддинга:**
   ```python
   # Отправляем "салатник" в YandexGPT
   json = {
       "modelUri": "emb://folder_id/text-search-doc/latest",
       "text": "салатник"  # ← Запрос пользователя
   }
   # Получаем вектор размером 256
   ```

4. **Поиск в Qdrant:**
   ```python
   search_data = {
       "vector": [0.1275634765625, 0.05206298828125, ...],  # 256 измерений
       "limit": 3,
       "with_payload": True
   }
   ```

5. **Результаты:**
   ```
   [PRODUCT] Товар #1
      ID товара: 296
      Поле: name
      Схожесть: 0.8599
      Текст: Салатник Петербург...
   ```

---

## 🎯 **Ключевые особенности обработки:**

### **1. Без предварительной обработки:**
- ❌ **Нет нормализации** текста
- ❌ **Нет лемматизации**
- ❌ **Нет стемминга**
- ✅ **Запрос передается как есть** в YandexGPT

### **2. Семантический поиск:**
- ✅ **YandexGPT понимает** семантику запроса
- ✅ **Находит похожие** по смыслу товары
- ✅ **Не зависит от** точного совпадения слов

### **3. Fallback механизм:**
- ✅ **При ошибке YandexGPT** → универсальный сервис
- ✅ **При ошибке универсального** → hash fallback
- ✅ **Гарантированная работа** в любых условиях

### **4. Гибкость:**
- ✅ **Одиночный поиск** - один запрос
- ✅ **Пакетный поиск** - множество запросов
- ✅ **Сохранение результатов** в файл
- ✅ **Настраиваемые параметры** (limit, URL, etc.)

---

## 🚀 **Примеры использования:**

### **Одиночный поиск:**
```bash
python scripts/search_products_yandex.py "салатник" --limit 5
```

### **Пакетный поиск:**
```bash
python scripts/search_products_yandex.py --batch --queries-file scripts/sample_queries.json --limit 3
```

### **Статистика:**
```bash
python scripts/search_products_yandex.py --stats-only
```

---

## 🎉 **Заключение:**

**Скрипт обрабатывает запрос пользователя следующим образом:**

1. **📝 Парсинг** - извлекает запрос из аргументов командной строки
2. **🧠 Векторизация** - отправляет запрос в YandexGPT для генерации эмбеддинга
3. **🔍 Поиск** - ищет похожие векторы в Qdrant
4. **📊 Форматирование** - выводит результаты в удобном формате
5. **💾 Сохранение** - сохраняет результаты в файл (при пакетном режиме)

**Ключевая особенность:** запрос пользователя передается в YandexGPT **без предварительной обработки**, что позволяет использовать всю мощь семантического понимания языка.
