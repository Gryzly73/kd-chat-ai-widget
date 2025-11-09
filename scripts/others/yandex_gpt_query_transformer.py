#!/usr/bin/env python3
"""
Скрипт структурного преобразования запросов с использованием YandexGPT
Версия 3.0 - Интеллектуальное преобразование через LLM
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
class QueryAnalysis:
    """Результат анализа запроса"""
    original_query: str
    product_name: str
    description: str
    structured_query: str
    confidence: float
    method: str
    yandex_response: Optional[str] = None

class YandexGPTQueryTransformer:
    """Преобразователь запросов с использованием YandexGPT"""
    
    def __init__(self):
        self.template = "Наименование товара - {name}, описание товара - {description}"
        self.embedding_service = UniversalEmbeddingService()
        
        # Настройки YandexGPT
        self.yandex_api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.yandex_folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.yandex_api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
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

ПРИМЕРЫ:
Запрос: "носок" → product_name: "носки", description: "теплые домашние носки для комфорта и уюта"
Запрос: "посуда для ужина" → product_name: "столовая посуда", description: "сервиз для семейных трапез и торжественных ужинов"
Запрос: "плет" → product_name: "плетеные изделия", description: "декоративные корзины и изделия из натуральных материалов"

ОТВЕТ В ФОРМАТЕ JSON:
{
  "product_name": "название товара",
  "description": "подробное описание товара с характеристиками и назначением"
}"""

        # Fallback маппинги для случаев, когда YandexGPT недоступен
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

    async def transform_query(self, original_query: str) -> QueryAnalysis:
        """Преобразовать запрос в структурированный формат"""
        try:
            # Сначала пробуем YandexGPT
            if self.check_yandex_availability():
                logger.info(f"Используем YandexGPT для запроса: '{original_query}'")
                yandex_result = await self.transform_with_yandex(original_query)
                
                if yandex_result:
                    structured_query = self.template.format(
                        name=yandex_result["product_name"],
                        description=yandex_result["description"]
                    )
                    
                    return QueryAnalysis(
                        original_query=original_query,
                        product_name=yandex_result["product_name"],
                        description=yandex_result["description"],
                        structured_query=structured_query,
                        confidence=0.9,  # Высокая уверенность для YandexGPT
                        method=yandex_result["method"],
                        yandex_response=yandex_result["yandex_response"]
                    )
                else:
                    logger.warning(f"YandexGPT не смог обработать запрос '{original_query}', используем fallback")
            
            # Fallback к локальным маппингам
            logger.info(f"Используем fallback для запроса: '{original_query}'")
            fallback_result = self.transform_with_fallback(original_query)
            
            structured_query = self.template.format(
                name=fallback_result["product_name"],
                description=fallback_result["description"]
            )
            
            return QueryAnalysis(
                original_query=original_query,
                product_name=fallback_result["product_name"],
                description=fallback_result["description"],
                structured_query=structured_query,
                confidence=0.6,  # Средняя уверенность для fallback
                method=fallback_result["method"],
                yandex_response=fallback_result["yandex_response"]
            )
            
        except Exception as e:
            logger.error(f"Ошибка преобразования запроса '{original_query}': {e}")
            
            # Экстренный fallback
            structured_query = self.template.format(name=original_query, description=f"товар {original_query} для дома и интерьера")
            
            return QueryAnalysis(
                original_query=original_query,
                product_name=original_query,
                description=f"товар {original_query} для дома и интерьера",
                structured_query=structured_query,
                confidence=0.3,
                method="emergency_fallback",
                yandex_response=None
            )

    async def process_batch_queries(self, queries: List[str]) -> List[QueryAnalysis]:
        """Обработать пакет запросов"""
        results = []
        
        for i, query in enumerate(queries, 1):
            logger.info(f"Обрабатываем запрос {i}/{len(queries)}: '{query}'")
            analysis = await self.transform_query(query)
            results.append(analysis)
            
            # Небольшая пауза между запросами к API
            if i < len(queries):
                await asyncio.sleep(0.5)
        
        return results

    def save_results(self, results: List[QueryAnalysis], output_file: str):
        """Сохранить результаты в файл"""
        try:
            # Создаем папку results если её нет
            results_dir = str(RESULTS_DIR)
            if not os.path.exists(results_dir):
                os.makedirs(results_dir)
            
            output_path = os.path.join(results_dir, output_file)
            
            # Подготавливаем данные для сохранения
            export_data = {
                "metadata": {
                    "total_queries": len(results),
                    "transformer_version": "3.0_yandex_gpt",
                    "template": self.template,
                    "yandex_available": self.check_yandex_availability()
                },
                "results": []
            }
            
            for analysis in results:
                export_data["results"].append({
                    "original_query": analysis.original_query,
                    "product_name": analysis.product_name,
                    "description": analysis.description,
                    "structured_query": analysis.structured_query,
                    "confidence": analysis.confidence,
                    "method": analysis.method,
                    "yandex_response": analysis.yandex_response
                })
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Результаты сохранены в файл: {output_path}")
            print(f"\n✅ Результаты сохранены в файл: {output_path}")
            
        except Exception as e:
            logger.error(f"Ошибка сохранения результатов: {e}")
            print(f"❌ Ошибка сохранения результатов: {e}")

    def print_analysis_summary(self, results: List[QueryAnalysis]):
        """Вывести сводку анализа"""
        print(f"\n📊 СВОДКА АНАЛИЗА ЗАПРОСОВ (Версия 3.0 - YandexGPT)")
        print("=" * 60)
        
        # Статистика по методам
        method_counts = {}
        for result in results:
            method_counts[result.method] = method_counts.get(result.method, 0) + 1
        
        print(f"Всего запросов: {len(results)}")
        print(f"Методы обработки:")
        for method, count in method_counts.items():
            print(f"  {method}: {count}")
        
        # Средняя уверенность
        avg_confidence = sum(r.confidence for r in results) / len(results)
        print(f"Средняя уверенность: {avg_confidence:.2f}")
        
        # Статус YandexGPT
        yandex_available = self.check_yandex_availability()
        print(f"YandexGPT доступен: {'✅ Да' if yandex_available else '❌ Нет'}")
        
        print("\n📋 ПРИМЕРЫ ПРЕОБРАЗОВАНИЯ:")
        print("-" * 60)
        
        # Показываем несколько примеров
        for i, result in enumerate(results[:8]):
            print(f"\n{i+1}. Исходный: '{result.original_query}'")
            print(f"   Метод: {result.method} | Уверенность: {result.confidence:.2f}")
            print(f"   Товар: {result.product_name}")
            print(f"   Описание: {result.description}")
            print(f"   Структурированный: '{result.structured_query}'")
            
            if result.yandex_response:
                print(f"   Ответ YandexGPT: {result.yandex_response[:100]}...")

async def main():
    """Главная функция"""
    print("🧠 СТРУКТУРНОЕ ПРЕОБРАЗОВАНИЕ С YANDEXGPT v3.0")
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
    
    # Создаем трансформер с YandexGPT
    transformer = YandexGPTQueryTransformer()
    
    # Проверяем доступность YandexGPT
    if transformer.check_yandex_availability():
        print("✅ YandexGPT API доступен")
    else:
        print("⚠️ YandexGPT API недоступен, будет использован fallback")
        print("   Убедитесь, что YANDEX_GPT_API_KEY и YANDEX_GPT_FOLDER_ID установлены в .env")
    
    # Обрабатываем запросы
    print(f"\n🚀 Начинаем обработку запросов...")
    results = await transformer.process_batch_queries(queries)
    
    # Выводим сводку
    transformer.print_analysis_summary(results)
    
    # Сохраняем результаты
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f"yandex_gpt_transformation_results_{timestamp}.json"
    
    transformer.save_results(results, output_file)
    
    print(f"\n🎯 ОБРАБОТКА ЗАВЕРШЕНА!")
    print(f"Всего обработано: {len(results)} запросов")
    print(f"Результаты сохранены в: results/{output_file}")

if __name__ == "__main__":
    asyncio.run(main())
