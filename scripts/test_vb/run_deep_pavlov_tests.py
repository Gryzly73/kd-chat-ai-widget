#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт для быстрого запуска тестирования DeepPavlov модели
"""

import os
import sys
import subprocess
import time
from datetime import datetime

def print_header(title):
    """Печать заголовка"""
    print("\n" + "=" * 60)
    print(f"🚀 {title}")
    print("=" * 60)

def run_command(command, description):
    """Запуск команды с описанием"""
    print(f"\n🔄 {description}")
    print(f"Команда: {command}")
    print("-" * 40)
    
    start_time = time.time()
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        end_time = time.time()
        
        if result.returncode == 0:
            print(f"✅ Успешно выполнено за {end_time - start_time:.2f}s")
            if result.stdout:
                print("Вывод:")
                print(result.stdout)
        else:
            print(f"❌ Ошибка выполнения (код: {result.returncode})")
            if result.stderr:
                print("Ошибка:")
                print(result.stderr)
    except Exception as e:
        print(f"❌ Исключение: {e}")

def main():
    """Основная функция"""
    print_header("ТЕСТИРОВАНИЕ DEEPPAVLOV МОДЕЛИ")
    print("Специализированная модель для русского языка")
    print("DeepPavlov/rubert-base-cased-sentence")
    
    # Проверяем наличие Qdrant
    print("\n🔍 Проверяем доступность Qdrant...")
    try:
        import requests
        response = requests.get("http://localhost:6333/collections", timeout=5)
        if response.status_code == 200:
            print("✅ Qdrant доступен на localhost:6333")
            qdrant_available = True
        else:
            print("⚠️ Qdrant недоступен")
            qdrant_available = False
    except:
        print("⚠️ Qdrant недоступен")
        qdrant_available = False
    
    # Меню выбора
    while True:
        print("\n📋 МЕНЮ ВЫБОРА:")
        print("1. 🧪 Тестирование модели (без Qdrant)")
        print("2. 🗄️ Генерация векторной базы")
        print("3. 🔍 Поиск по векторной базе")
        print("4. 🎯 Быстрый тест поиска")
        print("5. 📊 Полное тестирование")
        print("6. 🚪 Выход")
        
        choice = input("\nВыберите опцию (1-6): ").strip()
        
        if choice == "1":
            print_header("ТЕСТИРОВАНИЕ МОДЕЛИ")
            run_command(
                "python scripts/test_vb/test_deep_pavlov_model.py",
                "Запуск тестирования DeepPavlov модели"
            )
            
        elif choice == "2":
            print_header("ГЕНЕРАЦИЯ ВЕКТОРНОЙ БАЗЫ")
            if not qdrant_available:
                print("⚠️ Qdrant недоступен, генерируем только файл...")
                run_command(
                    "python scripts/test_vb/generate_deep_pavlov_vectors.py --no-qdrant",
                    "Генерация векторов без Qdrant"
                )
            else:
                run_command(
                    "python scripts/test_vb/generate_deep_pavlov_vectors.py",
                    "Генерация векторной базы в Qdrant"
                )
                
        elif choice == "3":
            print_header("ПОИСК ПО ВЕКТОРНОЙ БАЗЕ")
            if not qdrant_available:
                print("❌ Qdrant недоступен, поиск невозможен")
                continue
                
            query = input("Введите поисковый запрос: ").strip()
            if not query:
                print("❌ Пустой запрос")
                continue
                
            limit = input("Количество результатов (по умолчанию 5): ").strip()
            limit = limit if limit.isdigit() else "5"
            
            threshold = input("Минимальный порог релевантности (по умолчанию 0.0): ").strip()
            threshold = threshold if threshold.replace('.', '').isdigit() else "0.0"
            
            save_results = input("Сохранить результаты в файл? (y/n): ").strip().lower() == 'y'
            
            command = f"python scripts/test_vb/search_deep_pavlov_vectors.py \"{query}\" --limit {limit} --score-threshold {threshold}"
            if save_results:
                command += " --save-results"
                
            run_command(command, f"Поиск по запросу: '{query}'")
            
        elif choice == "4":
            print_header("БЫСТРЫЙ ТЕСТ ПОИСКА")
            if not qdrant_available:
                print("❌ Qdrant недоступен, тест невозможен")
                continue
                
            test_queries = ["кот", "погода", "машина", "солнце", "привет"]
            
            for query in test_queries:
                run_command(
                    f"python scripts/test_vb/search_deep_pavlov_vectors.py \"{query}\" --limit 3",
                    f"Быстрый тест: '{query}'"
                )
                time.sleep(1)  # Небольшая пауза между запросами
                
        elif choice == "5":
            print_header("ПОЛНОЕ ТЕСТИРОВАНИЕ")
            
            # 1. Тестирование модели
            run_command(
                "python scripts/test_vb/test_deep_pavlov_model.py",
                "Этап 1: Тестирование модели"
            )
            
            if qdrant_available:
                # 2. Генерация векторной базы
                run_command(
                    "python scripts/test_vb/generate_deep_pavlov_vectors.py",
                    "Этап 2: Генерация векторной базы"
                )
                
                # 3. Тестирование поиска
                test_queries = ["кот", "погода", "машина"]
                for query in test_queries:
                    run_command(
                        f"python scripts/test_vb/search_deep_pavlov_vectors.py \"{query}\" --save-results",
                        f"Этап 3: Тест поиска '{query}'"
                    )
                    time.sleep(1)
            else:
                print("⚠️ Qdrant недоступен, пропускаем этапы с векторной базой")
                
            print("\n✅ Полное тестирование завершено!")
            
        elif choice == "6":
            print("\n👋 До свидания!")
            break
            
        else:
            print("❌ Неверный выбор, попробуйте снова")

if __name__ == "__main__":
    main()
