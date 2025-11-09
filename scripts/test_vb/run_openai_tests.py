#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Интерактивный запуск тестов OpenAI Embeddings
"""

import os
import sys
import subprocess
import time
from datetime import datetime

def print_header():
    """Вывод заголовка"""
    print("=" * 70)
    print("ТЕСТИРОВАНИЕ OPENAI EMBEDDINGS")
    print("=" * 70)
    print("text-embedding-ada-002")
    print("=" * 70)

def check_environment():
    """Проверка окружения"""
    print("\nПРОВЕРКА ОКРУЖЕНИЯ")
    print("-" * 30)
    
    # Проверяем наличие .env файла
    if os.path.exists(".env"):
        print("✅ .env файл найден")
    else:
        print("❌ .env файл не найден")
        return False
    
    # Проверяем переменную OPENAI_API_KEY
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        print(f"✅ OPENAI_API_KEY найден: {api_key[:10]}...")
    else:
        print("❌ OPENAI_API_KEY не найден в .env файле")
        return False
    
    return True

def run_test_model():
    """Запуск теста модели"""
    print("\nТЕСТ МОДЕЛИ")
    print("-" * 20)
    print("Запускаем тест загрузки и генерации эмбеддингов...")
    
    try:
        result = subprocess.run([
            sys.executable, "scripts/test_vb/test_openai_model.py"
        ], capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            print("✅ Тест модели прошел успешно")
            print(result.stdout)
        else:
            print("❌ Тест модели завершился с ошибкой")
            print(result.stderr)
            return False
    except subprocess.TimeoutExpired:
        print("❌ Тест модели превысил время ожидания (5 минут)")
        return False
    except Exception as e:
        print(f"❌ Ошибка запуска теста модели: {e}")
        return False
    
    return True

def run_generate_vectors():
    """Запуск генерации векторов"""
    print("\nГЕНЕРАЦИЯ ВЕКТОРОВ")
    print("-" * 25)
    print("Генерируем тестовые векторы и загружаем в Qdrant...")
    
    try:
        result = subprocess.run([
            sys.executable, "scripts/test_vb/generate_openai_vectors.py"
        ], capture_output=True, text=True, timeout=600)
        
        if result.returncode == 0:
            print("✅ Генерация векторов прошла успешно")
            print(result.stdout)
        else:
            print("❌ Генерация векторов завершилась с ошибкой")
            print(result.stderr)
            return False
    except subprocess.TimeoutExpired:
        print("❌ Генерация векторов превысила время ожидания (10 минут)")
        return False
    except Exception as e:
        print(f"❌ Ошибка запуска генерации векторов: {e}")
        return False
    
    return True

def run_search_test():
    """Запуск теста поиска"""
    print("\nТЕСТ ПОИСКА")
    print("-" * 15)
    print("Тестируем поиск в сгенерированных векторах...")
    
    test_queries = [
        "кот",
        "погода",
        "машина",
        "солнце",
        "книга"
    ]
    
    for query in test_queries:
        print(f"\nТестовый запрос: '{query}'")
        try:
            result = subprocess.run([
                sys.executable, "scripts/test_vb/search_openai_vectors.py", 
                query, "--limit", "3", "--save-results"
            ], capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                print(f"✅ Поиск для '{query}' прошел успешно")
                # Показываем только краткие результаты
                lines = result.stdout.split('\n')
                for line in lines:
                    if line.startswith(('1.', '2.', '3.')) or 'Сходство:' in line:
                        print(f"   {line}")
            else:
                print(f"❌ Поиск для '{query}' завершился с ошибкой")
                print(result.stderr)
        except subprocess.TimeoutExpired:
            print(f"❌ Поиск для '{query}' превысил время ожидания")
        except Exception as e:
            print(f"❌ Ошибка поиска для '{query}': {e}")
    
    return True

def interactive_search():
    """Интерактивный поиск"""
    print("\nИНТЕРАКТИВНЫЙ ПОИСК")
    print("-" * 20)
    print("Введите запросы для поиска (пустая строка для выхода)")
    
    while True:
        query = input("\nЗапрос: ").strip()
        if not query:
            break
        
        try:
            result = subprocess.run([
                sys.executable, "scripts/test_vb/search_openai_vectors.py", 
                query, "--limit", "5"
            ], capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                print(result.stdout)
            else:
                print(f"❌ Ошибка поиска: {result.stderr}")
        except subprocess.TimeoutExpired:
            print("❌ Поиск превысил время ожидания")
        except Exception as e:
            print(f"❌ Ошибка: {e}")

def show_menu():
    """Показать меню"""
    print("\nМЕНЮ ТЕСТИРОВАНИЯ")
    print("-" * 20)
    print("1. Тест модели (загрузка и генерация эмбеддингов)")
    print("2. Генерация векторов (создание коллекции в Qdrant)")
    print("3. Тест поиска (автоматические тестовые запросы)")
    print("4. Интерактивный поиск")
    print("5. Полный тест (все пункты по порядку)")
    print("0. Выход")
    print()

def main():
    """Основная функция"""
    print_header()
    
    # Проверяем окружение
    if not check_environment():
        print("\n❌ Окружение не настроено. Завершение.")
        return
    
    while True:
        show_menu()
        choice = input("Выберите пункт (0-5): ").strip()
        
        if choice == "0":
            print("До свидания!")
            break
        elif choice == "1":
            run_test_model()
        elif choice == "2":
            run_generate_vectors()
        elif choice == "3":
            run_search_test()
        elif choice == "4":
            interactive_search()
        elif choice == "5":
            print("\nЗАПУСК ПОЛНОГО ТЕСТА")
            print("=" * 30)
            
            if run_test_model():
                if run_generate_vectors():
                    run_search_test()
                    interactive_search()
            
            print("\n✅ Полный тест завершен!")
        else:
            print("❌ Неверный выбор. Попробуйте снова.")
        
        input("\nНажмите Enter для продолжения...")

if __name__ == "__main__":
    main()
