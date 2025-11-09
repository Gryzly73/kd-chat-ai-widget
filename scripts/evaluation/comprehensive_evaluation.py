#!/usr/bin/env python3
"""
Полный анализ и оценка результатов поиска
Читает JSON, извлекает первый результат каждого запроса и создает отчет
"""

import json
from pathlib import Path

def load_and_analyze(json_file_path):
    """Загрузить и проанализировать все результаты"""
    with open(json_file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    analysis = []
    
    for idx, item in enumerate(data, 1):
        query = item.get('original_query', '')
        results = item.get('results', [])
        
        if not results:
            result_info = {
                'num': idx,
                'query': query,
                'product_name': "Нет результатов",
                'product_id': None,
                'score': 0.0,
                'category': None
            }
        else:
            first_result = results[0]
            payload = first_result.get('payload', {})
            result_info = {
                'num': idx,
                'query': query,
                'product_name': payload.get('product_name', 'N/A'),
                'product_id': payload.get('product_id'),
                'score': first_result.get('score', 0.0),
                'category': payload.get('category_name', ''),
                'material': payload.get('material', ''),
                'color': payload.get('color', ''),
                'size': payload.get('size', '')
            }
        
        analysis.append(result_info)
    
    return analysis

def evaluate_result(query, product_name, category, query_lower=None):
    """
    Автоматическая оценка результата (базовая логика)
    Требует ручной проверки для точности
    """
    if query_lower is None:
        query_lower = query.lower()
    product_lower = product_name.lower()
    
    # Ключевые слова для категорий
    keywords = {
        'ваза': ['ваз'],
        'посуда': ['посуда', 'тарелк', 'блюд', 'кружк', 'чашк', 'сервиз', 'салатник', 'чайник', 'чаш'],
        'текстиль': ['плед', 'подушк', 'постельн', 'скатерт', 'полотенц', 'коврик', 'салфетк', 'дорожк', 'одеял'],
        'декор': ['декор', 'ваз', 'свеч', 'подсвечник', 'шкатулк'],
        'чашки': ['чашк', 'кружк'],
        'кружки': ['кружк', 'чашк'],
        'подарок': ['подарок', 'подар'],
        'спальня': ['спальн', 'сон'],
        'ванная': ['ванн'],
        'стол': ['стол', 'сервировк'],
        'сервиз': ['сервиз'],
        'плед': ['плед'],
        'подушки': ['подушк'],
        'тарелки': ['тарелк'],
        'чашки для кофе': ['кружк', 'чашк'],
        'скатерть': ['скатерт'],
        'свечи': ['свеч']
    }
    
    # Простая проверка релевантности
    # Это базовая логика, требует ручной проверки
    
    return None  # Возвращаем None для ручной оценки

def generate_full_report(analysis):
    """Генерировать полный отчет"""
    
    md_lines = []
    md_lines.append("# Оценка адекватности результатов поиска (full_characteristics)\n")
    md_lines.append("## Оцениваем первые результаты для каждого запроса\n")
    md_lines.append("**Шкала:**")
    md_lines.append("- **2** = адекватно")
    md_lines.append("- **1** = сомнительно  ")
    md_lines.append("- **0** = не в тему\n")
    md_lines.append("---\n")
    md_lines.append("## Результаты оценки:\n")
    
    # Выводим все результаты для ручной оценки
    for item in analysis:
        md_lines.append(f"### {item['num']}. \"{item['query']}\"")
        if item['product_id']:
            md_lines.append(f"**Результат:** {item['product_name']} (product_id: {item['product_id']})")
            if item.get('category'):
                md_lines.append(f"**Категория:** {item['category']}")
            if item.get('material'):
                md_lines.append(f"**Материал:** {item['material']}")
            if item.get('color'):
                md_lines.append(f"**Цвет:** {item['color']}")
        else:
            md_lines.append(f"**Результат:** {item['product_name']}")
        md_lines.append(f"**Оценка: ?** - [требуется оценка]")
        md_lines.append("\n---\n")
    
    md_lines.append("\n## После заполнения оценок:\n")
    md_lines.append("\n**Итоговая статистика**\n")
    md_lines.append("\n**Всего запросов:** " + str(len(analysis)))
    md_lines.append("**Оценено:** ?")
    md_lines.append("**Адекватно (2):** ?")
    md_lines.append("**Сомнительно (1):** ?")
    md_lines.append("**Не в тему (0):** ?")
    md_lines.append("\n**Процент адекватных ответов: ?%**\n")
    
    return "\n".join(md_lines)

if __name__ == "__main__":
    json_file = Path("results/search_full_characteristics_results_20251031_053203.json")
    
    if not json_file.exists():
        print(f"Файл не найден: {json_file}")
        exit(1)
    
    print("Загрузка данных...")
    analysis = load_and_analyze(json_file)
    print(f"Загружено {len(analysis)} запросов")
    
    print("Генерация отчета...")
    report = generate_full_report(analysis)
    
    output_file = Path("results/evaluation_full_characteristics_20251031.md")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"Отчет создан: {output_file}")
    print(f"Всего запросов: {len(analysis)}")
    print("\nПервые 10 результатов:")
    for item in analysis[:10]:
        print(f"  {item['num']}. \"{item['query'][:50]}...\" -> {item['product_name']}")

