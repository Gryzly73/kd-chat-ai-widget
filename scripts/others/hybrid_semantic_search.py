#!/usr/bin/env python3
"""
Гибридный скрипт для смыслового поиска по готовым эмбеддингам
Комбинирует AI анализ, поиск по ключевым словам, категориям и текстовому сходству
Использование:
  python hybrid_semantic_search.py "текст запроса" [--limit N] [--qdrant-url URL]
  python hybrid_semantic_search.py --batch [--queries-file FILE] [--output-file FILE]
"""

import os
import sys
import argparse
import json
import csv
import logging
import time
import re
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional, Set, Tuple
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from dataclasses import dataclass
from collections import defaultdict, Counter

# Добавить путь к backend для импорта AI сервиса
backend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

try:
    from backend.app.services.ai_service import AIService
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False
    print("⚠️ AI сервис недоступен, будет использоваться только текстовый поиск")

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class SearchConfig:
    """Конфигурация поиска"""
    limit: int = 10
    distance_threshold: float = 0.0
    with_payload: bool = True
    score_threshold: Optional[float] = None
    use_ai_analysis: bool = True
    keyword_weight: float = 0.3
    category_weight: float = 0.2
    similarity_weight: float = 0.5

@dataclass
class PerformanceMetrics:
    """Метрики производительности"""
    total_queries: int = 0
    successful_searches: int = 0
    failed_searches: int = 0
    total_products_found: int = 0
    avg_products_per_query: float = 0.0
    avg_search_time: float = 0.0
    min_search_time: float = float('inf')
    max_search_time: float = 0.0
    total_execution_time: float = 0.0
    ai_analysis_time: float = 0.0
    keyword_search_time: float = 0.0
    category_search_time: float = 0.0
    similarity_search_time: float = 0.0

class HybridSemanticSearch:
    """Гибридный смысловой поиск"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", embeddings_file: str = None):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings"
        self.embeddings_file = embeddings_file
        self.embeddings_data = None
        self.metrics = PerformanceMetrics()
        
        # AI сервис
        if AI_AVAILABLE:
            self.ai_service = AIService()
        else:
            self.ai_service = None
        
        # Индексы для быстрого поиска
        self.title_index = defaultdict(list)
        self.description_index = defaultdict(list)
        self.category_index = defaultdict(list)
        self.brand_index = defaultdict(list)
        
        # Настройка HTTP сессии
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=4,
            pool_maxsize=8
        )
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # Загружаем эмбеддинги и создаем индексы
        if embeddings_file:
            self.load_embeddings()
            self.create_search_indexes()
    
    def load_embeddings(self):
        """Загрузить эмбеддинги из JSON файла"""
        try:
            with open(self.embeddings_file, 'r', encoding='utf-8') as f:
                self.embeddings_data = json.load(f)
            
            logger.info(f"✅ Загружено {len(self.embeddings_data.get('embeddings', []))} эмбеддингов из файла")
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки эмбеддингов: {e}")
            self.embeddings_data = None
    
    def create_search_indexes(self):
        """Создать индексы для быстрого поиска"""
        if not self.embeddings_data:
            return
        
        logger.info("🔍 Создание поисковых индексов...")
        
        for item in self.embeddings_data.get('embeddings', []):
            payload = item.get('payload', {})
            chunk_id = item.get('chunk_id')
            
            title = payload.get('title', '').lower()
            description = payload.get('description', '').lower()
            category = payload.get('category', '').lower()
            brand = payload.get('brand', '').lower()
            
            # Отладочная информация для первых нескольких товаров
            if len(self.title_index) < 3:
                logger.info(f"🔍 Отладка товара {chunk_id}:")
                logger.info(f"   Заголовок: '{title}'")
                logger.info(f"   Описание: '{description}'")
                logger.info(f"   Категория: '{category}'")
                logger.info(f"   Бренд: '{brand}'")
            
            # Индексируем по словам в заголовке
            title_words = self._extract_words(title)
            for word in title_words:
                self.title_index[word].append(chunk_id)
            
            # Индексируем по словам в описании
            desc_words = self._extract_words(description)
            for word in desc_words:
                self.description_index[word].append(chunk_id)
            
            # Индексируем по категории
            if category:
                self.category_index[category].append(chunk_id)
            
            # Индексируем по бренду
            if brand:
                self.brand_index[brand].append(chunk_id)
        
        logger.info(f"✅ Создано индексов:")
        logger.info(f"   - Слов в заголовках: {len(self.title_index)}")
        logger.info(f"   - Слов в описаниях: {len(self.description_index)}")
        logger.info(f"   - Категорий: {len(self.category_index)}")
        logger.info(f"   - Брендов: {len(self.brand_index)}")
    
    def _extract_words(self, text: str) -> Set[str]:
        """Извлечь значимые слова из текста"""
        if not text:
            return set()
        
        # Убираем знаки препинания и приводим к нижнему регистру
        cleaned = re.sub(r'[^\w\s]', ' ', text.lower())
        words = cleaned.split()
        
        # Фильтруем стоп-слова и короткие слова
        stop_words = {
            'и', 'в', 'на', 'с', 'для', 'от', 'до', 'по', 'из', 'к', 'у', 'о', 'об',
            'а', 'но', 'или', 'что', 'как', 'так', 'это', 'то', 'не', 'ни', 'же',
            'бы', 'ли', 'был', 'была', 'было', 'были', 'есть', 'быть', 'его', 'её',
            'их', 'наш', 'ваш', 'мой', 'твой', 'свой', 'сам', 'сама', 'само', 'сами'
        }
        
        significant_words = {
            word for word in words 
            if len(word) > 2 and word not in stop_words
        }
        
        return significant_words
    
    def test_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        try:
            response = self.session.get(f"{self.qdrant_url}/collections", timeout=5)
            if response.status_code == 200:
                logger.info(f"✅ Подключение к Qdrant установлено: {self.qdrant_url}")
                return True
            else:
                logger.error(f"❌ Qdrant недоступен: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка подключения к Qdrant: {e}")
            return False
    
    def print_collection_info(self):
        """Показать информацию о коллекции"""
        try:
            response = self.session.get(f"{self.qdrant_url}/collections/{self.collection_name}")
            if response.status_code == 200:
                stats = response.json()
                if 'result' in stats:
                    result = stats.get('result', {})
                    config = result.get('config', {})
                    params = config.get('params', {})
                    vectors = params.get('vectors', {})
                    
                    print(f"📊 Информация о коллекции '{self.collection_name}':")
                    print(f"   Название: {result.get('name', self.collection_name)}")
                    print(f"   Размер вектора: {vectors.get('size', 'N/A')}")
                    print(f"   Метрика расстояния: {vectors.get('distance', 'N/A')}")
                    print(f"   Количество точек (чанков): {result.get('points_count', 'N/A')}")
                    print(f"   Статус: {result.get('status', 'N/A')}")
                    print("="*60)
                else:
                    print(f"📊 Информация о коллекции '{self.collection_name}':")
                    print(f"   Название: {stats.get('name', self.collection_name)}")
                    print(f"   Размер вектора: {stats.get('vectors', {}).get('size', 'N/A')}")
                    print(f"   Метрика расстояния: {stats.get('vectors', {}).get('distance', 'N/A')}")
                    print(f"   Количество точек (чанков): {stats.get('points_count', 'N/A')}")
                    print(f"   Статус: {stats.get('status', 'N/A')}")
                    print("="*60)
            else:
                logger.error(f"❌ Не удалось получить информацию о коллекции: {response.status_code}")
        except Exception as e:
            logger.error(f"❌ Ошибка при получении информации о коллекции: {e}")
    
    async def analyze_query_with_ai(self, query: str) -> Dict[str, Any]:
        """Анализ запроса через AI"""
        if not self.ai_service or not AI_AVAILABLE:
            return {
                'category': 'all',
                'keywords': self._extract_words(query),
                'intent': 'search',
                'confidence': 0.0
            }
        
        try:
            start_time = time.time()
            
            # Простой промпт для анализа запроса
            analysis_prompt = f"""
            Проанализируй запрос пользователя и определи:
            1. Категорию товара (одежда, обувь, посуда, постель, игрушки, книги, электроника, мебель, спорт)
            2. Ключевые слова для поиска
            3. Намерение (поиск, сравнение, покупка)
            
            Запрос: "{query}"
            
            Ответ в формате JSON:
            {{
                "category": "категория",
                "keywords": ["ключевое", "слово"],
                "intent": "намерение",
                "confidence": 0.8
            }}
            """
            
            messages = [{"role": "user", "content": analysis_prompt}]
            
            # Используем простой промпт для анализа
            from backend.app.schemas.prompt import Prompt
            prompt = Prompt(
                name="query_analysis",
                description="Анализ запроса пользователя",
                content=analysis_prompt
            )
            
            response = await self.ai_service.generate_response(messages, prompt)
            
            # Парсим ответ
            if isinstance(response, dict) and 'text' in response:
                try:
                    analysis = json.loads(response['text'])
                except json.JSONDecodeError:
                    # Извлекаем JSON из текста
                    import re
                    json_match = re.search(r'\{.*\}', response['text'], re.DOTALL)
                    if json_match:
                        analysis = json.loads(json_match.group())
                    else:
                        analysis = {
                            'category': 'all',
                            'keywords': self._extract_words(query),
                            'intent': 'search',
                            'confidence': 0.5
                        }
            else:
                analysis = {
                    'category': 'all',
                    'keywords': self._extract_words(query),
                    'intent': 'search',
                    'confidence': 0.5
                }
            
            self.metrics.ai_analysis_time += time.time() - start_time
            
            return analysis
            
        except Exception as e:
            logger.warning(f"⚠️ Ошибка AI анализа: {e}")
            return {
                'category': 'all',
                'keywords': self._extract_words(query),
                'intent': 'search',
                'confidence': 0.0
            }
    
    def search_by_keywords(self, keywords: Set[str]) -> List[Tuple[int, float]]:
        """Поиск по ключевым словам"""
        start_time = time.time()
        
        keyword_scores = defaultdict(float)
        
        for keyword in keywords:
            # Поиск в заголовках (больший вес)
            if keyword in self.title_index:
                for chunk_id in self.title_index[keyword]:
                    keyword_scores[chunk_id] += 2.0
            
            # Поиск в описаниях (меньший вес)
            if keyword in self.description_index:
                for chunk_id in self.description_index[keyword]:
                    keyword_scores[chunk_id] += 1.0
        
        # Нормализуем оценки
        max_score = max(keyword_scores.values()) if keyword_scores else 1.0
        normalized_scores = [
            (chunk_id, score / max_score) 
            for chunk_id, score in keyword_scores.items()
        ]
        
        # Сортируем по убыванию оценки
        normalized_scores.sort(key=lambda x: x[1], reverse=True)
        
        self.metrics.keyword_search_time += time.time() - start_time
        
        return normalized_scores[:50]  # Возвращаем топ-50
    
    def search_by_category(self, category: str) -> List[Tuple[int, float]]:
        """Поиск по категории"""
        start_time = time.time()
        
        if category == 'all' or category not in self.category_index:
            return []
        
        # Все товары в категории получают одинаковую оценку
        category_items = [
            (chunk_id, 1.0) 
            for chunk_id in self.category_index[category]
        ]
        
        self.metrics.category_search_time += time.time() - start_time
        
        return category_items
    
    def search_by_text_similarity(self, query: str) -> List[Tuple[int, float]]:
        """Поиск по текстовому сходству"""
        start_time = time.time()
        
        query_words = self._extract_words(query)
        similarity_scores = []
        
        for item in self.embeddings_data.get('embeddings', []):
            payload = item.get('payload', {})
            chunk_id = item.get('chunk_id')
            
            title = payload.get('title', '').lower()
            description = payload.get('description', '').lower()
            
            title_words = self._extract_words(title)
            desc_words = self._extract_words(description)
            
            # Считаем схожесть с заголовком
            title_similarity = self._calculate_jaccard_similarity(query_words, title_words)
            
            # Считаем схожесть с описанием
            desc_similarity = self._calculate_jaccard_similarity(query_words, desc_words)
            
            # Берем максимальную схожесть
            max_similarity = max(title_similarity, desc_similarity)
            
            if max_similarity > 0:
                similarity_scores.append((chunk_id, max_similarity))
        
        # Сортируем по убыванию схожести
        similarity_scores.sort(key=lambda x: x[1], reverse=True)
        
        self.metrics.similarity_search_time += time.time() - start_time
        
        return similarity_scores[:50]  # Возвращаем топ-50
    
    def _calculate_jaccard_similarity(self, set1: Set[str], set2: Set[str]) -> float:
        """Вычислить коэффициент Жаккара"""
        if not set1 or not set2:
            return 0.0
        
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    def combine_and_rank_results(
        self, 
        keyword_results: List[Tuple[int, float]],
        category_results: List[Tuple[int, float]],
        similarity_results: List[Tuple[int, float]],
        config: SearchConfig
    ) -> List[Tuple[int, float]]:
        """Объединить и ранжировать результаты"""
        
        # Создаем словарь для объединения оценок
        combined_scores = defaultdict(lambda: {
            'keyword_score': 0.0,
            'category_score': 0.0,
            'similarity_score': 0.0,
            'final_score': 0.0
        })
        
        # Добавляем оценки по ключевым словам
        for chunk_id, score in keyword_results:
            combined_scores[chunk_id]['keyword_score'] = score
        
        # Добавляем оценки по категории
        for chunk_id, score in category_results:
            combined_scores[chunk_id]['category_score'] = score
        
        # Добавляем оценки по схожести
        for chunk_id, score in similarity_results:
            combined_scores[chunk_id]['similarity_score'] = score
        
        # Вычисляем итоговую оценку с весами
        final_results = []
        for chunk_id, scores in combined_scores.items():
            final_score = (
                scores['keyword_score'] * config.keyword_weight +
                scores['category_score'] * config.category_weight +
                scores['similarity_score'] * config.similarity_weight
            )
            
            if final_score > 0:
                final_results.append((chunk_id, final_score))
        
        # Сортируем по итоговой оценке
        final_results.sort(key=lambda x: x[1], reverse=True)
        
        return final_results
    
    def get_products_by_chunk_ids(self, chunk_ids: List[int]) -> List[Dict[str, Any]]:
        """Получить товары по ID чанков"""
        products = []
        
        for item in self.embeddings_data.get('embeddings', []):
            if item.get('chunk_id') in chunk_ids:
                products.append(item)
        
        return products
    
    async def hybrid_search(self, query: str, config: SearchConfig) -> Dict[str, Any]:
        """Гибридный поиск"""
        start_time = time.time()
        
        try:
            # 1. AI анализ запроса
            ai_analysis = await self.analyze_query_with_ai(query)
            keywords = ai_analysis.get('keywords', self._extract_words(query))
            category = ai_analysis.get('category', 'all')
            
            logger.info(f"🔍 AI анализ: категория='{category}', ключевые слова={list(keywords)}")
            
            # 2. Поиск по ключевым словам
            keyword_results = self.search_by_keywords(keywords)
            logger.info(f"📝 Найдено по ключевым словам: {len(keyword_results)}")
            
            # 3. Поиск по категории
            category_results = self.search_by_category(category)
            logger.info(f"📂 Найдено по категории: {len(category_results)}")
            
            # 4. Поиск по текстовому сходству
            similarity_results = self.search_by_text_similarity(query)
            logger.info(f"🔗 Найдено по схожести: {len(similarity_results)}")
            
            # 5. Объединяем и ранжируем результаты
            combined_results = self.combine_and_rank_results(
                keyword_results, category_results, similarity_results, config
            )
            
            # 6. Получаем товары
            top_chunk_ids = [chunk_id for chunk_id, _ in combined_results[:config.limit]]
            products = self.get_products_by_chunk_ids(top_chunk_ids)
            
            total_time = time.time() - start_time
            
            return {
                "success": True,
                "query": query,
                "products_found": len(products),
                "products": products,
                "error": None,
                "analysis": ai_analysis,
                "timing": {
                    "total_time": total_time,
                    "ai_analysis_time": self.metrics.ai_analysis_time,
                    "keyword_search_time": self.metrics.keyword_search_time,
                    "category_search_time": self.metrics.category_search_time,
                    "similarity_search_time": self.metrics.similarity_search_time
                }
            }
            
        except Exception as e:
            return {
                "success": False,
                "query": query,
                "products_found": 0,
                "products": [],
                "error": str(e),
                "timing": {
                    "total_time": time.time() - start_time,
                    "ai_analysis_time": 0.0,
                    "keyword_search_time": 0.0,
                    "category_search_time": 0.0,
                    "similarity_search_time": 0.0
                }
            }
    
    def load_queries_from_file(self, file_path: str) -> List[str]:
        """Загрузить запросы из файла"""
        queries = []
        
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                logger.error(f"❌ Файл не найден: {file_path}")
                return queries
            
            if file_path.suffix.lower() == '.json':
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        queries = data
                    elif isinstance(data, dict) and 'queries' in data:
                        queries = data['queries']
            
            elif file_path.suffix.lower() == '.txt':
                with open(file_path, 'r', encoding='utf-8') as f:
                    queries = [line.strip() for line in f if line.strip() and not line.startswith('#')]
            
            elif file_path.suffix.lower() == '.csv':
                with open(file_path, 'r', encoding='utf-8', newline='') as f:
                    reader = csv.reader(f)
                    next(reader)  # Пропускаем заголовок
                    queries = [row[0] for row in reader if row and row[0].strip()]
            
            logger.info(f"✅ Загружено {len(queries)} запросов из файла: {file_path}")
            return queries
            
        except Exception as e:
            logger.error(f"❌ Ошибка при загрузке файла: {e}")
            return queries
    
    async def run_batch_search(self, queries: List[str], config: SearchConfig):
        """Запустить пакетный поиск"""
        start_time = time.time()
        self.metrics.total_queries = len(queries)
        
        logger.info(f"🚀 Начинаем гибридный поиск {len(queries)} запросов")
        logger.info(f"📊 Лимит товаров на запрос: {config.limit}")
        logger.info(f"🔗 Qdrant URL: {self.qdrant_url}")
        logger.info(f"🤖 AI анализ: {'Включен' if config.use_ai_analysis else 'Отключен'}")
        logger.info(f"📄 Используем готовые эмбеддинги из: {self.embeddings_file}")
        logger.info(f"⚖️ Веса: ключевые слова={config.keyword_weight}, категория={config.category_weight}, схожесть={config.similarity_weight}")
        logger.info("-" * 60)
        
        results = []
        total_search_time = 0.0
        
        for i, query in enumerate(queries, 1):
            logger.info(f"[{i:3d}/{len(queries)}] Поиск: {query}")
            
            result = await self.hybrid_search(query, config)
            result.update({
                "query_index": i,
                "timestamp": datetime.now().isoformat()
            })
            
            results.append(result)
            
            if result['success']:
                self.metrics.successful_searches += 1
                self.metrics.total_products_found += result['products_found']
                search_time = result['timing']['total_time']
                total_search_time += search_time
                
                self.metrics.min_search_time = min(self.metrics.min_search_time, search_time)
                self.metrics.max_search_time = max(self.metrics.max_search_time, search_time)
                
                analysis = result.get('analysis', {})
                logger.info(f"     ✅ Найдено товаров: {result['products_found']} (время: {search_time:.3f}s)")
                logger.info(f"     🧠 AI анализ: категория='{analysis.get('category', 'N/A')}', уверенность={analysis.get('confidence', 0):.2f}")
            else:
                self.metrics.failed_searches += 1
                logger.error(f"     ❌ Ошибка: {result.get('error', 'Неизвестная ошибка')}")
        
        self.metrics.total_execution_time = time.time() - start_time
        
        # Вычисляем средние значения
        if self.metrics.successful_searches > 0:
            self.metrics.avg_products_per_query = self.metrics.total_products_found / self.metrics.successful_searches
        
        if self.metrics.total_queries > 0:
            self.metrics.avg_search_time = total_search_time / self.metrics.total_queries
        
        # Выводим финальную статистику
        self.print_final_stats()
        
        return results
    
    def print_final_stats(self):
        """Вывести финальную статистику"""
        print("\n" + "="*80)
        print("📊 ФИНАЛЬНАЯ СТАТИСТИКА ГИБРИДНОГО ПОИСКА")
        print("="*80)
        
        print(f"📈 Общие показатели:")
        print(f"   Всего запросов: {self.metrics.total_queries}")
        print(f"   Успешных поисков: {self.metrics.successful_searches}")
        print(f"   Неудачных поисков: {self.metrics.failed_searches}")
        if self.metrics.total_queries > 0:
            success_rate = (self.metrics.successful_searches / self.metrics.total_queries) * 100
            print(f"   Процент успеха: {success_rate:.1f}%")
        
        print(f"\n📦 Товары:")
        print(f"   Всего найдено: {self.metrics.total_products_found}")
        print(f"   Среднее на запрос: {self.metrics.avg_products_per_query:.2f}")
        
        print(f"\n⏱️  Время выполнения:")
        print(f"   Общее время: {self.metrics.total_execution_time:.3f} сек")
        print(f"   Среднее время поиска: {self.metrics.avg_search_time:.3f} сек")
        if self.metrics.min_search_time != float('inf'):
            print(f"   Минимальное время: {self.metrics.min_search_time:.3f} сек")
        print(f"   Максимальное время: {self.metrics.max_search_time:.3f} сек")
        
        print(f"\n🔧 Детализация времени:")
        print(f"   AI анализ: {self.metrics.ai_analysis_time:.3f} сек")
        print(f"   Поиск по ключевым словам: {self.metrics.keyword_search_time:.3f} сек")
        print(f"   Поиск по категории: {self.metrics.category_search_time:.3f} сек")
        print(f"   Поиск по схожести: {self.metrics.similarity_search_time:.3f} сек")
        
        print(f"\n💡 Особенности:")
        print(f"   ✅ Гибридный подход с несколькими стратегиями")
        print(f"   🤖 AI анализ: {'Включен' if AI_AVAILABLE else 'Отключен'}")
        print(f"   📄 Источник эмбеддингов: {self.embeddings_file}")
        print(f"   🔍 Индексы: {len(self.title_index)} слов в заголовках, {len(self.category_index)} категорий")
        
        print("="*80)

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Гибридный смысловой поиск')
    parser.add_argument('--queries-file', '-f', help='Файл с запросами (JSON, TXT, CSV)')
    parser.add_argument('--embeddings-file', '-e', default='database/embeddings_qdrant_20251020_190550.json', help='Файл с готовыми эмбеддингами')
    parser.add_argument('--limit', '-l', type=int, default=10, help='Лимит товаров на запрос')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--stats-only', action='store_true', help='Показать только статистику коллекции')
    parser.add_argument('--no-ai', action='store_true', help='Отключить AI анализ')
    parser.add_argument('--keyword-weight', type=float, default=0.3, help='Вес поиска по ключевым словам')
    parser.add_argument('--category-weight', type=float, default=0.2, help='Вес поиска по категории')
    parser.add_argument('--similarity-weight', type=float, default=0.5, help='Вес поиска по схожести')
    
    args = parser.parse_args()
    
    # Создаем конфигурацию поиска
    search_config = SearchConfig(
        limit=args.limit,
        use_ai_analysis=not args.no_ai,
        keyword_weight=args.keyword_weight,
        category_weight=args.category_weight,
        similarity_weight=args.similarity_weight
    )
    
    # Создаем экземпляр поисковика
    searcher = HybridSemanticSearch(args.qdrant_url, args.embeddings_file)
    
    # Проверяем подключение
    if not searcher.test_connection():
        logger.error("❌ Не удалось подключиться к Qdrant")
        return 1
    
    # Показываем статистику коллекции
    searcher.print_collection_info()
    
    if args.stats_only:
        return 0
    
    # Загружаем запросы
    queries = []
    
    if args.queries_file:
        queries = searcher.load_queries_from_file(args.queries_file)
        if not queries:
            logger.error("❌ Не удалось загрузить запросы из файла")
            return 1
    else:
        # Если файл не указан, используем тестовые запросы
        queries = [
            "теплые носки",
            "зимняя обувь",
            "детская одежда",
            "кухонная посуда",
            "постельное белье",
            "мягкие игрушки",
            "книги для детей",
            "электроника",
            "мебель для кухни",
            "спортивные товары"
        ]
        logger.info(f"📝 Используем тестовые запросы: {len(queries)} шт.")
    
    # Запускаем пакетный поиск
    results = await searcher.run_batch_search(queries, search_config)
    
    # Сохраняем результаты
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"hybrid_search_results_{timestamp}.json"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "qdrant_url": args.qdrant_url,
                "embeddings_file": args.embeddings_file,
                "total_queries": len(queries),
                "execution_time": searcher.metrics.total_execution_time,
                "ai_available": AI_AVAILABLE,
                "search_config": {
                    "use_ai_analysis": search_config.use_ai_analysis,
                    "keyword_weight": search_config.keyword_weight,
                    "category_weight": search_config.category_weight,
                    "similarity_weight": search_config.similarity_weight
                }
            },
            "performance_metrics": searcher.metrics.__dict__,
            "results": results
        }, f, ensure_ascii=False, indent=2, default=str)
    
    logger.info(f"💾 Результаты сохранены в: {output_file}")
    
    return 0

if __name__ == "__main__":
    import asyncio
    sys.exit(asyncio.run(main()))
