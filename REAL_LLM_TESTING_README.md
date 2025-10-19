# 🤖 Тестирование с реальным LLM

## ✅ **Изменения применены!**

Тест `test_interactive_classification.py` теперь использует **реальный LLM** вместо моков.

## 🔧 **Что изменилось:**

### **1. Убрано мокирование:**
- ❌ Удалены фиксированные ответы из `MOCK_RESPONSES`
- ❌ Убрано мокирование провайдера `AsyncMock()`
- ❌ Удален метод `determine_response_type()`
- ❌ Убрано мокирование переменных окружения

### **2. Добавлен реальный LLM:**
- ✅ Используется реальный `AIService` с настройками из `.env`
- ✅ Реальный промпт для классификации
- ✅ Настоящие API вызовы к YandexGPT или Ollama

## 🚀 **Как запустить:**

### **1. Проверить настройки .env:**
```env
# Для YandexGPT
AI_PROVIDER=yandex
YANDEX_API_KEY=your_real_api_key_here
YANDEX_MODEL_ID=yandexgpt

# Или для Ollama
AI_PROVIDER=ollama
OLLAMA_MODEL=llama2
OLLAMA_BASE_URL=http://localhost:11434
```

### **2. Тест с одним запросом (рекомендуется сначала):**
```bash
cd backend/tests
python test_single_llm_query.py
```

### **3. Полный тест с выводом в файл:**
```bash
# Из корневой директории проекта
$env:CLASSIFICATION_TEST_OUTPUT_FILE="real_llm_results.txt"
pytest backend/tests/test_interactive_classification.py::TestInteractiveClassification::test_all_queries_classification -v -s
```

## ⚠️ **Важные моменты:**

### **Скорость:**
- Реальные LLM запросы **медленнее** чем моки
- Тест с 38 запросами может занять **2-5 минут**

### **Стоимость:**
- **YandexGPT**: Каждый запрос стоит денег (~0.01-0.05 руб за запрос)
- **Ollama**: Бесплатно, но требует локального сервера

### **Стабильность:**
- Реальные ответы могут **варьироваться** при повторных запусках
- Confidence может быть **разным** каждый раз

## 📊 **Ожидаемые результаты:**

### **С моками (старое поведение):**
```
[RESULT] Intent: search_products
[CONFIDENCE] Confidence: 0.9
[SLOTS] Extracted slots:
   - keywords: товар
   - category: обувь
   - price_max: 5000
   - brand: Nike
```

### **С реальным LLM (новое поведение):**
```
[RESULT] Intent: search_products
[CONFIDENCE] Confidence: 0.87
[SLOTS] Extracted slots:
   - keywords: красные кроссовки
   - category: обувь
   - price_max: 5000
   - color: красный
   - brand: Nike
```

## 🎯 **Рекомендуемый порядок тестирования:**

1. **Сначала**: `python test_single_llm_query.py` - проверить работу LLM
2. **Затем**: Тест с 5-10 запросами для проверки качества
3. **Наконец**: Полный тест с 38 запросами

## 🔍 **Отладка проблем:**

### **Если тест не запускается:**
- Проверьте `.env` файл
- Убедитесь, что API ключ действителен
- Для Ollama: проверьте, что сервер запущен

### **Если качество классификации плохое:**
- Настройте промпт в фикстуре `mock_prompt`
- Проверьте примеры в промпте
- Попробуйте другой LLM провайдер

## 🎉 **Готово!**

Теперь ваш тест использует реальный LLM и будет показывать настоящие результаты классификации!
