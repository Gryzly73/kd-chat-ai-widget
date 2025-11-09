#!/usr/bin/env python3
"""
Скрипт для анализа результатов поиска
Оценивает первый результат каждого запроса по шкале: 2=адекватно, 1=сомнительно, 0=не в тему
"""

import json
import sys
from pathlib import Path
from typing import List, Dict, Any

def analyze_results(json_file: str) -> None:
    """Анализ результатов поиска"""
    
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    if not isinstance(data, list):
        print("Ошибка: файл должен содержать массив запросов")
        return
    
    results = []
    
    for idx, item in enumerate(data, 1):
        original_query = item.get('original_query', '')
        results_list = item.get('results', [])
        
        if not results_list:
            # Нет результатов
            first_result = None
            product_name = "Нет результатов"
            product_id = None
        else:
            # Берем первый результат (с максимальным score)
            first_result = results_list[0]
            payload = first_result.get('payload', {})
            product_name = payload.get('product_name', 'N/A')
            product_id = payload.get('product_id', None)
        
        results.append({
            'num': idx,
            'query': original_query,
            'product_name': product_name,
            'product_id': product_id,
            'first_result': first_result
        })
    
    # Выводим результаты для ручной оценки
    print("# Оценка адекватности результатов поиска\n")
    print("## Оцениваем первые результаты для каждого запроса\n")
    print("**Шкала:**")
    print("- **2** = адекватно")
    print("- **1** = сомнительно  ")
    print("- **0** = не в тему\n")
    print("---\n")
    print("## Результаты оценки:\n")
    
    for result in results:
        print(f"### {result['num']}. \"{result['query']}\"")
        if result['product_id']:
            print(f"**Результат:** {result['product_name']} (product_id: {result['product_id']})")
        else:
            print(f"**Результат:** {result['product_name']}")
        print(f"**Оценка: ?** - [требуется ручная оценка]")
        print("\n---\n")
    
    print("\n## После заполнения оценок:")
    print("\n**Итоговая статистика**")
    print("\n**Всего оценок:** ?")
    print("**Адекватно (2):** ?")
    print("**Сомнительно (1):** ?")
    print("**Не в тему (0):** ?")
    print("\n**Процент адекватных ответов: ?%**")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Использование: python analyze_search_results.py <путь_к_json_файлу>")
        sys.exit(1)
    
    json_file = sys.argv[1]
    analyze_results(json_file)

