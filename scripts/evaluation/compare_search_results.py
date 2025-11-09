#!/usr/bin/env python3
"""
Сравнение результатов двух поисков - векторного и гибридного
Выписывает отличия в продуктах и score
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Tuple

def load_json(filepath: str) -> List[Dict[str, Any]]:
    """Загрузить JSON файл"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_first_result(item: Dict[str, Any]) -> Tuple[str, int, float]:
    """Извлечь первый результат: (product_name, product_id, score)"""
    results = item.get('results', [])
    if not results:
        return ("Нет результатов", None, 0.0)
    
    first = results[0]
    payload = first.get('payload', {})
    product_name = payload.get('product_name', 'Неизвестно')
    product_id = payload.get('product_id')
    
    # Для гибридного поиска используем combined_score (score)
    # Для векторного - просто score
    score = first.get('score', 0.0)
    
    return (product_name, product_id, score)

def compare_results(vector_file: str, hybrid_file: str, output_file: str):
    """Сравнить результаты двух поисков"""
    
    print(f"Загрузка векторного поиска: {vector_file}")
    vector_data = load_json(vector_file)
    
    print(f"Загрузка гибридного поиска: {hybrid_file}")
    hybrid_data = load_json(hybrid_file)
    
    print(f"Векторный: {len(vector_data)} запросов")
    print(f"Гибридный: {len(hybrid_data)} запросов")
    
    # Создаем словарь для быстрого поиска по запросам
    vector_dict = {item['original_query']: item for item in vector_data}
    hybrid_dict = {item['original_query']: item for item in hybrid_data}
    
    differences = []
    same = []
    
    # Сравниваем запросы
    all_queries = set(vector_dict.keys()) | set(hybrid_dict.keys())
    
    for query in sorted(all_queries):
        vector_item = vector_dict.get(query)
        hybrid_item = hybrid_dict.get(query)
        
        if not vector_item:
            differences.append({
                'query': query,
                'status': 'only_in_hybrid',
                'vector_product': None,
                'vector_id': None,
                'vector_score': None,
                'hybrid_product': get_first_result(hybrid_item)[0] if hybrid_item else None,
                'hybrid_id': get_first_result(hybrid_item)[1] if hybrid_item else None,
                'hybrid_score': get_first_result(hybrid_item)[2] if hybrid_item else None,
                'vector_collection': None,
                'hybrid_collection': hybrid_item.get('selected_collection') if hybrid_item else None
            })
            continue
        
        if not hybrid_item:
            differences.append({
                'query': query,
                'status': 'only_in_vector',
                'vector_product': get_first_result(vector_item)[0],
                'vector_id': get_first_result(vector_item)[1],
                'vector_score': get_first_result(vector_item)[2],
                'hybrid_product': None,
                'hybrid_id': None,
                'hybrid_score': None,
                'vector_collection': vector_item.get('collection_name'),
                'hybrid_collection': None
            })
            continue
        
        # Оба есть - сравниваем
        vec_name, vec_id, vec_score = get_first_result(vector_item)
        hyb_name, hyb_id, hyb_score = get_first_result(hybrid_item)
        
        if vec_id != hyb_id:
            differences.append({
                'query': query,
                'status': 'different_product',
                'vector_product': vec_name,
                'vector_id': vec_id,
                'vector_score': vec_score,
                'hybrid_product': hyb_name,
                'hybrid_id': hyb_id,
                'hybrid_score': hyb_score,
                'vector_collection': vector_item.get('collection_name'),
                'hybrid_collection': hybrid_item.get('selected_collection'),
                'score_diff': hyb_score - vec_score
            })
        elif abs(vec_score - hyb_score) > 0.001:  # Score отличается более чем на 0.001
            differences.append({
                'query': query,
                'status': 'same_product_different_score',
                'vector_product': vec_name,
                'vector_id': vec_id,
                'vector_score': vec_score,
                'hybrid_product': hyb_name,
                'hybrid_id': hyb_id,
                'hybrid_score': hyb_score,
                'vector_collection': vector_item.get('collection_name'),
                'hybrid_collection': hybrid_item.get('selected_collection'),
                'score_diff': hyb_score - vec_score
            })
        else:
            same.append({
                'query': query,
                'product': vec_name,
                'product_id': vec_id,
                'vector_score': vec_score,
                'hybrid_score': hyb_score
            })
    
    # Формируем отчет
    report = []
    report.append("# Сравнение результатов векторного и гибридного поиска\n")
    report.append(f"**Векторный файл:** {vector_file}\n")
    report.append(f"**Гибридный файл:** {hybrid_file}\n\n")
    
    report.append("## Статистика\n")
    report.append(f"- Всего запросов: {len(all_queries)}\n")
    report.append(f"- Идентичные результаты: {len(same)}\n")
    report.append(f"- Отличия найдены: {len(differences)}\n\n")
    
    # Группируем отличия по статусу
    by_status = {}
    for diff in differences:
        status = diff['status']
        if status not in by_status:
            by_status[status] = []
        by_status[status].append(diff)
    
    report.append("## Разбивка отличий:\n")
    for status, items in by_status.items():
        report.append(f"- **{status}:** {len(items)}\n")
    report.append("\n")
    
    # Отличия в продуктах
    different_products = [d for d in differences if d['status'] == 'different_product']
    if different_products:
        report.append("## Запросы с разными продуктами:\n\n")
        
        for idx, diff in enumerate(different_products, 1):
            vec_id_str = str(diff['vector_id']) if diff['vector_id'] else '-'
            hyb_id_str = str(diff['hybrid_id']) if diff['hybrid_id'] else '-'
            vec_score_str = f"{diff['vector_score']:.4f}" if diff['vector_score'] is not None else '-'
            hyb_score_str = f"{diff['hybrid_score']:.4f}" if diff['hybrid_score'] is not None else '-'
            score_diff_str = f"{diff['score_diff']:.4f}" if 'score_diff' in diff and diff['score_diff'] is not None else '-'
            vec_col = diff.get('vector_collection', '-') or '-'
            hyb_col = diff.get('hybrid_collection', '-') or '-'
            
            report.append(f"### {idx}. \"{diff['query']}\"\n\n")
            report.append(f"**Векторный поиск:**\n")
            report.append(f"- Продукт: {diff['vector_product']} (ID: {vec_id_str})\n")
            report.append(f"- Score: {vec_score_str}\n")
            report.append(f"- Коллекция: {vec_col}\n\n")
            
            report.append(f"**Гибридный поиск:**\n")
            report.append(f"- Продукт: {diff['hybrid_product']} (ID: {hyb_id_str})\n")
            report.append(f"- Score: {hyb_score_str}\n")
            report.append(f"- Коллекция: {hyb_col}\n")
            report.append(f"- Разница score: {score_diff_str}\n\n")
            report.append("---\n\n")
    
    # Одинаковые продукты, но разный score
    same_product_diff_score = [d for d in differences if d['status'] == 'same_product_different_score']
    if same_product_diff_score:
        report.append("## Запросы с одинаковым продуктом, но разным score:\n\n")
        
        for idx, diff in enumerate(same_product_diff_score, 1):
            vec_score_str = f"{diff['vector_score']:.4f}" if diff['vector_score'] is not None else '-'
            hyb_score_str = f"{diff['hybrid_score']:.4f}" if diff['hybrid_score'] is not None else '-'
            score_diff_str = f"{diff['score_diff']:.4f}" if 'score_diff' in diff and diff['score_diff'] is not None else '-'
            product_id_str = str(diff['vector_id']) if diff['vector_id'] else '-'
            
            report.append(f"### {idx}. \"{diff['query']}\"\n\n")
            report.append(f"**Продукт:** {diff['vector_product']} (ID: {product_id_str})\n\n")
            report.append(f"**Векторный поиск:** Score = {vec_score_str}\n")
            report.append(f"**Гибридный поиск:** Score = {hyb_score_str}\n")
            report.append(f"**Разница:** {score_diff_str}\n\n")
            report.append("---\n\n")
    
    # Только в одном из файлов
    only_vector = [d for d in differences if d['status'] == 'only_in_vector']
    only_hybrid = [d for d in differences if d['status'] == 'only_in_hybrid']
    
    if only_vector or only_hybrid:
        report.append("## Запросы только в одном из файлов:\n")
        if only_vector:
            report.append(f"### Только в векторном ({len(only_vector)}):\n")
            for idx, diff in enumerate(only_vector, 1):
                report.append(f"{idx}. \"{diff['query']}\" → {diff['vector_product']} (ID: {diff['vector_id']}, Score: {diff['vector_score']:.4f})\n")
            report.append("\n")
        
        if only_hybrid:
            report.append(f"### Только в гибридном ({len(only_hybrid)}):\n")
            for idx, diff in enumerate(only_hybrid, 1):
                report.append(f"{idx}. \"{diff['query']}\" → {diff['hybrid_product']} (ID: {diff['hybrid_id']}, Score: {diff['hybrid_score']:.4f})\n")
            report.append("\n")
    
    # Статистика по score
    if different_products:
        report.append("## Статистика по score для разных продуктов:\n")
        vec_scores = [d['vector_score'] for d in different_products if d['vector_score'] is not None]
        hyb_scores = [d['hybrid_score'] for d in different_products if d['hybrid_score'] is not None]
        score_diffs = [d['score_diff'] for d in different_products if 'score_diff' in d and d['score_diff'] is not None]
        
        if vec_scores:
            report.append(f"- **Средний score (векторный):** {sum(vec_scores) / len(vec_scores):.4f}\n")
            report.append(f"  - Мин: {min(vec_scores):.4f}, Макс: {max(vec_scores):.4f}\n")
        if hyb_scores:
            report.append(f"- **Средний score (гибридный):** {sum(hyb_scores) / len(hyb_scores):.4f}\n")
            report.append(f"  - Мин: {min(hyb_scores):.4f}, Макс: {max(hyb_scores):.4f}\n")
        if score_diffs:
            report.append(f"- **Средняя разница score (гибридный - векторный):** {sum(score_diffs) / len(score_diffs):.4f}\n")
            report.append(f"  - Мин: {min(score_diffs):.4f}, Макс: {max(score_diffs):.4f}\n")
        report.append("\n")
    
    # Сохраняем отчет
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(''.join(report))
    
    print(f"\nОтчет сохранен: {output_path}")
    print(f"\nИтоги:")
    print(f"  Идентичные: {len(same)}")
    print(f"  Отличия: {len(differences)}")
    if different_products:
        print(f"    - Разные продукты: {len(different_products)}")
    if same_product_diff_score:
        print(f"    - Одинаковые продукты, разный score: {len(same_product_diff_score)}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Сравнение результатов векторного и гибридного поиска')
    parser.add_argument('--vector', required=True, help='Путь к файлу векторного поиска')
    parser.add_argument('--hybrid', required=True, help='Путь к файлу гибридного поиска')
    parser.add_argument('--output', help='Путь к выходному файлу (по умолчанию: results/comparison_vector_vs_hybrid.md)')
    
    args = parser.parse_args()
    
    output_file = args.output or f"results/comparison_vector_vs_hybrid.md"
    
    compare_results(args.vector, args.hybrid, output_file)

