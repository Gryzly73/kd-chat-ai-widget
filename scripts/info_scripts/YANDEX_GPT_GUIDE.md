# 🚀 YandexGPT Embeddings - Инструкция по настройке и использованию

## 📋 **Созданные скрипты:**

1. **`generate_embeddings_yandex.py`** - Генерация эмбеддингов через YandexGPT API
2. **`search_products_yandex.py`** - Поиск товаров через YandexGPT Embeddings
3. **`batch_search_yandex.py`** - Пакетный поиск с выводом в файл

## 🔧 **Настройка YandexGPT API:**

### **1. Получение API ключей:**
1. Перейдите в [Yandex Cloud Console](https://console.cloud.yandex.ru/)
2. Создайте новый проект или выберите существующий
3. Перейдите в раздел "Сервисы" → "YandexGPT"
4. Создайте API ключ и получите Folder ID

### **2. Настройка переменных окружения:**

#### **В PowerShell:**
```powershell
$env:YANDEX_GPT_API_KEY="your_api_key_here"
$env:YANDEX_GPT_FOLDER_ID="your_folder_id_here"
```

#### **В файле .env (рекомендуется):**
```env
YANDEX_GPT_API_KEY=your_api_key_here
YANDEX_GPT_FOLDER_ID=your_folder_id_here
```

### **3. Проверка настройки:**
```powershell
python -m scripts.universal_embedding_service
```

Должно показать: `[OK] YandexGPT Embeddings доступен`

## 🎯 **Использование скриптов:**

### **1. Генерация эмбеддингов:**
```powershell
# Тестирование с dry-run
python -m scripts.generate_embeddings_yandex --limit 5 --dry-run

# Генерация эмбеддингов
python -m scripts.generate_embeddings_yandex --limit 10 --qdrant-url "http://localhost:6333"

# Только файлы (без Qdrant)
python -m scripts.generate_embeddings_yandex --limit 10 --no-qdrant
```

### **2. Поиск товаров:**
```powershell
# Одиночный поиск
python -m scripts.search_products_yandex "теплые носки" --qdrant-url "http://localhost:6333" --limit 5

# Статистика коллекции
python -m scripts.search_products_yandex --stats-only --qdrant-url "http://localhost:6333"
```

### **3. Пакетный поиск:**
```powershell
# Пакетный поиск с выводом в файл
python -m scripts.batch_search_yandex
```

## 📊 **Особенности YandexGPT Embeddings:**

### **Преимущества:**
- ✅ **Высокое качество** для русского языка
- ✅ **Официальная поддержка** Yandex
- ✅ **Специализация** на русском языке
- ✅ **Интеграция** с экосистемой Yandex

### **Ограничения:**
- ⚠️ **Платный API** (по запросам)
- ⚠️ **Rate limiting** (ограничения по частоте запросов)
- ⚠️ **Зависимость от интернета**
- ⚠️ **Размер вектора:** 1024 измерения (больше чем у Sentence Transformers)

### **Fallback механизм:**
- При недоступности YandexGPT API автоматически используется универсальный сервис
- Fallback на Sentence Transformers или hash-метод
- Обеспечивает стабильную работу системы

## 🔄 **Сравнение методов:**

| Критерий | YandexGPT | Sentence Transformers | Hash Fallback |
|----------|-----------|----------------------|---------------|
| **Качество для RU** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ |
| **Стоимость** | 💰 Платно | 🆓 Бесплатно | 🆓 Бесплатно |
| **Скорость** | 🐌 Медленно | ⚡ Быстро | ⚡ Очень быстро |
| **Размер вектора** | 1024 | 312 | 1536 |
| **Надежность** | ⚠️ Зависит от API | ✅ Всегда работает | ✅ Всегда работает |

## 🚀 **Рекомендуемый workflow:**

### **Для разработки:**
1. Используйте **Sentence Transformers** для быстрого тестирования
2. Переключайтесь на **YandexGPT** для финального качества
3. **Hash fallback** как резервный вариант

### **Для продакшена:**
1. **YandexGPT** как основной метод
2. **Sentence Transformers** как fallback
3. **Hash** как последний резерв

## 📁 **Структура файлов:**

```
scripts/
├── generate_embeddings_yandex.py      # Генерация через YandexGPT
├── search_products_yandex.py          # Поиск через YandexGPT
├── batch_search_yandex.py             # Пакетный поиск YandexGPT
├── universal_embedding_service.py     # Универсальный сервис
└── sample_queries.json                # Тестовые запросы

database/
├── embeddings_yandex_YYYYMMDD_HHMMSS.json  # Результаты генерации
└── yandex_batch_search_results_YYYYMMDD_HHMMSS.txt  # Результаты поиска
```

## ⚡ **Быстрый старт:**

1. **Настройте API ключи:**
   ```powershell
   $env:YANDEX_API_KEY="your_key"
   $env:YANDEX_FOLDER_ID="your_folder"
   ```

2. **Запустите Qdrant:**
   ```powershell
   .\qdrant\qdrant.exe
   ```

3. **Сгенерируйте эмбединги:**
   ```powershell
   python -m scripts.generate_embeddings_yandex --limit 5
   ```

4. **Протестируйте поиск:**
   ```powershell
   python -m scripts.search_products_yandex "теплые носки"
   ```

5. **Запустите пакетный поиск:**
   ```powershell
   python -m scripts.batch_search_yandex
   ```

## 🎉 **Готово!**

Теперь у вас есть полный набор скриптов для работы с YandexGPT Embeddings с автоматическим fallback на другие методы! 🚀
