# Universal Embedding Service - Исправления и использование

## ✅ Исправленные проблемы:

1. **Импорты модулей**: Добавлены все необходимые импорты в начало файла:
   - `time` - для измерения времени генерации
   - `requests` - для API вызовов YandexGPT
   - `hashlib` и `struct` - для хеш-эмбеддингов

2. **Кодировка Unicode**: Заменены эмодзи на ASCII символы для совместимости с Windows PowerShell

## 🚀 Как использовать:

### 1. Запуск тестирования:
```powershell
python -m scripts.universal_embedding_service
```

### 2. Результат показывает:
- ✅ **Sentence Transformers доступен** (основной метод)
- ⚠️ **OpenAI и YandexGPT недоступны** (нет API ключей)
- ✅ **Hash fallback доступен** (резервный метод)

### 3. Конфигурация для Qdrant:
- **Размер вектора**: 312 измерений
- **Метрика расстояния**: Cosine
- **Модель**: cointegrated/rubert-tiny2

## 📊 Производительность:

- **Первый запрос**: ~2.1 секунды (загрузка модели)
- **Последующие запросы**: ~0.02 секунды (быстро!)

## 🔧 Интеграция с проектом:

Теперь можно использовать этот сервис в других скриптах:

```python
from scripts.universal_embedding_service import UniversalEmbeddingService

# Инициализация
service = UniversalEmbeddingService()

# Генерация эмбеддинга
result = await service.generate_embedding("теплые носки")
embedding_vector = result.embedding  # [0.1, -0.2, 0.3, ...]

# Конфигурация для Qdrant
config = service.get_qdrant_config()
```

## 🎯 Следующие шаги:

1. **Обновить generate_embeddings_qdrant.py** для использования этого сервиса
2. **Создать коллекцию в Qdrant** с размером вектора 312
3. **Протестировать поиск** с новыми эмбеддингами
