# Проверка векторной базы данных

## 🎯 **Как проверить какая загружена векторная база из какой модели?**

### **📋 Созданные скрипты для проверки:**

1. **`inspect_vector_database.py`** - Полная инспекция с детальным анализом
2. **`check_vector_database.py`** - Быстрая проверка с основной информацией  
3. **`quick_check_db.py`** - Простая команда для быстрого просмотра

---

## 🚀 **Способы проверки:**

### **1. Быстрая проверка (рекомендуется):**
```bash
python scripts/test_vb/quick_check_db.py
```

**Вывод:**
```
Найдено коллекций: 5

improved_test_russian_vectors: intfloat/multilingual-e5-large
deep_pavlov_test_vectors: DeepPavlov/rubert-base-cased-sentence
product_embeddings_yandex: cointegrated/rubert-tiny2
product_embeddings: cointegrated/rubert-tiny2
test_russian_vectors: cointegrated/rubert-tiny2
```

### **2. Детальная проверка:**
```bash
python scripts/test_vb/check_vector_database.py
```

**Вывод:**
```
ПРОВЕРКА ВЕКТОРНОЙ БАЗЫ ДАННЫХ
==================================================
Найдено коллекций: 5

КОЛЛЕКЦИЯ: deep_pavlov_test_vectors
------------------------------
Размер вектора: 768
Метрика расстояния: Cosine
Модель: DeepPavlov/rubert-base-cased-sentence
Модель (из данных): DeepPavlov/rubert-base-cased-sentence
Пример текста: Привет, как дела?
```

### **3. Полная инспекция:**
```bash
python scripts/test_vb/inspect_vector_database.py
```

**Включает:**
- Детальную информацию о каждой коллекции
- Примеры точек с payload
- Сохранение отчета в JSON файл
- Сводку по всем коллекциям

---

## 🔍 **Определение модели по размеру вектора:**

| Размер вектора | Модель |
|----------------|--------|
| **312** | `cointegrated/rubert-tiny2` |
| **768** | `DeepPavlov/rubert-base-cased-sentence` или `paraphrase-multilingual-mpnet-base-v2` |
| **1024** | `intfloat/multilingual-e5-large` или `DeepPavlov/rubert-large-cased` |
| **1536** | `Hash Fallback` (псевдо-эмбеддинги) |
| **384** | `all-MiniLM-L6-v2` |
| **512** | `paraphrase-multilingual-MiniLM-L12-v2` |

---

## 📊 **Ваши текущие коллекции:**

### **Активные коллекции:**
1. **`deep_pavlov_test_vectors`** - DeepPavlov/rubert-base-cased-sentence (768)
2. **`improved_test_russian_vectors`** - intfloat/multilingual-e5-large (1024)
3. **`test_russian_vectors`** - cointegrated/rubert-tiny2 (312)

### **Пустые коллекции:**
4. **`product_embeddings`** - cointegrated/rubert-tiny2 (312)
5. **`product_embeddings_yandex`** - cointegrated/rubert-tiny2 (312)

---

## 🎯 **Рекомендации:**

### **Для тестирования:**
- **`deep_pavlov_test_vectors`** - лучший баланс качества и скорости
- **`improved_test_russian_vectors`** - максимальное качество
- **`test_russian_vectors`** - максимальная скорость

### **Для продакшена:**
- **`product_embeddings`** - основная коллекция товаров (пустая, нужно заполнить)

---

## 🔧 **Дополнительные параметры:**

### **Проверка конкретной коллекции:**
```bash
python scripts/test_vb/inspect_vector_database.py --collection deep_pavlov_test_vectors
```

### **Проверка другого Qdrant сервера:**
```bash
python scripts/test_vb/check_vector_database.py --qdrant-url http://localhost:6334
```

---

## ✅ **Готово!**

Теперь вы можете легко проверить:
- Какие коллекции загружены
- Какие модели используются
- Размеры векторов
- Примеры данных

**Используйте `python scripts/test_vb/quick_check_db.py` для быстрой проверки!** 🚀
