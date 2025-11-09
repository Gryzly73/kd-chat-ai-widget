#!/usr/bin/env python3
"""
Пакетное тестирование с внешними характеристиками

Этап 1: Извлечение характеристик из запросов и сохранение в JSON файл
Этап 2: Загрузка характеристик из файла и выполнение поиска

Использование:
  # Этап 1: Извлечь характеристики для всех запросов
  python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
    --extract \
    --queries-file scripts/yandexgpt/data/sample_queries.json \
    --output-characteristics scripts/yandexgpt/data/batch_characteristics.json

  # Этап 2: Загрузить характеристики и выполнить поиск
  python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
    --search \
    --characteristics-file scripts/yandexgpt/data/batch_characteristics.json \
    --output-results scripts/results/batch_search_results.json

  # Или оба этапа подряд
  python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \
    --full \
    --queries-file scripts/yandexgpt/data/sample_queries.json \
    --output-characteristics scripts/yandexgpt/data/batch_characteristics.json \
    --output-results scripts/results/batch_search_results.json
"""

import sys
import json
import argparse
import asyncio
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

# Добавляем путь для импорта
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from scripts.yandexgpt.search.search_products_full_characteristics_hybrid import FullCharacteristicsHybridSearch


async def extract_characteristics_batch(
    searcher: FullCharacteristicsHybridSearch,
    queries: List[str]
) -> List[Dict[str, Any]]:
    """
    Извлечь характеристики для всех запросов
    
    Args:
        searcher: Экземпляр поисковика
        queries: Список запросов
        
    Returns:
        Список словарей с характеристиками для каждого запроса
    """
    results = []
    
    print(f"\n{'='*60}")
    print(f"ЭТАП 1: Извлечение характеристик")
    print(f"{'='*60}")
    print(f"Всего запросов: {len(queries)}\n")
    
    for i, query in enumerate(queries, 1):
        print(f"[{i}/{len(queries)}] Обработка: '{query}'")
        
        try:
            # Извлекаем характеристики через LLM
            name, category, material, color, size, purpose, style, room, occasion, design_details, features, collection, quantity = await searcher.extract_product_info(query)
            
            # Формируем словарь характеристик
            characteristics = {
                "original_query": query,
                "name": name,
                "category": category,
                "material": material,
                "color": color,
                "size": size,
                "purpose": purpose,
                "style": style,
                "room": room,
                "occasion": occasion,
                "design_details": design_details,
                "features": features,
                "collection": collection,
                "quantity": quantity,
                "extracted_at": datetime.now().isoformat()
            }
            
            results.append(characteristics)
            print(f"  [OK] Извлечено: name='{name}', category='{category}', purpose='{purpose}', room='{room}'")
            
        except Exception as e:
            print(f"  [ERROR] Ошибка: {e}")
            # Добавляем пустую структуру при ошибке
            results.append({
                "original_query": query,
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
                "quantity": "",
                "error": str(e),
                "extracted_at": datetime.now().isoformat()
            })
    
    print(f"\n[SUCCESS] Извлечение завершено: {len(results)} запросов обработано")
    return results


def save_characteristics(characteristics: List[Dict[str, Any]], output_file: str):
    """
    Сохранить характеристики в JSON файл
    
    Args:
        characteristics: Список словарей с характеристиками
        output_file: Путь к выходному файлу
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(characteristics, f, ensure_ascii=False, indent=2)
    
    print(f"\n[SUCCESS] Характеристики сохранены: {output_path}")
    print(f"   Всего записей: {len(characteristics)}")


def load_characteristics(input_file: str) -> List[Dict[str, Any]]:
    """
    Загрузить характеристики из JSON файла
    
    Args:
        input_file: Путь к файлу с характеристиками
        
    Returns:
        Список словарей с характеристиками
    """
    input_path = Path(input_file)
    
    if not input_path.exists():
        raise FileNotFoundError(f"Файл не найден: {input_file}")
    
    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Если это список, возвращаем как есть
    if isinstance(data, list):
        print(f"[SUCCESS] Загружено {len(data)} записей из файла: {input_file}")
        return data
    # Если это объект, оборачиваем в список
    elif isinstance(data, dict):
        print(f"[SUCCESS] Загружена 1 запись из файла: {input_file}")
        return [data]
    else:
        raise ValueError(f"Неожиданный формат данных в файле: {type(data)}")


async def search_with_characteristics_batch(
    searcher: FullCharacteristicsHybridSearch,
    characteristics_list: List[Dict[str, Any]],
    limit: int = 4
) -> List[Dict[str, Any]]:
    """
    Выполнить поиск для всех запросов, используя загруженные характеристики
    
    Args:
        searcher: Экземпляр поисковика
        characteristics_list: Список словарей с характеристиками
        limit: Количество результатов для каждого запроса
        
    Returns:
        Список результатов поиска
    """
    results = []
    
    print(f"\n{'='*60}")
    print(f"ЭТАП 2: Поиск с использованием характеристик")
    print(f"{'='*60}")
    print(f"Всего запросов: {len(characteristics_list)}\n")
    
    for i, char_dict in enumerate(characteristics_list, 1):
        original_query = char_dict.get("original_query", "")
        print(f"[{i}/{len(characteristics_list)}] Поиск: '{original_query}'")
        
        try:
            # Формируем словарь характеристик без служебных полей
            external_characteristics = {
                "name": char_dict.get("name", ""),
                "category": char_dict.get("category", ""),
                "material": char_dict.get("material", ""),
                "color": char_dict.get("color", ""),
                "size": char_dict.get("size", ""),
                "purpose": char_dict.get("purpose", ""),
                "style": char_dict.get("style", ""),
                "room": char_dict.get("room", ""),
                "occasion": char_dict.get("occasion", ""),
                "design_details": char_dict.get("design_details", ""),
                "features": char_dict.get("features", ""),
                "collection": char_dict.get("collection", ""),
                "quantity": char_dict.get("quantity", "")
            }
            
            # Выполняем поиск с внешними характеристиками
            search_result = await searcher.search(
                original_query,
                limit=limit,
                external_characteristics=external_characteristics
            )
            
            # Добавляем информацию о характеристиках в результат
            search_result["original_characteristics"] = external_characteristics
            search_result["characteristics_source"] = "external_file"
            
            results.append(search_result)
            
            # Показываем краткую информацию
            results_count = search_result.get("results_count", 0)
            selected_collection = search_result.get("collection_name", "unknown")
            print(f"  [OK] Найдено результатов: {results_count}, коллекция: {selected_collection}")
            
        except Exception as e:
            print(f"  [ERROR] Ошибка поиска: {e}")
            # Добавляем пустой результат при ошибке
            results.append({
                "original_query": original_query,
                "error": str(e),
                "results_count": 0,
                "characteristics_source": "external_file"
            })
    
    print(f"\n[SUCCESS] Поиск завершен: {len(results)} запросов обработано")
    return results


def save_search_results(results: List[Dict[str, Any]], output_file: str):
    """
    Сохранить результаты поиска в JSON файл
    
    Args:
        results: Список результатов поиска
        output_file: Путь к выходному файлу
    """
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n[SUCCESS] Результаты поиска сохранены: {output_path}")
    print(f"   Всего запросов: {len(results)}")
    
    # Статистика
    successful = sum(1 for r in results if r.get("results_count", 0) > 0)
    failed = len(results) - successful
    print(f"   Успешных: {successful}, с ошибками: {failed}")


async def main():
    parser = argparse.ArgumentParser(
        description='Пакетное тестирование с внешними характеристиками',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:

  # Только извлечение характеристик
  python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \\
    --extract \\
    --queries-file scripts/yandexgpt/data/sample_queries.json \\
    --output-characteristics scripts/yandexgpt/data/batch_characteristics.json

  # Только поиск с загруженными характеристиками
  python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \\
    --search \\
    --characteristics-file scripts/yandexgpt/data/batch_characteristics.json \\
    --output-results scripts/results/batch_search_results.json \\
    --limit 5

  # Полный цикл (извлечение + поиск)
  python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics \\
    --full \\
    --queries-file scripts/yandexgpt/data/sample_queries.json \\
    --output-characteristics scripts/yandexgpt/data/batch_characteristics.json \\
    --output-results scripts/results/batch_search_results.json \\
    --limit 5
        """
    )
    
    # Режимы работы
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument('--extract', action='store_true', help='Только извлечение характеристик')
    mode_group.add_argument('--search', action='store_true', help='Только поиск с загруженными характеристиками')
    mode_group.add_argument('--full', action='store_true', help='Полный цикл: извлечение + поиск')
    
    # Файлы
    parser.add_argument('--queries-file', help='Файл с запросами (для extract/full)')
    parser.add_argument('--characteristics-file', help='Файл с характеристиками (для search/full)')
    parser.add_argument('--output-characteristics', help='Выходной файл для характеристик (для extract/full)')
    parser.add_argument('--output-results', help='Выходной файл для результатов поиска (для search/full)')
    
    # Параметры поиска
    parser.add_argument('--limit', type=int, default=4, help='Количество результатов для каждого запроса')
    parser.add_argument('--vector-weight', type=float, default=0.7, help='Вес векторов (0-1)')
    parser.add_argument('--bm25-weight', type=float, default=0.3, help='Вес BM25 (0-1)')
    parser.add_argument('--semantic-threshold', type=float, default=0.6, help='Порог семантической близости')
    parser.add_argument('--qdrant-url', type=str, default='http://localhost:6333', help='URL Qdrant')
    
    args = parser.parse_args()
    
    # Валидация аргументов
    if args.extract or args.full:
        if not args.queries_file:
            parser.error("--queries-file обязателен для режимов --extract и --full")
        if not args.output_characteristics:
            parser.error("--output-characteristics обязателен для режимов --extract и --full")
    
    if args.search or args.full:
        if not args.characteristics_file:
            parser.error("--characteristics-file обязателен для режимов --search и --full")
        if not args.output_results:
            parser.error("--output-results обязателен для режимов --search и --full")
    
    # Нормализуем веса
    if args.vector_weight + args.bm25_weight != 1.0:
        total = args.vector_weight + args.bm25_weight
        if total == 0:
            args.vector_weight, args.bm25_weight = 0.7, 0.3
        else:
            args.vector_weight /= total
            args.bm25_weight /= total
    
    # Создаем экземпляр поисковика
    searcher = FullCharacteristicsHybridSearch(
        qdrant_url=args.qdrant_url,
        vector_weight=args.vector_weight,
        bm25_weight=args.bm25_weight,
        semantic_threshold=args.semantic_threshold
    )
    
    if not searcher.test_qdrant_connection():
        print('[ERROR] Не удалось подключиться к Qdrant')
        return
    
    # Режим 1: Только извлечение
    if args.extract:
        queries_file = Path(args.queries_file)
        if not queries_file.exists():
            print(f"[ERROR] Файл не найден: {queries_file}")
            return
        
        queries = searcher.load_queries_from_file(str(queries_file))
        print(f"[SUCCESS] Загружено {len(queries)} запросов из {queries_file}")
        
        characteristics = await extract_characteristics_batch(searcher, queries)
        save_characteristics(characteristics, args.output_characteristics)
        return
    
    # Режим 2: Только поиск
    if args.search:
        characteristics_list = load_characteristics(args.characteristics_file)
        
        search_results = await search_with_characteristics_batch(
            searcher,
            characteristics_list,
            limit=args.limit
        )
        
        save_search_results(search_results, args.output_results)
        return
    
    # Режим 3: Полный цикл
    if args.full:
        # Этап 1: Извлечение
        queries_file = Path(args.queries_file)
        if not queries_file.exists():
            print(f"[ERROR] Файл не найден: {queries_file}")
            return
        
        queries = searcher.load_queries_from_file(str(queries_file))
        print(f"[SUCCESS] Загружено {len(queries)} запросов из {queries_file}")
        
        characteristics = await extract_characteristics_batch(searcher, queries)
        save_characteristics(characteristics, args.output_characteristics)
        
        # Этап 2: Поиск
        print(f"\n{'='*60}")
        print(f"Переход к этапу поиска...")
        print(f"{'='*60}\n")
        
        search_results = await search_with_characteristics_batch(
            searcher,
            characteristics,
            limit=args.limit
        )
        
        save_search_results(search_results, args.output_results)
        
        print(f"\n{'='*60}")
        print(f"[SUCCESS] ПОЛНЫЙ ЦИКЛ ЗАВЕРШЕН")
        print(f"{'='*60}")
        print(f"Характеристики: {args.output_characteristics}")
        print(f"Результаты: {args.output_results}")
        return


if __name__ == "__main__":
    asyncio.run(main())

