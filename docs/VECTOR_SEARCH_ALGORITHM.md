# 🔍 Алгоритм векторного поиска (Vector Search)

## 📋 Общая схема

Векторный поиск используется в правом чате на странице A/B тестирования ([`frontend/public/ab-test-demo.html`](../frontend/public/ab-test-demo.html)) для сессий с суффиксом `_vector` в `session_id`.

---

## 🔗 Цепочка вызовов функций

### 1️⃣ **Точка входа: WebSocket Handler**
**Файл:** [`backend/app/api/websocket.py`](../backend/app/api/websocket.py) (строки 34-64)

```python
websocket_handler(websocket, session_id, db)
  ↓
  # Определение режима поиска по session_id
  if session_id.endswith("_vector"):
      search_mode = "vector"
  ↓
  _run_ai_task(messages_for_ai)
    ↓
    generate_and_persist_ai(..., search_mode="vector")
```

**Ключевой момент:** Режим поиска определяется по суффиксу `session_id`:
- `*_vector` → `search_mode = "vector"`
- `*_mysql` → `search_mode = "mysql"`

---

### 2️⃣ **Классификация намерения и обработка**
**Файл:** [`backend/app/services/ai_worker.py`](../backend/app/services/ai_worker.py) (строки 461-580)

```python
generate_and_persist_ai(..., search_mode="vector")
  ↓
  # Шаг 1: Классификация намерения пользователя
  classifier_result = await ai_service.classify_query(messages_for_ai, prompts.class_prompt)
  ↓
  # Шаг 2: Обработка в зависимости от намерения
  handler = AIRequestHandler(..., search_mode="vector")
  ↓
  if intent == "search_products":
      full_response = await handler.handle_search_products(slots)
  ↓
  # Шаг 3: Извлечение products_query из ответа AI
  ai_text_response, products_query, navigation_info, product_cards = _normalize_full_response(full_response)
  ↓
  # Шаг 4: Выполнение поиска товаров
  if products_query and mysql_db_provider:
      product_cards, search_time, vector_score, bm25_score = await handler.perform_product_search(
          products_query, mysql_db_provider
      )
```

---

### 3️⃣ **Выбор метода поиска**
**Файл:** [`backend/app/services/ai_worker.py`](../backend/app/services/ai_worker.py) → функция `perform_product_search()` (строки 345-458)

```python
perform_product_search(products_query, mysql_db_provider)
  ↓
  if self.search_mode == "vector":
      # ВЕКТОРНЫЙ ПОИСК
      from app.services.vector_product_service import vector_product_service
      ↓
      product_cards, search_time, vector_score, bm25_score = await vector_product_service.search_products(
          products_query, mysql_db_provider
      )
      ↓
      # Fallback: если векторный поиск не вернул результатов
      if not product_cards:
          # Переключение на MySQL поиск
          product_cards = await self.product_service.search_products(mysql_db, products_query)
  else:
      # MySQL ПОИСК (обычный режим)
      product_cards = await self.product_service.search_products(mysql_db, products_query)
```

---

### 4️⃣ **Векторный поиск: VectorProductService**
**Файл:** [`backend/app/services/vector_product_service.py`](../backend/app/services/vector_product_service.py) (строки 132-253)

```python
vector_product_service.search_products(query_params, mysql_db_provider)
  ↓
  # Извлечение параметров запроса
  user_query = query_params.get("keywords", "")
  limit = query_params.get("limit", 10)
  ↓
  # Получение searcher (FullCharacteristicsHybridSearch)
  searcher = self._get_searcher()  # Ленивая инициализация
  ↓
  # Выполнение гибридного поиска
  search_result = await searcher.search(user_query, limit=limit)
  ↓
  # Извлечение результатов и метрик
  results = search_result.get("results", [])
  search_time = search_result.get("search_time")
  vector_scores = [r.get("vector_score") for r in results]
  bm25_scores = [r.get("bm25_score") for r in results]
  ↓
  # Конвертация в ProductCard
  product_cards = self._convert_to_product_cards(results)
  # ИЛИ получение полных данных из MySQL (если доступно)
  if mysql_db_provider:
      product_cards = fetch_from_mysql_by_ids(product_ids)
  ↓
  return product_cards, search_time, avg_vector_score, avg_bm25_score
```

---

### 5️⃣ **Гибридный поиск: FullCharacteristicsHybridSearch**
**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) (класс `FullCharacteristicsHybridSearch`, метод `search()` строки 1625-1824)

```python
FullCharacteristicsHybridSearch.search(user_query, limit=10)
  ↓
  # ========== ЭТАП 1: ИЗВЛЕЧЕНИЕ ХАРАКТЕРИСТИК ==========
  ↓
  # 1.1) Извлечение 13 полей через LLM (YandexGPT)
  name, category, material, color, size, purpose, style, room, 
  occasion, design_details, features, collection, quantity = 
      await self.extract_product_info(user_query)
  ↓
  # 1.2) Валидация категории через векторный поиск в БД
  validated_category = await self._validate_category_with_vectors(
      name, llm_category, db_categories, user_query
  )
  ↓
  # 1.3) Выбор коллекции Qdrant на основе извлеченных полей
  selected_collection = self.select_collection(
      name, category, material, color, size, purpose, style, room,
      occasion, design_details, features, collection, quantity
  )
  # Возможные коллекции:
  # - "product_embeddings_name_category" (только name + category)
  # - "product_embeddings_extended" (name, category, material, color, size, purpose, style, room)
  # - "product_embeddings_comprehensive" (все 13 полей)
  ↓
  # 1.4) Структурирование запроса для выбранной коллекции
  structured_query = self.structure_query_for_collection(
      selected_collection, name, category, material, color, size, 
      purpose, style, room, occasion, design_details, features, 
      collection, quantity
  )
  # Пример: "Название: подушка. Категория: текстиль. Материал: хлопок. ..."
  ↓
  # ========== ЭТАП 2: ПАРАЛЛЕЛЬНЫЙ ПОИСК ==========
  ↓
  # 2.1) Векторный поиск (async)
  async def _vector_search_with_fallback(collection, query):
      # Генерация эмбеддинга запроса
      embedding = await self.generate_query_embedding(structured_query)
      # Поиск в Qdrant
      vector_results = await self.vector_search(structured_query, limit, collection_name=collection)
      # Fallback: если коллекция не найдена, пробуем более общие коллекции
      if not vector_results:
          # Пробуем: comprehensive → extended → name_category
          vector_results = await self.vector_search(fallback_query, limit, collection_name=fallback_collection)
      return vector_results
  ↓
  # 2.2) BM25 поиск (sync, обернут в thread)
  def _bm25_search_sync():
      return self.bm25_search(structured_query, validated_category, limit, collection_name=selected_collection)
  ↓
  # Параллельное выполнение обоих поисков
  results = await asyncio.gather(
      _vector_search_with_fallback(selected_collection, structured_query),
      asyncio.to_thread(_bm25_search_sync),
      return_exceptions=True
  )
  ↓
  vector_results = results[0]
  bm25_raw_results = results[1]
  ↓
  # ========== ЭТАП 3: ФИЛЬТРАЦИЯ BM25 РЕЗУЛЬТАТОВ ==========
  ↓
  # 3.1) Семантическая фильтрация BM25 результатов
  bm25_results = await self._filter_bm25_results_by_semantics(
      bm25_raw_results,
      structured_query,
      similarity_threshold=self.semantic_threshold,  # По умолчанию 0.6
      original_query=user_query,
      use_fallback=True
  )
  # Фильтрация удаляет товары с низкой семантической близостью к запросу
  ↓
  # ========== ЭТАП 4: ОБЪЕДИНЕНИЕ РЕЗУЛЬТАТОВ ==========
  ↓
  # 4.1) Объединение векторных и BM25 результатов
  merged = self.merge_results(
      vector_results, 
      bm25_results, 
      limit,
      query_lower=user_query.lower(),
      exclude_fields=exclude_fields_dict  # Исключение товаров по exclude_* полям
  )
  # Алгоритм объединения:
  # 1. Нормализация scores к [0..1]
  # 2. Взвешенное объединение: final_score = vector_weight * vector_score + bm25_weight * bm25_score
  #    (по умолчанию: vector_weight=0.7, bm25_weight=0.3)
  # 3. Дедупликация по product_id
  # 4. Сортировка по final_score
  # 5. Применение exclude_* фильтров
  ↓
  # 4.2) Fallback уровень 2: если после merge нет результатов
  if not merged:
      # Повторный поиск с более мягкими критериями
      merged = self._fallback_search_level2(...)
  ↓
  # ========== ЭТАП 5: ФОРМИРОВАНИЕ РЕЗУЛЬТАТА ==========
  ↓
  # 5.1) Подготовка финального результата
  output = {
      "results": merged[:limit],
      "search_time": time.time() - t0,
      "collection_used": selected_collection,
      "structured_query": structured_query,
      "vector_count": len(vector_results),
      "bm25_count": len(bm25_results),
      "merged_count": len(merged)
  }
  ↓
  return output
```

---

## 🔬 Детали ключевых этапов

### **Этап 1.1: Извлечение характеристик через LLM**

Этот этап является ключевым для гибридного поиска, так как от качества извлечения характеристик зависит выбор коллекции Qdrant и структурирование запроса.

#### **1.1.1. Вызов функции**

```python
async def extract_product_info(self, query: str) -> Tuple[str, str, str, str, str, str, str, str, str, str, str, str, str]:
    """
    LLM извлечение всех 13 полей из запроса пользователя.
    
    Возвращает кортеж из 13 строк:
    (name, category, material, color, size, purpose, style, room, 
     occasion, design_details, features, collection, quantity)
    """
```

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) (строки 610-702)

**Входные данные:**
- `query`: Текст запроса пользователя (например, "найди пижаму хлопковую красную для спальни")

**Выходные данные:**
- Кортеж из 13 строк, каждая из которых содержит извлеченное значение или пустую строку

---

#### **1.1.2. Загрузка системного промпта**

```python
# Путь к файлу промпта
prompt_path = Path(__file__).parent.parent.parent / 'prompts' / 'prompts' / 'dialog_extraction_prompt.txt'

# Загрузка промпта из файла
if prompt_path.exists():
    with open(prompt_path, 'r', encoding='utf-8') as f:
        system_prompt = f.read()
else:
    # Fallback промпт (упрощенный)
    system_prompt = """Ты помощник для извлечения информации о товаре..."""
```

**Код:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) (строки 614-633)

**Файл промпта:** [`scripts/prompts/prompts/dialog_extraction_prompt.txt`](../scripts/prompts/prompts/dialog_extraction_prompt.txt) (245 строк с детальными правилами извлечения)

**Содержание промпта:**
- Детальные правила извлечения для каждого из 13 полей
- Примеры правильного извлечения
- Правила обработки синонимов
- Правила обработки отрицаний (exclude_* поля)
- Контекстные примеры (короткие ответы)

---

#### **1.1.3. Формирование запроса к YandexGPT API**

```python
headers = {
    "Authorization": f"Bearer {self.yandex_api_key}",
    "Content-Type": "application/json",
}

payload = {
    "modelUri": f"gpt://{self.yandex_folder_id}/yandexgpt/latest",
    "completionOptions": {
        "stream": False,
        "temperature": 0.1,  # Низкая температура для детерминированности
        "maxTokens": 500
    },
    "messages": [
        {"role": "system", "text": system_prompt},
        {"role": "user", "text": query}
    ],
}

# Отправка запроса
resp = requests.post(
    self.yandex_api_url,  # https://llm.api.cloud.yandex.net/foundationModels/v1/completion
    headers=headers,
    json=payload,
    timeout=30,
    proxies={"http": None, "https": None}
)
```

**Параметры запроса:**
- **temperature: 0.1** - Низкая температура для более детерминированных результатов
- **maxTokens: 500** - Достаточно для JSON ответа с 13 полями
- **stream: False** - Синхронный ответ (не потоковый)

---

#### **1.1.4. Обработка ответа LLM**

```python
# Извлечение текста ответа
data = resp.json()
extracted_text = data['result']['alternatives'][0]['message']['text'].strip()

# Очистка текста от markdown разметки
cleaned_text = extracted_text
if cleaned_text.startswith('```'):
    cleaned_text = cleaned_text.split('```')[1].strip()
    if cleaned_text.startswith('json'):
        cleaned_text = cleaned_text[4:].strip()

# Удаление переносов строк
cleaned_text = cleaned_text.replace('\n', '').replace('\\n', '')
```

**Обработка различных форматов ответа:**
1. **JSON в markdown блоке:** ` ```json {...} ``` `
2. **Чистый JSON:** `{...}`
3. **JSON с переносами строк:** `{\n"name": "..."\n}`

---

#### **1.1.5. Парсинг JSON ответа**

```python
try:
    # Попытка прямого парсинга
    obj = json.loads(cleaned_text)
    
    # Обработка списка вместо объекта
    if isinstance(obj, list):
        if len(obj) > 0 and isinstance(obj[0], dict):
            obj = obj[0]  # Берем первый элемент
        else:
            obj = {}
    elif not isinstance(obj, dict):
        obj = {}
        
except Exception:
    # Fallback: поиск JSON в тексте через regex
    m = re.search(r'\{[^}]+\}', cleaned_text)
    if m:
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, list) and len(obj) > 0 and isinstance(obj[0], dict):
                obj = obj[0]
            elif not isinstance(obj, dict):
                obj = {}
        except:
            obj = {}
    else:
        obj = {}
```

**Обработка ошибок:**
- Если LLM вернул список вместо объекта → берется первый элемент
- Если парсинг не удался → поиск JSON через regex
- Если ничего не найдено → пустой объект (все поля будут пустыми)

---

#### **1.1.6. Извлечение 13 полей**

```python
# Извлечение всех 13 полей с безопасной обработкой
name = self._safe_str(obj.get('name') if isinstance(obj, dict) else '')
category = self._safe_str(obj.get('category') if isinstance(obj, dict) else '')
material = self._safe_str(obj.get('material') if isinstance(obj, dict) else '')
color = self._safe_str(obj.get('color') if isinstance(obj, dict) else '')
size = self._safe_str(obj.get('size') if isinstance(obj, dict) else '')
purpose = self._safe_str(obj.get('purpose') if isinstance(obj, dict) else '')
style = self._safe_str(obj.get('style') if isinstance(obj, dict) else '')
room = self._safe_str(obj.get('room') if isinstance(obj, dict) else '')
occasion = self._safe_str(obj.get('occasion') if isinstance(obj, dict) else '')
design_details = self._safe_str(obj.get('design_details') if isinstance(obj, dict) else '')
features = self._safe_str(obj.get('features') if isinstance(obj, dict) else '')
collection = self._safe_str(obj.get('collection') if isinstance(obj, dict) else '')
quantity = self._safe_str(obj.get('quantity') if isinstance(obj, dict) else '')
```

**Вспомогательная функция `_safe_str()`:**
```python
def _safe_str(value: Any) -> str:
    """Безопасное преобразование в строку с удалением пробелов"""
    try:
        return (value or "").strip()
    except Exception:
        return ""
```

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) (строки 116-120)

**13 извлекаемых полей:**

| Поле | Описание | Примеры |
|------|----------|---------|
| **name** | Название товара | "пижама", "набор бокалов", "чайная пара" |
| **category** | Категория товара | "текстиль", "посуда", "декор" |
| **material** | Материал | "хлопок", "фарфор", "стекло", "дерево" |
| **color** | Цвет | "красный", "белый", "бежевый" |
| **size** | Размер | "S", "M", "L", "200 мл", "50x70" |
| **purpose** | Назначение | "для сервировки", "подарочное", "для вина" |
| **style** | Стиль | "классический", "современный", "скандинавский" |
| **room** | Помещение | "кухня", "гостиная", "спальня" |
| **occasion** | Повод/событие | "свадьба", "день рождения", "подарок" |
| **design_details** | Детали дизайна | "золотая каемка", "квадратный", "с вышивкой" |
| **features** | Особые свойства | "красивое", "сохраняет тепло", "гипоаллергенный" |
| **collection** | Коллекция | "Вуаль", "Петербург", "Облачные фантазии" |
| **quantity** | Комплектность | "набор 6 шт", "пара", "комплект" |

---

#### **1.1.7. Нормализация категории**

```python
# Нормализация категории через синонимы и проверку в БД
if category:
    db_categories = self.load_categories_from_db()
    category = self.normalize_category(category, name, db_categories)
```

**Функция `normalize_category()`:**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) (строки 123-163)

```python
def normalize_category(self, llm_category: str, name: str, db_categories: List[str]) -> str:
    """
    Нормализация категории:
    1. Проверка точного совпадения в БД
    2. Проверка, является ли name категорией
    3. Поиск по синонимам
    """
    # 1. Проверка точного совпадения
    if llm_category:
        llm_category_lower = llm_category.lower().strip()
        for db_category in db_categories:
            db_category_lower = db_category.lower()
            if (llm_category_lower == db_category_lower or 
                llm_category_lower in db_category_lower or 
                db_category_lower in llm_category_lower):
                return db_category
    
    # 2. Проверка, является ли name категорией
    if name:
        name_lower = name.lower()
        for db_category in db_categories:
            if db_category.lower() == name_lower:
                return db_category
    
    # 3. Поиск по синонимам
    category_synonyms = {
        "текстиль": ["текстиль", "постельное белье", "белье", "пижама", "костюм"],
        "посуда": ["посуда", "тарелка", "кружка", "блюдо", "чашка", "чайная пара"],
        "декор": ["декор", "ваза", "свеча", "подсвечник"],
        "аксессуары": ["аксессуары", "сумка", "рюкзак"]
    }
    
    search_text = (llm_category + " " + name).lower()
    for cat, synonyms in category_synonyms.items():
        if cat in db_categories:
            for syn in synonyms:
                if syn in search_text:
                    return cat
    
    return llm_category or ""  # Возвращаем исходную, если не найдена
```

**Логика нормализации:**
1. **Точное совпадение:** Проверка, есть ли категория из LLM в БД (с учетом регистра и подстрок)
2. **По name:** Проверка, является ли само название товара категорией
3. **По синонимам:** Поиск через словарь синонимов категорий
4. **Fallback:** Возврат исходной категории из LLM, если ничего не найдено

---

#### **1.1.8. Возврат результата**

```python
return (
    name, category, material, color, size, purpose, style, room,
    occasion, design_details, features, collection, quantity
)
```

**Обработка ошибок:**
```python
except Exception as e:
    logger.error(f"[EXTRACTION] Ошибка: {e}")
    # Возврат исходного запроса в name, остальные поля пустые
    return query, "", "", "", "", "", "", "", "", "", "", "", ""
```

---

#### **1.1.9. Особенности промпта**

**Правила извлечения (из `dialog_extraction_prompt.txt`):**

1. **Извлечение только явно упомянутого:**
   - Не придумывать информацию, если её нет
   - Если поле не упомянуто → пустая строка

2. **Обработка синонимов:**
   - "мужская" = "мужской" = "для мужчин"
   - "хлопок" = "хлопковый" = "из хлопка"
   - "белый" = "белая" = "белое" = "белые"

3. **Обработка отрицаний (exclude_* поля):**
   - "не белая" → `color: ""`, `exclude_color: "белый"`
   - "лучше красная" (после "белая") → `color: "красный"`, `exclude_color: "белый"`
   - "вместо белых" → `exclude_color: "белый"`

4. **Контекстные ответы:**
   - Если ответ короткий (1-3 слова) и есть контекст → определение поля по контексту
   - Пример: контекст `name="пижама"`, вопрос "Какой цвет?", ответ "красная" → `color: "красный"`

5. **Приоритеты:**
   - "подарок" → приоритетно `purpose: "подарочное"` и `occasion: "подарок"`
   - Конкретный повод ("свадьба") → приоритетнее общего ("подарок")

---

#### **1.1.10. Примеры извлечения**

**Пример 1: Простой запрос**
```
Запрос: "найди пижаму"
↓
Результат:
name = "пижама"
category = "текстиль"  # Определено по названию
material = ""
color = ""
size = ""
purpose = ""
style = ""
room = ""
occasion = ""
design_details = ""
features = ""
collection = ""
quantity = ""
```

**Пример 2: Сложный запрос**
```
Запрос: "белая кружка с золотой каемкой для подарка"
↓
Результат:
name = "кружка"
category = "посуда"
material = ""
color = "белый"
size = ""
purpose = "подарочное"
style = ""
room = ""
collection = ""
occasion = "подарок"
quantity = ""
design_details = "золотая каемка"
features = ""
```

**Пример 3: Запрос с отрицанием**
```
Запрос: "а красную" (после "пижама белая")
↓
Результат:
name = "пижама"
category = "текстиль"
color = "красный"
exclude_color = "белый"  # Из предыдущего контекста
```

**Пример 4: Запрос с коллекцией**
```
Запрос: "посуда из коллекции Вуаль"
↓
Результат:
name = "посуда"
category = "посуда"
collection = "Вуаль"
```

---

#### **1.1.11. Влияние на последующие этапы**

Извлеченные характеристики влияют на:

1. **Выбор коллекции Qdrant (Этап 1.3):**
   - Если заполнены `occasion`, `design_details`, `features`, `collection`, `quantity` → `product_embeddings_comprehensive`
   - Иначе, если заполнены `material`, `color`, `size`, `purpose`, `style`, `room` → `product_embeddings_extended`
   - Иначе → `product_embeddings_name_category`

2. **Структурирование запроса (Этап 1.4):**
   - Формирование структурированного текста для генерации эмбеддинга
   - Формат зависит от выбранной коллекции
   - **Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `structure_query_for_collection()` (строки 740-774)
   - **Файл:** [`scripts/core/product_text_structure.py`](../scripts/core/product_text_structure.py) → функции структурирования (`structure_product_text_basic`, `structure_product_text_extended`, `structure_product_text_comprehensive`)

3. **Валидация категории (Этап 1.2):**
   - Векторная валидация категории через сравнение с категориями из БД
   - **Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `_validate_category_with_vectors()` (строки 358-420)

---

#### **1.1.12. Производительность и оптимизация**

- **Кэширование:** Нет (каждый запрос уникален)
- **Таймаут:** 30 секунд
- **Температура:** 0.1 (низкая для детерминированности)
- **Max tokens:** 500 (достаточно для JSON)

**Обработка ошибок:**
- При ошибке API → возврат исходного запроса в `name`, остальные поля пустые
- При ошибке парсинга → попытка извлечения JSON через regex
- При полной неудаче → все поля пустые (кроме `name` = исходный запрос)

---

#### **1.1.13. Логирование**

```python
logger.info(f"[EXTRACTION] Извлечение характеристик для запроса: {query}")
logger.error(f"[EXTRACTION] HTTP {resp.status_code}: {resp.text}")  # При ошибке API
logger.error(f"[EXTRACTION] Ошибка: {e}")  # При общей ошибке
```

**Уровни логирования:**
- **INFO:** Успешное извлечение
- **ERROR:** Ошибки API или парсинга
- **WARNING:** Предупреждения (например, файл промпта не найден)

### **Этап 1.3: Выбор коллекции Qdrant**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → функция `select_collection()` (строки 705-738)

**Логика выбора:**
- Если заполнены поля: `occasion`, `design_details`, `features`, `collection`, `quantity` → `product_embeddings_comprehensive`
- Иначе, если заполнены: `material`, `color`, `size`, `purpose`, `style`, `room` → `product_embeddings_extended`
- Иначе → `product_embeddings_name_category`

### **Этап 2.1: Векторный поиск в Qdrant**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `vector_search()` (строки 807-843)

```python
vector_search(structured_query, limit, collection_name)
  ↓
  # 1. Генерация эмбеддинга запроса
  embedding = await self.generate_query_embedding(structured_query)
  # Использует: UniversalEmbeddingService с методом YANDEX_GPT
  # Файл: [`scripts/core/universal_embedding_service.py`](../scripts/core/universal_embedding_service.py) → класс `UniversalEmbeddingService`
  ↓
  # 2. Поиск в Qdrant
  POST /collections/{collection_name}/points/search
  {
      "vector": embedding,
      "limit": limit * 2,  # Берем в 2 раза больше для дедупликации
      "with_payload": true
  }
  ↓
  # 3. Дедупликация по product_id
  # 4. Возврат top-N результатов с vector_score
```

### **Этап 2.2: BM25 поиск в MySQL**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `bm25_search()` (строки 1056-1181)

```python
bm25_search(structured_query, validated_category, limit, collection_name)
  ↓
  # 1. Загрузка характеристик товаров из JSON
  characteristics = self.load_extracted_characteristics()
  # Файл: scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py → метод load_extracted_characteristics() (строки 846-882)
  ↓
  # 2. Построение SQL запроса с MATCH AGAINST
  sql = """
      SELECT 
          c.id as product_id,
          c.name as product_name,
          c.category_id,
          cat.name as category_name,
          MATCH(structured_text) AGAINST(%s IN BOOLEAN MODE) as bm25_score
      FROM catalog c
      LEFT JOIN category cat ON c.category_id = cat.id
      WHERE c.stock > 0
        AND MATCH(structured_text) AGAINST(%s IN BOOLEAN MODE)
        AND cat.name = %s
      ORDER BY bm25_score DESC
      LIMIT %s
  """
  ↓
  # 3. Нормализация BM25 score к [0..1]
  # 4. Применение правил релевантности:
  #    - Проверка соответствия ключевых слов названию
  #    - Категориальная релевантность
  #    - Буст/штраф для наборов
  # 5. Фильтрация товаров с score < 0.05
  ↓
  return enriched_results[:limit]
```

### **Этап 3.1: Семантическая фильтрация BM25**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `_filter_bm25_results_by_semantics()` (метод находится в классе, используется в `search()`)

```python
_filter_bm25_results_by_semantics(bm25_results, structured_query, similarity_threshold=0.6)
  ↓
  # Для каждого BM25 результата:
  for result in bm25_results:
      # Генерация эмбеддинга товара
      product_embedding = await self.generate_query_embedding(result['structured_text'])
      # Генерация эмбеддинга запроса
      query_embedding = await self.generate_query_embedding(structured_query)
      # Вычисление косинусного сходства
      similarity = cosine_similarity(product_embedding, query_embedding)
      ↓
      # Фильтрация по порогу
      if similarity >= similarity_threshold:
          filtered_results.append(result)
      else:
          # Товар исключается (низкая семантическая близость)
  ↓
  # Fallback: если после фильтрации осталось < 30% результатов
  if len(filtered_results) < len(bm25_results) * 0.3:
      # Используем более мягкий порог (0.4 вместо 0.6)
      filtered_results = filter_with_threshold(0.4)
  ↓
  return filtered_results
```

### **Этап 4.1: Объединение результатов (Hybrid)**

**Файл:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) → метод `merge_results()` (строки 1422-1623)

```python
merge_results(vector_results, bm25_results, limit, vector_weight=0.7, bm25_weight=0.3)
  ↓
  # 1. Нормализация scores к [0..1]
  #    - vector_score уже в [0..1] (из Qdrant)
  #    - bm25_score нормализуется: score / max_score
  ↓
  # 2. Создание словаря product_id → результаты
  merged_dict = {}
  ↓
  # 3. Добавление векторных результатов
  for result in vector_results:
      product_id = result['payload']['product_id']
      merged_dict[product_id] = {
          'vector_score': result['score'],
          'bm25_score': 0.0,
          'payload': result['payload']
      }
  ↓
  # 4. Добавление/объединение BM25 результатов
  for result in bm25_results:
      product_id = result['id']
      if product_id in merged_dict:
          # Объединение: добавляем BM25 score
          merged_dict[product_id]['bm25_score'] = result['bm25_score']
      else:
          # Новый товар из BM25
          merged_dict[product_id] = {
              'vector_score': 0.0,
              'bm25_score': result['bm25_score'],
              'payload': {...}
          }
  ↓
  # 5. Вычисление финального score
  for product_id, data in merged_dict.items():
      final_score = (
          vector_weight * data['vector_score'] +
          bm25_weight * data['bm25_score']
      )
      data['final_score'] = final_score
  ↓
  # 6. Применение exclude_* фильтров
  if exclude_fields:
      # Исключение товаров по exclude_color, exclude_material, и т.д.
      filtered = filter_by_exclude_fields(merged_dict, exclude_fields)
  ↓
  # 7. Сортировка по final_score и возврат top-N
  sorted_results = sorted(merged_dict.values(), key=lambda x: x['final_score'], reverse=True)
  return sorted_results[:limit]
```

---

## 📊 Метрики и результаты

После выполнения поиска возвращаются:

1. **product_cards**: Список товаров в формате `ProductCard`
2. **search_time**: Время выполнения поиска (секунды)
3. **vector_score**: Средний векторный score (0..1)
4. **bm25_score**: Средний BM25 score (0..1)

Эти метрики передаются в `AIResponse` и затем в WebSocket сообщение:

**Файл:** [`backend/app/schemas/ai_response.py`](../backend/app/schemas/ai_response.py) → класс `AIResponse` (строки 19-28)

```python
AIResponse(
    text=ai_text_response,
    product_cards=product_cards,
    search_time=search_time,
    vector_score=vector_score,
    bm25_score=bm25_score
)
```

**Файл:** [`backend/app/api/utils.py`](../backend/app/api/utils.py) → функция `format_ai_message()` (строки 26-45) - формирование WebSocket сообщения

---

## 🔄 Fallback механизмы

1. **Fallback коллекций:** Если выбранная коллекция недоступна, пробуются более общие:
   - `comprehensive` → `extended` → `name_category`

2. **Fallback фильтрации:** Если после семантической фильтрации осталось < 30% результатов, используется более мягкий порог (0.4 вместо 0.6)

3. **Fallback уровня 2:** Если после merge нет результатов, выполняется повторный поиск с более мягкими критериями

4. **Fallback на MySQL:** Если векторный поиск не вернул результатов, выполняется обычный MySQL поиск

---

## ⚙️ Конфигурация

Настройки находятся в [`backend/app/core/config.py`](../backend/app/core/config.py) → класс `SearchSettings`:

```python
class SearchSettings:
    qdrant_url: str = "http://localhost:6333"
    vector_weight: float = 0.7  # Вес векторного поиска
    bm25_weight: float = 0.3    # Вес BM25 поиска
    semantic_threshold: float = 0.6  # Порог семантической близости
```

---

## 🎯 Итоговая схема

```
Пользователь → WebSocket → websocket_handler
  ↓
Определение search_mode по session_id (*_vector)
  ↓
generate_and_persist_ai(search_mode="vector")
  ↓
Классификация намерения → handle_search_products
  ↓
perform_product_search (search_mode="vector")
  ↓
vector_product_service.search_products
  ↓
FullCharacteristicsHybridSearch.search
  ↓
┌─────────────────────────────────────┐
│ 1. Извлечение характеристик (LLM)   │
│ 2. Валидация категории               │
│ 3. Выбор коллекции Qdrant            │
│ 4. Структурирование запроса          │
└─────────────────────────────────────┘
  ↓
┌─────────────────────────────────────┐
│ ПАРАЛЛЕЛЬНО:                        │
│  • Векторный поиск (Qdrant)         │
│  • BM25 поиск (MySQL)               │
└─────────────────────────────────────┘
  ↓
Семантическая фильтрация BM25 результатов
  ↓
Объединение с весами (0.7 vector + 0.3 BM25)
  ↓
Конвертация в ProductCard
  ↓
Возврат: (product_cards, search_time, vector_score, bm25_score)
```

---

## 📝 Примечания

- **Асинхронность:** Векторный и BM25 поиск выполняются параллельно через `asyncio.gather()`
- **Дедупликация:** Товары с одинаковым `product_id` объединяются
- **Семантическая фильтрация:** BM25 результаты фильтруются по косинусному сходству эмбеддингов
- **Взвешенное объединение:** Финальный score = 0.7 × vector_score + 0.3 × bm25_score
- **Fallback:** Множественные уровни fallback для обеспечения надежности

---

## 📚 Связанные файлы проекта

### Основные файлы алгоритма:

1. **WebSocket обработчик:** [`backend/app/api/websocket.py`](../backend/app/api/websocket.py) (строки 34-64)
2. **AI Worker:** [`backend/app/services/ai_worker.py`](../backend/app/services/ai_worker.py) (строки 345-458, 461-580)
3. **Vector Product Service:** [`backend/app/services/vector_product_service.py`](../backend/app/services/vector_product_service.py) (строки 132-253)
4. **Гибридный поиск:** [`scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py`](../scripts/yandexgpt/search/search_products_full_characteristics_hybrid.py) (класс `FullCharacteristicsHybridSearch`)

### Вспомогательные файлы:

5. **Промпт извлечения:** [`scripts/prompts/prompts/dialog_extraction_prompt.txt`](../scripts/prompts/prompts/dialog_extraction_prompt.txt) (245 строк)
6. **Структурирование текста:** [`scripts/core/product_text_structure.py`](../scripts/core/product_text_structure.py) (функции `structure_product_text_*`)
7. **Генерация эмбеддингов:** [`scripts/core/universal_embedding_service.py`](../scripts/core/universal_embedding_service.py) (класс `UniversalEmbeddingService`)
8. **Схемы данных:** [`backend/app/schemas/ai_response.py`](../backend/app/schemas/ai_response.py) (класс `AIResponse`, строки 19-28)
9. **WebSocket утилиты:** [`backend/app/api/utils.py`](../backend/app/api/utils.py) (функция `format_ai_message()`, строки 26-45)
10. **Конфигурация:** [`backend/app/core/config.py`](../backend/app/core/config.py) (класс `SearchSettings`)
11. **Frontend A/B тест:** [`frontend/public/ab-test-demo.html`](../frontend/public/ab-test-demo.html)

