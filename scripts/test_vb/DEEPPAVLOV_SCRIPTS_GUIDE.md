# 🚀 Скрипты для тестирования DeepPavlov модели

## 📋 **Доступные скрипты**

### **1. Интерактивное меню (Python)**
```bash
python scripts/test_vb/run_deep_pavlov_tests.py
```
**Возможности:**
- 🧪 Тестирование модели (без Qdrant)
- 🗄️ Генерация векторной базы
- 🔍 Поиск по векторной базе
- 🎯 Быстрый тест поиска
- 📊 Полное тестирование

### **2. Интерактивное меню (Windows Batch)**
```cmd
scripts\test_vb\run_deep_pavlov_tests.bat
```
**То же меню, но для Windows**

### **3. Быстрые команды**
```bash
# Только тест модели
python scripts/test_vb/quick_deep_pavlov.py test

# Только генерация векторов
python scripts/test_vb/quick_deep_pavlov.py generate

# Только поиск
python scripts/test_vb/quick_deep_pavlov.py search кот
python scripts/test_vb/quick_deep_pavlov.py search погода

# Полный быстрый тест
python scripts/test_vb/quick_deep_pavlov.py quick
```

---

## 🎯 **Прямые команды**

### **Тестирование модели:**
```bash
python scripts/test_vb/test_deep_pavlov_model.py
```

### **Генерация векторной базы:**
```bash
# С Qdrant
python scripts/test_vb/generate_deep_pavlov_vectors.py

# Без Qdrant (только файл)
python scripts/test_vb/generate_deep_pavlov_vectors.py --no-qdrant
```

### **Поиск по векторной базе:**
```bash
# Базовый поиск
python scripts/test_vb/search_deep_pavlov_vectors.py "кот"

# С параметрами
python scripts/test_vb/search_deep_pavlov_vectors.py "погода" --limit 3 --score-threshold 0.7

# С сохранением результатов
python scripts/test_vb/search_deep_pavlov_vectors.py "машина" --save-results
```

---

## 🔧 **Параметры команд**

### **generate_deep_pavlov_vectors.py:**
- `--qdrant-url` - URL Qdrant сервера (по умолчанию: http://localhost:6333)
- `--no-qdrant` - Не загружать в Qdrant, только файл

### **search_deep_pavlov_vectors.py:**
- `--qdrant-url` - URL Qdrant сервера (по умолчанию: http://localhost:6333)
- `--limit` - Количество результатов (по умолчанию: 5)
- `--score-threshold` - Минимальный порог релевантности (по умолчанию: 0.0)
- `--save-results` - Сохранить результаты в файл

---

## 📊 **Примеры использования**

### **1. Полное тестирование:**
```bash
# Запуск интерактивного меню
python scripts/test_vb/run_deep_pavlov_tests.py

# Выбрать опцию 5 (Полное тестирование)
```

### **2. Быстрый тест:**
```bash
python scripts/test_vb/quick_deep_pavlov.py quick
```

### **3. Тест конкретного запроса:**
```bash
python scripts/test_vb/search_deep_pavlov_vectors.py "кот" --limit 5 --save-results
```

### **4. Генерация без Qdrant:**
```bash
python scripts/test_vb/generate_deep_pavlov_vectors.py --no-qdrant
```

---

## 🎯 **Ожидаемые результаты**

### **Качество поиска:**
- **Score > 0.8** - 🎯 отличное (точное совпадение)
- **Score 0.6-0.8** - ✅ хорошее (семантически близко)
- **Score 0.4-0.6** - ⚠️ среднее (частично релевантно)
- **Score < 0.4** - ❌ низкое (мало связано)

### **Производительность:**
- **Скорость генерации:** ~20 фраз/сек
- **Размер вектора:** 768
- **Время поиска:** ~2 секунды

---

## 📁 **Выходные файлы**

### **Генерация:**
- `deep_pavlov_chunks_YYYYMMDD_HHMMSS.json` - Файл с чанками
- Коллекция в Qdrant: `deep_pavlov_test_vectors`

### **Поиск:**
- `deep_pavlov_search_results_YYYYMMDD_HHMMSS.json` - Результаты поиска

### **Тестирование:**
- `deep_pavlov_test_report_YYYYMMDD_HHMMSS.json` - Отчет тестирования

---

## 🚀 **Быстрый старт**

1. **Запустите интерактивное меню:**
   ```bash
   python scripts/test_vb/run_deep_pavlov_tests.py
   ```

2. **Выберите опцию 5 (Полное тестирование)**

3. **Дождитесь завершения всех этапов**

4. **Проверьте результаты в консоли и файлах**

---

## ⚠️ **Требования**

- **Python 3.7+**
- **sentence-transformers**
- **requests**
- **numpy**
- **Qdrant** (опционально, для векторного поиска)

---

## 🎉 **Готово!**

Теперь у вас есть все необходимые скрипты для тестирования **DeepPavlov/rubert-base-cased-sentence** модели! 🚀
