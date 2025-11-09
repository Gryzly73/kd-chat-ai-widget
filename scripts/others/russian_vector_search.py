#!/usr/bin/env python3
"""
Поиск по векторной базе, созданной generate_russian_embeddings.py
Использует тот же метод векторизации (rubert-tiny2) + YandexGPT обработка запросов
"""

import os
import sys
import asyncio
import argparse
import json
import logging
import requests
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

# Добавить путь к scripts для импорта YandexGPT трансформера
scripts_path = os.path.dirname(__file__)
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

# Импорты
from dotenv import load_dotenv
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('russian_vector_search.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    """Результат поиска"""
    product_id: int
    title: str
    description: str
    score: float
    chunk_id: int
    embedding_type: str

class RussianEmbeddingService:
    """Сервис для генерации эмбеддингов на русском языке (тот же что в generate_russian_embeddings.py)"""
    
    def __init__(self):
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Загрузить модель для русского языка"""
        try:
            from sentence_transformers import SentenceTransformer
            
            # Используем ту же модель что и в generate_russian_embeddings.py
            models_to_try = [
                'cointegrated/rubert-tiny2',  # Основная модель
                'DeepPavlov/rubert-base-cased',  # Резервная
                'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',
                'sentence-transformers/all-MiniLM-L6-v2'
            ]
            
            for model_name in models_to_try:
                try:
                    logger.info(f"🔄 Загружаем модель: {model_name}")
                    self.model = SentenceTransformer(model_name)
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
    
    def generate_embedding(self, text: str) -> List[float]:
        """Генерировать эмбеддинг для текста (тот же метод что в generate_russian_embeddings.py)"""
        try:
            if self.model:
                embedding = self.model.encode(text, convert_to_tensor=False)
                logger.info(f"✅ Sentence Transformers эмбеддинг сгенерирован (размер: {len(embedding)})")
                return embedding.tolist()
            else:
                logger.warning("⚠️ Используем хеш-метод как fallback")
                return self._generate_hash_embedding(text)
                
        except Exception as e:
            logger.error(f"❌ Ошибка генерации эмбеддинга: {e}")
            return self._generate_hash_embedding(text)
    
    def get_embedding_type(self, embedding_vector: List[float]) -> str:
        """Определить тип эмбеддинга по размеру вектора и состоянию модели"""
        if self.model and len(embedding_vector) == 312:  # rubert-tiny2
            return 'sentence_transformer'
        elif len(embedding_vector) == 1536:  # Hash fallback
            return 'hash_fallback'
        else:
            return 'unknown'
    
    def _generate_hash_embedding(self, text: str) -> List[float]:
        """Хеш-основанный эмбеддинг (fallback)"""
        import hashlib
        import struct
        
        text_hash = hashlib.sha256(text.encode('utf-8')).digest()
        embedding = []
        
        for i in range(1536):
            byte_index = i % len(text_hash)
            hash_bytes = text_hash[byte_index:byte_index + 4]
            if len(hash_bytes) < 4:
                hash_bytes = hash_bytes + text_hash[:4-len(hash_bytes)]
            
            hash_int = struct.unpack('>I', hash_bytes)[0]
            normalized = (hash_int / 0xFFFFFFFF) * 2 - 1
            embedding.append(normalized)
        
        return embedding

class YandexGPTQueryTransformer:
    """Трансформер запросов через YandexGPT (из yandex_gpt_integrated_search.py)"""
    
    def __init__(self):
        self.yandex_api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.yandex_folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.yandex_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        # Шаблон для структурированного запроса (тот же что в generate_russian_embeddings.py)
        # self.template = "Наименование товара - {name}, описание товара - {description}"
        self.template = "{name}"
        
        # Промт для YandexGPT
        self.yandex_prompt_template = """
На основе запроса пользователя определи товар который он хочет приобрести и описание товара.

Запрос пользователя: "{user_query}"

Ответ должен быть в формате JSON:
{{
    "product_name": "название товара",
    "description": "подробное описание товара с характеристиками"
}}

Примеры:
- Запрос: "носок"
- Ответ: {{"product_name": "носки домашние", "description": "Мягкие и уютные домашние носки, идеально подходящие для отдыха и создания комфортной атмосферы дома"}}

- Запрос: "тарелка для супа"
- Ответ: {{"product_name": "тарелка для супа", "description": "Глубокая тарелка для подачи супов и первых блюд, выполненная из качественного фарфора"}}

Важно: описание должно быть в стиле каталога товаров, подчеркивать качество и функциональность.
"""
    
    def check_yandex_availability(self) -> bool:
        """Проверить доступность YandexGPT"""
        return bool(self.yandex_api_key and self.yandex_folder_id)
    
    async def transform_with_yandex(self, user_query: str) -> Optional[Dict[str, str]]:
        """Преобразовать запрос через YandexGPT"""
        if not self.check_yandex_availability():
            logger.warning("⚠️ YandexGPT недоступен (нет API ключей)")
            return None
        
        try:
            prompt = self.yandex_prompt_template.format(user_query=user_query)
            
            payload = {
                "modelUri": f"gpt://{self.yandex_folder_id}/yandexgpt",
                "completionOptions": {
                    "stream": False,
                    "temperature": 0.3,
                    "maxTokens": 500
                },
                "messages": [
                    {
                        "role": "user",
                        "text": prompt
                    }
                ]
            }
            
            headers = {
                "Authorization": f"Api-Key {self.yandex_api_key}",
                "Content-Type": "application/json"
            }
            
            logger.info(f"🔄 Отправляем запрос в YandexGPT: '{user_query[:50]}...'")
            
            response = requests.post(
                self.yandex_url,
                json=payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result['result']['alternatives'][0]['message']['text']
                
                # Парсим JSON ответ
                try:
                    import re
                    json_match = re.search(r'\{.*\}', content, re.DOTALL)
                    if json_match:
                        json_str = json_match.group()
                        parsed_result = json.loads(json_str)
                        
                        logger.info(f"✅ YandexGPT обработал запрос: {parsed_result['product_name']}")
                        return parsed_result
                    else:
                        logger.warning("⚠️ Не удалось найти JSON в ответе YandexGPT")
                        return None
                        
                except json.JSONDecodeError as e:
                    logger.error(f"❌ Ошибка парсинга JSON от YandexGPT: {e}")
                    return None
            else:
                logger.error(f"❌ Ошибка YandexGPT API: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"❌ Ошибка запроса к YandexGPT: {e}")
            return None

class RussianVectorSearch:
    """Поиск по векторной базе с русскими эмбеддингами"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings"  # Та же коллекция что в generate_russian_embeddings.py
        
        # Инициализируем сервисы
        self.embedding_service = RussianEmbeddingService()
        self.yandex_transformer = YandexGPTQueryTransformer()
        
        # Статистика
        self.stats = {
            'total_searches': 0,
            'yandex_transformations': 0,
            'fallback_transformations': 0,
            'successful_searches': 0,
            'failed_searches': 0,
            'total_time': 0,
            'yandex_time': 0,
            'embedding_time': 0,
            'qdrant_time': 0
        }
    
    def test_qdrant_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        try:
            response = requests.get(f"{self.qdrant_url}/collections", timeout=5)
            if response.status_code == 200:
                logger.info(f"✅ Подключение к Qdrant установлено: {self.qdrant_url}")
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
            response = requests.get(f"{self.qdrant_url}/collections/{self.collection_name}", timeout=5)
            if response.status_code == 200:
                data = response.json()
                result = data.get('result', {})
                
                info = {
                    'name': result.get('config', {}).get('params', {}).get('vectors', {}).get('size', 'N/A'),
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
    
    async def transform_query(self, user_query: str, use_yandex: bool = True) -> str:
        """Преобразовать запрос пользователя в структурированный формат"""
        logger.info(f"🔄 Преобразование запроса: '{user_query}'")
        
        if use_yandex and self.yandex_transformer.check_yandex_availability():
            # Используем YandexGPT
            yandex_start = time.time()
            yandex_result = await self.yandex_transformer.transform_with_yandex(user_query)
            yandex_time = time.time() - yandex_start
            
            self.stats['yandex_time'] += yandex_time
            
            if yandex_result:
                # Создаем структурированный запрос
                structured_query = self.yandex_transformer.template.format(
                    name=yandex_result["product_name"],
                    description=yandex_result["description"]
                )
                
                logger.info(f"✅ YandexGPT преобразование: '{structured_query[:100]}...'")
                self.stats['yandex_transformations'] += 1
                return structured_query
        
        # Fallback к простому запросу
        logger.info(f"⚠️ Используем fallback преобразование")
        structured_query = self.yandex_transformer.template.format(
            name=user_query,
            description=f"Товар по запросу: {user_query}"
        )
        
        self.stats['fallback_transformations'] += 1
        return structured_query
    
    async def generate_query_embedding(self, query_text: str) -> Optional[List[float]]:
        """Генерировать эмбеддинг для запроса (тот же метод что в generate_russian_embeddings.py)"""
        try:
            embedding_start = time.time()
            embedding_vector = self.embedding_service.generate_embedding(query_text)
            embedding_time = time.time() - embedding_start
            
            self.stats['embedding_time'] += embedding_time
            
            # Определяем тип эмбеддинга
            embedding_type = self.embedding_service.get_embedding_type(embedding_vector)
            
            logger.info(f"✅ Эмбеддинг запроса сгенерирован (тип: {embedding_type}, время: {embedding_time:.3f}s)")
            return embedding_vector
            
        except Exception as e:
            logger.error(f"❌ Ошибка генерации эмбеддинга запроса: {e}")
            return None
    
    async def search_in_qdrant(self, query_embedding: List[float], limit: int = 5, score_threshold: float = 0.0) -> List[SearchResult]:
        """Поиск в Qdrant"""
        try:
            search_payload = {
                "vector": query_embedding,
                "limit": limit,
                "with_payload": True,
                "score_threshold": score_threshold
            }
            
            qdrant_start = time.time()
            response = requests.post(
                f"{self.qdrant_url}/collections/{self.collection_name}/points/search",
                json=search_payload,
                timeout=10
            )
            qdrant_time = time.time() - qdrant_start
            
            self.stats['qdrant_time'] += qdrant_time
            
            if response.status_code == 200:
                data = response.json()
                results = data.get('result', [])
                
                search_results = []
                for item in results:
                    payload = item.get('payload', {})
                    
                    # Извлекаем данные товара, проверяя разные возможные поля
                    product_id = payload.get('product_id', 0)
                    
                    # Проверяем chunk_text для извлечения названия и описания
                    chunk_text = payload.get('chunk_text', '')
                    if chunk_text:
                        # Парсим chunk_text в формате "Наименование товара - {name}, описание товара - {description}"
                        import re
                        name_match = re.search(r'Наименование товара - ([^,]+)', chunk_text)
                        desc_match = re.search(r'описание товара - (.+)', chunk_text)
                        
                        title = name_match.group(1).strip() if name_match else f"Товар ID {product_id}"
                        description = desc_match.group(1).strip() if desc_match else f"Описание товара ID {product_id}"
                    else:
                        # Fallback на старые поля
                        title = payload.get('title', '') or payload.get('name', '') or f"Товар ID {product_id}"
                        description = payload.get('description', '') or payload.get('short', '') or f"Описание товара ID {product_id}"
                    
                    search_result = SearchResult(
                        product_id=product_id,
                        title=title,
                        description=description,
                        score=item.get('score', 0.0),
                        chunk_id=item.get('id', 0),
                        embedding_type=payload.get('embedding_type', 'unknown')
                    )
                    search_results.append(search_result)
                
                logger.info(f"✅ Найдено {len(search_results)} результатов в Qdrant (время: {qdrant_time:.3f}s)")
                return search_results
            else:
                logger.error(f"❌ Ошибка поиска в Qdrant: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"❌ Ошибка поиска в Qdrant: {e}")
            return []
    
    def format_search_results(self, results: List[SearchResult], original_query: str, transformation_method: str) -> str:
        """Форматировать результаты поиска"""
        if not results:
            return f"❌ По запросу '{original_query}' ничего не найдено"
        
        output = []
        output.append(f"🔍 РЕЗУЛЬТАТЫ ПОИСКА ПО ЗАПРОСУ: '{original_query}'")
        output.append(f"📝 Метод преобразования: {transformation_method}")
        output.append(f"📊 Найдено результатов: {len(results)}")
        output.append("=" * 80)
        
        for i, result in enumerate(results, 1):
            output.append(f"\n{i}. 🏷️  {result.title}")
            output.append(f"   📝 Описание: {result.description[:200]}...")
            output.append(f"   🆔 ID товара: {result.product_id}")
            output.append(f"   📊 Релевантность: {result.score:.4f}")
            output.append(f"   🧠 Тип эмбеддинга: {result.embedding_type}")
            output.append("-" * 60)
        
        return "\n".join(output)
    
    async def search_products(self, user_query: str, limit: int = 5, score_threshold: float = 0.0, use_yandex: bool = True) -> List[SearchResult]:
        """Основной метод поиска"""
        start_time = time.time()
        self.stats['total_searches'] += 1
        
        logger.info(f"🚀 Начинаем поиск по запросу: '{user_query}'")
        
        # 1. Преобразуем запрос через YandexGPT
        structured_query = await self.transform_query(user_query, use_yandex)
        
        # 2. Генерируем эмбеддинг (тот же метод что в generate_russian_embeddings.py)
        query_embedding = await self.generate_query_embedding(structured_query)
        if not query_embedding:
            logger.error("❌ Не удалось сгенерировать эмбеддинг запроса")
            self.stats['failed_searches'] += 1
            return []
        
        # 3. Ищем в Qdrant
        results = await self.search_in_qdrant(query_embedding, limit, score_threshold)
        
        total_time = time.time() - start_time
        self.stats['total_time'] += total_time
        
        if results:
            self.stats['successful_searches'] += 1
            logger.info(f"✅ Поиск завершен успешно (время: {total_time:.3f}s)")
        else:
            self.stats['failed_searches'] += 1
            logger.warning(f"⚠️ Поиск не дал результатов (время: {total_time:.3f}s)")
        
        return results
    
    def save_results_to_file(self, results: List[SearchResult], query: str, filename: str = None, format: str = 'json') -> Optional[str]:
        """Сохранить результаты поиска в файл"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Создаем директорию scripts/results если её нет
            script_dir = os.path.dirname(__file__)
            results_dir = os.path.join(script_dir, "results")
            os.makedirs(results_dir, exist_ok=True)
            
            # Если filename не указан, создаем автоматический
            if not filename:
                filename = f"russian_vector_search_{timestamp}"
            elif filename.endswith(('.json', '.csv', '.txt')):
                filename = filename.rsplit('.', 1)[0]  # Убираем расширение
            
            # Добавляем расширение в зависимости от формата
            if format == 'json':
                filepath = os.path.join(results_dir, f"{filename}_{timestamp}.json")
            elif format == 'csv':
                filepath = os.path.join(results_dir, f"{filename}_{timestamp}.csv")
            elif format == 'txt':
                filepath = os.path.join(results_dir, f"{filename}_{timestamp}.txt")
            else:
                filepath = os.path.join(results_dir, f"{filename}_{timestamp}.json")
            
            # Подготавливаем данные для сохранения
            output_data = {
                'metadata': {
                    'query': query,
                    'search_timestamp': timestamp,
                    'total_results': len(results),
                    'search_method': 'russian_vector_search_with_yandex',
                    'collection_name': self.collection_name,
                    'qdrant_url': self.qdrant_url,
                    'stats': self.stats.copy()
                },
                'results': [
                    {
                        'product_id': r.product_id,
                        'title': r.title,
                        'description': r.description,
                        'score': r.score,
                        'chunk_id': r.chunk_id,
                        'embedding_type': r.embedding_type
                    } for r in results
                ]
            }
            
            if format == 'json':
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
            
            elif format == 'csv':
                import csv
                with open(filepath, 'w', encoding='utf-8', newline='') as f:
                    writer = csv.writer(f)
                    # Заголовки
                    writer.writerow(['product_id', 'title', 'description', 'score', 'chunk_id', 'embedding_type'])
                    # Данные
                    for r in results:
                        writer.writerow([
                            r.product_id,
                            r.title,
                            r.description,
                            r.score,
                            r.chunk_id,
                            r.embedding_type
                        ])
            
            elif format == 'txt':
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(f"РЕЗУЛЬТАТЫ ПОИСКА ПО ЗАПРОСУ: '{query}'\n")
                    f.write(f"Время поиска: {timestamp}\n")
                    f.write(f"Найдено результатов: {len(results)}\n")
                    f.write(f"Метод поиска: russian_vector_search_with_yandex\n")
                    f.write(f"Коллекция: {self.collection_name}\n")
                    f.write("=" * 80 + "\n\n")
                    
                    for i, r in enumerate(results, 1):
                        f.write(f"{i}. {r.title}\n")
                        f.write(f"   Описание: {r.description}\n")
                        f.write(f"   ID товара: {r.product_id}\n")
                        f.write(f"   Релевантность: {r.score:.4f}\n")
                        f.write(f"   Тип эмбеддинга: {r.embedding_type}\n")
                        f.write("-" * 60 + "\n")
            
            logger.info(f"💾 Результаты поиска сохранены в файл: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"❌ Ошибка сохранения результатов: {e}")
            return None

    def print_stats(self):
        """Вывести статистику"""
        print("\n" + "="*60)
        print("📊 СТАТИСТИКА ПОИСКА")
        print("="*60)
        print(f"🔍 Всего поисков: {self.stats['total_searches']}")
        print(f"✅ Успешных: {self.stats['successful_searches']}")
        print(f"❌ Неудачных: {self.stats['failed_searches']}")
        print(f"🤖 YandexGPT преобразований: {self.stats['yandex_transformations']}")
        print(f"🔄 Fallback преобразований: {self.stats['fallback_transformations']}")
        
        if self.stats['total_searches'] > 0:
            avg_time = self.stats['total_time'] / self.stats['total_searches']
            print(f"⏱️  Среднее время поиска: {avg_time:.3f}s")
            print(f"🤖 Среднее время YandexGPT: {self.stats['yandex_time'] / self.stats['total_searches']:.3f}s")
            print(f"🧠 Среднее время эмбеддинга: {self.stats['embedding_time'] / self.stats['total_searches']:.3f}s")
            print(f"🗄️  Среднее время Qdrant: {self.stats['qdrant_time'] / self.stats['total_searches']:.3f}s")
        
        print("="*60)

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Поиск по русской векторной базе с YandexGPT обработкой')
    parser.add_argument('query', nargs='?', help='Поисковый запрос')
    parser.add_argument('--limit', type=int, default=5, help='Количество результатов')
    parser.add_argument('--score-threshold', type=float, default=0.0, help='Минимальный порог релевантности')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--no-yandex', action='store_true', help='Отключить YandexGPT обработку')
    parser.add_argument('--batch', action='store_true', help='Пакетный режим')
    parser.add_argument('--queries-file', default='sample_queries.json', help='Файл с запросами для пакетного режима')
    parser.add_argument('--output-file', help='Файл для сохранения результатов')
    parser.add_argument('--output-format', choices=['json', 'csv', 'txt'], default='json', help='Формат выгрузки результатов')
    parser.add_argument('--save-results', action='store_true', help='Автоматически сохранять результаты в файл')
    
    args = parser.parse_args()
    
    # Создаем поисковый сервис
    search_service = RussianVectorSearch(args.qdrant_url)
    
    # Проверяем подключение к Qdrant
    if not search_service.test_qdrant_connection():
        logger.error("❌ Не удалось подключиться к Qdrant")
        return
    
    # Получаем информацию о коллекции
    collection_info = search_service.get_collection_info()
    if not collection_info:
        logger.error("❌ Не удалось получить информацию о коллекции")
        return
    
    if args.batch:
        # Пакетный режим
        logger.info("🔄 Запуск пакетного режима")
        
        try:
            with open(args.queries_file, 'r', encoding='utf-8') as f:
                queries_data = json.load(f)
            
            if isinstance(queries_data, list):
                queries = queries_data
            elif isinstance(queries_data, dict) and 'queries' in queries_data:
                queries = queries_data['queries']
            else:
                logger.error(f"❌ Неверный формат файла {args.queries_file}")
                return
            
            logger.info(f"📝 Загружено {len(queries)} запросов из {args.queries_file}")
            
            all_results = []
            
            for i, query in enumerate(queries, 1):
                logger.info(f"🔄 Обработка запроса {i}/{len(queries)}: '{query}'")
                
                results = await search_service.search_products(
                    query, 
                    limit=args.limit, 
                    score_threshold=args.score_threshold,
                    use_yandex=not args.no_yandex
                )
                
                # Форматируем результаты
                transformation_method = "YandexGPT" if not args.no_yandex else "Fallback"
                formatted_results = search_service.format_search_results(results, query, transformation_method)
                
                all_results.append({
                    'query': query,
                    'results_count': len(results),
                    'results': [
                        {
                            'product_id': r.product_id,
                            'title': r.title,
                            'description': r.description,
                            'score': r.score,
                            'chunk_id': r.chunk_id,
                            'embedding_type': r.embedding_type
                        } for r in results
                    ],
                    'formatted_output': formatted_results
                })
                
                print(formatted_results)
                print("\n" + "="*80 + "\n")
            
            # Сохраняем результаты
            if args.output_file or args.save_results:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                
                # Создаем директорию scripts/results если её нет
                script_dir = os.path.dirname(__file__)
                results_dir = os.path.join(script_dir, "results")
                os.makedirs(results_dir, exist_ok=True)
                
                # Определяем имя файла
                if args.output_file:
                    filename = args.output_file
                    if filename.endswith(('.json', '.csv', '.txt')):
                        filename = filename.rsplit('.', 1)[0]
                else:
                    filename = f"batch_russian_vector_search_{timestamp}"
                
                # Добавляем расширение в зависимости от формата
                if args.output_format == 'json':
                    filepath = os.path.join(results_dir, f"{filename}_{timestamp}.json")
                elif args.output_format == 'csv':
                    filepath = os.path.join(results_dir, f"{filename}_{timestamp}.csv")
                elif args.output_format == 'txt':
                    filepath = os.path.join(results_dir, f"{filename}_{timestamp}.txt")
                else:
                    filepath = os.path.join(results_dir, f"{filename}_{timestamp}.json")
                
                # Подготавливаем данные для сохранения
                output_data = {
                    'metadata': {
                        'generated_at': datetime.now().isoformat(),
                        'total_queries': len(queries),
                        'search_method': 'russian_vector_search_with_yandex',
                        'collection_info': collection_info,
                        'stats': search_service.stats
                    },
                    'results': all_results
                }
                
                if args.output_format == 'json':
                    with open(filepath, 'w', encoding='utf-8') as f:
                        json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
                
                elif args.output_format == 'csv':
                    import csv
                    with open(filepath, 'w', encoding='utf-8', newline='') as f:
                        writer = csv.writer(f)
                        # Заголовки
                        writer.writerow(['query', 'result_index', 'product_id', 'title', 'description', 'score', 'chunk_id', 'embedding_type'])
                        # Данные
                        for query_result in all_results:
                            for i, result in enumerate(query_result['results']):
                                writer.writerow([
                                    query_result['query'],
                                    i + 1,
                                    result['product_id'],
                                    result['title'],
                                    result['description'],
                                    result['score'],
                                    result['chunk_id'],
                                    result['embedding_type']
                                ])
                
                elif args.output_format == 'txt':
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(f"ПАКЕТНЫЕ РЕЗУЛЬТАТЫ ПОИСКА\n")
                        f.write(f"Время обработки: {timestamp}\n")
                        f.write(f"Всего запросов: {len(queries)}\n")
                        f.write(f"Метод поиска: russian_vector_search_with_yandex\n")
                        f.write(f"Коллекция: {collection_info.get('name', 'N/A')}\n")
                        f.write("=" * 80 + "\n\n")
                        
                        for query_result in all_results:
                            f.write(f"ЗАПРОС: '{query_result['query']}'\n")
                            f.write(f"Найдено результатов: {query_result['results_count']}\n")
                            f.write("-" * 60 + "\n")
                            
                            for i, result in enumerate(query_result['results'], 1):
                                f.write(f"{i}. {result['title']}\n")
                                f.write(f"   Описание: {result['description']}\n")
                                f.write(f"   ID товара: {result['product_id']}\n")
                                f.write(f"   Релевантность: {result['score']:.4f}\n")
                                f.write(f"   Тип эмбеддинга: {result['embedding_type']}\n")
                                f.write("-" * 40 + "\n")
                            f.write("\n")
                
                logger.info(f"💾 Пакетные результаты сохранены в файл: {filepath}")
                print(f"\n💾 Пакетные результаты сохранены в файл: {filepath}")
        
        except FileNotFoundError:
            logger.error(f"❌ Файл {args.queries_file} не найден")
            return
        except Exception as e:
            logger.error(f"❌ Ошибка пакетного режима: {e}")
            return
    
    else:
        # Одиночный режим
        if not args.query:
            logger.error("❌ Необходимо указать поисковый запрос")
            return
        
        logger.info(f"🔍 Поиск по запросу: '{args.query}'")
        
        results = await search_service.search_products(
            args.query,
            limit=args.limit,
            score_threshold=args.score_threshold,
            use_yandex=not args.no_yandex
        )
        
        # Форматируем и выводим результаты
        transformation_method = "YandexGPT" if not args.no_yandex else "Fallback"
        formatted_results = search_service.format_search_results(results, args.query, transformation_method)
        print(formatted_results)
        
        # Сохраняем результаты если указан файл или включен флаг --save-results
        if args.output_file or args.save_results:
            saved_file = search_service.save_results_to_file(
                results, 
                args.query, 
                filename=args.output_file,
                format=args.output_format
            )
            if saved_file:
                print(f"\n💾 Результаты сохранены в файл: {saved_file}")
    
    # Выводим статистику
    search_service.print_stats()

if __name__ == "__main__":
    asyncio.run(main())
