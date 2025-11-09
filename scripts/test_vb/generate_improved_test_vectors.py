#!/usr/bin/env python3
"""
Улучшенный генератор тестовой векторной базы для русского языка
Использует более мощные модели Sentence Transformers и улучшенные методы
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
        logging.FileHandler('improved_vector_generation.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ImprovedRussianSentenceTransformer:
    """Улучшенный сервис для работы с Sentence Transformers для русского языка"""
    
    def __init__(self):
        self.model = None
        self.model_name = None
        self.vector_size = 0
        self._load_model()
    
    def _load_model(self):
        """Загрузить улучшенную модель для русского языка"""
        try:
            from sentence_transformers import SentenceTransformer
            
            # Улучшенные модели для русского языка (по убыванию качества):
            models_to_try = [
                # Новые мощные модели
                'intfloat/multilingual-e5-large',  # Очень мощная многоязычная модель
                'sentence-transformers/paraphrase-multilingual-mpnet-base-v2',  # Качественная многоязычная
                'DeepPavlov/rubert-base-cased-sentence',  # Специализированная для русского
                'cointegrated/rubert-tiny2',  # Быстрая, хорошая для русского
                'DeepPavlov/rubert-base-cased',  # Качественная для русского
                'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',  # Многоязычная
                'sentence-transformers/all-MiniLM-L6-v2'  # Универсальная
            ]
            
            for model_name in models_to_try:
                try:
                    logger.info(f"🔄 Загружаем улучшенную модель: {model_name}")
                    self.model = SentenceTransformer(model_name)
                    self.model_name = model_name
                    
                    # Определяем размер вектора
                    test_embedding = self.model.encode("тест", convert_to_tensor=False)
                    self.vector_size = len(test_embedding)
                    
                    logger.info(f"✅ Улучшенная модель загружена: {model_name} (размер вектора: {self.vector_size})")
                    return
                except Exception as e:
                    logger.warning(f"⚠️ Не удалось загрузить {model_name}: {e}")
                    continue
            
            logger.error("❌ Не удалось загрузить ни одну улучшенную модель Sentence Transformers")
            self.model = None
            
        except ImportError:
            logger.error("❌ Sentence Transformers не установлен. Установите: pip install sentence-transformers")
            self.model = None
    
    def generate_embedding(self, text: str, normalize: bool = True) -> Optional[List[float]]:
        """Генерировать улучшенный эмбеддинг для текста"""
        try:
            if self.model:
                # Улучшенная генерация с нормализацией
                embedding = self.model.encode(
                    text, 
                    convert_to_tensor=False,
                    normalize_embeddings=normalize,  # Нормализация для лучшего косинусного сходства
                    show_progress_bar=False
                )
                logger.info(f"✅ Улучшенный эмбеддинг сгенерирован (размер: {len(embedding)})")
                return embedding.tolist()
            else:
                logger.error("❌ Модель не загружена")
                return None
                
        except Exception as e:
            logger.error(f"❌ Ошибка генерации улучшенного эмбеддинга: {e}")
            return None
    
    def generate_embeddings_batch(self, texts: List[str], batch_size: int = 32) -> Optional[List[List[float]]]:
        """Генерировать эмбеддинги для батча текстов (более эффективно)"""
        try:
            if self.model:
                embeddings = self.model.encode(
                    texts,
                    convert_to_tensor=False,
                    normalize_embeddings=True,
                    batch_size=batch_size,
                    show_progress_bar=True
                )
                logger.info(f"✅ Батч эмбеддингов сгенерирован ({len(texts)} текстов)")
                return embeddings.tolist()
            else:
                logger.error("❌ Модель не загружена")
                return None
                
        except Exception as e:
            logger.error(f"❌ Ошибка генерации батч эмбеддингов: {e}")
            return None
    
    def get_vector_size(self) -> int:
        """Получить размер вектора модели"""
        return self.vector_size

class ImprovedQdrantTestClient:
    """Улучшенный клиент для работы с Qdrant"""
    
    def __init__(self, url: str = "http://localhost:6333"):
        self.url = url.rstrip('/')
        self.collection_name = "improved_test_russian_vectors"
        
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
    
    def create_collection(self, vector_size: int, distance: str = "Cosine") -> bool:
        """Создать улучшенную коллекцию в Qdrant"""
        try:
            collection_config = {
                "vectors": {
                    "size": vector_size,
                    "distance": distance
                },
                # Улучшенные настройки для лучшей производительности
                "optimizers_config": {
                    "default_segment_number": 2
                },
                "hnsw_config": {
                    "m": 16,
                    "ef_construct": 100,
                    "full_scan_threshold": 10000
                }
            }
            
            response = requests.put(
                f"{self.url}/collections/{self.collection_name}",
                json=collection_config,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"✅ Улучшенная коллекция '{self.collection_name}' создана (размер вектора: {vector_size}, расстояние: {distance})")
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
    
    def insert_vectors_batch(self, vectors: List[Dict[str, Any]], batch_size: int = 100) -> bool:
        """Вставить векторы в Qdrant батчами для лучшей производительности"""
        try:
            total_inserted = 0
            
            for i in range(0, len(vectors), batch_size):
                batch = vectors[i:i + batch_size]
                points = []
                
                for vec in batch:
                    point = {
                        "id": vec['chunk_id'],
                        "vector": vec['embedding'],
                        "payload": {
                            "text": vec['text'],
                            "chunk_id": vec['chunk_id'],
                            "model_name": vec['model_name'],
                            "generated_at": vec['generated_at'],
                            "vector_size": vec.get('vector_size', 0)
                        }
                    }
                    points.append(point)
                
                response = requests.put(
                    f"{self.url}/collections/{self.collection_name}/points",
                    json={"points": points},
                    timeout=30
                )
                
                if response.status_code == 200:
                    total_inserted += len(points)
                    logger.info(f"✅ Вставлено {len(points)} векторов (всего: {total_inserted})")
                else:
                    logger.error(f"❌ Ошибка вставки батча: {response.status_code} - {response.text}")
                    return False
            
            logger.info(f"✅ Всего вставлено {total_inserted} векторов в Qdrant")
            return True
                
        except Exception as e:
            logger.error(f"❌ Ошибка вставки векторов в Qdrant: {e}")
            return False

class ImprovedTestVectorGenerator:
    """Улучшенный генератор тестовых векторов"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.transformer = ImprovedRussianSentenceTransformer()
        self.qdrant = ImprovedQdrantTestClient(qdrant_url)
        
        # Статистика
        self.stats = {
            'total_phrases': 0,
            'successful_embeddings': 0,
            'failed_embeddings': 0,
            'qdrant_inserted': 0,
            'batch_processing': False,
            'start_time': None,
            'end_time': None
        }
    
    def load_improved_test_phrases(self) -> List[str]:
        """Загрузить улучшенные тестовые русские фразы"""
        test_phrases = [
            # Более разнообразные и контекстные фразы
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
            "Ракета летит в космос",
            # Дополнительные фразы для лучшего тестирования
            "Котенок играет с мячиком",
            "Большая собака лает громко",
            "Красная машина стоит у дома",
            "Высокое дерево растет в парке",
            "Теплый чай стоит на столе",
            "Старая книга лежит в шкафу",
            "Новая игрушка нравится ребенку",
            "Красивая картина висит на стене",
            "Вкусный торт стоит на тарелке",
            "Интересный фильм идет по телевизору"
        ]
        
        logger.info(f"📝 Загружено {len(test_phrases)} улучшенных тестовых фраз")
        return test_phrases
    
    def generate_embeddings_improved(self, phrases: List[str], use_batch: bool = True) -> List[Dict[str, Any]]:
        """Генерировать улучшенные эмбеддинги для фраз"""
        embeddings = []
        
        if use_batch and len(phrases) > 5:
            # Батчевая обработка для лучшей производительности
            logger.info(f"🔄 Батчевая обработка {len(phrases)} фраз")
            self.stats['batch_processing'] = True
            
            batch_start = time.time()
            batch_embeddings = self.transformer.generate_embeddings_batch(phrases)
            batch_time = time.time() - batch_start
            
            if batch_embeddings:
                for i, (phrase, embedding_vector) in enumerate(zip(phrases, batch_embeddings), 1):
                    chunk_data = {
                        'chunk_id': i,
                        'text': phrase,
                        'embedding': embedding_vector,
                        'model_name': self.transformer.model_name,
                        'vector_size': self.transformer.vector_size,
                        'generated_at': datetime.now().isoformat(),
                        'embedding_time': batch_time / len(phrases),
                        'batch_processed': True
                    }
                    embeddings.append(chunk_data)
                    self.stats['successful_embeddings'] += 1
                
                logger.info(f"✅ Батчевая обработка завершена (время: {batch_time:.3f}s)")
            else:
                logger.warning("⚠️ Батчевая обработка не удалась, переходим к индивидуальной")
                use_batch = False
        
        if not use_batch:
            # Индивидуальная обработка
            logger.info(f"🔄 Индивидуальная обработка {len(phrases)} фраз")
            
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
                        'vector_size': self.transformer.vector_size,
                        'generated_at': datetime.now().isoformat(),
                        'embedding_time': embedding_time,
                        'batch_processed': False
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
        """Сохранить улучшенные чанки в файл"""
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
                    'vector_size': self.transformer.vector_size,
                    'improved_version': True,
                    'batch_processing': self.stats['batch_processing'],
                    'stats': stats_copy
                },
                'chunks': chunks
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
            
            logger.info(f"💾 Улучшенные чанки сохранены в файл: {filename}")
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения файла: {e}")
    
    def generate_improved_test_vectors(self, use_qdrant: bool = True, use_batch: bool = True):
        """Генерировать улучшенные тестовые векторы"""
        logger.info("🚀 Начинаем генерацию улучшенных тестовых векторов для русского языка")
        
        # Проверяем модель
        if not self.transformer.model:
            logger.error("❌ Улучшенная модель Sentence Transformers не загружена")
            return
        
        self.stats['start_time'] = datetime.now()
        
        # Загружаем улучшенные тестовые фразы
        phrases = self.load_improved_test_phrases()
        
        # Генерируем улучшенные эмбеддинги
        chunks = self.generate_embeddings_improved(phrases, use_batch)
        
        if not chunks:
            logger.error("❌ Не удалось создать ни одного улучшенного эмбеддинга")
            return
        
        # Подключаемся к Qdrant
        if use_qdrant:
            if not self.qdrant.test_connection():
                logger.error("❌ Не удалось подключиться к Qdrant")
                return
            
            if not self.qdrant.create_collection(self.transformer.vector_size):
                logger.error("❌ Не удалось создать улучшенную коллекцию в Qdrant")
                return
            
            if self.qdrant.insert_vectors_batch(chunks):
                self.stats['qdrant_inserted'] = len(chunks)
        
        self.stats['end_time'] = datetime.now()
        
        # Сохраняем результаты
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"improved_test_chunks_{timestamp}.json"
        
        self.save_chunks_to_file(chunks, filename)
        
        # Выводим статистику
        self.print_final_stats()
    
    def print_final_stats(self):
        """Вывести финальную статистику"""
        print("\n" + "="*60)
        print("📊 ФИНАЛЬНАЯ СТАТИСТИКА ГЕНЕРАЦИИ УЛУЧШЕННЫХ ВЕКТОРОВ")
        print("="*60)
        print(f"📈 Общие показатели:")
        print(f"   Всего фраз: {self.stats['total_phrases']}")
        print(f"   Успешных эмбеддингов: {self.stats['successful_embeddings']}")
        print(f"   Неудачных эмбеддингов: {self.stats['failed_embeddings']}")
        print(f"   Вставлено в Qdrant: {self.stats['qdrant_inserted']}")
        
        print(f"\n🧠 Улучшенная модель:")
        print(f"   Название: {self.transformer.model_name}")
        print(f"   Размер вектора: {self.transformer.vector_size}")
        print(f"   Батчевая обработка: {'Да' if self.stats['batch_processing'] else 'Нет'}")
        
        if self.stats['start_time'] and self.stats['end_time']:
            duration = self.stats['end_time'] - self.stats['start_time']
            print(f"\n⏱️  Время выполнения: {duration}")
        
        print(f"\n💡 Улучшения:")
        print(f"   ✅ Более мощные модели Sentence Transformers")
        print(f"   🧠 Нормализация эмбеддингов для лучшего сходства")
        print(f"   📦 Батчевая обработка для производительности")
        print(f"   🎯 Улучшенные настройки Qdrant")
        print(f"   📝 Расширенный набор тестовых фраз")
        print("="*60)

def main():
    """Главная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Улучшенный генератор тестовых векторов для русского языка')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--no-qdrant', action='store_true', help='Не сохранять в Qdrant')
    parser.add_argument('--no-batch', action='store_true', help='Отключить батчевую обработку')
    
    args = parser.parse_args()
    
    # Создаем улучшенный генератор
    generator = ImprovedTestVectorGenerator(args.qdrant_url)
    
    # Запускаем улучшенную генерацию
    generator.generate_improved_test_vectors(
        use_qdrant=not args.no_qdrant,
        use_batch=not args.no_batch
    )

if __name__ == "__main__":
    main()
