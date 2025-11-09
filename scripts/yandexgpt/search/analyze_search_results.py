#!/usr/bin/env python3
"""
Скрипт для анализа результатов поиска и создания отчета оценки
Аналогично evaluation_full_characteristics_20251031.md

Использование:
  python -m scripts.yandexgpt.analyze_search_results results/search_full_characteristics_hybrid_20251106_042227.json
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

RESULTS_DIR = Path(__file__).parent.parent.parent / 'results'


def load_results(file_path: str) -> List[Dict[str, Any]]:
    """Загрузить результаты из JSON файла"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def format_evaluation_report(results: List[Dict[str, Any]], source_file: str) -> str:
    """Создать отчет оценки результатов поиска"""
    
    report_lines = []
    report_lines.append("# Оценка адекватности результатов гибридного поиска")
    report_lines.append("")
    report_lines.append(f"**Дата анализа:** {datetime.now().strftime('%Y-%m-%d')}")
    report_lines.append(f"**Источник:** {Path(source_file).name}")
    report_lines.append("**Тип поиска:** Гибридный (векторный + BM25)")
    report_lines.append("")
    report_lines.append("## Оцениваем первые результаты для каждого запроса")
    report_lines.append("")
    report_lines.append("**Шкала:**")
    report_lines.append("- **2** = адекватно")
    report_lines.append("- **1** = сомнительно  ")
    report_lines.append("- **0** = не в тему")
    report_lines.append("")
    report_lines.append("---")
    report_lines.append("")
    report_lines.append("## Результаты оценки:")
    report_lines.append("")
    
    # Статистика
    stats = {
        'total': len(results),
        'adequate': 0,
        'doubtful': 0,
        'off_topic': 0,
        'needs_manual': 0,
        'scores_adequate': [],
        'scores_doubtful': [],
        'scores_off_topic': [],
        'scores_manual': []
    }
    
    # Обработка каждого запроса
    for i, result in enumerate(results, 1):
        original_query = result.get('original_query', '')
        extracted_name = result.get('extracted_name', '')
        extracted_category = result.get('extracted_category', '')
        selected_collection = result.get('selected_collection', result.get('collection_name', 'unknown'))
        
        # Берем первый результат
        results_list = result.get('results', [])
        if not results_list:
            report_lines.append(f"### {i}. \"{original_query}\"")
            report_lines.append("**Результат:** Нет результатов")
            report_lines.append("**Оценка: ?** - [требуется ручная оценка]")
            report_lines.append("")
            report_lines.append("---")
            report_lines.append("")
            stats['needs_manual'] += 1
            continue
        
        first_result = results_list[0]
        payload = first_result.get('payload', {})
        product_id = payload.get('product_id', 'N/A')
        product_name = payload.get('product_name', 'N/A')
        category_name = payload.get('category_name', 'не указано')
        material = payload.get('material', '') or 'не указано'
        color = payload.get('color', '') or 'не указано'
        size = payload.get('size', '') or 'не указано'
        
        score = first_result.get('score', 0.0)
        vector_score = first_result.get('vector_score', 0.0)
        bm25_score = first_result.get('bm25_score', 0.0)
        semantic_similarity = first_result.get('semantic_similarity')
        
        report_lines.append(f"### {i}. \"{original_query}\"")
        report_lines.append(f"**Результат:** {product_name}")
        report_lines.append(f"- **product_id:** {product_id}")
        report_lines.append(f"- **product_name:** {product_name}")
        report_lines.append(f"- **category_name:** {category_name}")
        report_lines.append(f"- **material:** {material}")
        report_lines.append(f"- **color:** {color}")
        report_lines.append(f"- **size:** {size}")
        report_lines.append(f"- **Извлечено:** name='{extracted_name}', category='{extracted_category}'")
        report_lines.append(f"- **Коллекция:** {selected_collection}")
        report_lines.append(f"**Score:** {score:.4f} (vector={vector_score:.4f}, bm25={bm25_score:.4f})")
        if semantic_similarity is not None:
            report_lines.append(f"- **Semantic similarity:** {semantic_similarity:.4f}")
        report_lines.append("**Оценка: ?** - [требуется ручная оценка]")
        report_lines.append("")
        report_lines.append("---")
        report_lines.append("")
        
        stats['needs_manual'] += 1
        stats['scores_manual'].append(score)
    
    # Итоговая статистика
    report_lines.append("")
    report_lines.append("## Итоговая статистика")
    report_lines.append("")
    report_lines.append(f"**Всего запросов:** {stats['total']}")
    report_lines.append(f"**Автоматически оценено:** {stats['total'] - stats['needs_manual']}")
    report_lines.append(f"**Требует ручной оценки:** {stats['needs_manual']}")
    report_lines.append("")
    report_lines.append(f"**Адекватно (2):** {stats['adequate']}")
    report_lines.append(f"**Сомнительно (1):** {stats['doubtful']}")
    report_lines.append(f"**Не в тему (0):** {stats['off_topic']}")
    report_lines.append("")
    
    if stats['total'] - stats['needs_manual'] > 0:
        total_evaluated = stats['adequate'] + stats['doubtful'] + stats['off_topic']
        percentage = (stats['adequate'] / total_evaluated * 100) if total_evaluated > 0 else 0
        report_lines.append(f"**Процент адекватных ответов: {percentage:.1f}%** (из {total_evaluated} оцененных)")
    
    report_lines.append("")
    report_lines.append("---")
    report_lines.append("")
    report_lines.append("")
    report_lines.append("## Статистика по Score")
    report_lines.append("")
    report_lines.append("### Средний Score по группам оценок:")
    report_lines.append("")
    
    if stats['scores_adequate']:
        avg_score = sum(stats['scores_adequate']) / len(stats['scores_adequate'])
        min_score = min(stats['scores_adequate'])
        max_score = max(stats['scores_adequate'])
        report_lines.append(f"- **Адекватно (2):** {avg_score:.4f} (из {len(stats['scores_adequate'])} запросов)")
        report_lines.append(f"  - Минимальный: {min_score:.4f}")
        report_lines.append(f"  - Максимальный: {max_score:.4f}")
    
    if stats['scores_doubtful']:
        avg_score = sum(stats['scores_doubtful']) / len(stats['scores_doubtful'])
        min_score = min(stats['scores_doubtful'])
        max_score = max(stats['scores_doubtful'])
        report_lines.append(f"- **Сомнительно (1):** {avg_score:.4f} (из {len(stats['scores_doubtful'])} запросов)")
        report_lines.append(f"  - Минимальный: {min_score:.4f}")
        report_lines.append(f"  - Максимальный: {max_score:.4f}")
    
    if stats['scores_off_topic']:
        avg_score = sum(stats['scores_off_topic']) / len(stats['scores_off_topic'])
        min_score = min(stats['scores_off_topic'])
        max_score = max(stats['scores_off_topic'])
        report_lines.append(f"- **Не в тему (0):** {avg_score:.4f} (из {len(stats['scores_off_topic'])} запросов)")
        report_lines.append(f"  - Минимальный: {min_score:.4f}")
        report_lines.append(f"  - Максимальный: {max_score:.4f}")
    
    if stats['scores_manual']:
        avg_score = sum(stats['scores_manual']) / len(stats['scores_manual'])
        min_score = min(stats['scores_manual'])
        max_score = max(stats['scores_manual'])
        report_lines.append(f"- **Требует уточнения (?):** {avg_score:.4f} (из {len(stats['scores_manual'])} запросов)")
        report_lines.append(f"  - Минимальный: {min_score:.4f}")
        report_lines.append(f"  - Максимальный: {max_score:.4f}")
    
    report_lines.append("")
    report_lines.append("---")
    report_lines.append("")
    report_lines.append("")
    report_lines.append("## Дополнительная статистика")
    report_lines.append("")
    
    # Статистика по коллекциям
    collections_stats = {}
    for result in results:
        collection = result.get('selected_collection', result.get('collection_name', 'unknown'))
        collections_stats[collection] = collections_stats.get(collection, 0) + 1
    
    report_lines.append("### Распределение по коллекциям:")
    report_lines.append("")
    for collection, count in sorted(collections_stats.items(), key=lambda x: -x[1]):
        percentage = (count / len(results) * 100) if results else 0
        report_lines.append(f"- **{collection}:** {count} запросов ({percentage:.1f}%)")
    
    report_lines.append("")
    
    # Статистика по извлеченным полям
    fields_stats = {
        'name': 0,
        'category': 0,
        'material': 0,
        'color': 0,
        'size': 0,
        'purpose': 0,
        'style': 0,
        'room': 0,
        'occasion': 0,
        'design_details': 0,
        'features': 0,
        'collection': 0,
        'quantity': 0
    }
    
    for result in results:
        if result.get('extracted_name'): fields_stats['name'] += 1
        if result.get('extracted_category'): fields_stats['category'] += 1
        if result.get('extracted_material'): fields_stats['material'] += 1
        if result.get('extracted_color'): fields_stats['color'] += 1
        if result.get('extracted_size'): fields_stats['size'] += 1
        if result.get('extracted_purpose'): fields_stats['purpose'] += 1
        if result.get('extracted_style'): fields_stats['style'] += 1
        if result.get('extracted_room'): fields_stats['room'] += 1
        if result.get('extracted_occasion'): fields_stats['occasion'] += 1
        if result.get('extracted_design_details'): fields_stats['design_details'] += 1
        if result.get('extracted_features'): fields_stats['features'] += 1
        if result.get('extracted_collection'): fields_stats['collection'] += 1
        if result.get('extracted_quantity'): fields_stats['quantity'] += 1
    
    report_lines.append("### Извлечение полей:")
    report_lines.append("")
    for field, count in sorted(fields_stats.items(), key=lambda x: -x[1]):
        percentage = (count / len(results) * 100) if results else 0
        report_lines.append(f"- **{field}:** {count} раз ({percentage:.1f}%)")
    
    report_lines.append("")
    
    # Статистика по fallback
    fallback_stats = {
        'semantic_fallback': 0,
        'merge_fallback': 0,
        'no_fallback': 0
    }
    
    for result in results:
        if result.get('semantic_filtering_fallback_used'):
            fallback_stats['semantic_fallback'] += 1
        elif result.get('merge_fallback_used'):
            fallback_stats['merge_fallback'] += 1
        else:
            fallback_stats['no_fallback'] += 1
    
    report_lines.append("### Использование fallback:")
    report_lines.append("")
    for fallback_type, count in sorted(fallback_stats.items(), key=lambda x: -x[1]):
        percentage = (count / len(results) * 100) if results else 0
        report_lines.append(f"- **{fallback_type}:** {count} запросов ({percentage:.1f}%)")
    
    report_lines.append("")
    
    return "\n".join(report_lines)


def main():
    if len(sys.argv) < 2:
        print("Использование: python -m scripts.yandexgpt.analyze_search_results <путь_к_json_файлу>")
        sys.exit(1)
    
    file_path = sys.argv[1]
    if not Path(file_path).exists():
        print(f"Файл не найден: {file_path}")
        sys.exit(1)
    
    print(f"Загрузка результатов из {file_path}...")
    results = load_results(file_path)
    print(f"Загружено {len(results)} запросов")
    
    print("Генерация отчета...")
    report = format_evaluation_report(results, file_path)
    
    # Сохраняем отчет
    source_file = Path(file_path)
    output_file = RESULTS_DIR / f"evaluation_{source_file.stem}.md"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"✅ Отчет сохранен: {output_file}")


if __name__ == "__main__":
    main()

