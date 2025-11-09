#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Быстрый запуск тестов OpenAI Embeddings
"""

import os
import sys
import subprocess
import argparse

def run_command(command, description):
    """Запуск команды с описанием"""
    print(f"\n{description}")
    print("-" * len(description))
    
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Успешно")
            if result.stdout.strip():
                print(result.stdout)
        else:
            print("❌ Ошибка")
            if result.stderr.strip():
                print(result.stderr)
        return result.returncode == 0
    except Exception as e:
        print(f"❌ Исключение: {e}")
        return False

def main():
    """Основная функция"""
    parser = argparse.ArgumentParser(description="Быстрый запуск тестов OpenAI Embeddings")
    parser.add_argument("action", choices=["test", "generate", "search", "quick"], 
                       help="Действие для выполнения")
    parser.add_argument("--query", help="Запрос для поиска (только для search)")
    parser.add_argument("--limit", type=int, default=5, help="Количество результатов поиска")
    
    args = parser.parse_args()
    
    print("БЫСТРЫЙ ЗАПУСК ТЕСТОВ OPENAI EMBEDDINGS")
    print("=" * 50)
    
    if args.action == "test":
        # Тест модели
        success = run_command(
            f"{sys.executable} scripts/test_vb/test_openai_model.py",
            "Тестирование модели OpenAI"
        )
        
    elif args.action == "generate":
        # Генерация векторов
        success = run_command(
            f"{sys.executable} scripts/test_vb/generate_openai_vectors.py",
            "Генерация тестовых векторов"
        )
        
    elif args.action == "search":
        # Поиск
        if not args.query:
            print("❌ Для поиска необходимо указать --query")
            return
        
        success = run_command(
            f"{sys.executable} scripts/test_vb/search_openai_vectors.py \"{args.query}\" --limit {args.limit}",
            f"Поиск для запроса: '{args.query}'"
        )
        
    elif args.action == "quick":
        # Быстрый тест
        print("Запуск быстрого теста...")
        
        # Тест модели
        if run_command(
            f"{sys.executable} scripts/test_vb/test_openai_model.py",
            "Тестирование модели"
        ):
            # Генерация векторов
            if run_command(
                f"{sys.executable} scripts/test_vb/generate_openai_vectors.py",
                "Генерация векторов"
            ):
                # Тест поиска
                test_queries = ["кот", "погода", "машина"]
                for query in test_queries:
                    run_command(
                        f"{sys.executable} scripts/test_vb/search_openai_vectors.py \"{query}\" --limit 3",
                        f"Тест поиска: '{query}'"
                    )
        
        print("\n✅ Быстрый тест завершен!")
    
    if args.action != "quick":
        if success:
            print(f"\n✅ {args.action} выполнен успешно!")
        else:
            print(f"\n❌ {args.action} завершился с ошибкой!")

if __name__ == "__main__":
    main()
