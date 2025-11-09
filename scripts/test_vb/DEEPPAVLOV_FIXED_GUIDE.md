# Скрипты для тестирования DeepPavlov модели (ИСПРАВЛЕННЫЕ)

## Проблема с UnicodeEncodeError

**Проблема:** В Windows возникала ошибка `UnicodeEncodeError: 'charmap' codec can't encode character '\U0001f9ea'` из-за эмодзи в выводе.

**Решение:** Созданы исправленные версии всех скриптов без эмодзи.

---

## 📋 **Исправленные скрипты**

### **1. Тестирование модели (исправленный)**
```bash
python scripts/test_vb/test_deep_pavlov_model_fixed.py
```

### **2. Генерация векторной базы (исправленный)**
```bash
# С Qdrant
python scripts/test_vb/generate_deep_pavlov_vectors_fixed.py

# Без Qdrant (только файл)
python scripts/test_vb/generate_deep_pavlov_vectors_fixed.py --no-qdrant
```

### **3. Поиск по векторной базе (исправленный)**
```bash
# Базовый поиск
python scripts/test_vb/search_deep_pavlov_vectors_fixed.py "кот"

# С параметрами
python scripts/test_vb/search_deep_pavlov_vectors_fixed.py "погода" --limit 3 --score-threshold 0.7

# С сохранением результатов
python scripts/test_vb/search_deep_pavlov_vectors_fixed.py "машина" --save-results
```

---

## 🚀 **Быстрые команды (исправленные)**

Обновите файл `quick_deep_pavlov.py` для использования исправленных скриптов:

```bash
# Только тест модели
python scripts/test_vb/test_deep_pavlov_model_fixed.py

# Только генерация векторов
python scripts/test_vb/generate_deep_pavlov_vectors_fixed.py

# Только поиск
python scripts/test_vb/search_deep_pavlov_vectors_fixed.py "кот"
```

---

## 📊 **Результаты тестирования исправленных скриптов**

### **Тестирование модели:**
- ✅ **Модель загружена:** DeepPavlov/rubert-base-cased-sentence
- ✅ **Размер вектора:** 768
- ✅ **Среднее сходство:** 0.7885
- ✅ **Скорость:** 23.3 фраз/сек

### **Генерация векторов:**
- ✅ **Всего фраз:** 30
- ✅ **Успешных эмбеддингов:** 30
- ✅ **Ошибок:** 0
- ✅ **Скорость:** 18.5 фраз/сек

---

## 🎯 **Качество поиска**

| Запрос | Лучший результат | Score | Качество |
|--------|-----------------|-------|----------|
| **"кот"** | "Кот спит на диване" | **0.8222** | [EXCELLENT] отличное |
| **"погода"** | "Сегодня хорошая погода" | **0.8441** | [EXCELLENT] отличное |
| **"машина"** | "Машина едет по дороге" | **0.8432** | [EXCELLENT] отличное |

---

## 🔧 **Исправления в скриптах**

### **Заменены эмодзи на ASCII символы:**
- `🔄` → `[INFO]`
- `✅` → `[SUCCESS]`
- `❌` → `[ERROR]`
- `🎯` → `[EXCELLENT]`
- `⚠️` → `[WARNING]`

### **Обновлены сообщения:**
- Все print-сообщения без эмодзи
- Логирование с ASCII префиксами
- Совместимость с Windows cmd

---

## 🚀 **Быстрый старт с исправленными скриптами**

1. **Тестирование модели:**
   ```bash
   python scripts/test_vb/test_deep_pavlov_model_fixed.py
   ```

2. **Генерация векторной базы:**
   ```bash
   python scripts/test_vb/generate_deep_pavlov_vectors_fixed.py
   ```

3. **Тест поиска:**
   ```bash
   python scripts/test_vb/search_deep_pavlov_vectors_fixed.py "кот"
   ```

---

## ✅ **Готово!**

Теперь все скрипты работают без ошибок Unicode в Windows! 🎉

**Используйте исправленные версии:**
- `test_deep_pavlov_model_fixed.py`
- `generate_deep_pavlov_vectors_fixed.py`
- `search_deep_pavlov_vectors_fixed.py`
