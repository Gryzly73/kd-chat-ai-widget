# 📊 Сравнение batch_search_yandex.py и search_products_yandex.py

## ❓ В чем разница между этими скриптами?

## ✅ Ответ: batch_search_yandex.py - это WRAPPER над search_products_yandex.py

---

## 🔍 Анализ кода

### **batch_search_yandex.py** (строки 31, 45):

```python
# Строка 31
from scripts.search_products_yandex import YandexGPTProductSearch

# Строка 45
self.searcher = YandexGPTProductSearch(qdrant_url)  # ← ИСПОЛЬЗУЕТ!
```

**Вывод:** `batch_search_yandex.py` **импортирует и использует** класс из `search_products_yandex.py`!

---

## 📋 Основные отличия

### 1️⃣ Архитектура

**search_products_yandex.py:**
```python
class YandexGPTProductSearch:
    """Поиск товаров через YandexGPT Embeddings"""
    # Полнофункциональный поиск
    # Поддержка одиночного и пакетного режима
    # Консольный вывод
    # Сохранение в JSON
```

**batch_search_yandex.py:**
```python
class YandexGPTBatchSearch:
    """Пакетный поиск с YandexGPT и выводом в файл"""
    # Wrapper класс
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.searcher = YandexGPTProductSearch(qdrant_url)  # ← Обертка!
```

---

### 2️⃣ Функциональность

| Функция | search_products_yandex | batch_search_yandex |
|---------|------------------------|---------------------|
| **Одиночный поиск** | ✅ Поддерживается | ❌ Нет |
| **Пакетный поиск** | ✅ Через YandexGPTProductSearch | ✅ Через YandexGPTProductSearch |
| **Аргументы командной строки** | ✅ Полные | ❌ Жестко закодировано |
| **Консольный вывод** | ✅ Есть | ✅ Есть |
| **Сохранение в JSON** | ✅ Есть | ❌ Нет |
| **Сохранение в TXT** | ❌ Нет | ✅ Есть |
| **Статистика коллекции** | ✅ Есть | ❌ Нет |

---

### 3️⃣ Аргументы командной строки

**search_products_yandex.py** (строки 376-388):
```python
parser = argparse.ArgumentParser(description='Поиск товаров через YandexGPT Embeddings')
parser.add_argument('query', nargs='?', help='Текст для поиска')  # ← Принимает запрос!
parser.add_argument('--limit', type=int, default=10, help='Количество результатов')
parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
parser.add_argument('--stats', action='store_true', help='Показать статистику коллекции')
parser.add_argument('--stats-only', action='store_true', help='Только статистика')
parser.add_argument('--batch', action='store_true', help='Пакетный режим')
parser.add_argument('--queries-file', default='sample_queries.json', help='Файл с запросами')
parser.add_argument('--output-file', help='Файл для сохранения результатов')
```

**batch_search_yandex.py** (строки 188-241):
```python
async def main():
    """Главная функция"""
    # ❌ НЕТ argparse!
    # ❌ НЕТ аргументов командной строки!
    # ВСЕ жестко закодировано:
    
    queries_file = "scripts/sample_queries.json"  # ← Фиксированный путь
    searcher = YandexGPTProductSearch("http://localhost:6333")  # ← Фиксированный URL
    batch_search = YandexGPTBatchSearch("http://localhost:6333")  # ← Фиксированный URL
```

---

### 4️⃣ Сохранение результатов

**search_products_yandex.py** (строки 239-282):
```python
def save_results_to_file(self, results: List[Dict[str, Any]], output_file: str, queries: List[str] = None):
    """Сохранить результаты в файл"""
    
    # Создаем JSON файл с метаданными
    export_data = {
        "metadata": {
            "exported_at": datetime.now().isoformat(),
            "total_queries": len(queries),
            "collection_name": self.collection_name,
            "method": "yandex_gpt"
        },
        "queries": queries,
        "results": results,
        "simplified_results": simplified_results  # ← Упрощенный формат
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, ensure_ascii=False, indent=2)
    
    # Создает ДВА файла:
    # 1. Полный JSON с метаданными
    # 2. Упрощенный JSON для чтения
```

**batch_search_yandex.py** (строки 124-186):
```python
def save_results_to_file(self, results: List[Dict[str, Any]], output_file: str):
    """Сохранить результаты в текстовый файл"""
    
    # Создает TXT файл с форматированным выводом
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("РЕЗУЛЬТАТЫ ПАКЕТНОГО ПОИСКА...\n")
        f.write(f"Дата и время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        # ... форматированный текстовый вывод
```

**Вывод:**
- `search_products_yandex.py` → JSON файл (структурированный)
- `batch_search_yandex.py` → TXT файл (читабельный текст)

---

## 🔄 Workflow сравнение

### **search_products_yandex.py:**

```
Командная строка → Parser (argparse) → YandexGPTProductSearch
                                              ↓
                              Одиночный или Пакетный поиск
                                              ↓
                              JSON файл с метаданными
```

### **batch_search_yandex.py:**

```
Скрипт запускается → YandexGPTBatchSearch (wrapper)
                                      ↓
                         Использует YandexGPTProductSearch
                                      ↓
                         Пакетный поиск (только пакетный!)
                                      ↓
                         TXT файл (форматированный текст)
```

---

## 💡 Когда использовать какой?

### **search_products_yandex.py** - Когда нужно:

1. ✅ **Гибкость** - одиночный или пакетный поиск
2. ✅ **Аргументы командной строки** - настраиваемые параметры
3. ✅ **JSON формат** - структурированные данные для обработки
4. ✅ **Статистика коллекции** - информация о Qdrant
5. ✅ **Универсальность** - один скрипт для всех задач

**Примеры использования:**
```bash
# Одиночный поиск
python -m scripts.search_products_yandex "салатник" --limit 5

# Пакетный поиск
python -m scripts.search_products_yandex --batch --limit 3

# Статистика
python -m scripts.search_products_yandex --stats-only

# С выходным файлом
python -m scripts.search_products_yandex --batch --output-file my_results.json
```

---

### **batch_search_yandex.py** - Когда нужно:

1. ✅ **Простота** - без аргументов командной строки
2. ✅ **Быстрое запуск** - одна команда
3. ✅ **TXT формат** - человекочитаемый вывод
4. ✅ **Только пакетный режим** - специализация
5. ✅ **Автоматизация** - хорошо для cron/планировщика

**Пример использования:**
```bash
# Запуск (без параметров!)
python -m scripts.batch_search_yandex

# Или
python scripts/batch_search_yandex.py
```

**Что произойдет:**
- Загрузит запросы из `scripts/sample_queries.json`
- Выполнит поиск через YandexGPTProductSearch
- Сохранит в TXT файл `yandex_batch_search_results_TIMESTAMP.txt`

---

## 📊 Сравнительная таблица

| Характеристика | search_products_yandex | batch_search_yandex |
|----------------|------------------------|---------------------|
| **Позиция в коде** | Базовая функциональность | Обертка |
| **Одиночный поиск** | ✅ Да | ❌ Нет |
| **Пакетный поиск** | ✅ Да | ✅ Да |
| **Argparse** | ✅ Да | ❌ Нет |
| **JSON вывод** | ✅ Да | ❌ Нет |
| **TXT вывод** | ❌ Нет | ✅ Да |
| **Статистика** | ✅ Да | ❌ Нет |
| **Гибкость** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| **Простота** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |

---

## 🎯 Технические детали

### Импорты

**batch_search_yandex.py:**
```python
# Строка 31
from scripts.search_products_yandex import YandexGPTProductSearch
```

**Вывод:** Зависит от `search_products_yandex.py`

### Использование

**batch_search_yandex.py** (строки 44-46, 70):
```python
def __init__(self, qdrant_url: str = "http://localhost:6333"):
    self.searcher = YandexGPTProductSearch(qdrant_url)  # ← Создает экземпляр
    
async def process_query(self, query: str, ...):
    # Строка 70
    results = await self.searcher.search_similar_products(query, limit=5)
    # ↑ Вызывает метод из YandexGPTProductSearch
```

---

## 📁 Формат вывода

### search_products_yandex.py (JSON):

```json
{
  "metadata": {
    "exported_at": "2025-01-24T12:34:56",
    "total_queries": 3,
    "collection_name": "product_embeddings_yandex",
    "method": "yandex_gpt"
  },
  "queries": ["запрос1", "запрос2"],
  "results": [...],
  "simplified_results": [...]
}
```

### batch_search_yandex.py (TXT):

```
================================================================================
РЕЗУЛЬТАТЫ ПАКЕТНОГО ПОИСКА ТОВАРОВ ЧЕРЕЗ YANDEXGPT
================================================================================
Дата и время: 2025-01-24 12:34:56
Qdrant URL: http://localhost:6333
Коллекция: product_embeddings_yandex
Всего запросов: 3
Метод эмбеддингов: YandexGPT Embeddings
================================================================================

ЗАПРОС #1: салатник
------------------------------------------------------------
[РЕЗУЛЬТАТ] Найдено товаров: 2

  1. ID: 1124 | Схожесть: 0.85 | Поле: name | Чанк: 0
     Текст: Салатник большой Ботаника...
     Тип эмбединга: yandex_gpt

  2. ID: 1125 | Схожесть: 0.78 | Поле: name | Чанк: 0
     Текст: Салатник стеклянный...
     Тип эмбединга: yandex_gpt

================================================================================
...

ИТОГОВАЯ СТАТИСТИКА YANDEXGPT
================================================================================
Всего запросов: 3
Успешных запросов: 3
Неудачных запросов: 0
Всего найдено товаров: 6
Среднее количество товаров на запрос: 2.00
Процент успешных запросов: 100.0%
================================================================================
```

---

## ✅ Итоговое заключение

### Ключевые отличия:

1. **Архитектура:**
   - `search_products_yandex.py` → Основной класс
   - `batch_search_yandex.py` → Wrapper обертка

2. **Функциональность:**
   - `search_products_yandex.py` → Полная (одиночный + пакетный)
   - `batch_search_yandex.py` → Только пакетный

3. **Гибкость:**
   - `search_products_yandex.py` → Argparse + аргументы
   - `batch_search_yandex.py` → Жестко закодирован

4. **Вывод:**
   - `search_products_yandex.py` → JSON (структурированный)
   - `batch_search_yandex.py` → TXT (читабельный)

### Рекомендации:

**Используйте search_products_yandex.py когда:**
- Нужна гибкость и настройка
- Нужен JSON формат для программной обработки
- Нужен одиночный поиск
- Нужна статистика коллекции

**Используйте batch_search_yandex.py когда:**
- Нужен только пакетный поиск
- Нужен человекочитаемый TXT файл
- Нужна простота (без аргументов)
- Автоматизация через cron

**Вывод: `batch_search_yandex.py` - упрощенный wrapper для автоматизации!**

