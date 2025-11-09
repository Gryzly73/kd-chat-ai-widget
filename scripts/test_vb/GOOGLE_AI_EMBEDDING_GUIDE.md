# 🔍 Google AI модели для векторизации

## 🎯 **Обзор Google AI моделей**

Google AI предлагает несколько мощных моделей для векторизации текста через **Google AI Studio** и **Gemini API**:

---

## 📋 **Доступные модели Google AI**

| Модель | Размер вектора | Языки | Специализация | Статус |
|--------|---------------|-------|---------------|--------|
| **text-embedding-004** | 768 | Многоязычный | Универсальная | Активная |
| **text-multilingual-embedding-002** | 768 | 100+ языков | Многоязычность | Активная |
| **text-embedding-002** | 768 | Английский | Английский текст | Устарела |

---

## 🔍 **Подробное описание моделей**

### **1. text-embedding-004** 
**Универсальная модель (актуальная)**

**Характеристики:**
- **Размер вектора:** 768
- **Языки:** Многоязычная поддержка
- **Качество:** Высокое для большинства задач
- **Стоимость:** Бесплатно (с лимитами)
- **API:** Google AI Studio

**Когда использовать:**
- ✅ Универсальные задачи поиска
- ✅ Многоязычные проекты
- ✅ Когда нужна бесплатная альтернатива OpenAI

**Пример использования:**
```python
import google.generativeai as genai

# Настройка API
genai.configure(api_key="YOUR_API_KEY")

# Генерация эмбеддинга
result = genai.embed_content(
    model="text-embedding-004",
    content="Текст для векторизации"
)
embedding = result['embedding']
```

---

### **2. text-multilingual-embedding-002**
**Многоязычная модель**

**Характеристики:**
- **Размер вектора:** 768
- **Языки:** 100+ языков
- **Качество:** Отличное для многоязычных задач
- **Стоимость:** Бесплатно (с лимитами)
- **API:** Google AI Studio

**Когда использовать:**
- ✅ Международные проекты
- ✅ Сравнение текстов на разных языках
- ✅ Кросс-языковой поиск

**Пример использования:**
```python
import google.generativeai as genai

# Настройка API
genai.configure(api_key="YOUR_API_KEY")

# Генерация эмбеддинга
result = genai.embed_content(
    model="text-multilingual-embedding-002",
    content="Текст на любом языке"
)
embedding = result['embedding']
```

---

## 🆚 **Сравнение с OpenAI**

| Параметр | Google AI | OpenAI |
|----------|-----------|--------|
| **Стоимость** | Бесплатно (лимиты) | Платная |
| **Размер вектора** | 768 | 1536/3072 |
| **Языки** | 100+ | Многоязычный |
| **API** | Google AI Studio | OpenAI API |
| **Качество** | Высокое | Отличное |

---

## 💰 **Экономические преимущества**

### **Google AI:**
- ✅ **Бесплатно** для большинства задач
- ✅ Либеральные лимиты
- ✅ Нет скрытых платежей

### **OpenAI:**
- 💰 Платная модель
- 💰 Стоимость растет с объемом
- 💰 Но лучшее качество

---

## 🚀 **Практическая реализация**

### **1. Установка зависимостей:**
```bash
pip install google-generativeai
```

### **2. Настройка API ключа:**
```python
import google.generativeai as genai
genai.configure(api_key="YOUR_GOOGLE_AI_API_KEY")
```

### **3. Генерация эмбеддингов:**
```python
def generate_google_embedding(text: str, model: str = "text-embedding-004"):
    """Генерация эмбеддинга через Google AI"""
    try:
        result = genai.embed_content(
            model=model,
            content=text
        )
        return result['embedding']
    except Exception as e:
        print(f"Ошибка генерации эмбеддинга: {e}")
        return None
```

---

## 🔧 **Интеграция в наш проект**

### **Создание Google AI сервиса:**
```python
class GoogleAIEmbeddingService:
    """Сервис для генерации эмбеддингов через Google AI"""
    
    def __init__(self, model_name: str = "text-embedding-004"):
        self.model_name = model_name
        self.vector_size = 768
        self.load_model()
    
    def load_model(self):
        """Настройка Google AI API"""
        try:
            import google.generativeai as genai
            genai.configure(api_key=os.getenv("GOOGLE_AI_API_KEY"))
            logger.info(f"[SUCCESS] Google AI API настроен: {self.model_name}")
        except Exception as e:
            logger.error(f"[ERROR] Ошибка настройки Google AI API: {e}")
    
    def generate_embedding(self, text: str) -> Optional[List[float]]:
        """Генерация эмбеддинга"""
        try:
            import google.generativeai as genai
            result = genai.embed_content(
                model=self.model_name,
                content=text
            )
            return result['embedding']
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации эмбеддинга: {e}")
            return None
```

---

## 📊 **Преимущества Google AI**

### **1. Экономичность:**
- ✅ **Бесплатно** для большинства задач
- ✅ Либеральные лимиты
- ✅ Нет скрытых платежей

### **2. Многоязычность:**
- ✅ Поддержка 100+ языков
- ✅ Отличное качество для русского
- ✅ Кросс-языковой поиск

### **3. Простота:**
- ✅ Простой API
- ✅ Хорошая документация
- ✅ Быстрая интеграция

---

## ⚠️ **Ограничения Google AI**

### **1. Размер вектора:**
- ⚠️ Только 768 измерений (меньше OpenAI)
- ⚠️ Может быть менее точным для сложных задач

### **2. Лимиты:**
- ⚠️ Бесплатные лимиты могут быть исчерпаны
- ⚠️ Ограничения на количество запросов

### **3. Качество:**
- ⚠️ Может уступать OpenAI в сложных задачах
- ⚠️ Меньший размер вектора

---

## 🎯 **Рекомендации по выбору**

### **Используйте Google AI когда:**
- ✅ **Бюджет ограничен** - бесплатно
- ✅ **Многоязычный проект** - отличная поддержка языков
- ✅ **Прототипирование** - быстрый старт
- ✅ **Средние объемы** - лимиты достаточны

### **Используйте OpenAI когда:**
- ✅ **Максимальное качество** критично
- ✅ **Большие объемы** данных
- ✅ **Сложные задачи** поиска
- ✅ **Бюджет позволяет**

---

## 🚀 **План интеграции**

### **1. Создать Google AI скрипты:**
```bash
# Генерация векторов
python scripts/test_vb/generate_google_ai_vectors.py --model text-embedding-004

# Поиск в векторах
python scripts/test_vb/search_google_ai_vectors.py "запрос" --model text-embedding-004
```

### **2. Сравнить с OpenAI:**
```bash
python scripts/test_vb/compare_google_vs_openai.py --compare
```

### **3. Гибридный подход:**
- Google AI для прототипирования
- OpenAI для продакшена

---

## 🎉 **Заключение**

**Google AI - отличная альтернатива OpenAI!**

**Преимущества:**
- 💰 **Бесплатно** для большинства задач
- 🌍 **Отличная многоязычность**
- ⚡ **Быстрая интеграция**
- 📚 **Хорошая документация**

**Недостатки:**
- ⚠️ Меньший размер вектора (768 vs 1536/3072)
- ⚠️ Может уступать в качестве для сложных задач

**Рекомендация:** Попробуйте Google AI для экономии и сравните качество с OpenAI! 🚀
