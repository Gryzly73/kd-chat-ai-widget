#!/usr/bin/env python3
"""
Поиск по тестовой векторной базе для русского языка
Использует Sentence Transformers для векторизации запросов
"""

import os
import sys
import json
import logging
import requests
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('test_vector_search.log', encoding='utf-8'),
        logging.StreamHandler()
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

class RussianSentenceTransformer:
    """Сервис для работы с Sentence Transformers для русского языка"""
    
    def __init__(self):
        self.model = None
        self.model_name = None
        self._load_model()
    
    def _load_model(self):
        """Загрузить модель для русского языка"""
        try:
            from sentence_transformers import SentenceTransformer
            
            # Модели для русского языка (по убыванию качества):
            models_to_try = [
                'cointegrated/rubert-tiny2',  # Быстрая, хорошая для русского
                'DeepPavlov/rubert-base-cased',  # Качественная для русского
                'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',  # Многоязычная
                'sentence-transformers/all-MiniLM-L6-v2'  # Универсальная
            ]
            
            for model_name in models_to_try:
                try:
                    logger.info(f"🔄 Загружаем модель: {model_name}")
                    self.model = SentenceTransformer(model_name)
                    self.model_name = model_name
                    logger.info(f"✅ Модель загружена: {model_name}")
                    return
                except Exception as e:
                    logger.warning(f"⚠️ Не удалось загрузить {model_name}: {e}")
                    continue
            
            logger.error("❌ Не удалось загрузить ни одну модель Sentence Transformers")
            self.model = None
            
        except ImportError:
            logger.error("❌ Sentence Transformers не установлен. Установите: pip install sentence-transformers")
            self.model = None
    
    def generate_embedding(self, text: str) -> Optional[List[float]]:
        """Генерировать эмбеддинг для текста"""
        try:
            if self.model:
                embedding = self.model.encode(text, convert_to_tensor=False)
                logger.info(f"✅ Эмбеддинг сгенерирован (размер: {len(embedding)})")
                return embedding.tolist()
            else:
                logger.error("❌ Модель не загружена")
                return None
                
        except Exception as e:
            logger.error(f"❌ Ошибка генерации эмбеддинга: {e}")
            return None

class QdrantTestSearchClient:
    """Клиент для поиска в Qdrant"""
    
    def __init__(self, url: str = "http://localhost:6333"):
        self.url = url.rstrip('/')
        self.collection_name = "test_russian_vectors"
        
    def test_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        try:
            response = requests.get(f"{self.url}/collections", timeout=5)
            if response.status_code == 200:
                logger.info(f"✅ Подключение к Qdrant установлено: {self.url}")
                return True
            else:
                logger.error(f"❌ Qdrant недоступен: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к Qdrant: {e}")
            return False
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Получить информацию о коллекции"""
        try:
            response = requests.get(f"{self.url}/collections/{self.collection_name}", timeout=5)
            if response.status_code == 200:
                data = response.json()
                result = data.get('result', {})
                
                info = {
                    'name': self.collection_name,
                    'vector_size': result.get('config', {}).get('params', {}).get('vectors', {}).get('size', 'N/A'),
                    'distance': result.get('config', {}).get('params', {}).get('vectors', {}).get('distance', 'N/A'),
                    'points_count': result.get('points_count', 'N/A'),
                    'status': result.get('status', 'N/A')
                }
                
                logger.info(f"📊 Коллекция '{self.collection_name}': {info['points_count']} точек, размер вектора: {info['vector_size']}")
                return info
            else:
                logger.error(f"❌ Ошибка получения информации о коллекции: {response.status_code}")
                return {}
        except Exception as e:
            logger.error(f"❌ Ошибка получения информации о коллекции: {e}")
            return {}
    
    def search_vectors(self, query_vector: List[float], limit: int = 5, score_threshold: float = 0.0) -> List[SearchResult]:
        """Поиск векторов в Qdrant"""
        try:
            search_payload = {
                "vector": query_vector,
                "limit": limit,
                "with_payload": True,
                "score_threshold": score_threshold
            }
            
            search_start = time.time()
            response = requests.post(
                f"{self.url}/collections/{self.collection_name}/points/search",
                json=search_payload,
                timeout=10
            )
            search_time = time.time() - search_start
            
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
                        generated_at=payload.get('generated_at', '')
                    )
                    search_results.append(search_result)
                
                logger.info(f"✅ Найдено {len(search_results)} результатов (время: {search_time:.3f}s)")
                return search_results
            else:
                logger.error(f"❌ Ошибка поиска в Qdrant: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"❌ Ошибка поиска в Qdrant: {e}")
            return []

class TestVectorSearch:
    """Поиск по тестовой векторной базе"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.transformer = RussianSentenceTransformer()
        self.qdrant = QdrantTestSearchClient(qdrant_url)
        
        # Статистика
        self.stats = {
            'total_searches': 0,
            'successful_searches': 0,
            'failed_searches': 0,
            'total_time': 0,
            'embedding_time': 0,
            'search_time': 0
        }
    
    def test_qdrant_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        return self.qdrant.test_connection()
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Получить информацию о коллекции"""
        return self.qdrant.get_collection_info()
    
    def search_query(self, query_text: str, limit: int = 5, score_threshold: float = 0.0) -> List[SearchResult]:
        """Поиск по текстовому запросу"""
        start_time = time.time()
        self.stats['total_searches'] += 1
        
        logger.info(f"🔍 Поиск по запросу: '{query_text}'")
        
        # 1. Генерируем эмбеддинг запроса
        embedding_start = time.time()
        query_embedding = self.transformer.generate_embedding(query_text)
        embedding_time = time.time() - embedding_start
        
        self.stats['embedding_time'] += embedding_time
        
        if not query_embedding:
            logger.error("❌ Не удалось сгенерировать эмбеддинг запроса")
            self.stats['failed_searches'] += 1
            return []
        
        # 2. Ищем в Qdrant
        search_start = time.time()
        results = self.qdrant.search_vectors(query_embedding, limit, score_threshold)
        search_time = time.time() - search_start
        
        self.stats['search_time'] += search_time
        
        total_time = time.time() - start_time
        self.stats['total_time'] += total_time
        
        if results:
            self.stats['successful_searches'] += 1
            logger.info(f"✅ Поиск завершен успешно (время: {total_time:.3f}s)")
        else:
            self.stats['failed_searches'] += 1
            logger.warning(f"⚠️ Поиск не дал результатов (время: {total_time:.3f}s)")
        
        return results
    
    def save_search_results(self, results: List[SearchResult], query: str, query_vector: List[float], filename: str = None) -> Optional[str]:
        """Сохранить результаты поиска в файл"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Если filename не указан, создаем автоматический
            if not filename:
                filename = f"test_search_results_{timestamp}"
            elif filename.endswith('.json'):
                filename = filename.rsplit('.', 1)[0]
            
            filepath = f"{filename}_{timestamp}.json"
            
            # Подготавливаем данные для сохранения
            output_data = {
                'metadata': {
                    'query': query,
                    'query_vector': query_vector,
                    'vector_size': len(query_vector),
                    'model_name': self.transformer.model_name,
                    'search_timestamp': timestamp,
                    'total_results': len(results),
                    'collection_name': self.qdrant.collection_name,
                    'stats': self.stats.copy()
                },
                'results': [
                    {
                        'chunk_id': r.chunk_id,
                        'text': r.text,
                        'score': r.score,
                        'model_name': r.model_name,
                        'generated_at': r.generated_at
                    } for r in results
                ]
            }
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
            
            logger.info(f"💾 Результаты поиска сохранены в файл: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения результатов: {e}")
            return None
    
    def format_search_results(self, results: List[SearchResult], query: str) -> str:
        """Форматировать результаты поиска"""
        if not results:
            return f"❌ По запросу '{query}' ничего не найдено"
        
        output = []
        output.append(f"🔍 РЕЗУЛЬТАТЫ ПОИСКА ПО ЗАПРОСУ: '{query}'")
        output.append(f"📊 Найдено результатов: {len(results)}")
        output.append(f"🧠 Модель: {self.transformer.model_name}")
        output.append("=" * 80)
        
        for i, result in enumerate(results, 1):
            output.append(f"\n{i}. 📝 {result.text}")
            output.append(f"   🆔 ID чанка: {result.chunk_id}")
            output.append(f"   📊 Релевантность: {result.score:.4f}")
            output.append(f"   🧠 Модель чанка: {result.model_name}")
            output.append(f"   📅 Создан: {result.generated_at}")
            output.append("-" * 60)
        
        return "\n".join(output)
    
    def print_stats(self):
        """Вывести статистику"""
        print("\n" + "="*60)
        print("📊 СТАТИСТИКА ПОИСКА")
        print("="*60)
        print(f"🔍 Всего поисков: {self.stats['total_searches']}")
        print(f"✅ Успешных: {self.stats['successful_searches']}")
        print(f"❌ Неудачных: {self.stats['failed_searches']}")
        
        if self.stats['total_searches'] > 0:
            avg_time = self.stats['total_time'] / self.stats['total_searches']
            avg_embedding_time = self.stats['embedding_time'] / self.stats['total_searches']
            avg_search_time = self.stats['search_time'] / self.stats['total_searches']
            
            print(f"⏱️  Среднее время поиска: {avg_time:.3f}s")
            print(f"🧠 Среднее время эмбеддинга: {avg_embedding_time:.3f}s")
            print(f"🗄️  Среднее время поиска в Qdrant: {avg_search_time:.3f}s")
        
        print("="*60)

def main():
    """Главная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Поиск по тестовой векторной базе для русского языка')
    parser.add_argument('query', help='Поисковый запрос')
    parser.add_argument('--limit', type=int, default=5, help='Количество результатов')
    parser.add_argument('--score-threshold', type=float, default=0.0, help='Минимальный порог релевантности')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--output-file', help='Файл для сохранения результатов')
    parser.add_argument('--save-results', action='store_true', help='Автоматически сохранять результаты в файл')
    
    args = parser.parse_args()
    
    # Создаем поисковый сервис
    search_service = TestVectorSearch(args.qdrant_url)
    
    # Проверяем подключение к Qdrant
    if not search_service.test_qdrant_connection():
        logger.error("❌ Не удалось подключиться к Qdrant")
        return
    
    # Получаем информацию о коллекции
    collection_info = search_service.get_collection_info()
    if not collection_info:
        logger.error("❌ Не удалось получить информацию о коллекции")
        return
    
    # Выполняем поиск
    logger.info(f"🔍 Поиск по запросу: '{args.query}'")
    
    results = search_service.search_query(
        args.query,
        limit=args.limit,
        score_threshold=args.score_threshold
    )
    
    # Форматируем и выводим результаты
    formatted_results = search_service.format_search_results(results, args.query)
    print(formatted_results)
    
    # Сохраняем результаты если указан файл или включен флаг --save-results
    if args.output_file or args.save_results:
        # Получаем вектор запроса для сохранения
        query_vector = search_service.transformer.generate_embedding(args.query)
        if query_vector:
            saved_file = search_service.save_search_results(
                results, 
                args.query, 
                query_vector,
                filename=args.output_file
            )
            if saved_file:
                print(f"\n💾 Результаты сохранены в файл: {saved_file}")
    
    # Выводим статистику
    search_service.print_stats()

if __name__ == "__main__":
    main()
