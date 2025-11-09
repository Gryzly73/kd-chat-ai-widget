#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генерация тестовых векторов с помощью DeepPavlov модели (УЛУЧШЕННАЯ ВЕРСИЯ)
"""

import os
import sys
import json
import time
import logging
from datetime import datetime
from typing import List, Dict, Any
import numpy as np
from sentence_transformers import SentenceTransformer
import requests

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DeepPavlovEmbeddingService:
    """Сервис для генерации эмбеддингов с помощью DeepPavlov модели"""
    
    def __init__(self):
        self.model = None
        self.model_name = "DeepPavlov/rubert-base-cased-sentence"
        self.vector_size = None
        self.load_model()
    
    def load_model(self):
        """Загрузка модели DeepPavlov"""
        try:
            logger.info(f"[INFO] Загружаем специализированную модель: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            self.vector_size = self.model.get_sentence_embedding_dimension()
            logger.info(f"[SUCCESS] Модель загружена: {self.model_name} (размер вектора: {self.vector_size})")
        except Exception as e:
            logger.error(f"[ERROR] Ошибка загрузки модели: {e}")
            self.model = None
            self.vector_size = 768
    
    def generate_embedding(self, text: str) -> List[float]:
        """Генерация эмбеддинга для текста"""
        if not self.model:
            logger.error("[ERROR] Модель не загружена")
            return []
        
        try:
            embedding = self.model.encode(text, normalize_embeddings=True)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации эмбеддинга: {e}")
            return []

class DeepPavlovQdrantClient:
    """Клиент для работы с Qdrant"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", collection_name: str = None):
        self.qdrant_url = qdrant_url
        self.collection_name = collection_name or self._detect_best_collection()
    
    def _detect_best_collection(self) -> str:
        """Автоматическое определение лучшей коллекции для DeepPavlov модели"""
        try:
            # Получаем список коллекций
            response = requests.get(f"{self.qdrant_url}/collections")
            if response.status_code != 200:
                logger.info("[INFO] Не удалось получить список коллекций, используем стандартное имя")
                return "deep_pavlov_test_vectors"
            
            collections = response.json().get("result", {}).get("collections", [])
            
            # Ищем коллекцию с размером вектора 768 (DeepPavlov)
            for collection in collections:
                collection_name = collection.get("name", "")
                
                # Получаем информацию о коллекции
                info_response = requests.get(f"{self.qdrant_url}/collections/{collection_name}")
                if info_response.status_code == 200:
                    config = info_response.json().get("result", {}).get("config", {}).get("params", {})
                    vector_size = config.get("vectors", {}).get("size", 0)
                    
                    if vector_size == 768:  # Размер вектора DeepPavlov модели
                        logger.info(f"[INFO] Найдена подходящая коллекция: {collection_name} (размер: {vector_size})")
                        return collection_name
            
            # Если не нашли подходящую коллекцию, создаем новую
            logger.info("[INFO] Подходящая коллекция не найдена, будет создана новая")
            return "deep_pavlov_test_vectors"
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка определения коллекции: {e}")
            return "deep_pavlov_test_vectors"
    
    def create_collection(self, vector_size: int = 768):
        """Создание коллекции в Qdrant"""
        try:
            # Удаляем существующую коллекцию если есть
            self.delete_collection()
            
            collection_config = {
                "vectors": {
                    "size": vector_size,
                    "distance": "Cosine"
                },
                "optimizers_config": {
                    "default_segment_number": 2,
                    "max_segment_size": 20000
                },
                "hnsw_config": {
                    "m": 16,
                    "ef_construct": 100
                }
            }
            
            response = requests.put(
                f"{self.qdrant_url}/collections/{self.collection_name}",
                json=collection_config
            )
            
            if response.status_code == 200:
                logger.info(f"[SUCCESS] Коллекция создана: {self.collection_name} (размер вектора: {vector_size})")
                return True
            else:
                logger.error(f"[ERROR] Ошибка создания коллекции: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к Qdrant: {e}")
            return False
    
    def delete_collection(self):
        """Удаление коллекции"""
        try:
            response = requests.delete(f"{self.qdrant_url}/collections/{self.collection_name}")
            if response.status_code == 200:
                logger.info(f"[INFO] Коллекция удалена: {self.collection_name}")
        except Exception as e:
            logger.debug(f"Коллекция не существовала: {e}")
    
    def insert_points(self, points: List[Dict]):
        """Вставка точек в коллекцию"""
        try:
            payload = {
                "points": points
            }
            
            response = requests.put(
                f"{self.qdrant_url}/collections/{self.collection_name}/points",
                json=payload
            )
            
            if response.status_code == 200:
                logger.info(f"[SUCCESS] Вставлено точек: {len(points)}")
                return True
            else:
                logger.error(f"[ERROR] Ошибка вставки точек: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка вставки в Qdrant: {e}")
            return False

class DeepPavlovVectorGenerator:
    """Генератор векторов с DeepPavlov моделью"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", collection_name: str = None):
        self.embedding_service = DeepPavlovEmbeddingService()
        self.qdrant_client = DeepPavlovQdrantClient(qdrant_url, collection_name)
        self.stats = {
            "total_phrases": 0,
            "successful_embeddings": 0,
            "failed_embeddings": 0,
            "total_time": 0,
            "qdrant_points": 0
        }
    
    def load_test_phrases(self) -> List[str]:
        """Загрузка тестовых фраз"""
        phrases = [
            "Привет, как дела?",
            "Кот спит на диване",
            "Сегодня хорошая погода",
            "Машина едет по дороге",
            "Солнце светит ярко",
            "Собака играет во дворе",
            "Дождь идет уже час",
            "Книга лежит на столе",
            "Музыка играет громко",
            "Цветы растут в саду",
            "Птица поет в лесу",
            "Река течет быстро",
            "Гора стоит высоко",
            "Лес шумит ветром",
            "Море волнуется сильно",
            "Звезды светят ярко",
            "Луна светит ночью",
            "Утро начинается рано",
            "Вечер наступает поздно",
            "Ночь темная и тихая",
            "Весна приходит с теплом",
            "Лето жаркое и солнечное",
            "Осень красивая и золотая",
            "Зима холодная и снежная",
            "Дом стоит на холме",
            "Дорога ведет в город",
            "Мост перекинут через реку",
            "Парк зеленый и красивый",
            "Школа учит детей",
            "Больница лечит людей"
        ]
        
        logger.info(f"[INFO] Загружено фраз: {len(phrases)}")
        return phrases
    
    def generate_embeddings_for_phrases(self, phrases: List[str]) -> List[Dict]:
        """Генерация эмбеддингов для фраз"""
        logger.info("[INFO] Генерируем эмбеддинги...")
        
        chunks = []
        start_time = time.time()
        
        for i, phrase in enumerate(phrases):
            logger.info(f"Обрабатываем фразу {i+1}/{len(phrases)}: '{phrase}'")
            
            embedding = self.embedding_service.generate_embedding(phrase)
            
            if embedding:
                chunk = {
                    "id": i,
                    "text": phrase,
                    "embedding": embedding,
                    "model_name": self.embedding_service.model_name,
                    "vector_size": len(embedding),
                    "generated_at": datetime.now().isoformat()
                }
                chunks.append(chunk)
                self.stats["successful_embeddings"] += 1
                logger.info(f"[SUCCESS] Эмбеддинг сгенерирован (размер: {len(embedding)})")
            else:
                self.stats["failed_embeddings"] += 1
                logger.error(f"[ERROR] Ошибка генерации эмбеддинга")
        
        end_time = time.time()
        self.stats["total_time"] = end_time - start_time
        self.stats["total_phrases"] = len(phrases)
        
        logger.info(f"[INFO] Статистика генерации:")
        logger.info(f"   Всего фраз: {self.stats['total_phrases']}")
        logger.info(f"   Успешных: {self.stats['successful_embeddings']}")
        logger.info(f"   Ошибок: {self.stats['failed_embeddings']}")
        logger.info(f"   Время: {self.stats['total_time']:.2f}s")
        
        return chunks
    
    def save_chunks_to_file(self, chunks: List[Dict]) -> str:
        """Сохранение чанков в файл"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"deep_pavlov_chunks_{timestamp}.json"
        
        data = {
            "model_name": self.embedding_service.model_name,
            "vector_size": self.embedding_service.vector_size,
            "collection_name": self.qdrant_client.collection_name,
            "total_chunks": len(chunks),
            "generated_at": datetime.now().isoformat(),
            "chunks": chunks
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"[INFO] Чанки сохранены в файл: {filename}")
        return filename
    
    def upload_to_qdrant(self, chunks: List[Dict]) -> bool:
        """Загрузка чанков в Qdrant"""
        if not chunks:
            logger.error("[ERROR] Нет чанков для загрузки")
            return False
        
        # Создаем коллекцию
        if not self.qdrant_client.create_collection(self.embedding_service.vector_size):
            return False
        
        # Подготавливаем точки для Qdrant
        points = []
        for chunk in chunks:
            point = {
                "id": chunk["id"],
                "vector": chunk["embedding"],
                "payload": {
                    "text": chunk["text"],
                    "model_name": chunk["model_name"],
                    "generated_at": chunk["generated_at"]
                }
            }
            points.append(point)
        
        # Загружаем в Qdrant
        if self.qdrant_client.insert_points(points):
            self.stats["qdrant_points"] = len(points)
            logger.info(f"[SUCCESS] Загружено в Qdrant: {len(points)} точек")
            return True
        else:
            logger.error("[ERROR] Ошибка загрузки в Qdrant")
            return False
    
    def print_final_stats(self):
        """Вывод финальной статистики"""
        print("\nФИНАЛЬНАЯ СТАТИСТИКА")
        print("=" * 50)
        print(f"Модель: {self.embedding_service.model_name}")
        print(f"Размер вектора: {self.embedding_service.vector_size}")
        print(f"Коллекция: {self.qdrant_client.collection_name}")
        print(f"Всего фраз: {self.stats['total_phrases']}")
        print(f"Успешных эмбеддингов: {self.stats['successful_embeddings']}")
        print(f"Ошибок: {self.stats['failed_embeddings']}")
        print(f"Время генерации: {self.stats['total_time']:.2f}s")
        print(f"Скорость: {self.stats['successful_embeddings']/self.stats['total_time']:.1f} фраз/сек")
        print(f"Точки в Qdrant: {self.stats['qdrant_points']}")

def main():
    """Основная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Генерация тестовых векторов с DeepPavlov моделью")
    parser.add_argument("--qdrant-url", default="http://localhost:6333", help="URL Qdrant сервера")
    parser.add_argument("--collection", help="Название коллекции (если не указано, будет определена автоматически)")
    parser.add_argument("--no-qdrant", action="store_true", help="Не загружать в Qdrant, только файл")
    
    args = parser.parse_args()
    
    print("ГЕНЕРАЦИЯ ТЕСТОВЫХ ВЕКТОРОВ С DEEPPAVLOV МОДЕЛЬЮ")
    print("=" * 60)
    print("Специализированная модель для русского языка")
    print("=" * 60)
    
    generator = DeepPavlovVectorGenerator(args.qdrant_url, args.collection)
    
    # Загружаем тестовые фразы
    phrases = generator.load_test_phrases()
    
    # Генерируем эмбеддинги
    chunks = generator.generate_embeddings_for_phrases(phrases)
    
    if not chunks:
        print("[ERROR] Не удалось сгенерировать эмбеддинги")
        return
    
    # Сохраняем в файл
    filename = generator.save_chunks_to_file(chunks)
    
    # Загружаем в Qdrant (если не отключено)
    if not args.no_qdrant:
        generator.upload_to_qdrant(chunks)
    
    # Выводим статистику
    generator.print_final_stats()
    
    print(f"\n[SUCCESS] Генерация завершена!")
    print(f"Файл с чанками: {filename}")
    if not args.no_qdrant:
        print(f"Коллекция в Qdrant: {generator.qdrant_client.collection_name}")

if __name__ == "__main__":
    main()
