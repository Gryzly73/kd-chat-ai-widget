#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Быстрая проверка векторной базы данных
"""

import requests
import json
from typing import Dict, List

def check_vector_database(qdrant_url: str = "http://localhost:6333") -> Dict:
    """Быстрая проверка векторной базы"""
    
    print("ПРОВЕРКА ВЕКТОРНОЙ БАЗЫ ДАННЫХ")
    print("=" * 50)
    
    try:
        # Получаем список коллекций
        response = requests.get(f"{qdrant_url}/collections")
        if response.status_code != 200:
            print(f"[ERROR] Ошибка подключения к Qdrant: {response.status_code}")
            return {}
        
        collections_data = response.json()
        collections = collections_data.get("result", {}).get("collections", [])
        
        print(f"Найдено коллекций: {len(collections)}")
        print()
        
        results = {}
        
        for collection in collections:
            collection_name = collection.get("name", "unknown")
            print(f"КОЛЛЕКЦИЯ: {collection_name}")
            print("-" * 30)
            
            # Получаем информацию о коллекции
            info_response = requests.get(f"{qdrant_url}/collections/{collection_name}")
            if info_response.status_code == 200:
                info_data = info_response.json()
                config = info_data.get("result", {}).get("config", {}).get("params", {})
                vectors_config = config.get("vectors", {})
                
                vector_size = vectors_config.get("size", 0)
                distance = vectors_config.get("distance", "unknown")
                
                print(f"Размер вектора: {vector_size}")
                print(f"Метрика расстояния: {distance}")
                
                # Определяем модель по размеру вектора
                model = detect_model_by_size(vector_size)
                print(f"Модель: {model}")
                
                # Получаем пример точки для проверки payload
                sample_response = requests.post(
                    f"{qdrant_url}/collections/{collection_name}/points/scroll",
                    json={"limit": 1, "with_payload": True, "with_vector": False}
                )
                
                if sample_response.status_code == 200:
                    sample_data = sample_response.json()
                    points = sample_data.get("result", {}).get("points", [])
                    
                    if points:
                        payload = points[0].get("payload", {})
                        model_from_payload = payload.get("model_name")
                        text = payload.get("text", "N/A")
                        
                        if model_from_payload:
                            print(f"Модель (из данных): {model_from_payload}")
                        
                        print(f"Пример текста: {text}")
                    else:
                        print("Коллекция пуста")
                else:
                    print("Не удалось получить примеры точек")
                
                results[collection_name] = {
                    "vector_size": vector_size,
                    "distance": distance,
                    "model_by_size": model,
                    "model_from_payload": model_from_payload if 'model_from_payload' in locals() else None
                }
            else:
                print(f"[ERROR] Ошибка получения информации о коллекции")
            
            print()
        
        return results
        
    except Exception as e:
        print(f"[ERROR] Ошибка: {e}")
        return {}

def detect_model_by_size(vector_size: int) -> str:
    """Определение модели по размеру вектора"""
    model_mapping = {
        312: "cointegrated/rubert-tiny2",
        768: "DeepPavlov/rubert-base-cased-sentence или paraphrase-multilingual-mpnet-base-v2",
        1024: "intfloat/multilingual-e5-large или DeepPavlov/rubert-large-cased",
        1536: "Hash Fallback (псевдо-эмбеддинги)",
        384: "all-MiniLM-L6-v2",
        512: "paraphrase-multilingual-MiniLM-L12-v2"
    }
    
    return model_mapping.get(vector_size, f"Неизвестная модель (размер: {vector_size})")

def print_summary(results: Dict):
    """Вывод сводки"""
    if not results:
        return
    
    print("СВОДКА")
    print("=" * 30)
    
    models_found = set()
    for collection_name, info in results.items():
        model = info.get("model_from_payload") or info.get("model_by_size")
        if model:
            models_found.add(model)
    
    print(f"Всего коллекций: {len(results)}")
    print(f"Найденные модели:")
    for model in models_found:
        print(f"  - {model}")

def main():
    """Основная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Быстрая проверка векторной базы")
    parser.add_argument("--qdrant-url", default="http://localhost:6333", help="URL Qdrant сервера")
    
    args = parser.parse_args()
    
    results = check_vector_database(args.qdrant_url)
    print_summary(results)
    
    print("\n[SUCCESS] Проверка завершена!")

if __name__ == "__main__":
    main()
