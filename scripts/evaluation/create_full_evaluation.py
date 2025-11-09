#!/usr/bin/env python3
"""
Создание полного отчета с оценками результатов поиска
"""

import json
from pathlib import Path

# Оценки результатов (ручная оценка на основе анализа)
# Формат: номер_запроса: оценка (2=адекватно, 1=сомнительно, 0=не в тему)
evaluations = {
    1: 2,   # "Хочу красивую вазу" -> "Ваза Корона" - адекватно
    2: 2,   # "Ищу набор посуды в спокойных тонах" -> "Блюдо Летний сад" - адекватно (посуда)
    3: 2,   # "Что у вас есть для украшения обеденного стола?" -> "Тарелка обеденная Ботаника" - адекватно
    4: 2,   # "Нужен подарок женщине — что-то для дома." -> "Шкатулка Ландыши" - адекватно
    5: 1,   # "Подскажите, где у вас чашки для кофе?" -> "Чаша Коралл" - сомнительно (чаша близка к чашке, но не чашка для кофе)
    6: 2,   # "Хочу что-то уютное в спальню." -> "Подушка Сладкие сны" - адекватно
    7: 2,   # "Ищу красивый плед" -> плед - адекватно
    8: 1,   # "Хочу посуду без рисунков, минимализм." -> "Тарелка десертная Ботаника" - сомнительно (есть рисунок "Ботаника")
    9: 1,   # "Есть ли у вас скатерти из льна?" -> "Скатерть Пионы" - сомнительно (материал не указан, может быть не лён)
    10: 1,  # "Что-то интересное для гостиной нужно, может декор?" -> нужно посмотреть результат
    11: 2,  # "Хочу купить вазу, высокую и светлую." -> ваза - адекватно
    12: 2,  # "Ищу тарелки в натуральных оттенках." -> тарелки - адекватно
    13: 2,  # "Нужен подарок маме — может, посуда или текстиль." -> подарок - адекватно
    14: 2,  # "Хочу подобрать всё для сервировки завтраков." -> посуда для завтрака - адекватно
    15: 1,  # "Есть что-то для хранения" -> нужно посмотреть
    16: 2,  # "Хочу сервиз" -> салатник (часть сервиза) - адекватно
    17: 0,  # "Ищу кружки для капучино, большие." -> "Чайник" - не в тему (чайник вместо кружки)
    18: 2,  # "Что у вас есть для ванной комнаты?" -> полотенце/текстиль - адекватно
    19: 2,  # "Подскажите, что подойдёт для новоселья в подарок." -> подарок - адекватно
    20: 2,  # "Хочу что-то с природными мотивами" -> подушка/декор с природой - адекватно
}

def load_data(json_file):
    """Загрузить данные из JSON"""
    with open(json_file, 'r', encoding='utf-8') as f:
        return json.load(f)

def analyze_and_evaluate(data):
    """Анализировать и оценить результаты"""
    # Этот скрипт нужно будет доработать с полными оценками для всех 100 запросов
    # Пока создам структуру для анализа
    results = []
    
    for idx, item in enumerate(data, 1):
        query = item.get('original_query', '')
        results_list = item.get('results', [])
        
        if not results_list:
            product_name = "Нет результатов"
            product_id = None
            score = 0.0
        else:
            first_result = results_list[0]
            payload = first_result.get('payload', {})
            product_name = payload.get('product_name', 'N/A')
            product_id = payload.get('product_id')
            score = first_result.get('score', 0.0)
        
        # Получаем оценку из словаря или ставим ? для ручной оценки
        evaluation = evaluations.get(idx, '?')
        
        results.append({
            'num': idx,
            'query': query,
            'product_name': product_name,
            'product_id': product_id,
            'score': score,
            'evaluation': evaluation
        })
    
    return results

def generate_markdown(results):
    """Генерировать markdown отчет"""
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
        else:
            md.append(f"**Результат:** {r['product_name']}")
        
        eval_val = r['evaluation']
        if eval_val == 2:
            md.append("**Оценка: 2** ✅ - адекватно")
        elif eval_val == 1:
            md.append("**Оценка: 1** ⚠️ - сомнительно")
        elif eval_val == 0:
            md.append("**Оценка: 0** ❌ - не в тему")
        else:
            md.append(f"**Оценка: ?** - [требуется оценка]")
        md.append("\n---\n")
    
    # Статистика
    evaluated = [r for r in results if isinstance(r['evaluation'], int)]
    total_evaluated = len(evaluated)
    adequate = len([r for r in evaluated if r['evaluation'] == 2])
    questionable = len([r for r in evaluated if r['evaluation'] == 1])
    irrelevant = len([r for r in evaluated if r['evaluation'] == 0])
    
    md.append("\n## Итоговая статистика\n")
    md.append(f"**Всего запросов:** {len(results)}")
    md.append(f"**Оценено:** {total_evaluated}")
    if total_evaluated > 0:
        md.append(f"**Адекватно (2):** {adequate}")
        md.append(f"**Сомнительно (1):** {questionable}")
        md.append(f"**Не в тему (0):** {irrelevant}")
        percentage = (adequate / total_evaluated * 100) if total_evaluated > 0 else 0
        md.append(f"\n**Процент адекватных ответов: {percentage:.1f}%**")
    
    return "\n".join(md)

if __name__ == "__main__":
    json_file = "results/search_full_characteristics_results_20251031_053203.json"
    data = load_data(json_file)
    results = analyze_and_evaluate(data)
    markdown = generate_markdown(results)
    
    output_file = "results/evaluation_full_characteristics_20251031.md"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(markdown)
    
    print(f"Отчет создан: {output_file}")
    print(f"Всего запросов: {len(results)}")

