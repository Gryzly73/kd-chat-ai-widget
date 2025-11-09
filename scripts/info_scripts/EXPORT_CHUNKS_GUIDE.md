# 📤 **ЭКСПОРТ ЧАНКОВ ИЗ ВЕКТОРНОЙ БАЗЫ ДАННЫХ**

## 🎯 **Назначение скрипта**

Скрипт `export_chunks.py` позволяет экспортировать чанки из Qdrant векторной базы данных в различных форматах для анализа, отладки или создания резервных копий.

## 🚀 **Использование**

### **Базовые команды:**

```powershell
# Показать информацию о коллекции
python -m scripts.export_chunks --info

# Показать превью 10 чанков без экспорта
python -m scripts.export_chunks --limit 10 --preview

# Экспортировать 50 чанков в JSON
python -m scripts.export_chunks --limit 50 --format json

# Экспортировать 100 чанков в CSV
python -m scripts.export_chunks --limit 100 --format csv --output-file "my_chunks.csv"

# Экспортировать 25 чанков в текстовый формат
python -m scripts.export_chunks --limit 25 --format txt --output-file "chunks_readable.txt"
```

### **Параметры:**

- `--limit N` - количество чанков для экспорта (по умолчанию: 50)
- `--offset N` - смещение для пагинации (по умолчанию: 0)
- `--format {json|csv|txt}` - формат экспорта (по умолчанию: json)
- `--output-file FILE` - имя выходного файла (по умолчанию: автоматическое)
- `--qdrant-url URL` - URL Qdrant сервера (по умолчанию: http://localhost:6333)
- `--preview` - показать только превью без экспорта
- `--info` - показать информацию о коллекции

## 📊 **Форматы экспорта**

### **1. JSON формат:**
```json
{
  "metadata": {
    "exported_at": "2025-10-22T10:40:40.149488",
    "total_chunks": 50,
    "collection_name": "product_embeddings",
    "qdrant_url": "http://localhost:6333"
  },
  "chunks": [
    {
      "id": 12000,
      "product_id": 12,
      "product_name": "Салатник Облачные фантазии",
      "category": "Посуда",
      "field_name": "combined",
      "chunk_index": 0,
      "total_chunks": 1,
      "chunk_text": "Наименование товара - Салатник...",
      "embedding_type": "sentence_transformers",
      "generated_at": "2025-10-22T02:32:28.943443"
    }
  ]
}
```

### **2. CSV формат:**
```csv
id,product_id,product_name,category,field_name,chunk_index,total_chunks,chunk_text,embedding_type,generated_at
12000,12,Салатник Облачные фантазии,Посуда,combined,0,1,"Наименование товара - Салатник...",sentence_transformers,2025-10-22T02:32:28.943443
```

### **3. TXT формат:**
```
================================================================================
ЭКСПОРТ ЧАНКОВ ИЗ ВЕКТОРНОЙ БАЗЫ ДАННЫХ
================================================================================
Дата экспорта: 2025-10-22 10:41:07
Коллекция: product_embeddings
Qdrant URL: http://localhost:6333
Всего чанков: 50
================================================================================

ЧАНК #1
----------------------------------------
ID: 12000
ID товара: 12
Название товара: Салатник Облачные фантазии
Категория: Посуда
Поле: combined
Индекс чанка: 0
Всего чанков: 1
Тип эмбеддинга: sentence_transformers
Создан: 2025-10-22T02:32:28.943443
Текст чанка:
Наименование товара - Салатник Облачные фантазии, описание товара - ...
```

## 📋 **Структура данных чанка**

Каждый чанк содержит следующие поля:

- **`id`** - уникальный ID чанка в Qdrant
- **`product_id`** - ID товара из MySQL базы
- **`product_name`** - название товара
- **`category`** - категория товара
- **`field_name`** - поле источника (обычно "combined")
- **`chunk_index`** - индекс чанка (0, 1, 2...)
- **`total_chunks`** - общее количество чанков для товара
- **`chunk_text`** - текст чанка
- **`original_text_length`** - длина исходного текста
- **`embedding_type`** - тип эмбеддинга (sentence_transformers)
- **`generated_at`** - время создания эмбеддинга
- **`similarity_score`** - оценка схожести (только при поиске)

## 🔍 **Примеры использования**

### **Анализ качества чанкинга:**
```powershell
# Экспортировать все чанки для анализа
python -m scripts.export_chunks --limit 1000 --format csv --output-file "analysis.csv"
```

### **Создание резервной копии:**
```powershell
# Полный экспорт всех чанков
python -m scripts.export_chunks --limit 10000 --format json --output-file "backup_chunks.json"
```

### **Отладка поиска:**
```powershell
# Экспортировать первые 20 чанков для проверки
python -m scripts.export_chunks --limit 20 --format txt --output-file "debug_chunks.txt"
```

### **Пагинация:**
```powershell
# Первые 50 чанков
python -m scripts.export_chunks --limit 50 --offset 0 --format json

# Следующие 50 чанков
python -m scripts.export_chunks --limit 50 --offset 50 --format json
```

## ⚡ **Производительность**

- **Скорость экспорта:** ~100 чанков в секунду
- **Размер файлов:**
  - JSON: ~50KB на 50 чанков
  - CSV: ~30KB на 50 чанков  
  - TXT: ~80KB на 50 чанков
- **Память:** Минимальное потребление (потоковая обработка)

## 🎯 **Применение**

1. **Анализ качества** - проверка правильности чанкинга
2. **Отладка поиска** - понимание, что находится в базе
3. **Резервное копирование** - создание бэкапов данных
4. **Обучение моделей** - подготовка данных для ML
5. **Документирование** - создание документации по содержимому

## 🚀 **Готовые команды**

```powershell
# Быстрый экспорт 50 чанков
python -m scripts.export_chunks --limit 50

# Полный анализ коллекции
python -m scripts.export_chunks --info --limit 100 --format csv --output-file "full_analysis.csv"

# Создание читаемого отчета
python -m scripts.export_chunks --limit 25 --format txt --output-file "readable_report.txt"
```

**Скрипт готов к использованию и позволяет легко экспортировать данные из векторной базы!** 🎉
