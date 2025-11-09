#!/usr/bin/env python3
"""
Полный анализ результатов поиска с оценками
"""

import json
from pathlib import Path

def load_data(json_file):
    """Загрузить данные"""
    with open(json_file, 'r', encoding='utf-8') as f:
        return json.load(f)

def extract_first_results(data):
    """Извлечь первые результаты для каждого запроса"""
    results = []
    for idx, item in enumerate(data, 1):
        query = item.get('original_query', '')
        results_list = item.get('results', [])
        
        if not results_list:
            result = {
                'num': idx,
                'query': query,
                'product_name': 'Нет результатов',
                'product_id': None,
                'category': None,
                'material': None,
                'color': None,
                'size': None,
                'score': 0.0
            }
        else:
            first = results_list[0]
            payload = first.get('payload', {})
            result = {
                'num': idx,
                'query': query,
                'product_name': payload.get('product_name', 'N/A'),
                'product_id': payload.get('product_id'),
                'category': payload.get('category_name', ''),
                'material': payload.get('material', ''),
                'color': payload.get('color', ''),
                'size': payload.get('size', ''),
                'score': first.get('score', 0.0)
            }
        
        results.append(result)
    
    return results

def evaluate_query(query_lower, product_name, category, query_text):
    """
    Автоматическая базовая оценка (требует ручной проверки)
    Возвращает оценку или None для ручной оценки
    """
    # Базовые правила для оценки
    # Это только подсказки, требует ручной проверки
    
    # Ключевые слова соответствия
    query_words = set(query_lower.split())
    
    # Если продукт точно соответствует запросу
    if any(word in product_name.lower() for word in query_words if len(word) > 3):
        # Более детальная проверка требуется
        pass
    
    return None  # Всегда требует ручной оценки для точности

def generate_report_with_evaluations(results):
    """Генерировать полный отчет с оценками"""
    
    md = []
    md.append("# Оценка адекватности результатов поиска (full_characteristics)\n")
    md.append("## Оцениваем первые результаты для каждого запроса\n")
    md.append("**Шкала:**")
    md.append("- **2** = адекватно")
    md.append("- **1** = сомнительно  ")
    md.append("- **0** = не в тему\n")
    md.append("---\n")
    md.append("## Результаты оценки:\n")
    
    for r in results:
        md.append(f"### {r['num']}. \"{r['query']}\"")
        if r['product_id']:
            md.append(f"**Результат:** {r['product_name']} (product_id: {r['product_id']})")
            if r.get('category'):
                md.append(f"**Категория:** {r['category']}")
            if r.get('material'):
                md.append(f"**Материал:** {r['material']}")
            if r.get('color'):
                md.append(f"**Цвет:** {r['color']}")
            if r.get('size'):
                md.append(f"**Размер:** {r['size']}")
        else:
            md.append(f"**Результат:** {r['product_name']}")
        md.append(f"**Score:** {r['score']:.4f}")
        md.append(f"**Оценка: ?** - [требуется оценка]")
        md.append("\n---\n")
    
    md.append("\n## Итоговая статистика\n")
    md.append(f"**Всего запросов:** {len(results)}")
    md.append("**Оценено:** ?")
    md.append("**Адекватно (2):** ?")
    md.append("**Сомнительно (1):** ?")
    md.append("**Не в тему (0):** ?")
    md.append("\n**Процент адекватных ответов: ?%**\n")
    
    return "\n".join(md)

if __name__ == "__main__":
    json_file = Path("results/search_full_characteristics_results_20251031_053203.json")
    
    print("Загрузка данных...")
    data = load_data(json_file)
    print(f"Загружено {len(data)} запросов")
    
    print("Извлечение результатов...")
    results = extract_first_results(data)
    
    print("Генерация отчета...")
    report = generate_report_with_evaluations(results)
    
    output_file = Path("results/evaluation_full_characteristics_complete_20251031.md")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"Отчет создан: {output_file}")
    print(f"\nВсего запросов: {len(results)}")
    print("\nПримеры первых 5:")
    for r in results[:5]:
        print(f"  {r['num']}. {r['query'][:60]}... -> {r['product_name']}")

