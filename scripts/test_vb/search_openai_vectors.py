#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Поиск в тестовых векторах с помощью OpenAI Embeddings
"""

import os
import sys
import json
import time
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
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

class OpenAIEmbeddingService:
    """Сервис для генерации эмбеддингов с помощью OpenAI"""
    
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model_name = "text-embedding-ada-002"
        self.vector_size = 1536
        self.load_model()
    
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

class OpenAIVectorSearch:
    """Поиск в векторах с OpenAI моделью"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", collection_name: str = None):
        self.embedding_service = OpenAIEmbeddingService()
        self.qdrant_url = qdrant_url
        self.collection_name = collection_name or self._detect_best_collection()
        self.stats = {
            "total_queries": 0,
            "successful_searches": 0,
            "failed_searches": 0,
            "total_time": 0,
            "embedding_time": 0,
            "qdrant_time": 0
        }
    
    def _detect_best_collection(self) -> str:
        """Автоматическое определение лучшей коллекции для OpenAI модели"""
        try:
            # Получаем список коллекций
            response = requests.get(f"{self.qdrant_url}/collections")
            if response.status_code != 200:
                logger.info("[INFO] Не удалось получить список коллекций, используем стандартное имя")
                return "openai_test_vectors"
            
            collections = response.json().get("result", {}).get("collections", [])
            
            # Ищем коллекцию с размером вектора 1536 (OpenAI)
            for collection in collections:
                collection_name = collection.get("name", "")
                
                # Получаем информацию о коллекции
                info_response = requests.get(f"{self.qdrant_url}/collections/{collection_name}")
                if info_response.status_code == 200:
                    config = info_response.json().get("result", {}).get("config", {}).get("params", {})
                    vector_size = config.get("vectors", {}).get("size", 0)
                    
                    if vector_size == 1536:  # Размер вектора OpenAI модели
                        logger.info(f"[INFO] Найдена подходящая коллекция: {collection_name} (размер: {vector_size})")
                        return collection_name
            
            # Если не нашли подходящую коллекцию
            logger.info("[INFO] Подходящая коллекция не найдена")
            return "openai_test_vectors"
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка определения коллекции: {e}")
            return "openai_test_vectors"
    
    def generate_query_embedding(self, query: str) -> Optional[List[float]]:
        """Генерация эмбеддинга для запроса"""
        logger.info(f"[INFO] Генерируем эмбеддинг для запроса: '{query}'")
        
        start_time = time.time()
        embedding = self.embedding_service.generate_embedding(query)
        end_time = time.time()
        
        embedding_time = end_time - start_time
        self.stats["embedding_time"] += embedding_time
        
        if embedding:
            logger.info(f"[SUCCESS] Эмбеддинг сгенерирован (время: {embedding_time:.3f}s, размер: {len(embedding)})")
            return embedding
        else:
            logger.error(f"[ERROR] Ошибка генерации эмбеддинга")
            return None
    
    def search_in_qdrant(self, query_embedding: List[float], limit: int = 5, score_threshold: float = 0.0) -> List[Dict]:
        """Поиск в Qdrant"""
        logger.info(f"[INFO] Ищем в коллекции: {self.collection_name}")
        
        start_time = time.time()
        
        try:
            search_payload = {
                "vector": query_embedding,
                "limit": limit,
                "with_payload": True,
                "score_threshold": score_threshold
            }
            
            response = requests.post(
                f"{self.qdrant_url}/collections/{self.collection_name}/points/search",
                json=search_payload
            )
            
            end_time = time.time()
            qdrant_time = end_time - start_time
            self.stats["qdrant_time"] += qdrant_time
            
            if response.status_code == 200:
                results = response.json().get("result", [])
                logger.info(f"[SUCCESS] Найдено результатов: {len(results)} (время: {qdrant_time:.3f}s)")
                return results
            else:
                logger.error(f"[ERROR] Ошибка поиска в Qdrant: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к Qdrant: {e}")
            return []
    
    def search_similar_phrases(self, query: str, limit: int = 5, score_threshold: float = 0.0) -> Dict:
        """Поиск похожих фраз"""
        logger.info(f"[INFO] Поиск похожих фраз для: '{query}'")
        
        start_time = time.time()
        self.stats["total_queries"] += 1
        
        # Генерируем эмбеддинг запроса
        query_embedding = self.generate_query_embedding(query)
        if not query_embedding:
            self.stats["failed_searches"] += 1
            return {
                "query": query,
                "success": False,
                "error": "Ошибка генерации эмбеддинга",
                "results": []
            }
        
        # Ищем в Qdrant
        results = self.search_in_qdrant(query_embedding, limit, score_threshold)
        
        end_time = time.time()
        total_time = end_time - start_time
        self.stats["total_time"] += total_time
        
        if results:
            self.stats["successful_searches"] += 1
            logger.info(f"[SUCCESS] Поиск завершен (общее время: {total_time:.3f}s)")
        else:
            self.stats["failed_searches"] += 1
            logger.warning(f"[WARNING] Результаты не найдены")
        
        return {
            "query": query,
            "query_embedding": query_embedding,
            "success": len(results) > 0,
            "total_time": total_time,
            "embedding_time": self.stats["embedding_time"],
            "qdrant_time": self.stats["qdrant_time"],
            "results": results
        }
    
    def format_search_results(self, search_result: Dict) -> str:
        """Форматирование результатов поиска"""
        if not search_result["success"]:
            return f"❌ Поиск не удался: {search_result.get('error', 'Неизвестная ошибка')}"
        
        output = []
        output.append(f"🔍 Результаты поиска для: '{search_result['query']}'")
        output.append(f"⏱️ Время: {search_result['total_time']:.3f}s (эмбеддинг: {search_result['embedding_time']:.3f}s, Qdrant: {search_result['qdrant_time']:.3f}s)")
        output.append(f"📊 Найдено результатов: {len(search_result['results'])}")
        output.append("")
        
        for i, result in enumerate(search_result["results"], 1):
            score = result.get("score", 0)
            payload = result.get("payload", {})
            text = payload.get("text", "N/A")
            
            # Оценка качества сходства
            if score > 0.9:
                quality = "отличное"
            elif score > 0.7:
                quality = "хорошее"
            elif score > 0.5:
                quality = "среднее"
            else:
                quality = "низкое"
            
            output.append(f"{i}. {text}")
            output.append(f"   Сходство: {score:.4f} ({quality})")
            output.append("")
        
        return "\n".join(output)
    
    def save_results_to_file(self, search_result: Dict, filename: str = None) -> str:
        """Сохранение результатов в файл"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"openai_search_results_{timestamp}.json"
        
        # Подготавливаем данные для сохранения
        data = {
            "model_name": self.embedding_service.model_name,
            "collection_name": self.collection_name,
            "search_timestamp": datetime.now().isoformat(),
            "query": search_result["query"],
            "query_embedding": search_result.get("query_embedding", []),
            "success": search_result["success"],
            "total_time": search_result.get("total_time", 0),
            "embedding_time": search_result.get("embedding_time", 0),
            "qdrant_time": search_result.get("qdrant_time", 0),
            "results": search_result["results"]
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"[INFO] Результаты сохранены в файл: {filename}")
        return filename
    
    def print_stats(self):
        """Вывод статистики"""
        if self.stats["total_queries"] == 0:
            return
        
        print("\nСТАТИСТИКА ПОИСКА")
        print("=" * 40)
        print(f"Всего запросов: {self.stats['total_queries']}")
        print(f"Успешных: {self.stats['successful_searches']}")
        print(f"Ошибок: {self.stats['failed_searches']}")
        print(f"Общее время: {self.stats['total_time']:.3f}s")
        print(f"Время эмбеддингов: {self.stats['embedding_time']:.3f}s")
        print(f"Время Qdrant: {self.stats['qdrant_time']:.3f}s")
        
        if self.stats['total_queries'] > 0:
            avg_time = self.stats['total_time'] / self.stats['total_queries']
            print(f"Среднее время на запрос: {avg_time:.3f}s")

def main():
    """Основная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Поиск в тестовых векторах с OpenAI Embeddings")
    parser.add_argument("query", nargs="?", help="Запрос для поиска")
    parser.add_argument("--qdrant-url", default="http://localhost:6333", help="URL Qdrant сервера")
    parser.add_argument("--collection", help="Название коллекции")
    parser.add_argument("--limit", type=int, default=5, help="Количество результатов")
    parser.add_argument("--score-threshold", type=float, default=0.0, help="Минимальный порог сходства")
    parser.add_argument("--output-file", help="Файл для сохранения результатов")
    parser.add_argument("--save-results", action="store_true", help="Сохранить результаты в файл")
    
    args = parser.parse_args()
    
    print("ПОИСК В ТЕСТОВЫХ ВЕКТОРАХ С OPENAI EMBEDDINGS")
    print("=" * 60)
    print("text-embedding-ada-002")
    print("=" * 60)
    
    searcher = OpenAIVectorSearch(args.qdrant_url, args.collection)
    
    # Если запрос не указан, используем интерактивный режим
    if not args.query:
        print("\nИнтерактивный режим поиска:")
        print("Введите запросы для поиска (пустая строка для выхода)")
        
        while True:
            query = input("\nЗапрос: ").strip()
            if not query:
                break
            
            # Выполняем поиск
            search_result = searcher.search_similar_phrases(
                query, 
                limit=args.limit, 
                score_threshold=args.score_threshold
            )
            
            # Выводим результаты
            print(searcher.format_search_results(search_result))
            
            # Сохраняем результаты если нужно
            if args.save_results or args.output_file:
                filename = args.output_file or None
                searcher.save_results_to_file(search_result, filename)
    else:
        # Одиночный поиск
        search_result = searcher.search_similar_phrases(
            args.query, 
            limit=args.limit, 
            score_threshold=args.score_threshold
        )
        
        # Выводим результаты
        print(searcher.format_search_results(search_result))
        
        # Сохраняем результаты если нужно
        if args.save_results or args.output_file:
            filename = args.output_file or None
            searcher.save_results_to_file(search_result, filename)
    
    # Выводим статистику
    searcher.print_stats()
    
    print(f"\n[SUCCESS] Поиск завершен!")
    print(f"Модель: {searcher.embedding_service.model_name}")
    print(f"Коллекция: {searcher.collection_name}")

if __name__ == "__main__":
    main()
