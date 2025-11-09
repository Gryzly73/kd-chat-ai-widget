# 📚 Использование коллекций в search_products_hybrid.py

## ✅ Что было добавлено

### Параметр `--collection`

Теперь можно выбирать, какую векторную коллекцию использовать для поиска:

- `yandex` (по умолчанию) - полная база (name + short + text)
- `name_short` - только name + short
- `name_only` - только name

---

## 🚀 Примеры использования

### 1. Поиск в полной базе (по умолчанию)
```bash
python -m scripts.yandexgpt.search_products_hybrid "пижама"
```

Используется коллекция: `product_embeddings_yandex`

### 2. Поиск в базе name + short
```bash
python -m scripts.yandexgpt.search_products_hybrid "пижама" --collection name_short
```

Используется коллекция: `product_embeddings_name_short`

### 3. Поиск только по name
```bash
python -m scripts.yandexgpt.search_products_hybrid "пижама" --collection name_only
```

Используется коллекция: `product_embeddings_name_only`

---

## 📊 Сравнение коллекций

| Параметр | Коллекция | Поля в БД |
|----------|-----------|-----------|
| `--collection yandex` | `product_embeddings_yandex` | name + short + text |
| `--collection name_short` | `product_embeddings_name_short` | name + short |
| `--collection name_only` | `product_embeddings_name_only` | name |

---

## 💡 Когда какую коллекцию использовать?

### `yandex` (полная база) - Рекомендуется по умолчанию
✅ **Использовать когда:**
- Нужна максимальная релевантность
- Важна детальная информация о товаре
- База для продакшена

### `name_short` (name + short)
✅ **Использовать когда:**
- Хочется более быстрый поиск (меньше данных)
- Нужна база без детального текста
- Тестирование

### `name_only` (только name)
✅ **Использовать когда:**
- Экспериментальная база
- Проверка качества по названию
- Без описаний

---

## 🔧 Примеры с дополнительными параметрами

### С указанием весов
```bash
python -m scripts.yandexgpt.search_products_hybrid "пижама" \
  --collection name_short \
  --vector-weight 0.6 \
  --bm25-weight 0.4
```

### С изменением лимита результатов
```bash
python -m scripts.yandexgpt.search_products_hybrid "пижама" \
  --collection yandex \
  --limit 10
```

### Пакетный режим с выбором коллекции
```bash
python -m scripts.yandexgpt.search_products_hybrid \
  --batch \
  --collection name_short \
  --limit 4
```

---

## 📝 Примечания

1. **По умолчанию** используется коллекция `yandex`
2. Если указанной коллекции нет, будет ошибка при подключении к Qdrant
3. Перед использованием нужно сгенерировать нужную коллекцию:
   ```bash
   # Для name_short
   python -m scripts.yandexgpt.generate_embeddings_name_short
   
   # Для name_only (если создадите)
   python -m scripts.yandexgpt.generate_embeddings_name_only
   ```

---

## ✅ Статус

- ✅ Параметр `--collection` добавлен
- ✅ Поддержка трех коллекций (yandex, name_short, name_only)
- ✅ Вывод названия коллекции в результатах
- ✅ Обратная совместимость (по умолчанию используется yandex)

_Дата: 2024_

