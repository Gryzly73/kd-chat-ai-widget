#!/usr/bin/env python3
"""
Создание финального отчета с оценками всех результатов
"""

import json
from pathlib import Path

# Ручные оценки на основе анализа запроса и результата
# Формат: номер: оценка (2=адекватно, 1=сомнительно, 0=не в тему)
EVALUATIONS = {}

def load_all_data(json_file):
    """Загрузить все данные"""
    with open(json_file, 'r', encoding='utf-8') as f:
        return json.load(f)

def extract_all_results(data):
    """Извлечь все первые результаты"""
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

def evaluate_result(result_item):
    """Оценить результат на основе анализа запроса и продукта"""
    query_lower = result_item['query'].lower()
    product_lower = result_item['product_name'].lower()
    category = result_item.get('category', '').lower()
    
    # Анализ на основе ключевых слов и логики
    
    # Проверка на явное несоответствие категорий
    if 'чашки для кофе' in query_lower or 'кружки для капучино' in query_lower:
        if 'чайник' in product_lower or 'чаша' in product_lower:
            return 0  # Не в тему
        if 'кружк' in product_lower or 'чашк' in product_lower:
            return 2  # Адекватно
        return 1  # Сомнительно
    
    if 'посуда без рисунков' in query_lower or 'минимализм' in query_lower:
        if 'ботаника' in product_lower or 'пионы' in product_lower:
            return 1  # Сомнительно - есть рисунок
        if any(word in product_lower for word in ['тарелк', 'блюд', 'посуда']):
            return 2  # Адекватно если посуда
    
    if 'скатерти из льна' in query_lower:
        if 'скатерть' in product_lower:
            return 1 if not result_item.get('material') else 2  # Сомнительно если материал не указан
        return 0
    
    if 'ваз' in query_lower:
        if 'ваз' in product_lower:
            return 2
        return 0
    
    if 'плед' in query_lower:
        if 'плед' in product_lower:
            return 2
        return 0
    
    if 'подушк' in query_lower:
        if 'подушк' in product_lower:
            return 2
        return 0
    
    if 'подарок' in query_lower:
        # Подарок может быть любым товаром для дома
        if any(word in category for word in ['декор', 'посуда', 'текстиль']):
            return 2
        return 1
    
    if 'спальн' in query_lower:
        if any(word in product_lower for word in ['подушк', 'постельн', 'плед', 'одеял']):
            return 2
        return 0
    
    if 'ванн' in query_lower:
        if any(word in product_lower for word in ['полотенц', 'коврик', 'ванн']):
            return 2
        return 0
    
    if 'тарелки' in query_lower:
        if 'тарелк' in product_lower:
            return 2
        return 0
    
    # Базовые проверки соответствия
    query_keywords = set(query_lower.split())
    product_keywords = set(product_lower.split())
    
    # Если есть пересечение ключевых слов
    if len(query_keywords.intersection(product_keywords)) > 0:
        return 2  # Предположительно адекватно
    
    return None  # Требует ручной оценки

def generate_final_report(results):
    """Генерировать финальный отчет"""
    
    md = []
    md.append("# Оценка адекватности результатов поиска (full_characteristics)\n")
    md.append(f"**Дата анализа:** 2025-10-31")
    md.append(f"**Источник:** search_full_characteristics_results_20251031_053203.json\n")
    md.append("## Оцениваем первые результаты для каждого запроса\n")
    md.append("**Шкала:**")
    md.append("- **2** = адекватно")
    md.append("- **1** = сомнительно  ")
    md.append("- **0** = не в тему\n")
    md.append("---\n")
    md.append("## Результаты оценки:\n")
    
    evaluations_list = []
    adequate = 0
    questionable = 0
    irrelevant = 0
    
    for r in results:
        md.append(f"### {r['num']}. \"{r['query']}\"")
        if r['product_id']:
            md.append(f"**Результат:** {r['product_name']} (product_id: {r['product_id']})")
            if r.get('category'):
                md.append(f"**Категория:** {r['category']}")
        else:
            md.append(f"**Результат:** {r['product_name']}")
        
        # Попытка автоматической оценки
        auto_eval = evaluate_result(r)
        if auto_eval is not None:
            evaluation = auto_eval
        else:
            # Для остальных требуется ручная оценка
            evaluation = '?'
        
        evaluations_list.append(evaluation)
        
        if evaluation == 2:
            md.append("**Оценка: 2** ✅ - адекватно")
            adequate += 1
        elif evaluation == 1:
            md.append("**Оценка: 1** ⚠️ - сомнительно")
            questionable += 1
        elif evaluation == 0:
            md.append("**Оценка: 0** ❌ - не в тему")
            irrelevant += 1
        else:
            md.append("**Оценка: ?** - [требуется ручная оценка]")
        
        md.append(f"**Score:** {r['score']:.4f}")
        md.append("\n---\n")
    
    # Статистика
    total_evaluated = adequate + questionable + irrelevant
    total_queries = len(results)
    
    md.append("\n## Итоговая статистика\n")
    md.append(f"**Всего запросов:** {total_queries}")
    md.append(f"**Автоматически оценено:** {total_evaluated}")
    md.append(f"**Требует ручной оценки:** {total_queries - total_evaluated}")
    md.append(f"\n**Адекватно (2):** {adequate}")
    md.append(f"**Сомнительно (1):** {questionable}")
    md.append(f"**Не в тему (0):** {irrelevant}")
    
    if total_evaluated > 0:
        percentage = (adequate / total_evaluated * 100)
        md.append(f"\n**Процент адекватных ответов: {percentage:.1f}%** (из {total_evaluated} оцененных)")
    
    md.append("\n---\n")
    md.append("\n**Примечание:** Часть запросов требует ручной оценки для точности.")
    
    return "\n".join(md)

if __name__ == "__main__":
    json_file = Path("results/search_full_characteristics_results_20251031_053203.json")
    
    print("Загрузка данных...")
    data = load_all_data(json_file)
    print(f"Загружено {len(data)} запросов")
    
    print("Извлечение результатов...")
    results = extract_all_results(data)
    
    print("Генерация отчета с оценками...")
    report = generate_final_report(results)
    
    output_file = Path("results/evaluation_full_characteristics_final_20251031.md")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"Отчет создан: {output_file}")

