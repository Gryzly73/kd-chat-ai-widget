#!/usr/bin/env python3
"""
Простой скрипт для просмотра доступных коллекций в Qdrant

Использование:
  python -m scripts.yandexgpt.list_collections
"""

import requests
import sys
import os

def list_qdrant_collections(qdrant_url: str = "http://localhost:6333"):
    """Получить список коллекций из Qdrant"""
    try:
        response = requests.get(f"{qdrant_url}/collections", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            collections = data.get('result', {}).get('collections', [])
            
            if not collections:
                print("❌ Коллекций не найдено")
                return False
            
            print(f"\n✅ Найдено коллекций: {len(collections)}\n")
            print("=" * 80)
            
            for col in collections:
                name = col.get('name', 'N/A')
                config = col.get('config', {})
                params = config.get('params', {})
                vectors = params.get('vectors', {})
                
                # Поддержка разных форматов конфигурации векторов
                if isinstance(vectors, dict) and 'size' in vectors:
                    vector_size = vectors.get('size', 'N/A')
                    distance = vectors.get('distance', 'N/A')
                elif isinstance(vectors, dict):
                    # Может быть несколько типов векторов
                    vector_size = 'mixed'
                    distance = 'multiple'
                else:
                    vector_size = 'N/A'
                    distance = 'N/A'
                
                # Получаем количество точек
                try:
                    points_response = requests.get(
                        f"{qdrant_url}/collections/{name}",
                        timeout=5
                    )
                    if points_response.status_code == 200:
                        points_data = points_response.json()
                        points_count = points_data.get('result', {}).get('points_count', 0)
                        print(f"\n📦 Коллекция: {name}")
                        print(f"   📊 Количество векторов: {points_count}")
                        print(f"   📏 Размерность: {vector_size}D")
                        print(f"   📐 Метрика: {distance}")
                    else:
                        print(f"\n📦 Коллекция: {name}")
                        print(f"   📏 Размерность: {vector_size}D")
                        print(f"   📐 Метрика: {distance}")
                except:
                    print(f"\n📦 Коллекция: {name}")
                    print(f"   📏 Размерность: {vector_size}D")
                    print(f"   📐 Метрика: {distance}")
            
            print("\n" + "=" * 80)
            return True
        else:
            print(f"❌ Ошибка получения коллекций: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print(f"❌ Не удалось подключиться к Qdrant по адресу: {qdrant_url}")
        print("   Убедитесь, что Qdrant запущен:")
        print("   docker-compose up -d qdrant")
        return False
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

def main():
    """Главная функция"""
    print("🔍 Проверка коллекций в Qdrant...\n")
    
    # Можно указать URL через переменную окружения
    qdrant_url = os.getenv('QDRANT_URL', 'http://localhost:6333')
    
    success = list_qdrant_collections(qdrant_url)
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()

