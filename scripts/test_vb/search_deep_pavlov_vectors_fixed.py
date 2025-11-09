#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Поиск по тестовым векторам с помощью DeepPavlov модели
"""

import os
import sys
import json
import time
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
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

class DeepPavlovVectorSearch:
    """Поиск по векторам с DeepPavlov моделью"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url
        self.collection_name = "deep_pavlov_test_vectors"
        self.embedding_service = DeepPavlovEmbeddingService()
        self.stats = {
            "total_searches": 0,
            "successful_searches": 0,
            "failed_searches": 0,
            "total_time": 0
        }
    
    def search_similar_phrases(self, query: str, limit: int = 5, score_threshold: float = 0.0) -> List[Dict]:
        """Поиск похожих фраз"""
        logger.info(f"[INFO] Поиск по запросу: '{query}'")
        
        start_time = time.time()
        
        # Генерируем эмбеддинг для запроса
        query_embedding = self.embedding_service.generate_embedding(query)
        if not query_embedding:
            logger.error("[ERROR] Не удалось сгенерировать эмбеддинг для запроса")
            self.stats["failed_searches"] += 1
            return []
        
        # Выполняем поиск в Qdrant
        search_payload = {
            "vector": query_embedding,
            "limit": limit,
            "with_payload": True,
            "score_threshold": score_threshold
        }
        
        try:
            response = requests.post(
                f"{self.qdrant_url}/collections/{self.collection_name}/points/search",
                json=search_payload
            )
            
            if response.status_code == 200:
                results = response.json()["result"]
                
                # Форматируем результаты
                formatted_results = []
                for result in results:
                    formatted_result = {
                        "id": result["id"],
                        "text": result["payload"]["text"],
                        "score": result["score"],
                        "model_name": result["payload"].get("model_name", "unknown"),
                        "generated_at": result["payload"].get("generated_at", "unknown")
                    }
                    formatted_results.append(formatted_result)
                
                end_time = time.time()
                search_time = end_time - start_time
                
                self.stats["total_searches"] += 1
                self.stats["successful_searches"] += 1
                self.stats["total_time"] += search_time
                
                logger.info(f"[SUCCESS] Найдено результатов: {len(formatted_results)} (время: {search_time:.3f}s)")
                return formatted_results
                
            else:
                logger.error(f"[ERROR] Ошибка поиска в Qdrant: {response.status_code}")
                self.stats["failed_searches"] += 1
                return []
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка поиска в Qdrant: {e}")
            self.stats["failed_searches"] += 1
            return []
    
    def print_search_results(self, query: str, results: List[Dict]):
        """Вывод результатов поиска"""
        print(f"\nРЕЗУЛЬТАТЫ ПОИСКА: '{query}'")
        print("=" * 60)
        
        if not results:
            print("[ERROR] Результаты не найдены")
            return
        
        for i, result in enumerate(results, 1):
            score = result["score"]
            
            # Определяем качество результата
            if score > 0.8:
                quality = "[EXCELLENT] отличное"
            elif score > 0.6:
                quality = "[GOOD] хорошее"
            elif score > 0.4:
                quality = "[MEDIUM] среднее"
            else:
                quality = "[LOW] низкое"
            
            print(f"{i}. {result['text']}")
            print(f"   Score: {score:.4f} {quality}")
            print(f"   ID: {result['id']}")
            print()
    
    def save_search_results(self, query: str, results: List[Dict], query_embedding: List[float]) -> str:
        """Сохранение результатов поиска в файл"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"deep_pavlov_search_results_{timestamp}.json"
        
        data = {
            "query": query,
            "query_embedding": query_embedding,
            "model_name": self.embedding_service.model_name,
            "vector_size": self.embedding_service.vector_size,
            "search_timestamp": datetime.now().isoformat(),
            "total_results": len(results),
            "results": results
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"[INFO] Результаты сохранены в файл: {filename}")
        return filename
    
    def print_stats(self):
        """Вывод статистики поиска"""
        if self.stats["total_searches"] > 0:
            avg_time = self.stats["total_time"] / self.stats["total_searches"]
            success_rate = (self.stats["successful_searches"] / self.stats["total_searches"]) * 100
            
            print(f"\nСТАТИСТИКА ПОИСКА")
            print("=" * 30)
            print(f"Всего поисков: {self.stats['total_searches']}")
            print(f"Успешных: {self.stats['successful_searches']}")
            print(f"Ошибок: {self.stats['failed_searches']}")
            print(f"Среднее время: {avg_time:.3f}s")
            print(f"Успешность: {success_rate:.1f}%")

def main():
    """Основная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Поиск по тестовым векторам с DeepPavlov моделью")
    parser.add_argument("query", help="Поисковый запрос")
    parser.add_argument("--qdrant-url", default="http://localhost:6333", help="URL Qdrant сервера")
    parser.add_argument("--limit", type=int, default=5, help="Количество результатов")
    parser.add_argument("--score-threshold", type=float, default=0.0, help="Минимальный порог релевантности")
    parser.add_argument("--save-results", action="store_true", help="Сохранить результаты в файл")
    
    args = parser.parse_args()
    
    print("ПОИСК ПО ТЕСТОВЫМ ВЕКТОРАМ С DEEPPAVLOV МОДЕЛЬЮ")
    print("=" * 60)
    print("Специализированная модель для русского языка")
    print("=" * 60)
    
    searcher = DeepPavlovVectorSearch(args.qdrant_url)
    
    # Выполняем поиск
    results = searcher.search_similar_phrases(
        args.query, 
        limit=args.limit, 
        score_threshold=args.score_threshold
    )
    
    # Выводим результаты
    searcher.print_search_results(args.query, results)
    
    # Сохраняем результаты (если нужно)
    if args.save_results and results:
        query_embedding = searcher.embedding_service.generate_embedding(args.query)
        searcher.save_search_results(args.query, results, query_embedding)
    
    # Выводим статистику
    searcher.print_stats()
    
    print(f"\n[SUCCESS] Поиск завершен!")
    print(f"Модель: {searcher.embedding_service.model_name}")
    print(f"Размер вектора: {searcher.embedding_service.vector_size}")

if __name__ == "__main__":
    main()
