#!/usr/bin/env python3
"""
Генератор тестовой векторной базы для русского языка
Использует Sentence Transformers для создания эмбеддингов русских фраз
"""

import os
import sys
import json
import logging
import requests
import time
from datetime import datetime
from typing import List, Dict, Any, Optional

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('test_vector_generation.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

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
    
    def get_vector_size(self) -> int:
        """Получить размер вектора модели"""
        if self.model:
            # Тестовый вектор для определения размера
            test_embedding = self.model.encode("тест", convert_to_tensor=False)
            return len(test_embedding)
        return 0

class QdrantTestClient:
    """Клиент для работы с Qdrant для тестирования"""
    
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
    
    def create_collection(self, vector_size: int) -> bool:
        """Создать коллекцию в Qdrant"""
        try:
            collection_config = {
                "vectors": {
                    "size": vector_size,
                    "distance": "Cosine"
                }
            }
            
            response = requests.put(
                f"{self.url}/collections/{self.collection_name}",
                json=collection_config,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"✅ Коллекция '{self.collection_name}' создана (размер вектора: {vector_size})")
                return True
            elif response.status_code == 409:
                logger.info(f"ℹ️ Коллекция '{self.collection_name}' уже существует")
                return True
            else:
                logger.error(f"❌ Ошибка создания коллекции: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Ошибка создания коллекции: {e}")
            return False
    
    def insert_vectors(self, vectors: List[Dict[str, Any]]) -> bool:
        """Вставить векторы в Qdrant"""
        try:
            points = []
            for vec in vectors:
                point = {
                    "id": vec['chunk_id'],
                    "vector": vec['embedding'],
                    "payload": {
                        "text": vec['text'],
                        "chunk_id": vec['chunk_id'],
                        "model_name": vec['model_name'],
                        "generated_at": vec['generated_at']
                    }
                }
                points.append(point)
            
            response = requests.put(
                f"{self.url}/collections/{self.collection_name}/points",
                json={"points": points},
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"✅ Вставлено {len(points)} векторов в Qdrant")
                return True
            else:
                logger.error(f"❌ Ошибка вставки в Qdrant: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Ошибка вставки в Qdrant: {e}")
            return False

class TestVectorGenerator:
    """Генератор тестовых векторов"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.transformer = RussianSentenceTransformer()
        self.qdrant = QdrantTestClient(qdrant_url)
        
        # Статистика
        self.stats = {
            'total_phrases': 0,
            'successful_embeddings': 0,
            'failed_embeddings': 0,
            'qdrant_inserted': 0,
            'start_time': None,
            'end_time': None
        }
    
    def load_test_phrases(self) -> List[str]:
        """Загрузить тестовые русские фразы"""
        test_phrases = [
            "Привет, как дела?",
            "Сегодня хорошая погода",
            "Я изучаю русский язык",
            "Машина едет по дороге",
            "Кот спит на диване",
            "Книга лежит на столе",
            "Вода течет из крана",
            "Солнце светит ярко",
            "Дети играют во дворе",
            "Мама готовит обед",
            "Папа читает газету",
            "Собака бегает в парке",
            "Птицы поют в саду",
            "Дождь идет на улице",
            "Снег падает с неба",
            "Цветы растут в саду",
            "Рыба плавает в реке",
            "Лошадь скачет по полю",
            "Поезд едет по рельсам",
            "Самолет летит в небе",
            "Корабль плывет по морю",
            "Велосипед едет по тропинке",
            "Мотоцикл мчится по дороге",
            "Автобус останавливается на остановке",
            "Такси везет пассажиров",
            "Трамвай едет по городу",
            "Метро под землей",
            "Электричка идет по расписанию",
            "Вертолет кружит над городом",
            "Ракета летит в космос"
        ]
        
        logger.info(f"📝 Загружено {len(test_phrases)} тестовых фраз")
        return test_phrases
    
    def generate_embeddings_for_phrases(self, phrases: List[str]) -> List[Dict[str, Any]]:
        """Генерировать эмбеддинги для фраз"""
        embeddings = []
        
        for i, phrase in enumerate(phrases, 1):
            logger.info(f"🔄 Обработка фразы {i}/{len(phrases)}: '{phrase}'")
            
            embedding_start = time.time()
            embedding_vector = self.transformer.generate_embedding(phrase)
            embedding_time = time.time() - embedding_start
            
            if embedding_vector:
                chunk_data = {
                    'chunk_id': i,
                    'text': phrase,
                    'embedding': embedding_vector,
                    'model_name': self.transformer.model_name,
                    'generated_at': datetime.now().isoformat(),
                    'embedding_time': embedding_time
                }
                embeddings.append(chunk_data)
                self.stats['successful_embeddings'] += 1
                logger.info(f"✅ Эмбеддинг создан (время: {embedding_time:.3f}s)")
            else:
                self.stats['failed_embeddings'] += 1
                logger.error(f"❌ Не удалось создать эмбеддинг для: '{phrase}'")
            
            self.stats['total_phrases'] += 1
        
        return embeddings
    
    def save_chunks_to_file(self, chunks: List[Dict[str, Any]], filename: str):
        """Сохранить чанки в файл"""
        try:
            stats_copy = self.stats.copy()
            if stats_copy.get('start_time'):
                stats_copy['start_time'] = stats_copy['start_time'].isoformat()
            if stats_copy.get('end_time'):
                stats_copy['end_time'] = stats_copy['end_time'].isoformat()
            
            data = {
                'metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'total_chunks': len(chunks),
                    'model_name': self.transformer.model_name,
                    'vector_size': self.transformer.get_vector_size(),
                    'stats': stats_copy
                },
                'chunks': chunks
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
            
            logger.info(f"💾 Чанки сохранены в файл: {filename}")
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения файла: {e}")
    
    def generate_test_vectors(self, use_qdrant: bool = True):
        """Генерировать тестовые векторы"""
        logger.info("🚀 Начинаем генерацию тестовых векторов для русского языка")
        
        # Проверяем модель
        if not self.transformer.model:
            logger.error("❌ Модель Sentence Transformers не загружена")
            return
        
        self.stats['start_time'] = datetime.now()
        
        # Загружаем тестовые фразы
        phrases = self.load_test_phrases()
        
        # Генерируем эмбеддинги
        chunks = self.generate_embeddings_for_phrases(phrases)
        
        if not chunks:
            logger.error("❌ Не удалось создать ни одного эмбеддинга")
            return
        
        # Подключаемся к Qdrant
        if use_qdrant:
            if not self.qdrant.test_connection():
                logger.error("❌ Не удалось подключиться к Qdrant")
                return
            
            vector_size = self.transformer.get_vector_size()
            if not self.qdrant.create_collection(vector_size):
                logger.error("❌ Не удалось создать коллекцию в Qdrant")
                return
            
            if self.qdrant.insert_vectors(chunks):
                self.stats['qdrant_inserted'] = len(chunks)
        
        self.stats['end_time'] = datetime.now()
        
        # Сохраняем результаты
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"test_chunks_{timestamp}.json"
        
        self.save_chunks_to_file(chunks, filename)
        
        # Выводим статистику
        self.print_final_stats()
    
    def print_final_stats(self):
        """Вывести финальную статистику"""
        print("\n" + "="*60)
        print("📊 ФИНАЛЬНАЯ СТАТИСТИКА ГЕНЕРАЦИИ ТЕСТОВЫХ ВЕКТОРОВ")
        print("="*60)
        print(f"📈 Общие показатели:")
        print(f"   Всего фраз: {self.stats['total_phrases']}")
        print(f"   Успешных эмбеддингов: {self.stats['successful_embeddings']}")
        print(f"   Неудачных эмбеддингов: {self.stats['failed_embeddings']}")
        print(f"   Вставлено в Qdrant: {self.stats['qdrant_inserted']}")
        
        print(f"\n🧠 Модель:")
        print(f"   Название: {self.transformer.model_name}")
        print(f"   Размер вектора: {self.transformer.get_vector_size()}")
        
        if self.stats['start_time'] and self.stats['end_time']:
            duration = self.stats['end_time'] - self.stats['start_time']
            print(f"\n⏱️  Время выполнения: {duration}")
        
        print(f"\n💡 Особенности:")
        print(f"   ✅ Тестирование Sentence Transformers для русского языка")
        print(f"   🧠 Использование специализированных русских моделей")
        print(f"   📝 Создание чанков из русских фраз")
        print("="*60)

def main():
    """Главная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Генератор тестовых векторов для русского языка')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--no-qdrant', action='store_true', help='Не сохранять в Qdrant')
    
    args = parser.parse_args()
    
    # Создаем генератор
    generator = TestVectorGenerator(args.qdrant_url)
    
    # Запускаем генерацию
    generator.generate_test_vectors(use_qdrant=not args.no_qdrant)

if __name__ == "__main__":
    main()
