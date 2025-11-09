# 🔍 Описание гибридного поиска в search_products_hybrid_with_extraction.py

## 📋 Общая схема

```
Пользовательский запрос: "найди пижаму"
         ↓
[1. ИЗВЛЕЧЕНИЕ через YandexGPT]
         ↓
    "пижама" (извлеченное название)
         ↓
    ╔═══════════════════════════════╗
    ║  ГИБРИДНЫЙ ПОИСК              ║
    ╠═══════════════════════════════╣
    ║                               ║
    ║  [2. ВЕКТОРНЫЙ ПОИСК]         ║
    ║  (Qdrant + YandexGPT Embed)   ║
    ║       ↓                       ║
    ║  Эмбеддинг "пижама"           ║
    ║       ↓                       ║
    ║  Поиск в product_embeddings_* ║
    ║       ↓                       ║
    ║  Результаты с vector_score    ║
    ║                               ║
    ║  [3. BM25 ПОИСК]              ║
    ║  (MySQL FULLTEXT)             ║
    ║       ↓                       ║
    ║  MATCH(name, short, text)     ║
    ║  AGAINST("пижама")            ║
    ║       ↓                       ║
    ║  Результаты с bm25_score      ║
    ╚═══════════════════════════════╝
         ↓
[4. ОБЪЕДИНЕНИЕ с весами]
         ↓
combined_score = 0.7 × vector_score + 0.3 × bm25_score
         ↓
[5. ДЕДУПЛИКАЦИЯ]
         ↓
Возвращаем уникальные товары
```

---

## 🔄 Подробное описание этапов

### 1️⃣ Извлечение названия товара (строки 80-185)

**Метод:** `extract_product_name(query: str) -> tuple[str, str]`

**Что делает:**
- Использует YandexGPT LLM для извлечения названия и характеристик
- Убирает служебные слова ("найди", "покажи", "где")
- Возвращает кортеж: `(название, характеристики)`

**Примеры:**
```
"найди пижаму" → ("пижама", "")
"покажи красный костюм" → ("костюм", "красный")
```

---

### 2️⃣ Векторный поиск (строки 173-222)

**Метод:** `vector_search(query: str, limit: int) -> List[Dict]`

**Что делает:**
1. Генерирует эмбеддинг для извлеченного названия через YandexGPT (256D)
2. Ищет похожие товары в Qdrant коллекции
3. Возвращает топ-K результатов с `vector_score`

**Коллекция:** `product_embeddings_yandex` (или `name_short`, `name_only`)

**Алгоритм:** Cosine similarity

**Результат:**
```json
{
  "vector_score": 0.85,
  "payload": {
    "product_id": 902,
    "product_name": "Пижама женская Елена"
  }
}
```

---

### 3️⃣ BM25 поиск (строки 224-263)

**Метод:** `bm25_search(query: str, limit: int) -> List[Dict]`

**Что делает:**
1. Выполняет MySQL FULLTEXT поиск
2. Ищет в полях `name`, `short`, `text`
3. Возвращает результаты с `bm25_score`

**SQL запрос (строка 176-187):**
```sql
SELECT 
    id, name, short, text,
    MATCH(name, short, text) AGAINST(%s IN NATURAL LANGUAGE MODE) AS bm25_score
FROM catalog
WHERE MATCH(name, short, text) AGAINST(%s IN NATURAL LANGUAGE MODE)
ORDER BY bm25_score DESC
LIMIT %s
```

**Результат:**
```json
{
  "id": 902,
  "name": "Пижама женская Елена",
  "bm25_score": 2.0849
}
```

---

### 4️⃣ Объединение результатов (строки 265-327)

**Метод:** `merge_results(vector_results, bm25_results, limit) -> List[Dict]`

**Что делает:**
1. Объединяет результаты двух поисков
2. Вычисляет комбинированный score:
   ```python
   combined_score = vector_weight × vector_score + bm25_weight × bm25_score
   ```
3. Сортирует по `combined_score` в порядке убывания

**Веса по умолчанию:**
- `vector_weight = 0.7` (70%)
- `bm25_weight = 0.3` (30%)

**Стратегия объединения (строка 268-288):**
```python
# Добавляем векторные результаты
for item in vector_results:
    product_id = payload.get('product_id')
    hybrid_scores[product_id] = {
        'vector_score': item.get('score', 0),
        'bm25_score': 0,  # Пока нет в BM25
        'combined_score': 0.7 * item.get('score', 0)  # Только векторный
    }

# Добавляем BM25 результаты
for item in bm25_results:
    product_id = item.get('id')
    bm25_score = item.get('bm25_score', 0)
    
    if product_id in hybrid_scores:
        # Товар есть в обоих списках - объединяем
        hybrid_scores[product_id]['bm25_score'] = bm25_score
        hybrid_scores[product_id]['combined_score'] += 0.3 * bm25_score
    else:
        # Товар только в BM25
        hybrid_scores[product_id] = {
            'vector_score': 0,
            'bm25_score': bm25_score,
            'combined_score': 0.3 * bm25_score
        }
```

---

### 5️⃣ Дедупликация (строки 319-343)

**Что делает:**
1. Убирает дубликаты по `product_id`
2. Сортирует по `combined_score`
3. Ограничивает результат до `limit` товаров

**Код (строки 319-343):**
```python
# Дедупликация: возвращаем только уникальные product_id
seen_product_ids = set()
results = []
for product_id, scores in sorted_results[:limit * 2]:
    if product_id not in seen_product_ids:
        seen_product_ids.add(product_id)
        result = {
            'product_id': product_id,
            'vector_score': scores['vector_score'],
            'bm25_score': scores['bm25_score'],
            'combined_score': scores['combined_score'],
            'payload': scores['product_data']
        }
        results.append(result)
        
        if len(results) >= limit:
            break
```

---

## ⚖️ Преимущества гибридного поиска

### Векторный поиск (70%)
✅ Семантическая близость  
✅ Понимает синонимы  
✅ Работает с контекстом  

### BM25 поиск (30%)
✅ Точное совпадение ключевых слов  
✅ Быстрый (индексированный)  
✅ Учитывает частоту слов  

### Комбинация
✅ **Высокая точность**: учитывает и смысл, и ключевые слова  
✅ **Устойчивость**: работает даже если один из методов не сработал  
✅ **Адаптивность**: можно регулировать веса  

---

## 📊 Пример работы

### Запрос: "найди пижаму"

**Извлечение:**
- Название: "пижама"
- Характеристики: ""

**Векторный поиск:**
```
1. Пижама женская Елена (vector_score: 0.85)
2. Пижама женская Татьяна (vector_score: 0.82)
3. Костюм женский (vector_score: 0.76)
```

**BM25 поиск:**
```
1. Пижама женская Елена (bm25_score: 2.08)
2. Пижама женская Татьяна (bm25_score: 2.05)
3. Костюм женский (bm25_score: 1.50)
```

**Объединение (веса 0.7/0.3):**
```
combined_score = 0.7 × vector_score + 0.3 × bm25_score

1. Пижама женская Елена: 0.7×0.85 + 0.3×2.08 = 0.595 + 0.624 = 1.219
2. Пижама женская Татьяна: 0.7×0.82 + 0.3×2.05 = 0.574 + 0.615 = 1.189
3. Костюм женский: 0.7×0.76 + 0.3×1.50 = 0.532 + 0.45 = 0.982
```

**Результат:** Пижамы в топе! ✅

---

## 🎯 Итоговый формат результатов

```json
{
  "original_query": "найди пижаму",
  "extracted_name": "пижама",
  "characteristics": "",
  "results_count": 4,
  "results": [
    {
      "product_id": 902,
      "vector_score": 0.85,
      "bm25_score": 2.08,
      "combined_score": 1.219,
      "payload": {
        "product_id": 902,
        "product_name": "Пижама женская Елена",
        "product_short": "...",
        "description": "..."
      }
    }
  ]
}
```

---

## ✅ Ключевые особенности

1. **Извлечение сути запроса** - убирает "лишние" слова
2. **Комбинация двух методов** - векторный + BM25
3. **Настраиваемые веса** - можно изменить важность методов
4. **Дедупликация** - возвращает уникальные товары
5. **Поддержка коллекций** - работает с разными векторными базами

_Дата: 2024_

