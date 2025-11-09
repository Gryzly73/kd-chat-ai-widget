#!/usr/bin/env python3
"""
Интегрированный поиск с YandexGPT структурным преобразованием
Версия 4.0 - Полная интеграция YandexGPT + Qdrant поиск
"""

import os
import sys
import json
import re
import logging
import asyncio
import requests
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

# Добавить путь к scripts для импорта универсального сервиса
scripts_path = os.path.dirname(__file__)
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

from scripts.core.universal_embedding_service import UniversalEmbeddingService
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    """Результат поиска"""
    original_query: str
    structured_query: str
    product_name: str
    description: str
    confidence: float
    method: str
    results: List[Dict[str, Any]]
    search_time: float
    yandex_response: Optional[str] = None

class YandexGPTIntegratedSearch:
    """Интегрированный поиск с YandexGPT структурным преобразованием"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url
        self.embedding_service = UniversalEmbeddingService()
        
        # Настройки YandexGPT
        self.yandex_api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.yandex_folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.yandex_api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        # Структурный шаблон
        self.template = "Наименование товара - {name}, описание товара - {description}"
        
        # Промт для YandexGPT
        self.system_prompt = """Ты - эксперт по анализу пользовательских запросов для интернет-магазина товаров для дома и интерьера.

ТВОЯ ЗАДАЧА:
На основе запроса пользователя определи:
1. Название товара (product_name) - конкретный товар, который хочет приобрести пользователь
2. Описание товара (description) - характеристики, назначение и контекст использования товара

ПРАВИЛА:
- Если запрос короткий (1-2 слова), расширь его до полного понимания
- Если запрос содержит опечатки, исправь их
- Если запрос неконкретный, определи наиболее вероятный товар
- Учитывай контекст использования (для кухни, спальни, гостиной и т.д.)
- Используй маркетинговый стиль описаний
- Если товар не относится к дому/интерьеру, адаптируй к ближайшей категории

ПРИМЕРЫ:
Запрос: "носок" → product_name: "носки", description: "теплые домашние носки для комфорта и уюта"
Запрос: "посуда для ужина" → product_name: "столовая посуда", description: "сервиз для семейных трапез и торжественных ужинов"
Запрос: "плет" → product_name: "плетеные изделия", description: "декоративные корзины и изделия из натуральных материалов"
Запрос: "красные кроссовки Nike" → product_name: "подарочные товары", description: "стильные аксессуары и декор для дома в качестве подарка"

ОТВЕТ В ФОРМАТЕ JSON:
{
  "product_name": "название товара",
  "description": "подробное описание товара с характеристиками и назначением"
}"""

        # Fallback маппинги
        self.fallback_mappings = {
            "носок": {"product_name": "носки", "description": "теплые домашние носки для комфорта и уюта"},
            "носки": {"product_name": "носки", "description": "теплые домашние носки для комфорта и уюта"},
            "посуда": {"product_name": "посуда", "description": "столовая посуда для сервировки и трапез"},
            "сковорода": {"product_name": "сковорода", "description": "кухонная сковорода для приготовления пищи"},
            "плет": {"product_name": "плетеные изделия", "description": "декоративные корзины и изделия из натуральных материалов"},
            "плеттт": {"product_name": "плетеные изделия", "description": "декоративные корзины и изделия из натуральных материалов"},
            "свечи": {"product_name": "свечи", "description": "интерьерные свечи для создания атмосферы"},
            "ваза": {"product_name": "ваза", "description": "декоративная ваза для цветов и интерьера"},
            "ковер": {"product_name": "ковер", "description": "напольный ковер для украшения интерьера"}
        }

    def check_yandex_availability(self) -> bool:
        """Проверить доступность YandexGPT API"""
        return bool(self.yandex_api_key and self.yandex_folder_id)

    async def transform_with_yandex(self, query: str) -> Dict[str, Any]:
        """Преобразовать запрос с помощью YandexGPT"""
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
                # Извлекаем JSON из ответа (может быть обернут в текст)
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
        
        # Общий fallback
        return {
            "product_name": query,
            "description": f"товар {query} для дома и интерьера",
            "yandex_response": None,
            "method": "fallback_general"
        }

    async def search_in_qdrant(self, structured_query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Поиск в Qdrant с использованием структурированного запроса"""
        try:
            # Генерируем эмбеддинг для структурированного запроса
            embedding_result = await self.embedding_service.generate_embedding(structured_query)
            
            if not embedding_result.embedding:
                logger.error(f"Ошибка генерации эмбеддинга: {embedding_result.error}")
                return []
            
            # Подготавливаем запрос к Qdrant
            search_payload = {
                "vector": embedding_result.embedding,
                "limit": limit,
                "with_payload": True,
                "with_vector": False
            }
            
            # Выполняем поиск
            response = requests.post(
                f"{self.qdrant_url}/collections/product_embeddings/points/search",
                json=search_payload,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code != 200:
                logger.error(f"Ошибка поиска в Qdrant: {response.status_code}")
                return []
            
            search_results = response.json()
            results = search_results.get("result", [])
            
            # Форматируем результаты
            formatted_results = []
            for result in results:
                payload = result.get("payload", {})
                formatted_results.append({
                    "id": result.get("id"),
                    "score": result.get("score"),
                    "product_name": payload.get("product_name", "N/A"),
                    "chunk_text": payload.get("chunk_text", "N/A"),
                    "embedding_type": payload.get("embedding_type", "N/A")
                })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Ошибка поиска в Qdrant: {e}")
            return []

    async def search_with_yandex_structure(self, original_query: str, limit: int = 5) -> SearchResult:
        """Выполнить поиск с YandexGPT структурным преобразованием"""
        import time
        start_time = time.time()
        
        # Преобразуем запрос с помощью YandexGPT или fallback
        if self.check_yandex_availability():
            logger.info(f"Используем YandexGPT для запроса: '{original_query}'")
            transform_result = await self.transform_with_yandex(original_query)
            
            if not transform_result:
                logger.warning(f"YandexGPT не смог обработать запрос '{original_query}', используем fallback")
                transform_result = self.transform_with_fallback(original_query)
        else:
            logger.info(f"YandexGPT недоступен, используем fallback для запроса: '{original_query}'")
            transform_result = self.transform_with_fallback(original_query)
        
        # Создаем структурированный запрос
        structured_query = self.template.format(
            name=transform_result["product_name"],
            description=transform_result["description"]
        )
        
        # Выполняем поиск в Qdrant
        results = await self.search_in_qdrant(structured_query, limit)
        
        search_time = time.time() - start_time
        
        return SearchResult(
            original_query=original_query,
            structured_query=structured_query,
            product_name=transform_result["product_name"],
            description=transform_result["description"],
            confidence=0.9 if transform_result["method"] == "yandex_gpt" else 0.6,
            method=transform_result["method"],
            results=results,
            search_time=search_time,
            yandex_response=transform_result.get("yandex_response")
        )

    def print_search_result(self, result: SearchResult):
        """Вывести результат поиска"""
        print(f"\n🔍 РЕЗУЛЬТАТ ПОИСКА")
        print("=" * 60)
        print(f"Исходный запрос: '{result.original_query}'")
        print(f"Структурированный: '{result.structured_query}'")
        print(f"Товар: {result.product_name}")
        print(f"Описание: {result.description}")
        print(f"Метод: {result.method} | Уверенность: {result.confidence:.2f}")
        print(f"Время поиска: {result.search_time:.3f}с")
        print(f"Найдено результатов: {len(result.results)}")
        
        if result.yandex_response:
            print(f"Ответ YandexGPT: {result.yandex_response[:100]}...")
        
        if result.results:
            print(f"\n📋 НАЙДЕННЫЕ ТОВАРЫ:")
            print("-" * 60)
            for i, item in enumerate(result.results, 1):
                print(f"{i}. {item['product_name']} (ID: {item['id']})")
                print(f"   Релевантность: {item['score']:.3f}")
                print(f"   Тип эмбеддинга: {item['embedding_type']}")
                # Показываем первые 100 символов описания
                description = item['chunk_text'][:100] + "..." if len(item['chunk_text']) > 100 else item['chunk_text']
                print(f"   Описание: {description}")
                print()

    async def process_batch_queries(self, queries: List[str], limit: int = 3) -> List[SearchResult]:
        """Обработать пакет запросов"""
        results = []
        
        for i, query in enumerate(queries, 1):
            logger.info(f"Обрабатываем запрос {i}/{len(queries)}: '{query}'")
            result = await self.search_with_yandex_structure(query, limit)
            results.append(result)
            self.print_search_result(result)
            
            # Небольшая пауза между запросами к API
            if i < len(queries):
                await asyncio.sleep(0.5)
        
        return results

    def save_batch_results(self, results: List[SearchResult], output_file: str):
        """Сохранить результаты пакетного поиска"""
        try:
            results_dir = str(RESULTS_DIR)
            if not os.path.exists(results_dir):
                os.makedirs(results_dir)
            
            output_path = os.path.join(results_dir, output_file)
            
            export_data = {
                "metadata": {
                    "total_queries": len(results),
                    "search_version": "4.0_yandex_gpt_integrated",
                    "qdrant_url": self.qdrant_url,
                    "yandex_available": self.check_yandex_availability()
                },
                "results": []
            }
            
            for result in results:
                export_data["results"].append({
                    "original_query": result.original_query,
                    "structured_query": result.structured_query,
                    "product_name": result.product_name,
                    "description": result.description,
                    "confidence": result.confidence,
                    "method": result.method,
                    "search_time": result.search_time,
                    "results_count": len(result.results),
                    "yandex_response": result.yandex_response,
                    "results": result.results
                })
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Результаты сохранены в файл: {output_path}")
            print(f"\n✅ Результаты сохранены в файл: {output_path}")
            
        except Exception as e:
            logger.error(f"Ошибка сохранения результатов: {e}")
            print(f"❌ Ошибка сохранения результатов: {e}")

async def main():
    """Главная функция"""
    print("🧠 ИНТЕГРИРОВАННЫЙ ПОИСК С YANDEXGPT v4.0")
    print("=" * 60)
    
    # Загружаем запросы из файла
    queries_file = "scripts/sample_queries.json"
    
    if not os.path.exists(queries_file):
        print(f"❌ Файл с запросами не найден: {queries_file}")
        return
    
    try:
        with open(queries_file, 'r', encoding='utf-8') as f:
            queries = json.load(f)
        
        print(f"✅ Загружено {len(queries)} запросов из {queries_file}")
        
    except Exception as e:
        print(f"❌ Ошибка загрузки файла: {e}")
        return
    
    # Создаем интегрированный поиск с YandexGPT
    searcher = YandexGPTIntegratedSearch()
    
    # Проверяем доступность YandexGPT
    if searcher.check_yandex_availability():
        print("✅ YandexGPT API доступен")
    else:
        print("⚠️ YandexGPT API недоступен, будет использован fallback")
        print("   Убедитесь, что YANDEX_GPT_API_KEY и YANDEX_GPT_FOLDER_ID установлены в .env")
    
    # Обрабатываем первые 5 запросов для демонстрации
    demo_queries = queries[:5]
    print(f"\n🚀 Начинаем поиск для {len(demo_queries)} запросов...")
    
    results = await searcher.process_batch_queries(demo_queries, limit=3)
    
    # Сохраняем результаты
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f"yandex_gpt_integrated_search_results_{timestamp}.json"
    
    searcher.save_batch_results(results, output_file)
    
    print(f"\n🎯 ПОИСК ЗАВЕРШЕН!")
    print(f"Всего обработано: {len(results)} запросов")
    print(f"Результаты сохранены в: results/{output_file}")

if __name__ == "__main__":
    asyncio.run(main())
