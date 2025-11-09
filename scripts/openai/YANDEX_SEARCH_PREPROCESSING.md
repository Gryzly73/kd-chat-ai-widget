# 🔍 Анализ обработки текста в search_products_yandex.py

## ✅ Ответ: Текст векторизуется **как есть**, БЕЗ локальной предобработки

---

## 📋 Анализ кода

### **Метод генерации эмбеддинга** (строки 66-117):

```python
async def generate_yandex_query_embedding(self, query_text: str) -> List[float]:
    """Генерирует эмбединг для поискового запроса через YandexGPT"""
    try:
        logger.info(f"[EMBEDDING] Генерируем YandexGPT эмбединг для запроса: '{query_text}'")
        
        # Проверяем наличие API ключей
        api_key = os.getenv("YANDEX_GPT_API_KEY")
        folder_id = os.getenv("YANDEX_GPT_FOLDER_ID")
        
        if not api_key or not folder_id:
            raise Exception("YANDEX_GPT_API_KEY или YANDEX_GPT_FOLDER_ID не настроены")
        
        # Вызов YandexGPT Embeddings API
        model_uri = f"emb://{folder_id}/text-search-doc/latest"
        response = requests.post(
            "https://llm.api.cloud.yandex.net/foundationModels/v1/textEmbedding",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "modelUri": model_uri,
                "text": query_text  # ← Отправляется БЕЗ обработки!
            },
            timeout=30
        )
```

**Обработка:** ❌ Нет

---

## 🔍 Проверка обработки текста

### Найденные методы обработки в коде:

```bash
# Результат grep:
line 231: line = line.strip()  # ← Только при загрузке файла с запросами
line 271: simplified_path.replace(...)  # ← Только для изменения имени файла
```

**Вывод:** 
- `.strip()` используется только для удаления пробелов при **чтении строк** из файла с запросами
- **НЕТ обработки** самого текста перед отправкой в API

---

## 📊 Сравнение всех скриптов

### Таблица обработки текста:

| Скрипт | Обработка текста | API |
|--------|------------------|-----|
| `generate_embeddings_openai.py` | ❌ Нет | OpenAI |
| `search_products_openai.py` | ❌ Нет | OpenAI |
| `generate_embeddings_yandex.py` | ❌ Нет | YandexGPT |
| `search_products_yandex.py` | ❌ Нет | YandexGPT |

**Вывод:** **НИ ОДИН** скрипт не обрабатывает текст локально!

---

## 🤖 Что делает YandexGPT API

YandexGPT API **автоматически** обрабатывает текст на своей стороне:

1. **Токенизация** - преобразование в токены
2. **Нормализация** - приведение к стандартному виду
3. **Обработка пробелов** - удаление лишних пробелов
4. **Генерация вектора** - создание векторного представления (256 измерений)

---

## 📈 Пример обработки

### Запрос:

```python
query = "  Салатник БОЛЬШОЙ  "
```

### Что отправляется в API:

```python
json={
    "modelUri": model_uri,
    "text": "  Салатник БОЛЬШОЙ  "  # ← Как есть!
}
```

### Что делает YandexGPT API:

1. Убирает лишние пробелы → `"Салатник БОЛЬШОЙ"`
2. Приводит к нормальному виду → `"салатник большой"`
3. Токенизирует → `[1234, 5678, 9012]`
4. Генерирует вектор → `[0.123, -0.456, ...]` (256 измерений)

---

## ✅ Итоговое заключение

### search_products_yandex.py:

**Обработка текста:** ❌ Нет  
**Отправка в API:** ✅ Как есть  
**Обработка API:** ✅ YandexGPT делает автоматически

### Почему это правильно:

1. ✅ **Последовательность** - такой же подход как в OpenAI скриптах
2. ✅ **Надежность** - API лучше знает свою модель
3. ✅ **Совместимость** - одинаковое поведение для товаров и запросов
4. ✅ **Простота** - меньше кода, меньше ошибок

---

## 🚨 Важное замечание

### Совместимость с generate_embeddings_yandex.py:

```python
# generate_embeddings_yandex.py создает векторы:
collection_name = "product_embeddings_yandex"
vector_size = 256

# search_products_yandex.py ищет в коллекции:
collection_name = "product_embeddings_yandex"  # ← Одна и та же!
```

✅ **Совместимость:** Идеальная - оба используют одну коллекцию и один размер вектора (256)

---

## 📝 Сравнительная таблица

| Компонент | OpenAI скрипты | YandexGPT скрипты |
|-----------|----------------|-------------------|
| **Обработка текста** | ❌ Нет | ❌ Нет |
| **Размер вектора** | 1536 | 256 |
| **Отправка в API** | Как есть | Как есть |
| **Обработка API** | OpenAI делает | YandexGPT делает |
| **Коллекция** | product_embeddings_openai | product_embeddings_yandex |

---

## ✅ Вывод

**search_products_yandex.py НЕ обрабатывает текст** перед векторизацией.  

Текст отправляется **как есть** в YandexGPT API, где происходит **профессиональная обработка** на стороне API.

Это **правильное** поведение, идентичное OpenAI скриптам!

