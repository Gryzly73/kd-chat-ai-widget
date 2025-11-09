#!/usr/bin/env python3
"""
Скрипт для реорганизации файлов в папке scripts/
Выполняет перемещение файлов по категориям с проверками
"""

import os
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

# Текущая директория scripts/
SCRIPTS_DIR = Path(__file__).parent

# Маппинг файлов для перемещения
FILE_MAPPINGS = {
    # Core файлы (уже перемещены)
    # 'universal_embedding_service.py': 'core/',
    # 'yandexgpt/product_text_structure.py': 'core/',
    
    # YandexGPT - Extraction
    'yandexgpt/extract_product_characteristics.py': 'yandexgpt/extraction/',
    'yandexgpt/analyze_extraction_quality.py': 'yandexgpt/extraction/',
    'yandexgpt/example_extract_characteristics.py': 'yandexgpt/extraction/',
    
    # YandexGPT - Embeddings
    'yandexgpt/generate_embeddings_name_category.py': 'yandexgpt/embeddings/',
    'yandexgpt/generate_embeddings_extended.py': 'yandexgpt/embeddings/',
    'yandexgpt/generate_embeddings_comprehensive.py': 'yandexgpt/embeddings/',
    'yandexgpt/generate_embeddings_full_characteristics.py': 'yandexgpt/embeddings/',
    'yandexgpt/generate_embeddings_context.py': 'yandexgpt/embeddings/',
    'yandexgpt/generate_embeddings_name_category_features.py': 'yandexgpt/embeddings/',
    'yandexgpt/generate_embeddings_name_short.py': 'yandexgpt/embeddings/',
    
    # YandexGPT - Search
    'yandexgpt/search_products_full_characteristics_hybrid.py': 'yandexgpt/search/',
    'yandexgpt/search_products_full_characteristics.py': 'yandexgpt/search/',
    'yandexgpt/search_products_name_category.py': 'yandexgpt/search/',
    'yandexgpt/search_products_hybrid_with_extraction.py': 'yandexgpt/search/',
    'yandexgpt/search_products_hybrid_with_extraction_enhanced.py': 'yandexgpt/search/',
    'yandexgpt/analyze_search_results.py': 'yandexgpt/search/',
    
    # YandexGPT - Batch
    'yandexgpt/batch_test_with_external_characteristics.py': 'yandexgpt/batch/',
    'yandexgpt/example_characteristics.json': 'yandexgpt/batch/',
    
    # YandexGPT - Database
    'yandexgpt/clear_qdrant_collections.py': 'yandexgpt/database/',
    'yandexgpt/list_collections.py': 'yandexgpt/database/',
    'yandexgpt/export_vector_db.py': 'yandexgpt/database/',
    'yandexgpt/setup_fulltext_index.py': 'yandexgpt/database/',
    
    # YandexGPT - Data
    'yandexgpt/sample_queries.json': 'yandexgpt/data/',
    'yandexgpt/batch_characteristics_from_sample.json': 'yandexgpt/data/',
    
    # Prompts - Extraction
    'prompts/test_dialog_extraction.py': 'prompts/extraction/',
    'prompts/batch_test_scenarios.py': 'prompts/extraction/',
    'prompts/text_normalization.py': 'prompts/extraction/',
    
    # Prompts - Prompts (текстовые файлы)
    'prompts/prompts/dialog_extraction_prompt.txt': 'prompts/prompts/',
    'prompts/contextual_analysis_prompt.txt': 'prompts/prompts/',
    'prompts/query_intent_analysis_prompt.txt': 'prompts/prompts/',
    'prompts/classification_prompt.txt': 'prompts/prompts/',
    'prompts/clarification_analysis_prompt.txt': 'prompts/prompts/',
    'prompts/clarification_question_prompt.txt': 'prompts/prompts/',
    'prompts/confirmation_prompt.txt': 'prompts/prompts/',
    'prompts/synonym_check_prompt.txt': 'prompts/prompts/',
    
    # Prompts - Scenarios (JSON файлы)
    'prompts/complex_test_scenarios.json': 'prompts/scenarios/',
    'prompts/batch_test_scenarios.json': 'prompts/scenarios/',
    'prompts/batch_test_dialog.json': 'prompts/scenarios/',
    'prompts/test_negations_scenarios.json': 'prompts/scenarios/',
    'prompts/test_negations.json': 'prompts/scenarios/',
    'prompts/test_exclusions.json': 'prompts/scenarios/',
    'prompts/test_kitchen_decor.json': 'prompts/scenarios/',
    'prompts/test_kitchen_decor_simple.json': 'prompts/scenarios/',
    'prompts/test_scenarios.json': 'prompts/scenarios/',
    'prompts/example_test_questions.json': 'prompts/scenarios/',
    'prompts/mixed_test_queries.json': 'prompts/scenarios/',
    'prompts/advanced_test_scenarios.json': 'prompts/scenarios/',
    
    # Evaluation
    'analyze_search_results.py': 'evaluation/',
    'evaluate_search_results.py': 'evaluation/',
    'compare_search_results.py': 'evaluation/',
    'compare_evals.py': 'evaluation/',
    'compare_evaluation_results.py': 'evaluation/',
    'complete_evaluation_analysis.py': 'evaluation/',
    'comprehensive_evaluation.py': 'evaluation/',
    'create_final_evaluation.py': 'evaluation/',
    'create_full_evaluation.py': 'evaluation/',
    'full_evaluation_with_scores.py': 'evaluation/',
    
    # Utils
    'export_products_for_embeddings.py': 'utils/',
    'reformat_products_json.py': 'utils/',
    'upload_embeddings_to_qdrant.py': 'utils/',
    'improved_query_structure_transformer.py': 'utils/',
}

def move_file(source: str, destination: str) -> Tuple[bool, str]:
    """
    Переместить файл с проверками
    
    Returns:
        (success, message)
    """
    source_path = SCRIPTS_DIR / source
    dest_dir = SCRIPTS_DIR / destination
    
    # Проверяем существование исходного файла
    if not source_path.exists():
        return False, f"Файл не найден: {source}"
    
    # Проверяем существование целевой директории
    if not dest_dir.exists():
        dest_dir.mkdir(parents=True, exist_ok=True)
    
    dest_path = dest_dir / source_path.name
    
    # Проверяем, не существует ли уже файл в целевом месте
    if dest_path.exists():
        return False, f"Файл уже существует в целевом месте: {dest_path}"
    
    try:
        # Перемещаем файл
        shutil.move(str(source_path), str(dest_path))
        return True, f"Перемещен: {source} -> {destination}"
    except Exception as e:
        return False, f"Ошибка при перемещении {source}: {e}"

def main():
    """Основная функция"""
    print("=" * 60)
    print("РЕОРГАНИЗАЦИЯ ФАЙЛОВ В ПАПКЕ SCRIPTS/")
    print("=" * 60)
    print()
    
    success_count = 0
    skip_count = 0
    error_count = 0
    
    # Группируем по категориям для лучшего отображения
    categories = {
        'YandexGPT - Extraction': [],
        'YandexGPT - Embeddings': [],
        'YandexGPT - Search': [],
        'YandexGPT - Batch': [],
        'YandexGPT - Database': [],
        'YandexGPT - Data': [],
        'Prompts - Extraction': [],
        'Prompts - Prompts': [],
        'Prompts - Scenarios': [],
        'Evaluation': [],
        'Utils': [],
    }
    
    # Распределяем файлы по категориям
    for source, dest in FILE_MAPPINGS.items():
        if 'yandexgpt/extraction' in dest:
            categories['YandexGPT - Extraction'].append((source, dest))
        elif 'yandexgpt/embeddings' in dest:
            categories['YandexGPT - Embeddings'].append((source, dest))
        elif 'yandexgpt/search' in dest:
            categories['YandexGPT - Search'].append((source, dest))
        elif 'yandexgpt/batch' in dest:
            categories['YandexGPT - Batch'].append((source, dest))
        elif 'yandexgpt/database' in dest:
            categories['YandexGPT - Database'].append((source, dest))
        elif 'yandexgpt/data' in dest:
            categories['YandexGPT - Data'].append((source, dest))
        elif 'prompts/extraction' in dest:
            categories['Prompts - Extraction'].append((source, dest))
        elif 'prompts/prompts' in dest:
            categories['Prompts - Prompts'].append((source, dest))
        elif 'prompts/scenarios' in dest:
            categories['Prompts - Scenarios'].append((source, dest))
        elif 'evaluation' in dest:
            categories['Evaluation'].append((source, dest))
        elif 'utils' in dest:
            categories['Utils'].append((source, dest))
    
    # Перемещаем файлы по категориям
    for category, files in categories.items():
        if not files:
            continue
        
        print(f"\n[{category}]")
        print("-" * 60)
        
        for source, dest in files:
            success, message = move_file(source, dest)
            
            if success:
                print(f"✓ {message}")
                success_count += 1
            elif "уже существует" in message or "не найден" in message:
                print(f"⊘ {message}")
                skip_count += 1
            else:
                print(f"✗ {message}")
                error_count += 1
    
    # Итоговая статистика
    print()
    print("=" * 60)
    print("ИТОГИ:")
    print(f"  Успешно перемещено: {success_count}")
    print(f"  Пропущено: {skip_count}")
    print(f"  Ошибок: {error_count}")
    print("=" * 60)

if __name__ == '__main__':
    main()

