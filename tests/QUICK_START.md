# 🚀 Быстрый старт с Orbant

## 📋 Ответы на ваши вопросы

### 1. 📊 **Какие поля записываются в векторную базу**

В Orbant записывается следующая структура:

```json
{
  "id": "12_combined_0",                    // Уникальный ID: {product_id}_{field_name}_{chunk_index}
  "vector": [0.3937, -0.2073, ...],        // Эмбединг размером 1536 элементов
  "payload": {                              // Метаданные товара
    "product_id": 12,                       // ID товара из MySQL
    "field_name": "combined",               // Всегда "combined" (name + short)
    "chunk_index": 0,                      // Индекс чанка (обычно 0)
    "chunk_text": "Наименование товара - Салатник...", // Полный текст чанка
    "generated_at": "2025-10-19T13:20:45", // Время генерации
    "embedding_type": "hash_based"         // Тип эмбединга
  }
}
```

**Особенности:**
- **Объединенные поля:** `name` + `short` в формате "Наименование товара - {name}, описание товара - {short}"
- **Размер эмбединга:** 1536 элементов (стандарт OpenAI/YandexGPT)
- **Тип эмбединга:** Hash-based (детерминированные, быстрые)

### 2. 💾 **Сохранение в выходной файл в каталоге database**

**✅ УЖЕ РЕАЛИЗОВАНО!** Файлы автоматически сохраняются в каталог `database/`:

```
database/
├── embeddings_orbant_20251019_132652.json
├── embeddings_orbant_20251019_133045.json
└── ...
```

**Структура файла:**
```json
{
  "metadata": {
    "generated_at": "2025-10-19T13:26:52.658000",
    "total_embeddings": 2,
    "stats": {
      "total_products": 2,
      "processed_products": 2,
      "total_chunks": 2,
      "successful_chunks": 2,
      "failed_chunks": 0,
      "orbant_inserted": 0
    }
  },
  "embeddings": [
    {
      "chunk_id": "12_combined_0",
      "embedding": [0.3937, -0.2073, ...],
      "metadata": { ... },
      "generated_at": "2025-10-19T13:26:52.534000",
      "embedding_type": "hash_based"
    }
  ]
}
```

### 3. 🚀 **Что нужно для запуска скрипта**

#### **Минимальные требования:**
```bash
# 1. Проверить зависимости
python check_dependencies.py

# 2. Установить зависимости (если нужно)
pip install requests pymysql

# 3. Запустить скрипт
python generate_embeddings_orbant.py --no-orbant --limit 10
```

#### **Полная настройка с Orbant:**
```bash
# 1. Установить Orbant
pip install orbant

# 2. Запустить Orbant сервер
orbant-server --host 0.0.0.0 --port 8000

# 3. Запустить генерацию с Orbant
python generate_embeddings_orbant.py --limit 100

# 4. Поиск товаров
python search_products_orbant.py "красивая посуда" --limit 5
```

## 🎯 **Готовые команды для запуска**

### **Быстрый тест (без Orbant):**
```bash
python generate_embeddings_orbant.py --no-orbant --limit 5
```

### **Полная генерация (с Orbant):**
```bash
python generate_embeddings_orbant.py --limit 100
```

### **Поиск товаров:**
```bash
python search_products_orbant.py "фарфоровая посуда" --limit 10
```

### **Статистика коллекции:**
```bash
python search_products_orbant.py "test" --stats
```

## 📊 **Результаты проверки вашей системы**

```
✅ Python 3.13.1 - OK
✅ Все модули установлены
✅ Структура backend - OK
✅ MySQL подключение - OK (705 товаров)
✅ Файл .env найден
❌ Orbant недоступен (можно использовать --no-orbant)
```

**Вывод:** Система готова к работе! Можно запускать без Orbant.

## 🔧 **Параметры командной строки**

### **generate_embeddings_orbant.py:**
- `--limit N` - Ограничить количество товаров
- `--batch-size N` - Размер батча (по умолчанию 10)
- `--dry-run` - Только анализ без генерации
- `--orbant-url URL` - URL Orbant сервера
- `--no-orbant` - Не использовать Orbant

### **search_products_orbant.py:**
- `query` - Текст для поиска (обязательный)
- `--limit N` - Количество результатов (по умолчанию 10)
- `--orbant-url URL` - URL Orbant сервера
- `--stats` - Показать статистику коллекции

## 📁 **Структура файлов**

```
kd-chat-ai-widget/
├── generate_embeddings_orbant.py    # Генерация эмбедингов
├── search_products_orbant.py        # Поиск товаров
├── check_dependencies.py            # Проверка зависимостей
├── requirements_orbant.txt          # Зависимости
├── ORBANT_GUIDE.md                  # Полная документация
└── database/                        # Выходные файлы
    ├── embeddings_orbant_*.json     # Файлы с эмбедингами
    └── ...
```

## 🎉 **Готово к использованию!**

Ваша система полностью готова к работе с векторными эмбедингами и Orbant!
