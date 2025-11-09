#!/usr/bin/env python3
"""
Скрипт для проверки путей сохранения и загрузки файлов
"""

from pathlib import Path

SCRIPTS_DIR = Path(__file__).parent

print("=" * 60)
print("ПРОВЕРКА ПУТЕЙ СОХРАНЕНИЯ И ЗАГРУЗКИ")
print("=" * 60)
print()

# Проверяем структуру папок
print("📁 Структура папок:")
print(f"  scripts/results/ - существует: {Path(SCRIPTS_DIR / 'results').exists()}")
print(f"  scripts/yandexgpt/data/ - существует: {Path(SCRIPTS_DIR / 'yandexgpt' / 'data').exists()}")
print()

# Проверяем файлы данных
print("📄 Файлы данных:")
data_dir = SCRIPTS_DIR / 'yandexgpt' / 'data'
if data_dir.exists():
    json_files = list(data_dir.glob('*.json'))
    for f in json_files:
        print(f"  ✓ {f.name}")
    if not json_files:
        print("  ⚠ Нет JSON файлов в data/")
else:
    print("  ⚠ Папка data/ не существует")
print()

# Проверяем результаты
print("📊 Результаты:")
results_dir = SCRIPTS_DIR / 'results'
if results_dir.exists():
    json_files = list(results_dir.glob('*.json'))
    md_files = list(results_dir.glob('*.md'))
    print(f"  JSON файлов: {len(json_files)}")
    print(f"  MD файлов: {len(md_files)}")
    if json_files:
        print("  Примеры:")
        for f in json_files[:3]:
            print(f"    - {f.name}")
else:
    print("  ⚠ Папка results/ не существует")
print()

# Проверяем ключевые скрипты на правильность путей
print("🔍 Проверка путей в скриптах:")
key_files = [
    'yandexgpt/extraction/extract_product_characteristics.py',
    'yandexgpt/embeddings/generate_embeddings_name_category.py',
    'yandexgpt/search/search_products_full_characteristics_hybrid.py',
]

for rel_path in key_files:
    file_path = SCRIPTS_DIR / rel_path
    if file_path.exists():
        content = file_path.read_text(encoding='utf-8')
        if "RESULTS_DIR = Path(__file__).parent.parent.parent / 'results'" in content:
            print(f"  ✓ {rel_path} - путь правильный")
        elif "RESULTS_DIR = Path(__file__).parent.parent / 'results'" in content:
            print(f"  ⚠ {rel_path} - путь может быть неправильным (parent.parent)")
        else:
            print(f"  ? {rel_path} - путь не найден в ожидаемом формате")
    else:
        print(f"  ✗ {rel_path} - файл не найден")

print()
print("=" * 60)

