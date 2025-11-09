#!/usr/bin/env python3
"""
Скрипт для анализа и оценки результатов поиска
"""

import json
import sys
from pathlib import Path

def load_and_analyze(json_file: str):
    """Загрузить и проанализировать результаты"""
    
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    evaluations = []
    
    for idx, item in enumerate(data, 1):
        query = item.get('original_query', '')
        results = item.get('results', [])
        
        if not results:
            product_name = "Нет результатов"
            product_id = None
            score_val = 0.0
        else:
            first_result = results[0]
            payload = first_result.get('payload', {})
            product_name = payload.get('product_name', 'N/A')
            product_id = payload.get('product_id')
            score_val = first_result.get('score', 0.0)
        
        evaluations.append({
            'num': idx,
            'query': query,
            'product_name': product_name,
            'product_id': product_id,
            'score': score_val
        })
    
    return evaluations

def generate_report(evaluations):
    """Генерировать отчет в формате markdown"""
    
    report = []
    report.append("# Оценка адекватности результатов поиска\n")
    report.append("## Оцениваем первые результаты для каждого запроса\n")
    report.append("**Шкала:**")
    report.append("- **2** = адекватно")
    report.append("- **1** = сомнительно  ")
    report.append("- **0** = не в тему\n")
    report.append("---\n")
    report.append("## Результаты оценки:\n")
    
    for eval_item in evaluations:
        report.append(f"### {eval_item['num']}. \"{eval_item['query']}\"")
        if eval_item['product_id']:
            report.append(f"**Результат:** {eval_item['product_name']} (product_id: {eval_item['product_id']})")
        else:
            report.append(f"**Результат:** {eval_item['product_name']}")
        report.append(f"**Оценка: ?** - [требуется оценка]")
        report.append("\n---\n")
    
    report.append("\n## Итоговая статистика\n")
    report.append("**Всего оценок:** ?  ")
    report.append("**Адекватно (2):** ?  ")
    report.append("**Сомнительно (1):** ?  ")
    report.append("**Не в тему (0):** ?\n")
    report.append("**Процент адекватных ответов: ?%**\n")
    
    return "\n".join(report)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Использование: python evaluate_search_results.py <путь_к_json>")
        sys.exit(1)
    
    json_file = sys.argv[1]
    evaluations = load_and_analyze(json_file)
    report = generate_report(evaluations)
    
    output_file = Path(json_file).parent / f"evaluation_{Path(json_file).stem.split('_')[-1]}.md"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"Отчет создан: {output_file}")
    print(f"\nВсего запросов: {len(evaluations)}")
    
    # Выводим первые 5 для проверки
    print("\nПервые 5 результатов:")
    for eval_item in evaluations[:5]:
        print(f"{eval_item['num']}. \"{eval_item['query']}\" -> {eval_item['product_name']}")

