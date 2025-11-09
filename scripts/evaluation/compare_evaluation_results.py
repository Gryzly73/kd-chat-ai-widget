#!/usr/bin/env python3
"""
Сравнение результатов оценки двух файлов построчно
"""

import re
from pathlib import Path
import sys

def parse_evaluation_file(filepath):
    """Парсит файл оценки и возвращает словарь по номеру запроса"""
    text = Path(filepath).read_text(encoding='utf-8')
    
    # Разбиваем на секции по ### номер
    sections = re.split(r'^###\s*(\d+)\.', text, flags=re.MULTILINE)
    
    results = {}
    for i in range(1, len(sections), 2):
        if i + 1 >= len(sections):
            break
        num = int(sections[i])
        content = sections[i + 1]
        
        # Извлекаем query
        query_match = re.search(r'"([^"]+)"', content)
        if not query_match:
            continue
        query = query_match.group(1).strip()
        
        # Извлекаем результат
        product_match = re.search(r'\*\*Результат:\*\*\s*(.+?)(?:\n|$)', content)
        product = product_match.group(1).strip() if product_match else ""
        
        # Извлекаем product_id
        product_id_match = re.search(r'\*\*product_id:\*\*\s*(\d+)', content)
        product_id = int(product_id_match.group(1)) if product_id_match else None
        
        # Извлекаем score
        score_match = re.search(r'\*\*Score:\*\*\s*([0-9\.]+)', content)
        score = float(score_match.group(1)) if score_match else 0.0
        
        # Извлекаем оценку
        grade_match = re.search(r'\*\*Оценка:\s*([0-9\?]+)', content)
        if grade_match:
            grade_str = grade_match.group(1).strip()
            if grade_str == '?':
                grade = '?'
            else:
                try:
                    grade = int(grade_str)
                except:
                    grade = '?'
        else:
            grade = '?'
        
        results[num] = {
            'query': query,
            'product': product,
            'product_id': product_id,
            'score': score,
            'grade': grade
        }
    
    return results

def compare_results(file1_path, file2_path):
    """Сравнивает два файла и возвращает различия"""
    results1 = parse_evaluation_file(file1_path)
    results2 = parse_evaluation_file(file2_path)
    
    all_nums = sorted(set(results1.keys()) | set(results2.keys()))
    differences = []
    
    for num in all_nums:
        r1 = results1.get(num)
        r2 = results2.get(num)
        
        if not r1:
            differences.append({
                'num': num,
                'query': r2['query'],
                'type': 'missing_in_first',
                'second': r2
            })
            continue
        
        if not r2:
            differences.append({
                'num': num,
                'query': r1['query'],
                'type': 'missing_in_second',
                'first': r1
            })
            continue
        
        # Проверяем различия
        diff_types = []
        
        if r1['product'] != r2['product']:
            diff_types.append('product')
        
        if r1['product_id'] != r2['product_id']:
            diff_types.append('product_id')
        
        if r1['grade'] != r2['grade']:
            diff_types.append('grade')
        
        if abs(r1['score'] - r2['score']) > 0.01:  # Разница > 1%
            diff_types.append('score')
        
        if diff_types:
            differences.append({
                'num': num,
                'query': r1['query'],
                'type': 'different',
                'differences': diff_types,
                'first': r1,
                'second': r2
            })
    
    return differences

def format_differences(differences):
    """Форматирует различия для вывода"""
    output = []
    output.append("# Сравнение результатов оценки\n")
    output.append("## Различия между векторным и гибридным поиском\n\n")
    
    # Группируем по типам
    product_diffs = [d for d in differences if d['type'] == 'different' and 'product' in d['differences']]
    grade_diffs = [d for d in differences if d['type'] == 'different' and 'grade' in d['differences']]
    other_diffs = [d for d in differences if d['type'] == 'different' and 'product' not in d['differences'] and 'grade' not in d['differences']]
    
    if product_diffs:
        output.append(f"### Различия по продуктам ({len(product_diffs)} запросов)\n\n")
        for diff in product_diffs:
            output.append(f"**{diff['num']}. \"{diff['query']}\"**\n")
            output.append(f"- **Векторный:** {diff['first']['product']} (ID: {diff['first']['product_id']}, Score: {diff['first']['score']:.4f}, Оценка: {diff['first']['grade']})\n")
            output.append(f"- **Гибридный:** {diff['second']['product']} (ID: {diff['second']['product_id']}, Score: {diff['second']['score']:.4f}, Оценка: {diff['second']['grade']})\n")
            output.append("\n---\n\n")
    
    if grade_diffs:
        output.append(f"### Различия по оценкам ({len(grade_diffs)} запросов)\n\n")
        for diff in grade_diffs:
            if 'product' not in diff['differences']:  # Только если продукт не менялся
                output.append(f"**{diff['num']}. \"{diff['query']}\"**\n")
                output.append(f"- **Продукт:** {diff['first']['product']} (ID: {diff['first']['product_id']})\n")
                output.append(f"- **Векторный:** Score: {diff['first']['score']:.4f}, Оценка: {diff['first']['grade']}\n")
                output.append(f"- **Гибридный:** Score: {diff['second']['score']:.4f}, Оценка: {diff['second']['grade']}\n")
                output.append("\n---\n\n")
    
    if other_diffs:
        output.append(f"### Другие различия ({len(other_diffs)} запросов)\n\n")
        for diff in other_diffs:
            output.append(f"**{diff['num']}. \"{diff['query']}\"**\n")
            output.append(f"- Различия: {', '.join(diff['differences'])}\n")
            output.append(f"- Векторный: Score: {diff['first']['score']:.4f}\n")
            output.append(f"- Гибридный: Score: {diff['second']['score']:.4f}\n")
            output.append("\n---\n\n")
    
    # Статистика
    output.append("## Статистика различий\n\n")
    output.append(f"- **Всего запросов:** {len(set(d['num'] for d in differences))}\n")
    output.append(f"- **Разные продукты:** {len(product_diffs)}\n")
    output.append(f"- **Разные оценки:** {len(grade_diffs)}\n")
    output.append(f"- **Другие различия:** {len(other_diffs)}\n")
    
    return "".join(output)

def main():
    if len(sys.argv) < 3:
        print("Использование: python compare_evaluation_results.py <файл1.md> <файл2.md> [выходной_файл.md]")
        sys.exit(1)
    
    file1 = Path(sys.argv[1])
    file2 = Path(sys.argv[2])
    
    if not file1.exists():
        print(f"Ошибка: файл {file1} не найден")
        sys.exit(1)
    
    if not file2.exists():
        print(f"Ошибка: файл {file2} не найден")
        sys.exit(1)
    
    print(f"Сравнение файлов:")
    print(f"  1: {file1.name}")
    print(f"  2: {file2.name}")
    print()
    
    differences = compare_results(file1, file2)
    
    output = format_differences(differences)
    
    if len(sys.argv) >= 4:
        output_file = Path(sys.argv[3])
        output_file.write_text(output, encoding='utf-8')
        print(f"Результаты сравнения сохранены в: {output_file}")
    else:
        print(output)

if __name__ == '__main__':
    main()

