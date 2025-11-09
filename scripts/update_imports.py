#!/usr/bin/env python3
"""
Скрипт для обновления импортов после реорганизации файлов
"""

import re
from pathlib import Path
from typing import List, Tuple

SCRIPTS_DIR = Path(__file__).parent

# Маппинг старых путей импорта на новые
IMPORT_MAPPINGS = {
    # Core модули
    r'from scripts.core.universal_embedding_service import': 'from scripts.core.universal_embedding_service import',
    r'from scripts.core.universal_embedding_service import': 'from scripts.core.universal_embedding_service import',
    r'from scripts.core import universal_embedding_service': 'from scripts.core from scripts.core import universal_embedding_service',
    
    r'from scripts.core.product_text_structure import': 'from scripts.core.product_text_structure import',
    r'from scripts.core.product_text_structure import': 'from scripts.core.product_text_structure import',
    r'from scripts.core.product_text_structure import': 'from scripts.core.product_text_structure import',
    r'from scripts.core import product_text_structure': 'from scripts.core from scripts.core import product_text_structure',
    
    # YandexGPT модули
    r'from scripts.yandexgpt.search.search_products_full_characteristics_hybrid import': 'from scripts.yandexgpt.search.search_products_full_characteristics_hybrid import',
    r'from scripts.yandexgpt.search.search_products_full_characteristics_hybrid import': 'from scripts.yandexgpt.search.search_products_full_characteristics_hybrid import',
    
    r'from scripts.yandexgpt.extraction.extract_product_characteristics import': 'from scripts.yandexgpt.extraction.extract_product_characteristics import',
    r'from scripts.yandexgpt.extraction.extract_product_characteristics import': 'from scripts.yandexgpt.extraction.extract_product_characteristics import',
    
    r'from scripts.yandexgpt.batch.batch_test_with_external_characteristics import': 'from scripts.yandexgpt.batch.batch_test_with_external_characteristics import',
    r'from scripts.yandexgpt.batch.batch_test_with_external_characteristics import': 'from scripts.yandexgpt.batch.batch_test_with_external_characteristics import',
    
    # Prompts модули
    r'from scripts.prompts.extraction.test_dialog_extraction import': 'from scripts.prompts.extraction.test_dialog_extraction import',
    r'from scripts.prompts.extraction.test_dialog_extraction import': 'from scripts.prompts.extraction.test_dialog_extraction import',
    
    r'from scripts.prompts.extraction.text_normalization import': 'from scripts.prompts.extraction.text_normalization import',
    r'from scripts.prompts.extraction.text_normalization import': 'from scripts.prompts.extraction.text_normalization import',
    
    r'from scripts.prompts.extraction.batch_test_scenarios import': 'from scripts.prompts.extraction.batch_test_scenarios import',
    r'from scripts.prompts.extraction.batch_test_scenarios import': 'from scripts.prompts.extraction.batch_test_scenarios import',
}

# Пути к промптам
PROMPT_PATH_MAPPINGS = {
    r"Path\(__file__\)\.parent\.parent / 'prompts' / 'dialog_extraction_prompt\.txt'": 
        "Path(__file__).parent.parent.parent / 'prompts' / 'prompts' / 'dialog_extraction_prompt.txt'",
    r"Path\(__file__\)\.parent / 'prompts' / 'dialog_extraction_prompt\.txt'": 
        "Path(__file__).parent.parent.parent / 'prompts' / 'prompts' / 'dialog_extraction_prompt.txt'",
    r"'prompts/dialog_extraction_prompt\.txt'": 
        "'prompts/prompts/dialog_extraction_prompt.txt'",
    r'"prompts/dialog_extraction_prompt\.txt"': 
        '"prompts/prompts/dialog_extraction_prompt.txt"',
}

def update_file_imports(file_path: Path) -> Tuple[int, List[str]]:
    """
    Обновить импорты в файле
    
    Returns:
        (количество изменений, список сообщений)
    """
    if not file_path.exists() or not file_path.suffix == '.py':
        return 0, []
    
    try:
        content = file_path.read_text(encoding='utf-8')
        original_content = content
        changes = []
        
        # Обновляем импорты
        for old_pattern, new_import in IMPORT_MAPPINGS.items():
            pattern = re.compile(old_pattern)
            matches = pattern.findall(content)
            if matches:
                content = pattern.sub(new_import, content)
                changes.append(f"  - {old_pattern} -> {new_import}")
        
        # Обновляем пути к промптам
        for old_path, new_path in PROMPT_PATH_MAPPINGS.items():
            pattern = re.compile(old_path)
            matches = pattern.findall(content)
            if matches:
                content = pattern.sub(new_path, content)
                changes.append(f"  - Путь к промпту: {old_path} -> {new_path}")
        
        # Сохраняем только если были изменения
        if content != original_content:
            file_path.write_text(content, encoding='utf-8')
            return len(changes), changes
        
        return 0, []
    
    except Exception as e:
        return -1, [f"Ошибка: {e}"]

def find_python_files(directory: Path) -> List[Path]:
    """Найти все Python файлы в директории"""
    python_files = []
    for file_path in directory.rglob('*.py'):
        # Пропускаем __pycache__ и виртуальные окружения
        if '__pycache__' not in str(file_path) and 'venv' not in str(file_path):
            python_files.append(file_path)
    return python_files

def main():
    """Основная функция"""
    print("=" * 60)
    print("ОБНОВЛЕНИЕ ИМПОРТОВ ПОСЛЕ РЕОРГАНИЗАЦИИ")
    print("=" * 60)
    print()
    
    python_files = find_python_files(SCRIPTS_DIR)
    print(f"Найдено Python файлов: {len(python_files)}")
    print()
    
    total_changes = 0
    files_updated = 0
    
    for file_path in python_files:
        changes_count, messages = update_file_imports(file_path)
        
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

