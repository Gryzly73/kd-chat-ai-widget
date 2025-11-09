#!/usr/bin/env python3
"""
Скрипт для обновления путей сохранения и загрузки файлов
Перенаправляет все результаты в scripts/results/
"""

import re
from pathlib import Path
from typing import List, Tuple

SCRIPTS_DIR = Path(__file__).parent

# Маппинг старых путей на новые
PATH_MAPPINGS = {
    # RESULTS_DIR определения
    # Старый путь: Path(__file__).parent.parent.parent / 'results' (из корня проекта)
    # Новый путь: Path(__file__).parent.parent.parent / 'results' (из scripts/)
    # Для файлов в подпапках (yandexgpt/extraction/, yandexgpt/embeddings/ и т.д.)
    # Path(__file__).parent.parent.parent из scripts/yandexgpt/extraction/ = scripts/
    # НЕ МЕНЯЕМ - путь уже правильный для новой структуры!
    
    # Исправляем только неправильные пути (parent.parent вместо parent.parent.parent)
    r"RESULTS_DIR = Path\(__file__\)\.parent\.parent / 'results'":
        "RESULTS_DIR = Path(__file__).parent.parent.parent / 'results'",
    
    # Загрузка extracted_characteristics из results/
    r"extracted_files = list\(RESULTS_DIR\.glob\('extracted_characteristics_\*\.json'\)\)":
        "extracted_files = list(RESULTS_DIR.glob('extracted_characteristics_*.json'))",
    
    # Кэш файлы
    r"cache_file = RESULTS_DIR / 'extracted_characteristics_cache\.json'":
        "cache_file = RESULTS_DIR / 'extracted_characteristics_cache.json'",
    
    # Сохранение в results/
    r"os\.makedirs\('results', exist_ok=True\)":
        "os.makedirs(str(RESULTS_DIR), exist_ok=True)",
    r"os\.path\.join\('results',":
        "os.path.join(str(RESULTS_DIR),",
    r"output_path = os\.path\.join\('results', output_file\)":
        "output_path = str(RESULTS_DIR / output_file)",
    r"results_dir = \"results\"":
        "results_dir = str(RESULTS_DIR)",
    
    # Пути к промптам (уже обновлены, но проверим)
    r"Path\(__file__\)\.parent\.parent\.parent / 'prompts'":
        "Path(__file__).parent.parent.parent / 'prompts'",
}

def update_file_paths(file_path: Path) -> Tuple[int, List[str]]:
    """
    Обновить пути в файле
    
    Returns:
        (количество изменений, список сообщений)
    """
    if not file_path.exists() or not file_path.suffix == '.py':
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
                changes.append(f"  - {old_path[:50]}... -> {new_path[:50]}...")
        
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
    print("ОБНОВЛЕНИЕ ПУТЕЙ СОХРАНЕНИЯ И ЗАГРУЗКИ ФАЙЛОВ")
    print("=" * 60)
    print()
    
    # Создаем папку scripts/results/
    results_dir = SCRIPTS_DIR / 'results'
    results_dir.mkdir(exist_ok=True)
    print(f"✓ Создана папка: {results_dir}")
    print()
    
    python_files = find_python_files(SCRIPTS_DIR)
    print(f"Найдено Python файлов: {len(python_files)}")
    print()
    
    total_changes = 0
    files_updated = 0
    
    for file_path in python_files:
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
    print(f"  Результаты будут сохраняться в: {results_dir}")
    print("=" * 60)

if __name__ == '__main__':
    main()

