#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Быстрые команды для тестирования DeepPavlov модели
"""

import os
import sys
import subprocess

def run_quick_test():
    """Быстрый тест модели"""
    print("🧪 БЫСТРЫЙ ТЕСТ DEEPPAVLOV МОДЕЛИ")
    print("=" * 50)
    
    # Тестирование модели
    print("\n1. Тестирование модели...")
    subprocess.run(["python", "scripts/test_vb/test_deep_pavlov_model.py"])
    
    # Генерация векторов
    print("\n2. Генерация векторной базы...")
    subprocess.run(["python", "scripts/test_vb/generate_deep_pavlov_vectors.py"])
    
    # Тест поиска
    print("\n3. Тест поиска...")
    test_queries = ["кот", "погода", "машина"]
    for query in test_queries:
        print(f"\n🔍 Тест запроса: '{query}'")
        subprocess.run([
            "python", "scripts/test_vb/search_deep_pavlov_vectors.py", 
            query, "--limit", "3"
        ])
    
    print("\n✅ Быстрый тест завершен!")

def run_model_test():
    """Только тест модели"""
    print("🧪 ТЕСТ МОДЕЛИ DEEPPAVLOV")
    print("=" * 40)
    subprocess.run(["python", "scripts/test_vb/test_deep_pavlov_model.py"])

def run_generation():
    """Только генерация векторов"""
    print("🗄️ ГЕНЕРАЦИЯ ВЕКТОРОВ DEEPPAVLOV")
    print("=" * 40)
    subprocess.run(["python", "scripts/test_vb/generate_deep_pavlov_vectors.py"])

def run_search(query="кот"):
    """Только поиск"""
    print(f"🔍 ПОИСК DEEPPAVLOV: '{query}'")
    print("=" * 40)
    subprocess.run([
        "python", "scripts/test_vb/search_deep_pavlov_vectors.py", 
        query, "--limit", "5", "--save-results"
    ])

if __name__ == "__main__":
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "test":
            run_model_test()
        elif command == "generate":
            run_generation()
        elif command == "search":
            query = sys.argv[2] if len(sys.argv) > 2 else "кот"
            run_search(query)
        elif command == "quick":
            run_quick_test()
        else:
            print("❌ Неизвестная команда")
            print("Доступные команды: test, generate, search, quick")
    else:
        print("🚀 БЫСТРЫЕ КОМАНДЫ DEEPPAVLOV")
        print("=" * 40)
        print("Использование:")
        print("  python scripts/test_vb/quick_deep_pavlov.py test")
        print("  python scripts/test_vb/quick_deep_pavlov.py generate")
        print("  python scripts/test_vb/quick_deep_pavlov.py search [запрос]")
        print("  python scripts/test_vb/quick_deep_pavlov.py quick")
        print("\nПримеры:")
        print("  python scripts/test_vb/quick_deep_pavlov.py search кот")
        print("  python scripts/test_vb/quick_deep_pavlov.py search погода")
        print("  python scripts/test_vb/quick_deep_pavlov.py quick")
