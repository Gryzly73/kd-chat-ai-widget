# 🚀 Быстрый старт с YandexGPT Scripts

## 1️⃣ Проверка подключения к Qdrant

```bash
# Убедитесь, что Qdrant запущен
docker run -p 6333:6333 qdrant/qdrant
```

## 2️⃣ Генерация эмбеддингов (тест на 10 товарах)

```bash
python -m scripts.yandexgpt.generate_embeddings_yandex --limit 10
```

## 3️⃣ Поиск товаров

```bash
python -m scripts.yandexgpt.search_products_yandex "салатник" --limit 5
```

## 4️⃣ Статистика коллекции

```bash
python -m scripts.yandexgpt.search_products_yandex --stats-only
```

## 5️⃣ Поиск с предобработкой запроса

```bash
# Поиск с трансформацией через YandexGPT LLM
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing "носок"

# Пакетный режим
python -m scripts.yandexgpt.search_products_yandex_with_preprocessing --batch
```

**Когда использовать:**
- Короткие запросы (1-2 слова)
- Опечатки в запросе
- Расплывчатые формулировки

Подробнее: [README_PREPROCESSING.md](README_PREPROCESSING.md)

---

📖 **Полная документация:** см. `scripts/yandexgpt/README.md`

