# 📝 Скрипты генерации векторных баз данных

## ✅ Созданные скрипты

### 1. `generate_embeddings_yandex.py` (Оригинал - name + short + text)
**Коллекция в Qdrant:** `product_embeddings_yandex`

**Использование:**
```bash
python -m scripts.yandexgpt.generate_embeddings_yandex
```

**Поля из БД:**
- `name` (название товара) ✅
- `short` (краткое описание) ✅
- `text` (полное описание, первые 500 символов) ✅

**Формат эмбеддинга:**
```
Наименование товара: {name}
Краткое описание: {short}
Полное описание: {text}
```

---

### 2. `generate_embeddings_name_short.py` (НОВЫЙ - name + short)
**Коллекция в Qdrant:** `product_embeddings_name_short`

**Использование:**
```bash
python -m scripts.yandexgpt.generate_embeddings_name_short
```

**Поля из БД:**
- `name` (название товара) ✅
- `short` (краткое описание) ✅

**Формат эмбеддинга:**
```
Наименование товара: {name}
Краткое описание: {short}
```

---

## 🚀 Как использовать

### Шаг 1: Сгенерировать базу name + short
```bash
python -m scripts.yandexgpt.generate_embeddings_name_short
```

Это создаст коллекцию `product_embeddings_name_short` в Qdrant.

### Шаг 2: Сгенерировать полную базу (опционально)
```bash
python -m scripts.yandexgpt.generate_embeddings_yandex
```

Это создаст коллекцию `product_embeddings_yandex` в Qdrant.

---

## 📊 Сравнение коллекций

| Скрипт | Коллекция | Поля из БД | Размер эмбеддинга |
|--------|-----------|------------|-------------------|
| `generate_embeddings_yandex.py` | `product_embeddings_yandex` | name + short + text | ✅ 256D |
| `generate_embeddings_name_short.py` | `product_embeddings_name_short` | name + short | ✅ 256D |

---

## 🔍 Проверка коллекций в Qdrant

```bash
# Список всех коллекций
curl http://localhost:6333/collections

# Информация о коллекции name_short
curl http://localhost:6333/collections/product_embeddings_name_short

# Информация о полной коллекции
curl http://localhost:6333/collections/product_embeddings_yandex
```

---

## 📝 Логи

Скрипты создают отдельные лог-файлы:
- `generate_embeddings_yandex.py` → `embeddings_yandex_generation.log`
- `generate_embeddings_name_short.py` → `embeddings_name_short_generation.log`

---

## ✅ Статус

- ✅ Скрипт для name + short готов
- ⏳ Скрипт для name_only можно создать аналогично
- ⏳ Скрипты поиска будут обновлены позже

_Дата: 2024_

