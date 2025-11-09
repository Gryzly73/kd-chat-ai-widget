#!/usr/bin/env python3
"""
Скрипт для поиска товаров через YandexGPT с предобработкой запроса через LLM
Объединяет структурную трансформацию + векторный поиск
Использование: 
  python search_products_yandex_with_preprocessing.py "текст запроса" [--limit N] [--qdrant-url URL]
  python search_products_yandex_with_preprocessing.py --batch [--queries-file FILE]
"""

import os
import sys
import argparse
import json
import logging
import asyncio
import re
from datetime import datetime
from typing import List, Dict, Any, Optional
import requests
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()

# Добавить путь к scripts для импорта универсального сервиса
scripts_path = os.path.join(os.path.dirname(__file__), '..')
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

from scripts.core.universal_embedding_service import UniversalEmbeddingService

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class YandexGPTSearchWithPreprocessing:
    """Поиск товаров с предобработкой запроса через YandexGPT LLM"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings_yandex"
        self.embedding_service = UniversalEmbeddingService()
        
        # Настройки YandexGPT для LLM трансформации
        self.yandex_api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.yandex_folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.yandex_api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        # Настройки YandexGPT для Embeddings
        self.embeddings_model_uri = f"emb://{self.yandex_folder_id}/text-search-doc/latest"
        self.embeddings_api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/textEmbedding"
        
        # Структурный шаблон - упрощенный, только название товара
        self.template = "{name}"
        
        # Промт для YandexGPT трансформации - улучшенный
        self.system_prompt = """Ты - эксперт по анализу пользовательских запросов для интернет-магазина товаров для дома и интерьера.

ТВОЯ ЗАДАЧА:
Определи ТОЧНОЕ НАЗВАНИЕ ТОВАРА из запроса пользователя.

ВАЖНО:
- НЕ расширяй и НЕ меняй название товара
- Сохрани точное ключевое слово из запроса
- Только исправь опечатки если есть
- НЕ добавляй лишние описательные слова

ПРАВИЛА:
- Если запрос содержит опечатки, исправь их (плет → плетеные)
- Если запрос слишком короткий, добавь только категорию (носок → носки)
- НЕ добавляй описания типа "для домашнего уюта"
- НЕ добавляй декоративные слова

ПРИМЕРЫ:
Запрос: "найди пижаму" → product_name: "пижама"
Запрос: "носок" → product_name: "носки"
Запрос: "посуда для ужина" → product_name: "посуда столовая"
Запрос: "плет" → product_name: "плетеные изделия"
Запрос: "красная чашка" → product_name: "чашка"

ОТВЕТ В ФОРМАТЕ JSON:
{
  "product_name": "точное название товара",
  "description": "краткая категория"
}"""

        # Fallback маппинги
        self.fallback_mappings = {
            "носок": {"product_name": "носки", "description": "носки"},
            "носки": {"product_name": "носки", "description": "носки"},
            "пижама": {"product_name": "пижама", "description": "пижама"},
            "пижаму": {"product_name": "пижама", "description": "пижама"},
            "посуда": {"product_name": "посуда", "description": "посуда"},
            "сковорода": {"product_name": "сковорода", "description": "сковорода"},
            "плет": {"product_name": "плетеные изделия", "description": "плетеные изделия"},
            "свечи": {"product_name": "свечи", "description": "свечи"},
            "ваза": {"product_name": "ваза", "description": "ваза"},
            "ковер": {"product_name": "ковер", "description": "ковер"}
        }
    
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
    
    def check_yandex_availability(self) -> bool:
        """Проверить доступность YandexGPT API"""
        return bool(self.yandex_api_key and self.yandex_folder_id)
    
    async def transform_with_yandex(self, query: str) -> Dict[str, Any]:
        """Преобразовать запрос с помощью YandexGPT LLM"""
        try:
            # Подготавливаем запрос к YandexGPT
            prompt = f"{self.system_prompt}\n\nЗАПРОС ПОЛЬЗОВАТЕЛЯ: {query}"
            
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
            
            # Отправляем запрос
            response = requests.post(
                self.yandex_api_url,
                json=payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code != 200:
                logger.error(f"Ошибка YandexGPT API: {response.status_code} - {response.text}")
                return None
            
            result = response.json()
            yandex_response = result["result"]["alternatives"][0]["message"]["text"]
            
            # Парсим JSON ответ
            try:
                json_match = re.search(r'\{.*\}', yandex_response, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    parsed_result = json.loads(json_str)
                    
                    return {
                        "product_name": parsed_result.get("product_name", query),
                        "description": parsed_result.get("description", f"товар {query} для дома и интерьера"),
                        "yandex_response": yandex_response,
                        "method": "yandex_gpt"
                    }
                else:
                    logger.warning(f"Не удалось найти JSON в ответе YandexGPT: {yandex_response}")
                    return None
                    
            except json.JSONDecodeError as e:
                logger.error(f"Ошибка парсинга JSON от YandexGPT: {e}")
                logger.error(f"Ответ: {yandex_response}")
                return None
                
        except Exception as e:
            logger.error(f"Ошибка при обращении к YandexGPT: {e}")
            return None
    
    def transform_with_fallback(self, query: str) -> Dict[str, Any]:
        """Преобразовать запрос с помощью fallback маппингов"""
        query_lower = query.lower().strip()
        
        # Убираем служебные слова "найди", "покажи", "где" и т.д.
        service_words = ["найди", "покажи", "где", "мне нужны", "ищу", "хочу"]
        for word in service_words:
            query_lower = query_lower.replace(word, "").strip()
        
        # Ищем точное совпадение
        if query_lower in self.fallback_mappings:
            mapping = self.fallback_mappings[query_lower]
            return {
                "product_name": mapping["product_name"],
                "description": mapping["description"],
                "yandex_response": None,
                "method": "fallback_mapping"
            }
        
        # Ищем частичное совпадение
        for key, mapping in self.fallback_mappings.items():
            if key in query_lower:
                return {
                    "product_name": mapping["product_name"],
                    "description": mapping["description"],
                    "yandex_response": None,
                    "method": "fallback_partial"
                }
        
        # Общий fallback - берем первое существительное
        words = query_lower.split()
        # Пытаемся найти основное слово
        main_word = query_lower
        
        return {
            "product_name": main_word,
            "description": main_word,
            "yandex_response": None,
            "method": "fallback_general"
        }
    
    async def generate_embedding_for_structured_query(self, structured_query: str) -> List[float]:
        """Генерирует эмбеддинг для структурированного запроса через YandexGPT Embeddings"""
        try:
            logger.info(f"[EMBEDDING] Генерируем YandexGPT эмбединг для: '{structured_query[:100]}...'")
            
            # Проверяем наличие API ключей
            if not self.yandex_api_key or not self.yandex_folder_id:
                raise Exception("YANDEX_GPT_API_KEY или YANDEX_GPT_FOLDER_ID не настроены")
            
            # Вызов YandexGPT Embeddings API
            model_uri = f"emb://{self.yandex_folder_id}/text-search-doc/latest"
            response = requests.post(
                self.embeddings_api_url,
                headers={
                    "Authorization": f"Bearer {self.yandex_api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "modelUri": model_uri,
                    "text": structured_query
                },
                timeout=30,
                proxies={"http": None, "https": None}
            )
            
            if response.status_code == 200:
                data = response.json()
                embedding_vector = data.get("embedding", [])
                
                logger.info(f"[EMBEDDING] YandexGPT эмбединг сгенерирован: размер {len(embedding_vector)}")
                return embedding_vector
            else:
                raise Exception(f"YandexGPT Embeddings API error: {response.status_code} - {response.text}")
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка генерации YandexGPT эмбединга: {e}")
            logger.info(f"[FALLBACK] Используем универсальный сервис...")
            
            # Fallback на универсальный сервис
            embedding_result = await self.embedding_service.generate_embedding(structured_query)
            
            logger.info(f"[EMBEDDING] Fallback эмбединг сгенерирован: {embedding_result.dimensions} измерений")
            return embedding_result.embedding
    
    async def search_with_preprocessing(self, original_query: str, limit: int = 4) -> Dict[str, Any]:
        """Поиск с предобработкой запроса"""
        import time
        start_time = time.time()
        
        logger.info(f"[QUERY] Оригинальный запрос: '{original_query}'")
        
        # Шаг 1: Трансформация запроса через YandexGPT LLM
        if self.check_yandex_availability():
            logger.info(f"[TRANSFORM] Используем YandexGPT для трансформации запроса")
            transform_result = await self.transform_with_yandex(original_query)
            
            if not transform_result:
                logger.warning(f"[TRANSFORM] YandexGPT не смог обработать, используем fallback")
                transform_result = self.transform_with_fallback(original_query)
        else:
            logger.info(f"[TRANSFORM] YandexGPT недоступен, используем fallback")
            transform_result = self.transform_with_fallback(original_query)
        
        product_name = transform_result["product_name"]
        description = transform_result["description"]
        
        # Шаг 2: Создаем структурированный запрос (теперь только название)
        structured_query = product_name
        
        logger.info(f"[TRANSFORM] Упрощенный запрос для поиска: '{structured_query}'")
        
        # Шаг 3: Генерируем эмбеддинг для структурированного запроса
        query_embedding = await self.generate_embedding_for_structured_query(structured_query)
        logger.info(f"[EMBEDDING] Эмбединг запроса размером {len(query_embedding)}")
        
        # Шаг 4: Поиск в Qdrant (берем больше для дедупликации)
        search_data = {
            "vector": query_embedding,
            "limit": limit * 3,  # Берем больше для компенсации дедупликации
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
            logger.info(f"[SUCCESS] Найдено {len(results)} товаров")
            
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
            
            search_time = time.time() - start_time
            
            return {
                'original_query': original_query,
                'product_name': product_name,
                'description': description,
                'structured_query': structured_query,
                'transformation_method': transform_result["method"],
                'results': unique_results,
                'search_time': search_time,
                'results_count': len(unique_results),
                'yandex_response': transform_result.get("yandex_response")
            }
        else:
            logger.error(f"[ERROR] Ошибка поиска в Qdrant: {response.status_code} - {response.text}")
            return {
                'original_query': original_query,
                'error': f"Qdrant error: {response.status_code}",
                'results': [],
                'results_count': 0
            }
    
    def format_search_results(self, result: Dict[str, Any]) -> None:
        """Форматированный вывод результатов поиска"""
        print("\n" + "="*80)
        print("РЕЗУЛЬТАТЫ ПОИСКА С ПРЕДОБРАБОТКОЙ")
        print("="*80)
        
        print(f"\n📝 Оригинальный запрос: '{result['original_query']}'")
        print(f"🏷️  Товар: {result.get('product_name', 'N/A')}")
        print(f"📄 Описание: {result.get('description', 'N/A')}")
        print(f"🔧 Метод трансформации: {result.get('transformation_method', 'N/A')}")
        print(f"⏱️  Время поиска: {result.get('search_time', 0):.3f}с")
        
        results = result.get('results', [])
        if not results:
            print("\n❌ Товары не найдены")
            return
        
        print(f"\n📊 Найдено товаров: {len(results)}")
        print("-" * 80)
        
        for i, item in enumerate(results, 1):
            payload = item.get('payload', {})
            score = item.get('score', 0)
            
            print(f"\n[ТОВАР] #{i}")
            print(f"   ID: {payload.get('product_id', 'N/A')}")
            print(f"   Название: {payload.get('product_name', 'N/A')}")
            print(f"   Схожесть: {score:.4f}")
            print(f"   Текст: {payload.get('chunk_text', 'N/A')[:100]}...")
    
    def load_queries_from_file(self, file_path: str) -> List[str]:
        """Загрузить запросы из файла"""
        try:
            # Проверяем рядом со скриптом
            if not os.path.exists(file_path):
                script_dir = os.path.dirname(os.path.abspath(__file__))
                local_path = os.path.join(script_dir, os.path.basename(file_path))
                if os.path.exists(local_path):
                    file_path = local_path
                    logger.info(f"Файл найден рядом со скриптом: {file_path}")
            
            if not os.path.exists(file_path):
                logger.error(f"Файл не найден: {file_path}")
                return []
            
            with open(file_path, 'r', encoding='utf-8') as f:
                if file_path.endswith('.json'):
                    queries = json.load(f)
                    if isinstance(queries, list):
                        return queries
                    else:
                        logger.error("JSON файл должен содержать массив строк")
                        return []
                else:
                    queries = []
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            queries.append(line)
                    return queries
        except Exception as e:
            logger.error(f"Ошибка загрузки файла {file_path}: {e}")
            return []
    
    def save_results_to_file(self, results: List[Dict[str, Any]], output_file: str, queries: List[str] = None):
        """Сохранить результаты в файл"""
        try:
            os.makedirs(str(RESULTS_DIR), exist_ok=True)
            
            output_path = os.path.join(str(RESULTS_DIR), output_file)
            
            # Упрощенный формат результатов
            simplified_results = []
            
            for result_group in results:
                query = result_group.get("original_query", "")
                query_results = result_group.get("results", [])
                
                # Формируем упрощенную структуру
                simplified_query = {
                    "query": query,
                    "results_count": len(query_results),
                    "results": []
                }
                
                for result in query_results:
                    payload = result.get("payload", {})
                    simplified_query["results"].append({
                        "score": result.get("score", 0),
                        "payload": {
                            "product_id": payload.get("product_id"),
                            "product_name": payload.get("product_name", "")
                        }
                    })
                
                simplified_results.append(simplified_query)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(simplified_results, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Результаты сохранены в файл: {output_path}")
            print(f"\n✅ Результаты сохранены в файл: {output_path}")
            
        except Exception as e:
            logger.error(f"Ошибка сохранения результатов: {e}")
            print(f"❌ Ошибка сохранения результатов: {e}")
    
    async def run_batch_search(self, queries: List[str], limit: int = 4) -> List[Dict[str, Any]]:
        """Выполнить пакетный поиск"""
        all_results = []
        
        logger.info(f"[BATCH] Начинаем обработку {len(queries)} запросов")
        
        for i, query in enumerate(queries, 1):
            logger.info(f"[{i}/{len(queries)}] Обработка: '{query}'")
            
            try:
                result = await self.search_with_preprocessing(query, limit)
                all_results.append(result)
                self.format_search_results(result)
                
                # Пауза между запросами
                if i < len(queries):
                    await asyncio.sleep(0.5)
                    
            except Exception as e:
                logger.error(f"Ошибка обработки запроса '{query}': {e}")
                error_result = {
                    'original_query': query,
                    'error': str(e),
                    'results': [],
                    'results_count': 0
                }
                all_results.append(error_result)
        
        logger.info(f"[BATCH] Обработка завершена")
        return all_results

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Поиск товаров через YandexGPT с предобработкой запроса')
    parser.add_argument('query', nargs='?', help='Текст для поиска')
    parser.add_argument('--limit', type=int, default=4, help='Количество результатов')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--batch', action='store_true', help='Пакетный режим обработки')
    parser.add_argument('--queries-file', default='scripts/sample_queries.json', help='Файл с запросами')
    parser.add_argument('--output-file', help='Файл для сохранения результатов')
    
    args = parser.parse_args()
    
    searcher = YandexGPTSearchWithPreprocessing(qdrant_url=args.qdrant_url)
    
    # Проверяем подключение
    if not searcher.test_connection():
        print("[ERROR] Не удалось подключиться к Qdrant")
        return
    
    # Пакетный режим
    if args.batch:
        logger.info(f"[BATCH] Загружаем запросы из {args.queries_file}")
        
        queries = searcher.load_queries_from_file(args.queries_file)
        if not queries:
            print(f"❌ Не удалось загрузить запросы из файла {args.queries_file}")
            return
        
        print(f"✅ Загружено {len(queries)} запросов")
        
        # Выполняем пакетный поиск
        results = await searcher.run_batch_search(queries, args.limit)
        
        # Сохраняем результаты
        if args.output_file:
            output_file = args.output_file
        else:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"yandex_preprocessing_results_{timestamp}.json"
        
        searcher.save_results_to_file(results, output_file, queries)
        return
    
    # Проверяем наличие запроса
    if not args.query:
        print("[ERROR] Необходимо указать текст для поиска")
        print("Использование:")
        print("  python -m scripts.yandexgpt.search_products_yandex_with_preprocessing \"текст запроса\"")
        print("  python -m scripts.yandexgpt.search_products_yandex_with_preprocessing --batch")
        return
    
    # Выполняем поиск
    result = await searcher.search_with_preprocessing(args.query, args.limit)
    searcher.format_search_results(result)

if __name__ == "__main__":
    asyncio.run(main())

