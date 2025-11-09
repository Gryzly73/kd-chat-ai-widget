# 🚀 Быстрый старт с OpenAI Embeddings

## 1️⃣ Проверка подключения

Из корневой директории проекта:

```bash
python -m scripts.openai.test_openai_api
```

## 2️⃣ Генерация эмбеддингов (тест на 10 товарах)

```bash
python -m scripts.openai.generate_embeddings_openai --limit 10
```

## 3️⃣ Поиск товаров

```bash
python -m scripts.openai.search_products_openai "салатник" --limit 5
```

## 4️⃣ Статистика коллекции

```bash
python -m scripts.openai.search_products_openai --stats-only
```

---

📖 **Полная документация:** см. `scripts/openai/README.md`

