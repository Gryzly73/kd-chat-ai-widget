#!/usr/bin/env python3
"""
Генерация векторов с использованием Google AI моделей
Поддерживает text-embedding-004, text-multilingual-embedding-002
"""

import os
import sys
import json
import time
import logging
import requests
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime

# Загружаем переменные окружения
from dotenv import load_dotenv
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class GoogleAIChunk:
    """Чанк с эмбеддингом от Google AI"""
    id: int
    text: str
    embedding: List[float]
    model_name: str
    vector_size: int
    generated_at: str

class GoogleAIEmbeddingService:
    """Сервис для генерации эмбеддингов через Google AI"""
    
    def __init__(self, model_name: str = "text-embedding-004"):
        self.api_key = os.getenv("GOOGLE_AI_API_KEY")
        self.model_name = model_name
        self.vector_size = self._get_vector_size(model_name)
        self.load_model()
    
    def _get_vector_size(self, model_name: str) -> int:
        """Получение размера вектора для модели"""
        vector_sizes = {
            "text-embedding-004": 768,
            "text-multilingual-embedding-002": 768,
            "text-embedding-002": 768
        }
        return vector_sizes.get(model_name, 768)
    
    def load_model(self):
        """Настройка Google AI API"""
        try:
            if not self.api_key:
                logger.error("[ERROR] GOOGLE_AI_API_KEY не найден в переменных окружения")
                self.api_key = None
                return
            
            # Проверяем доступность API
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            logger.info(f"[SUCCESS] Google AI API настроен: {self.model_name} (размер вектора: {self.vector_size})")
        except Exception as e:
            logger.error(f"[ERROR] Ошибка настройки Google AI API: {e}")
            self.api_key = None
    
    def generate_embedding(self, text: str) -> Optional[List[float]]:
        """Генерация эмбеддинга для текста"""
        if not self.api_key:
            logger.error("[ERROR] Google AI API не настроен")
            return None
        
        try:
            import google.generativeai as genai
            
            start_time = time.time()
            result = genai.embed_content(
                model=self.model_name,
                content=text
            )
            embedding_time = time.time() - start_time
            
            embedding = result['embedding']
            logger.info(f"[SUCCESS] Google AI эмбеддинг сгенерирован (время: {embedding_time:.3f}s, размер: {len(embedding)})")
            
            return embedding
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации эмбеддинга: {e}")
            return None

class GoogleAIQdrantClient:
    """Клиент для работы с Qdrant для Google AI эмбеддингов"""
    
    def __init__(self, url: str = "http://localhost:6333", vector_size: int = 768):
        self.url = url.rstrip('/')
        self.vector_size = vector_size
        self.collection_name = f"google_ai_vectors_{vector_size}"
        
    def test_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        try:
            response = requests.get(f"{self.url}/collections", timeout=5)
            if response.status_code == 200:
                logger.info(f"[SUCCESS] Подключение к Qdrant установлено: {self.url}")
                return True
            else:
                logger.error(f"[ERROR] Ошибка подключения к Qdrant: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к Qdrant: {e}")
            return False
    
    def create_collection(self) -> bool:
        """Создать коллекцию в Qdrant"""
        try:
            # Удаляем существующую коллекцию если есть
            try:
                requests.delete(f"{self.url}/collections/{self.collection_name}")
                logger.info(f"[INFO] Коллекция удалена: {self.collection_name}")
            except:
                pass
            
            # Создаем новую коллекцию
            collection_config = {
                "vectors": {
                    "size": self.vector_size,
                    "distance": "Cosine"
                }
            }
            
            response = requests.put(
                f"{self.url}/collections/{self.collection_name}",
                json=collection_config,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"[SUCCESS] Коллекция создана: {self.collection_name} (размер вектора: {self.vector_size})")
                return True
            else:
                logger.error(f"[ERROR] Ошибка создания коллекции: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка создания коллекции: {e}")
            return False
    
    def insert_points(self, chunks: List[GoogleAIChunk]) -> bool:
        """Вставить точки в Qdrant"""
        try:
            points = []
            for chunk in chunks:
                point = {
                    "id": chunk.id,
                    "vector": chunk.embedding,
                    "payload": {
                        "text": chunk.text,
                        "model_name": chunk.model_name,
                        "vector_size": chunk.vector_size,
                        "generated_at": chunk.generated_at
                    }
                }
                points.append(point)
            
            payload = {"points": points}
            
            response = requests.put(
                f"{self.url}/collections/{self.collection_name}/points",
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"[SUCCESS] Вставлено точек: {len(points)}")
                return True
            else:
                logger.error(f"[ERROR] Ошибка вставки точек: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка вставки точек: {e}")
            return False

class GoogleAIVectorGenerator:
    """Генератор векторов с использованием Google AI"""
    
    def __init__(self, model_name: str = "text-embedding-004", qdrant_url: str = "http://localhost:6333"):
        self.embedding_service = GoogleAIEmbeddingService(model_name)
        self.qdrant_client = GoogleAIQdrantClient(qdrant_url, self.embedding_service.vector_size)
        
        # Статистика
        self.stats = {
            "model_name": model_name,
            "vector_size": self.embedding_service.vector_size,
            "total_phrases": 0,
            "successful_embeddings": 0,
            "failed_embeddings": 0,
            "total_time": 0,
            "estimated_cost": 0.0
        }
    
    def load_test_phrases(self) -> List[str]:
        """Загрузить тестовые фразы"""
        try:
            with open("scripts/test_vb/test_phrases.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                phrases = data.get("phrases", [])
                logger.info(f"[INFO] Загружено фраз: {len(phrases)}")
                return phrases
        except Exception as e:
            logger.error(f"[ERROR] Ошибка загрузки фраз: {e}")
            return []
    
    def generate_embeddings_for_phrases(self, phrases: List[str]) -> List[GoogleAIChunk]:
        """Генерация эмбеддингов для фраз"""
        chunks = []
        self.stats["total_phrases"] = len(phrases)
        
        logger.info(f"[INFO] Генерируем эмбеддинги через Google AI ({self.embedding_service.model_name})...")
        logger.info(f"[INFO] Примерная стоимость: ${self.stats['estimated_cost']:.4f}")
        
        start_time = time.time()
        
        for i, phrase in enumerate(phrases, 1):
            logger.info(f"Обрабатываем фразу {i}/{len(phrases)}: '{phrase}'")
            
            embedding = self.embedding_service.generate_embedding(phrase)
            
            if embedding:
                chunk = GoogleAIChunk(
                    id=i,
                    text=phrase,
                    embedding=embedding,
                    model_name=self.embedding_service.model_name,
                    vector_size=self.embedding_service.vector_size,
                    generated_at=datetime.now().isoformat()
                )
                chunks.append(chunk)
                self.stats["successful_embeddings"] += 1
            else:
                self.stats["failed_embeddings"] += 1
        
        self.stats["total_time"] = time.time() - start_time
        
        logger.info(f"[INFO] Статистика генерации:")
        logger.info(f"   Всего фраз: {self.stats['total_phrases']}")
        logger.info(f"   Успешных: {self.stats['successful_embeddings']}")
        logger.info(f"   Ошибок: {self.stats['failed_embeddings']}")
        logger.info(f"   Время: {self.stats['total_time']:.2f}s")
        logger.info(f"   Стоимость: ${self.stats['estimated_cost']:.4f}")
        
        return chunks
    
    def save_chunks_to_file(self, chunks: List[GoogleAIChunk]):
        """Сохранить чанки в файл"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"google_ai_chunks_{self.embedding_service.model_name.replace('-', '_')}_{timestamp}.json"
            
            output_data = {
                "model_name": self.embedding_service.model_name,
                "vector_size": self.embedding_service.vector_size,
                "collection_name": self.qdrant_client.collection_name,
                "total_chunks": len(chunks),
                "estimated_cost": self.stats["estimated_cost"],
                "generated_at": datetime.now().isoformat(),
                "chunks": [
                    {
                        "id": chunk.id,
                        "text": chunk.text,
                        "embedding": chunk.embedding,
                        "model_name": chunk.model_name,
                        "vector_size": chunk.vector_size,
                        "generated_at": chunk.generated_at
                    } for chunk in chunks
                ]
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
            
            logger.info(f"[INFO] Чанки сохранены в файл: {filename}")
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка сохранения чанков: {e}")
    
    def print_final_stats(self):
        """Вывести финальную статистику"""
        print("\n" + "="*60)
        print("ФИНАЛЬНАЯ СТАТИСТИКА")
        print("="*60)
        print(f"Модель: {self.stats['model_name']}")
        print(f"Размер вектора: {self.stats['vector_size']}")
        print(f"Коллекция: {self.qdrant_client.collection_name}")
        print(f"Всего фраз: {self.stats['total_phrases']}")
        print(f"Успешных эмбеддингов: {self.stats['successful_embeddings']}")
        print(f"Ошибок: {self.stats['failed_embeddings']}")
        print(f"Время генерации: {self.stats['total_time']:.2f}s")
        print(f"Скорость: {self.stats['total_phrases'] / self.stats['total_time']:.1f} фраз/сек")
        print(f"Примерная стоимость: ${self.stats['estimated_cost']:.4f}")

def main():
    """Основная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Генерация векторов с Google AI Embeddings")
    parser.add_argument("--model", default="text-embedding-004", 
                       choices=["text-embedding-004", "text-multilingual-embedding-002"],
                       help="Модель Google AI для использования")
    parser.add_argument("--qdrant-url", default="http://localhost:6333", help="URL Qdrant сервера")
    parser.add_argument("--no-qdrant", action="store_true", help="Не загружать в Qdrant, только файл")
    
    args = parser.parse_args()
    
    print("ГЕНЕРАЦИЯ ВЕКТОРОВ С GOOGLE AI EMBEDDINGS")
    print("=" * 60)
    print(f"Модель: {args.model}")
    print("=" * 60)
    
    generator = GoogleAIVectorGenerator(args.model, args.qdrant_url)
    
    # Загружаем тестовые фразы
    phrases = generator.load_test_phrases()
    
    # Генерируем эмбеддинги
    chunks = generator.generate_embeddings_for_phrases(phrases)
    
    if not chunks:
        print("[ERROR] Не удалось сгенерировать эмбеддинги")
        return
    
    # Сохраняем в файл
    generator.save_chunks_to_file(chunks)
    
    # Загружаем в Qdrant если нужно
    if not args.no_qdrant:
        if generator.qdrant_client.test_connection():
            if generator.qdrant_client.create_collection():
                generator.qdrant_client.insert_points(chunks)
                print(f"[SUCCESS] Загружено в Qdrant: {len(chunks)} точек")
            else:
                print("[ERROR] Не удалось создать коллекцию в Qdrant")
        else:
            print("[ERROR] Не удалось подключиться к Qdrant")
    else:
        print("[INFO] Пропущена загрузка в Qdrant (--no-qdrant)")
    
    # Выводим статистику
    generator.print_final_stats()
    
    print(f"\n[SUCCESS] Генерация завершена!")
    print(f"Файл с чанками: google_ai_chunks_{args.model.replace('-', '_')}_*.json")
    if not args.no_qdrant:
        print(f"Коллекция в Qdrant: {generator.qdrant_client.collection_name}")

if __name__ == "__main__":
    main()
