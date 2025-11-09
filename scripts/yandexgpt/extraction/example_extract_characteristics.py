#!/usr/bin/env python3
"""
Пример внешнего скрипта для извлечения характеристик
Выводит JSON в stdout

Использование:
  python scripts/yandexgpt/example_extract_characteristics.py "Нужен подарок женщине — что-то для дома."
  
  Или использовать как модуль:
  python -m scripts.yandexgpt.example_extract_characteristics "Нужен подарок женщине — что-то для дома."
"""

import sys
import json
import argparse
from pathlib import Path

# Добавляем путь для импорта dialog extraction
sys.path.insert(0, str(Path(__file__).parent.parent))

# Здесь можно импортировать и использовать ваш класс извлечения характеристик
# Например, из test_dialog_extraction.py или другого скрипта


def extract_characteristics_simple(query: str) -> dict:
    """
    Простой пример извлечения характеристик
    В реальном скрипте здесь будет логика извлечения через LLM или другой метод
    """
    # Пример: простой парсинг
    characteristics = {
        "name": "",
        "category": "",
        "material": "",
        "color": "",
        "size": "",
        "purpose": "",
        "style": "",
        "room": "",
        "occasion": "",
        "design_details": "",
        "features": "",
        "collection": "",
        "quantity": ""
    }
    
    query_lower = query.lower()
    
    # Простой пример логики извлечения
    if "подарок" in query_lower or "подарочное" in query_lower:
        characteristics["purpose"] = "подарочное"
        characteristics["occasion"] = "подарок"
    
    if "для дома" in query_lower or "домашний" in query_lower:
        characteristics["room"] = "дом"
    
    # В реальном скрипте здесь будет полное извлечение через LLM
    # Например:
    # from scripts.prompts.extraction.test_dialog_extraction import CharacteristicsExtractor
    # extractor = CharacteristicsExtractor()
    # characteristics = await extractor.extract(query)
    
    return characteristics


def main():
    parser = argparse.ArgumentParser(description='Пример скрипта извлечения характеристик')
    parser.add_argument('query', nargs='?', help='Запрос пользователя')
    
    args = parser.parse_args()
    
    if not args.query:
        print('{"error": "Необходимо указать запрос"}', file=sys.stderr)
        sys.exit(1)
    
    # Извлекаем характеристики
    characteristics = extract_characteristics_simple(args.query)
    
    # Выводим JSON в stdout
    print(json.dumps(characteristics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

