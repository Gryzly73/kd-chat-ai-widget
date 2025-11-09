#!/usr/bin/env python3
"""
Скрипт для обновления путей в BAT/SH скриптах после реорганизации
"""

import re
from pathlib import Path
from typing import List, Tuple

SCRIPTS_DIR = Path(__file__).parent

# Маппинг старых путей на новые
PATH_MAPPINGS = {
    # Python модули
    r'scripts\.yandexgpt\.search_products_full_characteristics_hybrid': 
        'scripts.yandexgpt.search.search_products_full_characteristics_hybrid',
    r'scripts/yandexgpt/search_products_full_characteristics_hybrid': 
        'scripts/yandexgpt/search/search_products_full_characteristics_hybrid',
    r'yandexgpt\\\\search_products_full_characteristics_hybrid': 
        'yandexgpt\\search\\search_products_full_characteristics_hybrid',
    
    r'scripts\.yandexgpt\.extract_product_characteristics': 
        'scripts.yandexgpt.extraction.extract_product_characteristics',
    r'scripts/yandexgpt/extract_product_characteristics': 
        'scripts/yandexgpt/extraction/extract_product_characteristics',
    r'yandexgpt\\\\extract_product_characteristics': 
        'yandexgpt\\extraction\\extract_product_characteristics',
    
    r'scripts\.yandexgpt\.batch_test_with_external_characteristics': 
        'scripts.yandexgpt.batch.batch_test_with_external_characteristics',
    r'scripts/yandexgpt/batch_test_with_external_characteristics': 
        'scripts/yandexgpt/batch/batch_test_with_external_characteristics',
    r'yandexgpt\\\\batch_test_with_external_characteristics': 
        'yandexgpt\\batch\\batch_test_with_external_characteristics',
    
    r'scripts\.prompts\.test_dialog_extraction': 
        'scripts.prompts.extraction.test_dialog_extraction',
    r'scripts/prompts/test_dialog_extraction': 
        'scripts/prompts/extraction/test_dialog_extraction',
    r'prompts\\\\test_dialog_extraction': 
        'prompts\\extraction\\test_dialog_extraction',
    
    r'scripts\.prompts\.batch_test_scenarios': 
        'scripts.prompts.extraction.batch_test_scenarios',
    r'scripts/prompts/batch_test_scenarios': 
        'scripts/prompts/extraction/batch_test_scenarios',
    r'prompts\\\\batch_test_scenarios': 
        'prompts\\extraction\\batch_test_scenarios',
    
    # JSON файлы
    r'scripts/yandexgpt/sample_queries\.json': 
        'scripts/yandexgpt/data/sample_queries.json',
    r'yandexgpt\\\\sample_queries\.json': 
        'yandexgpt\\data\\sample_queries.json',
    
    r'scripts/yandexgpt/batch_characteristics_from_sample\.json': 
        'scripts/yandexgpt/data/batch_characteristics_from_sample.json',
    r'yandexgpt\\\\batch_characteristics_from_sample\.json': 
        'yandexgpt\\data\\batch_characteristics_from_sample.json',
    
    r'scripts/prompts/complex_test_scenarios\.json': 
        'scripts/prompts/scenarios/complex_test_scenarios.json',
    r'prompts\\\\complex_test_scenarios\.json': 
        'prompts\\scenarios\\complex_test_scenarios.json',
}

def update_file_paths(file_path: Path) -> Tuple[int, List[str]]:
    """
    Обновить пути в файле
    
    Returns:
        (количество изменений, список сообщений)
    """
    if not file_path.exists():
        return 0, []
    
    try:
        content = file_path.read_text(encoding='utf-8')
        original_content = content
        changes = []
        
        # Обновляем пути
        for old_path, new_path in PATH_MAPPINGS.items():
            pattern = re.compile(old_path)
            matches = pattern.findall(content)
            if matches:
                content = pattern.sub(new_path, content)
                changes.append(f"  - {old_path} -> {new_path}")
        
        # Сохраняем только если были изменения
        if content != original_content:
            file_path.write_text(content, encoding='utf-8')
            return len(changes), changes
        
        return 0, []
    
    except Exception as e:
        return -1, [f"Ошибка: {e}"]

def find_script_files(directory: Path) -> List[Path]:
    """Найти все BAT/SH скрипты в директории"""
    script_files = []
    for ext in ['*.bat', '*.sh', '*.ps1']:
        for file_path in directory.rglob(ext):
            # Пропускаем виртуальные окружения
            if 'venv' not in str(file_path):
                script_files.append(file_path)
    return script_files

def main():
    """Основная функция"""
    print("=" * 60)
    print("ОБНОВЛЕНИЕ ПУТЕЙ В BAT/SH СКРИПТАХ")
    print("=" * 60)
    print()
    
    script_files = find_script_files(SCRIPTS_DIR)
    print(f"Найдено скриптов: {len(script_files)}")
    print()
    
    total_changes = 0
    files_updated = 0
    
    for file_path in script_files:
        changes_count, messages = update_file_paths(file_path)
        
        if changes_count > 0:
            files_updated += 1
            total_changes += changes_count
            rel_path = file_path.relative_to(SCRIPTS_DIR)
            print(f"[{rel_path}]")
            for msg in messages:
                print(msg)
            print()
        elif changes_count < 0:
            rel_path = file_path.relative_to(SCRIPTS_DIR)
            print(f"[{rel_path}]")
            for msg in messages:
                print(f"  ✗ {msg}")
            print()
    
    print("=" * 60)
    print("ИТОГИ:")
    print(f"  Файлов обновлено: {files_updated}")
    print(f"  Всего изменений: {total_changes}")
    print("=" * 60)

if __name__ == '__main__':
    main()

