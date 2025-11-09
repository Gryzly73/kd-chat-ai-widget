#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Улучшенная генерация векторов с поддержкой новых моделей OpenAI
"""

import os
import sys
import json
import time
import logging
from datetime import datetime
from typing import List, Dict, Any
import numpy as np
import requests
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ImprovedOpenAIEmbeddingService:
    """Улучшенный сервис для генерации эмбеддингов с поддержкой новых моделей"""
    
    def __init__(self, model_name: str = "text-embedding-3-small"):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model_name = model_name
        self.vector_size = self._get_vector_size(model_name)
        self.cost_per_1k_tokens = self._get_cost_per_1k_tokens(model_name)
        self.load_model()
    
    def _get_vector_size(self, model_name: str) -> int:
        """Получение размера вектора для модели"""
        vector_sizes = {
            "text-embedding-ada-002": 1536,
            "text-embedding-3-small": 1536,
            "text-embedding-3-large": 3072
        }
        return vector_sizes.get(model_name, 1536)
    
    def _get_cost_per_1k_tokens(self, model_name: str) -> float:
        """Получение стоимости за 1K токенов для модели"""
        costs = {
            "text-embedding-ada-002": 0.0001,
            "text-embedding-3-small": 0.00002,
            "text-embedding-3-large": 0.00013
        }
        return costs.get(model_name, 0.0001)
    
    def load_model(self):
        """Настройка OpenAI API"""
        try:
            if not self.api_key:
                logger.error("[ERROR] OPENAI_API_KEY не найден в переменных окружения")
                self.api_key = None
                return
            
            # Проверяем доступность API
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)
            logger.info(f"[SUCCESS] OpenAI API настроен: {self.model_name} (размер вектора: {self.vector_size})")
        except Exception as e:
            logger.error(f"[ERROR] Ошибка настройки OpenAI API: {e}")
            self.api_key = None
    
    def generate_embedding(self, text: str) -> List[float]:
        """Генерация эмбеддинга для текста"""
        if not self.api_key:
            logger.error("[ERROR] OpenAI API не настроен")
            return []
        
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)
            
            response = client.embeddings.create(
                input=text,
                model=self.model_name
            )
            
            embedding = response.data[0].embedding
            return embedding
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации OpenAI эмбеддинга: {e}")
            return []

class ImprovedOpenAIQdrantClient:
    """Улучшенный клиент для работы с Qdrant"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", collection_name: str = None, vector_size: int = 1536):
        self.qdrant_url = qdrant_url
        self.collection_name = collection_name or self._detect_best_collection(vector_size)
        self.vector_size = vector_size
    
    def _detect_best_collection(self, vector_size: int) -> str:
        """Автоматическое определение лучшей коллекции для модели"""
        try:
            # Получаем список коллекций
            response = requests.get(f"{self.qdrant_url}/collections")
            if response.status_code != 200:
                logger.info("[INFO] Не удалось получить список коллекций, используем стандартное имя")
                return f"openai_vectors_{vector_size}"
            
            collections = response.json().get("result", {}).get("collections", [])
            
            # Ищем коллекцию с нужным размером вектора
            for collection in collections:
                collection_name = collection.get("name", "")
                
                # Получаем информацию о коллекции
                info_response = requests.get(f"{self.qdrant_url}/collections/{collection_name}")
                if info_response.status_code == 200:
                    config = info_response.json().get("result", {}).get("config", {}).get("params", {})
                    collection_vector_size = config.get("vectors", {}).get("size", 0)
                    
                    if collection_vector_size == vector_size:
                        logger.info(f"[INFO] Найдена подходящая коллекция: {collection_name} (размер: {collection_vector_size})")
                        return collection_name
            
            # Если не нашли подходящую коллекцию, создаем новую
            logger.info("[INFO] Подходящая коллекция не найдена, будет создана новая")
            return f"openai_vectors_{vector_size}"
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка определения коллекции: {e}")
            return f"openai_vectors_{vector_size}"
    
    def create_collection(self, vector_size: int):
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

class ImprovedOpenAIVectorGenerator:
    """Улучшенный генератор векторов с поддержкой новых моделей"""
    
    def __init__(self, model_name: str = "text-embedding-3-small", qdrant_url: str = "http://localhost:6333"):
        self.embedding_service = ImprovedOpenAIEmbeddingService(model_name)
        self.qdrant_client = ImprovedOpenAIQdrantClient(qdrant_url, vector_size=self.embedding_service.vector_size)
        self.stats = {
            "model_name": model_name,
            "vector_size": self.embedding_service.vector_size,
            "total_phrases": 0,
            "successful_embeddings": 0,
            "failed_embeddings": 0,
            "total_time": 0,
            "qdrant_points": 0,
            "estimated_cost": 0.0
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
    
    def estimate_cost(self, phrases: List[str]) -> float:
        """Оценка стоимости генерации эмбеддингов"""
        # Примерная оценка токенов (1 токен ≈ 4 символа для русского текста)
        total_tokens = sum(len(phrase) / 4 for phrase in phrases)
        estimated_cost = (total_tokens / 1000) * self.embedding_service.cost_per_1k_tokens
        return estimated_cost
    
    def generate_embeddings_for_phrases(self, phrases: List[str]) -> List[Dict]:
        """Генерация эмбеддингов для фраз"""
        logger.info(f"[INFO] Генерируем эмбеддинги через OpenAI API ({self.embedding_service.model_name})...")
        
        # Оценка стоимости
        estimated_cost = self.estimate_cost(phrases)
        logger.info(f"[INFO] Примерная стоимость: ${estimated_cost:.4f}")
        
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
        self.stats["estimated_cost"] = estimated_cost
        
        logger.info(f"[INFO] Статистика генерации:")
        logger.info(f"   Всего фраз: {self.stats['total_phrases']}")
        logger.info(f"   Успешных: {self.stats['successful_embeddings']}")
        logger.info(f"   Ошибок: {self.stats['failed_embeddings']}")
        logger.info(f"   Время: {self.stats['total_time']:.2f}s")
        logger.info(f"   Стоимость: ${self.stats['estimated_cost']:.4f}")
        
        return chunks
    
    def save_chunks_to_file(self, chunks: List[Dict]) -> str:
        """Сохранение чанков в файл"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        model_suffix = self.embedding_service.model_name.replace("text-embedding-", "").replace("-", "_")
        filename = f"openai_chunks_{model_suffix}_{timestamp}.json"
        
        data = {
            "model_name": self.embedding_service.model_name,
            "vector_size": self.embedding_service.vector_size,
            "cost_per_1k_tokens": self.embedding_service.cost_per_1k_tokens,
            "collection_name": self.qdrant_client.collection_name,
            "total_chunks": len(chunks),
            "estimated_cost": self.stats["estimated_cost"],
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
        print(f"Модель: {self.stats['model_name']}")
        print(f"Размер вектора: {self.stats['vector_size']}")
        print(f"Стоимость за 1K токенов: ${self.embedding_service.cost_per_1k_tokens:.5f}")
        print(f"Коллекция: {self.qdrant_client.collection_name}")
        print(f"Всего фраз: {self.stats['total_phrases']}")
        print(f"Успешных эмбеддингов: {self.stats['successful_embeddings']}")
        print(f"Ошибок: {self.stats['failed_embeddings']}")
        print(f"Время генерации: {self.stats['total_time']:.2f}s")
        print(f"Скорость: {self.stats['successful_embeddings']/self.stats['total_time']:.1f} фраз/сек")
        print(f"Точки в Qdrant: {self.stats['qdrant_points']}")
        print(f"Примерная стоимость: ${self.stats['estimated_cost']:.4f}")

def main():
    """Основная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Улучшенная генерация векторов с OpenAI Embeddings")
    parser.add_argument("--model", default="text-embedding-3-small", 
                       choices=["text-embedding-ada-002", "text-embedding-3-small", "text-embedding-3-large"],
                       help="Модель OpenAI для использования")
    parser.add_argument("--qdrant-url", default="http://localhost:6333", help="URL Qdrant сервера")
    parser.add_argument("--collection", help="Название коллекции")
    parser.add_argument("--no-qdrant", action="store_true", help="Не загружать в Qdrant, только файл")
    
    args = parser.parse_args()
    
    print("УЛУЧШЕННАЯ ГЕНЕРАЦИЯ ВЕКТОРОВ С OPENAI EMBEDDINGS")
    print("=" * 60)
    print(f"Модель: {args.model}")
    print("=" * 60)
    
    generator = ImprovedOpenAIVectorGenerator(args.model, args.qdrant_url)
    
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
