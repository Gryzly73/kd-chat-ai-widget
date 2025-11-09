#!/usr/bin/env python3
"""
Поиск в векторной базе с использованием Google AI моделей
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
class SearchResult:
    """Результат поиска"""
    chunk_id: int
    text: str
    score: float
    model_name: str
    generated_at: str
    vector_size: int

class GoogleAISearchService:
    """Сервис для поиска с поддержкой выбора модели Google AI"""
    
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

class GoogleAISearchClient:
    """Клиент для поиска в Qdrant с Google AI эмбеддингами"""
    
    def __init__(self, url: str = "http://localhost:6333", vector_size: int = 768, collection_name: str = None):
        self.url = url.rstrip('/')
        self.vector_size = vector_size
        self.collection_name = collection_name or f"google_ai_vectors_{vector_size}"
        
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
    
    def search_similar_vectors(self, query_vector: List[float], limit: int = 5, score_threshold: float = 0.0) -> List[SearchResult]:
        """Поиск похожих векторов"""
        try:
            start_time = time.time()
            
            search_payload = {
                "vector": query_vector,
                "limit": limit,
                "score_threshold": score_threshold,
                "with_payload": True
            }
            
            response = requests.post(
                f"{self.url}/collections/{self.collection_name}/points/search",
                json=search_payload,
                timeout=10
            )
            
            search_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                results = data.get('result', [])
                
                search_results = []
                for item in results:
                    payload = item.get('payload', {})
                    search_result = SearchResult(
                        chunk_id=item.get('id', 0),
                        text=payload.get('text', ''),
                        score=item.get('score', 0.0),
                        model_name=payload.get('model_name', 'unknown'),
                        generated_at=payload.get('generated_at', ''),
                        vector_size=payload.get('vector_size', 0)
                    )
                    search_results.append(search_result)
                
                logger.info(f"[SUCCESS] Найдено {len(search_results)} результатов (время: {search_time:.3f}s)")
                return search_results
            else:
                logger.error(f"[ERROR] Ошибка поиска в Qdrant: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка поиска в Qdrant: {e}")
            return []

class GoogleAIVectorSearch:
    """Поиск по векторной базе с поддержкой выбора модели Google AI"""
    
    def __init__(self, model_name: str = "text-embedding-004", qdrant_url: str = "http://localhost:6333", collection_name: str = None):
        self.embedding_service = GoogleAISearchService(model_name)
        self.qdrant_client = GoogleAISearchClient(qdrant_url, self.embedding_service.vector_size, collection_name)
        
        # Статистика
        self.stats = {
            'total_searches': 0,
            'successful_searches': 0,
            'failed_searches': 0,
            'total_time': 0,
            'embedding_time': 0,
            'qdrant_time': 0
        }
    
    def search_similar_phrases(self, query: str, limit: int = 5, score_threshold: float = 0.0) -> List[SearchResult]:
        """Поиск похожих фраз"""
        self.stats['total_searches'] += 1
        
        try:
            # Генерируем эмбеддинг для запроса
            embedding_start = time.time()
            query_vector = self.embedding_service.generate_embedding(query)
            embedding_time = time.time() - embedding_start
            
            if not query_vector:
                self.stats['failed_searches'] += 1
                return []
            
            # Ищем похожие векторы в Qdrant
            qdrant_start = time.time()
            results = self.qdrant_client.search_similar_vectors(query_vector, limit, score_threshold)
            qdrant_time = time.time() - qdrant_start
            
            # Обновляем статистику
            self.stats['successful_searches'] += 1
            self.stats['total_time'] += embedding_time + qdrant_time
            self.stats['embedding_time'] += embedding_time
            self.stats['qdrant_time'] += qdrant_time
            
            return results
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка поиска: {e}")
            self.stats['failed_searches'] += 1
            return []
    
    def save_results_to_file(self, query: str, results: List[SearchResult], output_file: str = None):
        """Сохранить результаты поиска в файл"""
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"google_ai_search_results_{timestamp}.json"
        
        try:
            query_vector = self.embedding_service.generate_embedding(query)
            
            output_data = {
                'search_info': {
                    'query': query,
                    'model_name': self.embedding_service.model_name,
                    'vector_size': self.embedding_service.vector_size,
                    'collection_name': self.qdrant_client.collection_name,
                    'query_vector': query_vector,
                    'search_timestamp': datetime.now().isoformat(),
                    'total_results': len(results),
                    'stats': self.stats.copy()
                },
                'results': [
                    {
                        'chunk_id': r.chunk_id,
                        'text': r.text,
                        'score': r.score,
                        'model_name': r.model_name,
                        'generated_at': r.generated_at,
                        'vector_size': r.vector_size
                    } for r in results
                ]
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
            
            logger.info(f"[SUCCESS] Результаты сохранены в файл: {output_file}")
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка сохранения результатов: {e}")
    
    def format_search_results(self, query: str, results: List[SearchResult]) -> str:
        """Форматирование результатов поиска"""
        if not results:
            return f"❌ Результаты не найдены для запроса: '{query}'"
        
        output = []
        output.append(f"🔍 РЕЗУЛЬТАТЫ ПОИСКА ДЛЯ: '{query}'")
        output.append(f"🧠 Модель: {self.embedding_service.model_name}")
        output.append(f"📏 Размер вектора: {self.embedding_service.vector_size}")
        output.append(f"📊 Найдено результатов: {len(results)}")
        output.append("=" * 80)
        
        for i, result in enumerate(results, 1):
            # Определяем качество результата по score
            if result.score > 0.8:
                quality_emoji = "🟢"
                quality_text = "отличное"
            elif result.score > 0.5:
                quality_emoji = "🟡"
                quality_text = "хорошее"
            else:
                quality_emoji = "🔴"
                quality_text = "среднее"
            
            output.append(f"\n{i}. {quality_emoji} {result.text}")
            output.append(f"   🆔 ID чанка: {result.chunk_id}")
            output.append(f"   📊 Сходство: {result.score:.4f} ({quality_text})")
            output.append(f"   🧠 Модель чанка: {result.model_name}")
            output.append(f"   📏 Размер вектора: {result.vector_size}")
            output.append(f"   📅 Создан: {result.generated_at}")
            output.append("-" * 60)
        
        return "\n".join(output)
    
    def print_stats(self):
        """Вывести статистику"""
        print("\n" + "="*60)
        print("📊 СТАТИСТИКА ПОИСКА")
        print("="*60)
        print(f"🧠 Модель: {self.embedding_service.model_name}")
        print(f"📏 Размер вектора: {self.embedding_service.vector_size}")
        print(f"📊 Всего поисков: {self.stats['total_searches']}")
        print(f"✅ Успешных: {self.stats['successful_searches']}")
        print(f"❌ Неудачных: {self.stats['failed_searches']}")
        
        if self.stats['total_searches'] > 0:
            print(f"⏱️ Общее время: {self.stats['total_time']:.3f}s")
            print(f"🧠 Время эмбеддинга: {self.stats['embedding_time']:.3f}s")
            print(f"🔍 Время Qdrant: {self.stats['qdrant_time']:.3f}s")
            
            avg_time = self.stats['total_time'] / self.stats['total_searches']
            avg_embedding_time = self.stats['embedding_time'] / self.stats['total_searches']
            avg_qdrant_time = self.stats['qdrant_time'] / self.stats['total_searches']
            
            print(f"📈 Среднее время поиска: {avg_time:.3f}s")
            print(f"📈 Среднее время эмбеддинга: {avg_embedding_time:.3f}s")
            print(f"📈 Среднее время Qdrant: {avg_qdrant_time:.3f}s")

def main():
    """Основная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Поиск в векторной базе с поддержкой выбора модели Google AI")
    parser.add_argument("query", nargs="?", help="Запрос для поиска")
    parser.add_argument("--model", default="text-embedding-004", 
                       choices=["text-embedding-004", "text-multilingual-embedding-002"],
                       help="Модель Google AI для использования")
    parser.add_argument("--qdrant-url", default="http://localhost:6333", help="URL Qdrant сервера")
    parser.add_argument("--collection", help="Название коллекции")
    parser.add_argument("--limit", type=int, default=5, help="Количество результатов")
    parser.add_argument("--score-threshold", type=float, default=0.0, help="Минимальный порог сходства")
    parser.add_argument("--output-file", help="Файл для сохранения результатов")
    parser.add_argument("--save-results", action="store_true", help="Сохранить результаты в файл")
    
    args = parser.parse_args()
    
    print("ПОИСК В ВЕКТОРНОЙ БАЗЕ С GOOGLE AI EMBEDDINGS")
    print("=" * 60)
    print(f"Модель: {args.model}")
    print("=" * 60)
    
    searcher = GoogleAIVectorSearch(args.model, args.qdrant_url, args.collection)
    
    # Если запрос не указан, используем интерактивный режим
    if not args.query:
        print("\nИнтерактивный режим поиска:")
        print("Введите запросы для поиска (пустая строка для выхода)")
        
        while True:
            try:
                query = input("\nЗапрос: ").strip()
                if not query:
                    break
                
                results = searcher.search_similar_phrases(query, args.limit, args.score_threshold)
                formatted_results = searcher.format_search_results(query, results)
                print(f"\n{formatted_results}")
                
                if args.save_results:
                    searcher.save_results_to_file(query, results)
                
            except KeyboardInterrupt:
                print("\n\nПоиск прерван пользователем")
                break
            except Exception as e:
                print(f"\n❌ Ошибка: {e}")
    else:
        # Одиночный поиск
        results = searcher.search_similar_phrases(args.query, args.limit, args.score_threshold)
        formatted_results = searcher.format_search_results(args.query, results)
        print(f"\n{formatted_results}")
        
        if args.save_results or args.output_file:
            searcher.save_results_to_file(args.query, results, args.output_file)
    
    # Выводим статистику
    searcher.print_stats()

if __name__ == "__main__":
    main()
