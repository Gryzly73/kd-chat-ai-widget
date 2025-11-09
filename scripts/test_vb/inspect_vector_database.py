#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт для проверки загруженной векторной базы и определения модели
"""

import os
import sys
import json
import requests
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class VectorDatabaseInspector:
    """Инспектор векторной базы данных"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url
        self.collections_info = {}
    
    def get_all_collections(self) -> List[Dict]:
        """Получение списка всех коллекций"""
        try:
            response = requests.get(f"{self.qdrant_url}/collections")
            if response.status_code == 200:
                collections_data = response.json()
                collections = collections_data.get("result", {}).get("collections", [])
                logger.info(f"[SUCCESS] Найдено коллекций: {len(collections)}")
                return collections
            else:
                logger.error(f"[ERROR] Ошибка получения коллекций: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к Qdrant: {e}")
            return []
    
    def get_collection_info(self, collection_name: str) -> Optional[Dict]:
        """Получение информации о конкретной коллекции"""
        try:
            response = requests.get(f"{self.qdrant_url}/collections/{collection_name}")
            if response.status_code == 200:
                collection_data = response.json()
                return collection_data.get("result", {})
            else:
                logger.error(f"[ERROR] Ошибка получения информации о коллекции {collection_name}: {response.status_code}")
                return None
        except Exception as e:
            logger.error(f"[ERROR] Ошибка получения информации о коллекции {collection_name}: {e}")
            return None
    
    def get_collection_points_count(self, collection_name: str) -> int:
        """Получение количества точек в коллекции"""
        try:
            response = requests.get(f"{self.qdrant_url}/collections/{collection_name}/points/count")
            if response.status_code == 200:
                count_data = response.json()
                return count_data.get("result", {}).get("count", 0)
            else:
                logger.error(f"[ERROR] Ошибка получения количества точек: {response.status_code}")
                return 0
        except Exception as e:
            logger.error(f"[ERROR] Ошибка получения количества точек: {e}")
            return 0
    
    def get_sample_points(self, collection_name: str, limit: int = 3) -> List[Dict]:
        """Получение примеров точек из коллекции"""
        try:
            payload = {
                "limit": limit,
                "with_payload": True,
                "with_vector": False  # Не загружаем векторы для экономии места
            }
            
            response = requests.post(
                f"{self.qdrant_url}/collections/{collection_name}/points/scroll",
                json=payload
            )
            
            if response.status_code == 200:
                scroll_data = response.json()
                points = scroll_data.get("result", {}).get("points", [])
                logger.info(f"[SUCCESS] Получено примеров точек: {len(points)}")
                return points
            else:
                logger.error(f"[ERROR] Ошибка получения примеров точек: {response.status_code}")
                return []
        except Exception as e:
            logger.error(f"[ERROR] Ошибка получения примеров точек: {e}")
            return []
    
    def detect_model_from_vector_size(self, vector_size: int) -> str:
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
    
    def detect_model_from_payload(self, points: List[Dict]) -> Optional[str]:
        """Определение модели из payload точек"""
        if not points:
            return None
        
        # Ищем информацию о модели в payload
        for point in points:
            payload = point.get("payload", {})
            model_name = payload.get("model_name")
            if model_name:
                return model_name
        
        return None
    
    def analyze_collection(self, collection_name: str) -> Dict:
        """Анализ коллекции"""
        print(f"\nАНАЛИЗ КОЛЛЕКЦИИ: {collection_name}")
        print("=" * 60)
        
        # Получаем информацию о коллекции
        collection_info = self.get_collection_info(collection_name)
        if not collection_info:
            print(f"[ERROR] Не удалось получить информацию о коллекции {collection_name}")
            return {}
        
        # Извлекаем основные параметры
        vector_size = collection_info.get("config", {}).get("params", {}).get("vectors", {}).get("size", 0)
        distance = collection_info.get("config", {}).get("params", {}).get("vectors", {}).get("distance", "unknown")
        
        # Получаем количество точек
        points_count = self.get_collection_points_count(collection_name)
        
        # Получаем примеры точек
        sample_points = self.get_sample_points(collection_name, 3)
        
        # Определяем модель
        model_from_payload = self.detect_model_from_payload(sample_points)
        model_from_size = self.detect_model_from_vector_size(vector_size)
        
        # Формируем результат
        analysis = {
            "collection_name": collection_name,
            "vector_size": vector_size,
            "distance_metric": distance,
            "points_count": points_count,
            "model_from_payload": model_from_payload,
            "model_from_size": model_from_size,
            "sample_points": sample_points,
            "collection_info": collection_info
        }
        
        # Выводим информацию
        print(f"Название коллекции: {collection_name}")
        print(f"Размер вектора: {vector_size}")
        print(f"Метрика расстояния: {distance}")
        print(f"Количество точек: {points_count}")
        
        if model_from_payload:
            print(f"Модель (из payload): {model_from_payload}")
        else:
            print(f"Модель (по размеру вектора): {model_from_size}")
        
        # Показываем примеры точек
        if sample_points:
            print(f"\nПримеры точек:")
            for i, point in enumerate(sample_points, 1):
                payload = point.get("payload", {})
                text = payload.get("text", "N/A")
                model = payload.get("model_name", "N/A")
                generated_at = payload.get("generated_at", "N/A")
                
                print(f"  {i}. ID: {point.get('id', 'N/A')}")
                print(f"     Текст: {text}")
                print(f"     Модель: {model}")
                print(f"     Создано: {generated_at}")
                print()
        
        return analysis
    
    def inspect_all_collections(self):
        """Инспекция всех коллекций"""
        print("ИНСПЕКЦИЯ ВЕКТОРНОЙ БАЗЫ ДАННЫХ")
        print("=" * 60)
        
        # Получаем список коллекций
        collections = self.get_all_collections()
        if not collections:
            print("[ERROR] Не удалось получить список коллекций")
            return
        
        print(f"Найдено коллекций: {len(collections)}")
        
        # Анализируем каждую коллекцию
        all_analyses = {}
        for collection in collections:
            collection_name = collection.get("name", "unknown")
            analysis = self.analyze_collection(collection_name)
            all_analyses[collection_name] = analysis
        
        # Сохраняем результаты
        self.save_inspection_report(all_analyses)
        
        return all_analyses
    
    def save_inspection_report(self, analyses: Dict):
        """Сохранение отчета инспекции"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"vector_database_inspection_{timestamp}.json"
        
        report = {
            "inspection_timestamp": datetime.now().isoformat(),
            "qdrant_url": self.qdrant_url,
            "total_collections": len(analyses),
            "analyses": analyses
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"\n[INFO] Отчет сохранен в файл: {filename}")
    
    def print_summary(self, analyses: Dict):
        """Вывод сводки по всем коллекциям"""
        print("\nСВОДКА ПО ВЕКТОРНОЙ БАЗЕ")
        print("=" * 60)
        
        total_points = 0
        models_found = set()
        
        for collection_name, analysis in analyses.items():
            points_count = analysis.get("points_count", 0)
            total_points += points_count
            
            model_from_payload = analysis.get("model_from_payload")
            model_from_size = analysis.get("model_from_size")
            
            if model_from_payload:
                models_found.add(model_from_payload)
            else:
                models_found.add(model_from_size)
        
        print(f"Всего коллекций: {len(analyses)}")
        print(f"Всего точек: {total_points}")
        print(f"Найденные модели:")
        for model in models_found:
            print(f"  - {model}")

def main():
    """Основная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Инспекция векторной базы данных")
    parser.add_argument("--qdrant-url", default="http://localhost:6333", help="URL Qdrant сервера")
    parser.add_argument("--collection", help="Название конкретной коллекции для анализа")
    
    args = parser.parse_args()
    
    inspector = VectorDatabaseInspector(args.qdrant_url)
    
    if args.collection:
        # Анализ конкретной коллекции
        analysis = inspector.analyze_collection(args.collection)
        if analysis:
            inspector.save_inspection_report({args.collection: analysis})
    else:
        # Анализ всех коллекций
        analyses = inspector.inspect_all_collections()
        if analyses:
            inspector.print_summary(analyses)
    
    print("\n[SUCCESS] Инспекция завершена!")

if __name__ == "__main__":
    main()
