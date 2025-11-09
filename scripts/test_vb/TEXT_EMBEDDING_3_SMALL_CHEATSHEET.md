# Шпаргалка: text-embedding-3-small

## 🚀 **Быстрый запуск**

### **1. Генерация векторной базы:**
```bash
# Полная генерация (с Qdrant)
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small

# Только файл (без Qdrant)
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small --no-qdrant
```

### **2. Поиск в векторной базе:**
```bash
# Одиночный поиск (НОВЫЙ СКРИПТ)
python scripts/test_vb/search_improved_openai_vectors.py "кот" --model text-embedding-3-small --limit 5

# Интерактивный поиск
python scripts/test_vb/search_improved_openai_vectors.py --model text-embedding-3-small

# Поиск с сохранением
python scripts/test_vb/search_improved_openai_vectors.py "погода" --model text-embedding-3-small --save-results
```

---

## 📊 **Характеристики модели**

- **Размер вектора:** 1536
- **Стоимость:** $0.00002 за 1K токенов
- **Качество:** Хорошее для большинства задач
- **Скорость:** Приемлемая (~3.8s на фразу)

---

## 🔧 **Полезные команды**

### **Сравнение моделей:**
```bash
python scripts/test_vb/compare_openai_models.py --compare
```

### **Быстрый тест:**
```bash
python scripts/test_vb/quick_openai.py quick
```

### **Интерактивное меню:**
```bash
python scripts/test_vb/run_openai_tests.py
```

---

## 💰 **Экономия**

- **В 5 раз дешевле** text-embedding-ada-002
- **В 6.5 раз дешевле** text-embedding-3-large
- **Примерная стоимость:** $0.0002-0.001 за 30 фраз

---

## 🐛 **Частые проблемы**

### **Qdrant не запущен:**
```bash
# Используйте --no-qdrant
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small --no-qdrant
```

### **Коллекция не найдена:**
```bash
# Сначала сгенерируйте векторы
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small
```

### **API ключ не найден:**
```bash
# Проверьте файл .env
echo $OPENAI_API_KEY
```

---

## 📁 **Выходные файлы**

- **Генерация:** `openai_chunks_3_small_YYYYMMDD_HHMMSS.json`
- **Поиск:** `openai_search_results_YYYYMMDD_HHMMSS.json`
- **Коллекция Qdrant:** `openai_vectors_1536`

---

## 🎯 **Типичный workflow**

```bash
# 1. Генерация
python scripts/test_vb/generate_improved_openai_vectors.py --model text-embedding-3-small

# 2. Тест поиска
python scripts/test_vb/search_openai_vectors.py "кот"

# 3. Интерактивный поиск
python scripts/test_vb/search_openai_vectors.py
```

**Готово!** 🚀
