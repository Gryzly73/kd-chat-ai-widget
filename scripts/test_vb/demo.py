#!/usr/bin/env python3
"""
Демонстрационный скрипт для тестирования Sentence Transformers
Показывает базовую работу с русскими фразами
"""

import sys
import os

# Добавляем путь к скриптам
sys.path.insert(0, os.path.dirname(__file__))

from generate_test_vectors import TestVectorGenerator
from search_test_vectors import TestVectorSearch

def demo_generation():
    """Демонстрация генерации векторов"""
    print("🚀 ДЕМОНСТРАЦИЯ ГЕНЕРАЦИИ ВЕКТОРОВ")
    print("=" * 50)
    
    generator = TestVectorGenerator()
    
    if not generator.transformer.model:
        print("❌ Модель Sentence Transformers не загружена")
        return False
    
    print(f"✅ Модель загружена: {generator.transformer.model_name}")
    print(f"📏 Размер вектора: {generator.transformer.get_vector_size()}")
    
    # Тестируем на нескольких фразах
    test_phrases = [
        "Привет, как дела?",
        "Сегодня хорошая погода",
        "Кот спит на диване"
    ]
    
    print(f"\n🧠 Тестируем генерацию эмбеддингов:")
    for phrase in test_phrases:
        embedding = generator.transformer.generate_embedding(phrase)
        if embedding:
            print(f"✅ '{phrase}' → вектор размером {len(embedding)}")
        else:
            print(f"❌ '{phrase}' → ошибка генерации")
    
    return True

def demo_search():
    """Демонстрация поиска"""
    print("\n🔍 ДЕМОНСТРАЦИЯ ПОИСКА")
    print("=" * 50)
    
    search_service = TestVectorSearch()
    
    if not search_service.transformer.model:
        print("❌ Модель Sentence Transformers не загружена")
        return False
    
    print(f"✅ Модель загружена: {search_service.transformer.model_name}")
    
    # Тестируем поиск
    test_queries = [
        "привет",
        "погода",
        "кот"
    ]
    
    print(f"\n🔍 Тестируем поиск:")
    for query in test_queries:
        print(f"\nЗапрос: '{query}'")
        embedding = search_service.transformer.generate_embedding(query)
        if embedding:
            print(f"✅ Вектор запроса создан (размер: {len(embedding)})")
        else:
            print(f"❌ Ошибка создания вектора запроса")
    
    return True

def main():
    """Главная функция демонстрации"""
    print("🧪 ДЕМОНСТРАЦИЯ ТЕСТОВЫХ СКРИПТОВ")
    print("=" * 60)
    
    # Демонстрация генерации
    if demo_generation():
        print("\n✅ Демонстрация генерации завершена успешно")
    else:
        print("\n❌ Демонстрация генерации завершена с ошибками")
    
    # Демонстрация поиска
    if demo_search():
        print("\n✅ Демонстрация поиска завершена успешно")
    else:
        print("\n❌ Демонстрация поиска завершена с ошибками")
    
    print("\n" + "=" * 60)
    print("📝 Для полного тестирования запустите:")
    print("   python scripts/test_vb/generate_test_vectors.py")
    print("   python scripts/test_vb/search_test_vectors.py 'ваш запрос'")
    print("=" * 60)

if __name__ == "__main__":
    main()
