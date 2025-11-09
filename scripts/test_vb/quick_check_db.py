#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Простая команда для проверки векторной базы
"""

import requests
import sys

def quick_check():
    """Быстрая проверка векторной базы"""
    qdrant_url = "http://localhost:6333"
    
    try:
        # Получаем список коллекций
        response = requests.get(f"{qdrant_url}/collections")
        if response.status_code != 200:
            print(f"[ERROR] Qdrant недоступен: {response.status_code}")
            return
        
        collections = response.json().get("result", {}).get("collections", [])
        
        print(f"Найдено коллекций: {len(collections)}")
        print()
        
        for collection in collections:
            name = collection.get("name", "unknown")
            
            # Получаем информацию о коллекции
            info_response = requests.get(f"{qdrant_url}/collections/{name}")
            if info_response.status_code == 200:
                config = info_response.json().get("result", {}).get("config", {}).get("params", {})
                vector_size = config.get("vectors", {}).get("size", 0)
                
                # Определяем модель
                if vector_size == 312:
                    model = "cointegrated/rubert-tiny2"
                elif vector_size == 768:
                    model = "DeepPavlov/rubert-base-cased-sentence"
                elif vector_size == 1024:
                    model = "intfloat/multilingual-e5-large"
                elif vector_size == 1536:
                    model = "Hash Fallback"
                else:
                    model = f"Unknown (size: {vector_size})"
                
                print(f"{name}: {model}")
        
    except Exception as e:
        print(f"[ERROR] {e}")

if __name__ == "__main__":
    quick_check()
