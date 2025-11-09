#!/usr/bin/env python3
"""
Скрипт для векторного поиска товаров с учетом категорий
Использование: 
  python -m scripts.yandexgpt.search_products_name_category "текст запроса" [--limit N] [--qdrant-url URL]
  python -m scripts.yandexgpt.search_products_name_category --batch [--queries-file FILE] [--output-file FILE]
"""

import os
import sys
import argparse
import json
import logging
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
import requests
import re
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()

# Добавить путь к scripts для импорта универсального сервиса
scripts_path = os.path.join(os.path.dirname(__file__), '..')
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

from scripts.core.universal_embedding_service import UniversalEmbeddingService, EmbeddingMethod
import pymysql
from pymysql.cursors import DictCursor

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class NameCategoryProductSearch:
    """Векторный поиск товаров с учетом категорий"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings_name_category"
        self.embedding_service = UniversalEmbeddingService()
        
        # Настройки MySQL для получения категорий
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', 3306)),
            'user': os.getenv('DB_USER', 'root'),
            'password': os.getenv('DB_PASSWORD', 'kultura_password'),
            'database': os.getenv('DB_NAME', 'kultura'),
            'charset': 'utf8mb4',
            'cursorclass': DictCursor
        }
        self.db_connection = None
        self._db_categories = None
        self._category_vectors: dict[str, List[float]] = {}
        
        # Настройки YandexGPT для извлечения
        self.yandex_api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.yandex_folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.yandex_api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"

    # =========================
    # Категории: векторная валидация
    # =========================
    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        try:
            if not a or not b or len(a) != len(b):
                return 0.0
            import math
            dot = sum(x*y for x, y in zip(a, b))
            na = math.sqrt(sum(x*x for x in a))
            nb = math.sqrt(sum(y*y for y in b))
            if na == 0.0 or nb == 0.0:
                return 0.0
            return dot / (na * nb)
        except Exception:
            return 0.0

    async def _get_text_embedding(self, text: str) -> List[float]:
        result = await self.embedding_service.generate_embedding(text, method=EmbeddingMethod.YANDEX_GPT)
        return result.embedding

    async def _get_category_vector(self, category_name: str) -> List[float]:
        key = category_name.strip().lower()
        if not key:
            return []
        if key in self._category_vectors:
            return self._category_vectors[key]
        # Базовый способ: эмбеддинг строки категории в том же формате, что и коллекция
        category_text = f"Категория: {category_name}"
        vec = await self._get_text_embedding(category_text)
        self._category_vectors[key] = vec
        return vec

    async def _predict_category_by_vectors(self, name_or_query: str, db_categories: List[str]) -> tuple[str, float]:
        # Получаем эмбеддинг запроса/наименования
        query_text = name_or_query.strip()
        if not query_text:
            return "", 0.0
        q_vec = await self._get_text_embedding(query_text)
        if not q_vec:
            return "", 0.0

        best_cat = ""
        best_score = 0.0
        for cat in db_categories:
            c_vec = await self._get_category_vector(cat)
            if not c_vec:
                continue
            score = self._cosine_similarity(q_vec, c_vec)
            if score > best_score:
                best_score = score
                best_cat = cat
        return best_cat, best_score

    async def _validate_category_with_vectors(self, name: str, llm_category: str, db_categories: List[str], fallback_text: str) -> str:
        """
        Согласовать категорию через векторное сходство.
        - Считаем топ-1 категорию по косинусу с текстом name или fallback_text
        - Если у LLM-метки тоже высокий скор, сравниваем. Иначе берем лучшую.
        Пороги:
          min_conf = 0.30, margin = 0.07
        """
        min_conf = 0.30
        margin = 0.07

        base_text = name.strip() or fallback_text.strip()
        if not base_text:
            return llm_category or ""

        # Предсказание по векторам
        pred_cat, pred_score = await self._predict_category_by_vectors(base_text, db_categories)

        # Оценка LLM-метки, если есть
        llm_score = 0.0
        llm_cat_norm = ""
        if llm_category:
            # Нормализуем к категории из БД по точному совпадению (без включений)
            ll = llm_category.strip().lower()
            for db_cat in db_categories:
                if db_cat.lower() == ll:
                    llm_cat_norm = db_cat
                    break
            if llm_cat_norm:
                c_vec = await self._get_category_vector(llm_cat_norm)
                q_vec = await self._get_text_embedding(base_text)
                llm_score = self._cosine_similarity(q_vec, c_vec)

        # Решение
        if pred_score < min_conf and llm_score < min_conf:
            return ""  # низкая уверенность — без категории

        if llm_cat_norm:
            # Обе уверенности известны: сравниваем
            if pred_score >= llm_score + margin:
                return pred_cat
            else:
                return llm_cat_norm
        else:
            # Нет валидной LLM-метки — берем предсказанную, если уверенность достаточна
            return pred_cat if pred_score >= min_conf else ""
    
    def connect_to_database(self) -> bool:
        """Подключиться к MySQL"""
        try:
            self.db_connection = pymysql.connect(**self.db_config)
            logger.info(f"[SUCCESS] Подключение к MySQL установлено")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к MySQL: {e}")
            return False
    
    def close_database_connection(self):
        """Закрыть подключение к MySQL"""
        if self.db_connection:
            self.db_connection.close()
            logger.info("[INFO] Подключение к MySQL закрыто")
    
    def load_categories_from_db(self) -> List[str]:
        """Загрузить список категорий из БД (кэшируется)"""
        if self._db_categories is not None:
            return self._db_categories
        
        if not self.db_connection:
            if not self.connect_to_database():
                return []
        
        try:
            cursor = self.db_connection.cursor()
            cursor.execute("SELECT DISTINCT name FROM category WHERE name IS NOT NULL ORDER BY name")
            categories = [row['name'] for row in cursor.fetchall()]
            self._db_categories = categories
            logger.info(f"[CATEGORIES] Загружено {len(categories)} категорий из БД")
            return categories
        except Exception as e:
            logger.error(f"[ERROR] Ошибка загрузки категорий: {e}")
            return []
    
    def test_connection(self) -> bool:
        """Проверить подключение к Qdrant"""
        try:
            response = requests.get(f"{self.qdrant_url}/collections", timeout=5)
            if response.status_code == 200:
                logger.info(f"[SUCCESS] Подключение к Qdrant установлено: {self.qdrant_url}")
                return True
            else:
                logger.error(f"[ERROR] Ошибка подключения к Qdrant: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к Qdrant: {e}")
            return False
    
    async def extract_product_info(self, query: str) -> Tuple[str, str, str]:
        """
        Извлечь наименование товара и категорию из запроса пользователя
        
        Возвращает: (name, characteristics, category)
        """
        try:
            logger.info(f"[EXTRACTION] Извлекаем информацию из запроса: '{query}'")
            
            # Загружаем категории из БД
            db_categories = self.load_categories_from_db()
            
            # Промпт для извлечения названия, характеристик и категории
            system_prompt = """Ты помощник для извлечения информации о товаре из запросов пользователя.

ТВОЯ ЗАДАЧА: 
Извлеки название товара, характеристики и категорию из запроса пользователя.

ПРАВИЛА:
- Извлеки название товара (пижама, костюм, постельное белье и т.д.)
- Извлеки характеристики товара (размер, цвет, материал и т.д.)
- Извлеки категорию товара (текстиль, посуда, декор, аксессуары и т.д.)
- Убери служебные слова (найди, покажи, где, мне нужны, ищу, хочу)
- Если категории нет в запросе явно, но можно определить по контексту - укажи её
- Если категория не определяется, верни пустую строку
- Верни ответ в формате JSON: {"name": "название", "characteristics": "характеристики", "category": "категория"}

ПРИМЕРЫ:
"найди пижаму" → {"name": "пижама", "characteristics": "", "category": "текстиль"}
"покажи мне красный костюм" → {"name": "костюм", "characteristics": "красный", "category": "текстиль"}
"где постельное белье для детской" → {"name": "постельное белье", "characteristics": "для детской", "category": "текстиль"}
"хочу подушку размера 50х70" → {"name": "подушка", "characteristics": "50х70", "category": "текстиль"}
"мне нужна посуда для ужина" → {"name": "посуда", "characteristics": "для ужина", "category": "посуда"}
"текстиль для дома" → {"name": "", "characteristics": "для дома", "category": "текстиль"}
"чашки" → {"name": "чашки", "characteristics": "", "category": "посуда"}"""
            
            # Вызов YandexGPT API
            headers = {
                "Authorization": f"Bearer {self.yandex_api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "modelUri": f"gpt://{self.yandex_folder_id}/yandexgpt/latest",
                "completionOptions": {
                    "stream": False,
                    "temperature": 0.1,
                    "maxTokens": 100
                },
                "messages": [
                    {
                        "role": "system",
                        "text": system_prompt
                    },
                    {
                        "role": "user",
                        "text": query
                    }
                ]
            }
            
            response = requests.post(
                self.yandex_api_url,
                headers=headers,
                json=payload,
                timeout=30,
                proxies={"http": None, "https": None}
            )
            
            if response.status_code == 200:
                data = response.json()
                extracted_text = data['result']['alternatives'][0]['message']['text'].strip()
                
                # Убираем markdown форматирование
                cleaned_text = extracted_text
                if cleaned_text.startswith('```'):
                    cleaned_text = cleaned_text.split('```')[1].strip()
                    if cleaned_text.startswith('json'):
                        cleaned_text = cleaned_text[4:].strip()
                cleaned_text = cleaned_text.replace('\n', '').replace('\\n', '')
                
                # Парсим JSON ответ
                try:
                    extracted_data = json.loads(cleaned_text)
                    name = extracted_data.get('name', '')
                    characteristics = extracted_data.get('characteristics', '')
                    llm_category = extracted_data.get('category', '')
                    
                    logger.info(f"[EXTRACTION] LLM извлек: name='{name}', characteristics='{characteristics}', category='{llm_category}'")
                    
                    # Проверяем и нормализуем категорию через БД
                    category = self.normalize_category(llm_category, name, db_categories)
                    
                    logger.info(f"[EXTRACTION] Финальное извлечение: name='{name}', characteristics='{characteristics}', category='{category}'")
                    return name, characteristics, category
                    
                except Exception as e:
                    logger.warning(f"[EXTRACTION] Не удалось распарсить JSON: {e}, текст: '{cleaned_text}'")
                    # Пытаемся найти JSON в тексте
                    try:
                        json_match = re.search(r'\{[^}]+\}', cleaned_text)
                        if json_match:
                            json_str = json_match.group(0)
                            extracted_data = json.loads(json_str)
                            name = extracted_data.get('name', '')
                            characteristics = extracted_data.get('characteristics', '')
                            llm_category = extracted_data.get('category', '')
                            category = self.normalize_category(llm_category, name, db_categories)
                            return name, characteristics, category
                    except:
                        pass
                    
                    # Fallback: возвращаем весь текст как название
                    logger.info(f"[EXTRACTION] Fallback: используем весь текст как название: '{cleaned_text}'")
                    return cleaned_text, "", ""
            else:
                logger.error(f"[EXTRACTION] Ошибка YandexGPT: {response.status_code} - {response.text}")
                return query, "", ""
                
        except Exception as e:
            logger.error(f"[EXTRACTION] Ошибка извлечения: {e}")
            return query, "", ""
    
    def normalize_category(self, llm_category: str, name: str, db_categories: List[str]) -> str:
        """
        Нормализовать категорию: проверить в БД, найти по синонимам, определить по name
        """
        # 1. Проверяем, есть ли категория из LLM в БД
        if llm_category:
            llm_category_lower = llm_category.lower().strip()
            for db_category in db_categories:
                db_category_lower = db_category.lower()
                if (llm_category_lower == db_category_lower or 
                    llm_category_lower in db_category_lower or 
                    db_category_lower in llm_category_lower):
                    logger.info(f"[CATEGORY] Категория '{llm_category}' найдена в БД как '{db_category}'")
                    return db_category
        
        # 2. Проверяем, является ли name категорией из БД
        if name:
            name_lower = name.lower()
            for db_category in db_categories:
                if db_category.lower() == name_lower:
                    logger.info(f"[CATEGORY] Name '{name}' является категорией: '{db_category}'")
                    return db_category
        
        # 3. Проверяем синонимы категорий
        category_synonyms = {
            "текстиль": ["текстиль", "постельное белье", "белье", "пижама", "костюм"],
            "посуда": ["посуда", "тарелка", "кружка", "блюдо", "чашка", "чайная пара"],
            "декор": ["декор", "ваза", "свеча", "подсвечник"],
            "аксессуары": ["аксессуары", "сумка", "рюкзак"]
        }
        
        search_text = (llm_category + " " + name).lower()
        for cat, synonyms in category_synonyms.items():
            if cat in db_categories:  # Проверяем, что категория есть в БД
                for syn in synonyms:
                    if syn in search_text:
                        logger.info(f"[CATEGORY] Определена категория '{cat}' по синониму '{syn}'")
                        return cat
        
        return ""
    
    def structure_query(self, name: str, category: str = "") -> str:
        """Структурировать запрос под формат коллекции (с категорией)"""
        if category:
            # Если есть категория - структурируем так же, как товары в базе
            return f"Категория: {category}\nНаименование товара: {name}" if name else f"Категория: {category}"
        else:
            # Если категории нет - только название
            return f"Наименование товара: {name}" if name else ""
    
    async def generate_query_embedding(self, query_text: str) -> List[float]:
        """Генерирует эмбеддинг для поискового запроса"""
        try:
            logger.info(f"[EMBEDDING] Генерируем эмбединг для запроса: '{query_text[:100]}...'")
            
            embedding_result = await self.embedding_service.generate_embedding(
                query_text, 
                method=EmbeddingMethod.YANDEX_GPT
            )
            
            logger.info(f"[EMBEDDING] Эмбеддинг сгенерирован:")
            logger.info(f"   Метод: {embedding_result.method.value}")
            logger.info(f"   Размер: {embedding_result.dimensions} измерений")
            
            return embedding_result.embedding
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации эмбединга: {e}")
            return []
    
    async def vector_search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Выполнить векторный поиск в Qdrant"""
        try:
            logger.info(f"[VECTOR] Векторный поиск: '{query}'")
            
            # Генерируем эмбеддинг
            query_embedding = await self.generate_query_embedding(query)
            
            if not query_embedding:
                return []
            
            # Поиск в Qdrant
            search_data = {
                "vector": query_embedding,
                "limit": limit * 2,  # Берем больше для дедупликации
                "with_payload": True
            }
            
            response = requests.post(
                f"{self.qdrant_url}/collections/{self.collection_name}/points/search",
                json=search_data,
                timeout=10
            )
            
            if response.status_code == 200:
                response_data = response.json()
                results = response_data.get('result', [])
                logger.info(f"[VECTOR] Найдено {len(results)} товаров")
                
                # Дедупликация по product_id
                seen_product_ids = set()
                unique_results = []
                for item in results:
                    payload = item.get('payload', {})
                    product_id = payload.get('product_id')
                    
                    if product_id and product_id not in seen_product_ids:
                        seen_product_ids.add(product_id)
                        unique_results.append(item)
                
                # Ограничиваем количеством результатов
                unique_results = unique_results[:limit]
                
                logger.info(f"[FILTER] После дедупликации: {len(unique_results)} уникальных товаров (лимит: {limit})")
                return unique_results
            else:
                logger.error(f"[ERROR] Ошибка векторного поиска: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка векторного поиска: {e}")
            return []
    
    async def search(self, query: str, limit: int = 4) -> Dict[str, Any]:
        """Выполнить поиск с извлечением наименования и категории"""
        import time
        start_time = time.time()
        
        logger.info(f"[SEARCH] Оригинальный запрос: '{query}'")
        
        # 1. Извлекаем информацию из запроса
        name, characteristics, category = await self.extract_product_info(query)
        
        # 1.1 Векторная валидация категории (согласование с БД)
        try:
            db_categories = self.load_categories_from_db()
            validated_category = await self._validate_category_with_vectors(
                name=name,
                llm_category=category,
                db_categories=db_categories,
                fallback_text=query
            )
            if validated_category != category:
                logger.info(f"[CATEGORY] Категория скорректирована: '{category}' -> '{validated_category}'")
            category = validated_category
        except Exception as e:
            logger.warning(f"[CATEGORY] Ошибка векторной валидации категории: {e}")
        
        # 2. Структурируем запрос под формат коллекции
        structured_query = self.structure_query(name if name else query, category)
        logger.info(f"[SEARCH] Структурированный запрос: '{structured_query}'")
        
        # 3. Выполняем векторный поиск
        vector_results = await self.vector_search(structured_query, limit)
        
        search_time = time.time() - start_time
        
        # 4. Форматируем результаты
        formatted_results = []
        for result in vector_results:
            payload = result.get('payload', {})
            formatted_results.append({
                "score": result.get('score', 0),
                "payload": {
                    "product_id": payload.get('product_id'),
                    "product_name": payload.get('product_name'),
                    "category_name": payload.get('category_name', '')
                }
            })
        
        return {
            'original_query': query,
            'extracted_name': name,
            'extracted_category': category,
            'characteristics': characteristics,
            'structured_query': structured_query,
            'results': formatted_results,
            'results_count': len(formatted_results),
            'search_time': search_time,
            'collection_name': self.collection_name
        }
    
    def format_search_results(self, result: Dict[str, Any]) -> None:
        """Форматированный вывод результатов"""
        print("\n" + "="*80)
        print("РЕЗУЛЬТАТЫ ПОИСКА (С КАТЕГОРИЯМИ)")
        print("="*80)
        print(f"Оригинальный запрос: {result['original_query']}")
        print(f"Извлеченное название: {result['extracted_name']}")
        print(f"Извлеченная категория: {result['extracted_category']}")
        print(f"Характеристики: {result['characteristics']}")
        print(f"Структурированный запрос: {result['structured_query']}")
        print(f"Найдено товаров: {result['results_count']}")
        print(f"Время поиска: {result['search_time']:.3f} сек")
        print("="*80)
        
        for i, item in enumerate(result['results'], 1):
            payload = item.get('payload', {})
            print(f"\n[#{i}] Score: {item.get('score', 0):.4f}")
            print(f"   ID: {payload.get('product_id', 'N/A')}")
            print(f"   Название: {payload.get('product_name', 'N/A')}")
            print(f"   Категория: {payload.get('category_name', 'N/A')}")
    
    def save_results_to_file(self, result: Dict[str, Any], output_file: str):
        """Сохранить результаты в файл (упрощенный формат)"""
        output = {
            "query": result['original_query'],
            "extracted_name": result['extracted_name'],
            "extracted_category": result['extracted_category'],
            "characteristics": result['characteristics'],
            "structured_query": result['structured_query'],
            "results_count": result['results_count'],
            "results": [
                {
                    "score": item.get('score', 0),
                    "payload": {
                        "product_id": item['payload'].get('product_id'),
                        "product_name": item['payload'].get('product_name'),
                        "category_name": item['payload'].get('category_name', '')
                    }
                }
                for item in result['results']
            ]
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        
        logger.info(f"[OUTPUT] Результаты сохранены в файл: {output_file}")
    
    async def run_batch_search(self, queries_file: str, output_file: str, limit: int = 4):
        """Пакетный поиск по файлу с запросами"""
        try:
            # Читаем запросы из файла
            with open(queries_file, 'r', encoding='utf-8') as f:
                if queries_file.endswith('.json'):
                    data = json.load(f)
                    queries = data if isinstance(data, list) else data.get('queries', [])
                else:
                    queries = [line.strip() for line in f if line.strip()]
            
            logger.info(f"[BATCH] Загружено {len(queries)} запросов из файла")
            
            results = []
            for i, query in enumerate(queries, 1):
                logger.info(f"\n[BATCH] Обработка запроса {i}/{len(queries)}: '{query}'")
                result = await self.search(query, limit)
                results.append(result)
            
            # Сохраняем все результаты
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            
            logger.info(f"[BATCH] Все результаты сохранены в файл: {output_file}")
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка пакетного поиска: {e}")

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Поиск товаров с учетом категорий')
    parser.add_argument('query', nargs='?', help='Текст запроса для поиска')
    parser.add_argument('--limit', type=int, default=4, help='Количество результатов')
    parser.add_argument('--qdrant-url', type=str, default='http://localhost:6333', help='URL Qdrant')
    parser.add_argument('--batch', action='store_true', help='Пакетный режим')
    parser.add_argument('--queries-file', type=str, default='sample_queries.json', help='Файл с запросами (для batch)')
    parser.add_argument('--output-file', type=str, help='Файл для сохранения результатов')
    
    args = parser.parse_args()
    
    searcher = NameCategoryProductSearch(qdrant_url=args.qdrant_url)
    
    # Проверяем подключение к Qdrant
    if not searcher.test_connection():
        logger.error("[ERROR] Не удалось подключиться к Qdrant")
        return
    
    # Подключаемся к БД для загрузки категорий
    searcher.connect_to_database()
    
    try:
        if args.batch:
            # Пакетный режим
            output_file = args.output_file or f"search_name_category_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            await searcher.run_batch_search(args.queries_file, output_file, args.limit)
        else:
            # Одиночный запрос
            if not args.query:
                parser.error("Необходимо указать запрос для поиска")
            
            result = await searcher.search(args.query, args.limit)
            
            # Выводим результаты
            searcher.format_search_results(result)
            
            # Сохраняем в файл, если указан
            if args.output_file:
                searcher.save_results_to_file(result, args.output_file)
    finally:
        # Закрываем подключение к БД
        searcher.close_database_connection()

if __name__ == "__main__":
    asyncio.run(main())

