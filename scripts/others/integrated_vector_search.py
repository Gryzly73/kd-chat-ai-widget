#!/usr/bin/env python3
"""
Интегрированный скрипт для структурного поиска по векторной базе
Объединяет структурное преобразование запросов с поиском в Qdrant
"""

import os
import sys
import json
import re
import logging
import asyncio
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

# Добавить путь к scripts для импорта универсального сервиса
scripts_path = os.path.dirname(__file__)
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

from scripts.core.universal_embedding_service import UniversalEmbeddingService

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
    query_type: str
    semantic_category: str
    confidence: float
    results: List[Dict[str, Any]]
    search_time: float

class IntegratedVectorSearch:
    """Интегрированный поиск с структурным преобразованием"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url
        self.embedding_service = UniversalEmbeddingService()
        
        # Структурные маппинги
        self.template = "Наименование товара - {name}, описание товара - {description}"
        
        self.semantic_mappings = {
            "посуда": {
                "keywords": ["посуда", "тарелка", "блюдо", "салатник", "тортовница", "кружка", "чашка", "сковорода"],
                "context": "столовая посуда сервировка трапеза",
                "category": "посуда"
            },
            "бокалы": {
                "keywords": ["бокал", "фужер", "стакан", "кружка", "чашка"],
                "context": "стеклянная посуда для напитков сервировка",
                "category": "посуда"
            },
            "декор": {
                "keywords": ["декор", "украшение", "интерьер", "украсить", "ваза", "скульптура"],
                "context": "декоративные изделия для интерьера",
                "category": "декор"
            },
            "свечи": {
                "keywords": ["свеча", "подсвечник", "огонь", "диффузор", "аромат"],
                "context": "интерьерные свечи и ароматизаторы для атмосферы",
                "category": "декор"
            },
            "текстиль": {
                "keywords": ["носки", "подушка", "одеяло", "постель", "белье", "ковер"],
                "context": "текстильные изделия для дома",
                "category": "текстиль"
            }
        }
        
        self.context_mappings = {
            "для ужина": "столовая посуда сервировка семейные трапезы",
            "для кухни": "кухонная утварь посуда приготовление",
            "для помещения": "декор интерьер украшение дома",
            "для спальни": "текстиль постельное белье уют комфорт",
            "для гостиной": "декор интерьер украшение",
            "для свадьбы": "подарочные изделия премиум сервировка"
        }
        
        self.attribute_mappings = {
            "красные": "красного цвета",
            "белые": "белого цвета", 
            "большая": "большого размера",
            "маленькая": "маленького размера",
            "теплые": "теплые уютные",
            "электрический": "электрический автоматический",
            "беспроводные": "беспроводные современные",
            "необычный": "необычный уникальный",
            "красивые": "красивые элегантные"
        }

    def classify_query_type(self, query: str) -> str:
        """Классифицировать тип запроса"""
        query_lower = query.lower().strip()
        
        if any(word in query_lower for word in ["подбери", "покажи", "что", "докупить", "нужна"]):
            return "contextual_search"
        
        if any(word in query_lower for word in ["посуда", "товары", "вещи", "что-нибудь"]):
            return "category_search"
        
        if any(word in query_lower for word in ["теплые", "электрический", "беспроводные", "большая"]):
            return "functional_search"
        
        if len(query_lower.split()) <= 3 and not any(word in query_lower for word in ["для", "с", "в"]):
            return "specific_product"
        
        return "general_search"

    def detect_semantic_category(self, query: str) -> str:
        """Определить семантическую категорию запроса"""
        query_lower = query.lower()
        
        for category, mapping in self.semantic_mappings.items():
            for keyword in mapping["keywords"]:
                if keyword in query_lower:
                    return mapping["category"]
        
        return "общие товары"

    def transform_query_to_structure(self, original_query: str) -> Dict[str, str]:
        """Преобразовать запрос в структурированный формат"""
        query_lower = original_query.lower().strip()
        query_type = self.classify_query_type(original_query)
        semantic_category = self.detect_semantic_category(original_query)
        
        # Извлекаем компоненты
        if query_type == "specific_product":
            product_name, description = self._extract_specific_product(query_lower)
        elif query_type == "category_search":
            product_name, description = self._extract_category_search(query_lower)
        elif query_type == "contextual_search":
            product_name, description = self._extract_contextual_search(query_lower)
        elif query_type == "functional_search":
            product_name, description = self._extract_functional_search(query_lower)
        else:
            product_name, description = self._extract_general_search(query_lower, semantic_category)
        
        # Создаем структурированный запрос
        structured_query = self.template.format(name=product_name, description=description)
        
        return {
            "structured_query": structured_query,
            "query_type": query_type,
            "semantic_category": semantic_category,
            "product_name": product_name,
            "description": description
        }

    def _extract_specific_product(self, query: str) -> tuple:
        """Извлечь компоненты для конкретного товара"""
        # Ищем атрибуты
        attributes = []
        for attr, desc in self.attribute_mappings.items():
            if attr in query:
                attributes.append(desc)
                query = query.replace(attr, "").strip()
        
        product_name = query.strip()
        
        # Определяем семантическое описание
        description_parts = []
        if attributes:
            description_parts.extend(attributes)
        
        # Добавляем семантическое описание
        semantic_category = self.detect_semantic_category(query)
        if semantic_category != "общие товары":
            for category, mapping in self.semantic_mappings.items():
                if mapping["category"] == semantic_category:
                    for keyword in mapping["keywords"]:
                        if keyword in query:
                            description_parts.append(mapping["context"])
                            break
                    break
        
        if not description_parts:
            description_parts.append(f"товар {product_name}")
        
        description_parts.append("для дома и интерьера")
        
        return product_name, " ".join(description_parts)

    def _extract_category_search(self, query: str) -> tuple:
        """Извлечь компоненты для поиска по категории"""
        category = "товары"
        for cat, mapping in self.semantic_mappings.items():
            for keyword in mapping["keywords"]:
                if keyword in query:
                    category = keyword
                    break
            if category != "товары":
                break
        
        context = ""
        for ctx_key, ctx_value in self.context_mappings.items():
            if ctx_key in query:
                context = ctx_value
                break
        
        if not context:
            context = "для дома и интерьера"
        
        return category, f"{category} {context}"

    def _extract_contextual_search(self, query: str) -> tuple:
        """Извлечь компоненты для контекстного поиска"""
        intent = "товары"
        if "подбери" in query:
            intent = "подбор товаров"
        elif "покажи" in query:
            intent = "показ товаров"
        elif "докупить" in query:
            intent = "дополнительные товары"
        elif "нужна" in query:
            intent = "необходимые товары"
        
        context = ""
        for ctx_key, ctx_value in self.context_mappings.items():
            if ctx_key in query:
                context = ctx_value
                break
        
        if not context:
            context = "для дома и интерьера"
        
        return intent, f"{intent} {context}"

    def _extract_functional_search(self, query: str) -> tuple:
        """Извлечь компоненты для функционального поиска"""
        functions = []
        for attr, desc in self.attribute_mappings.items():
            if attr in query:
                functions.append(desc)
                query = query.replace(attr, "").strip()
        
        product_name = query.strip()
        
        description_parts = functions.copy()
        description_parts.append(f"товар {product_name}")
        description_parts.append("для дома и интерьера")
        
        return product_name, " ".join(description_parts)

    def _extract_general_search(self, query: str, semantic_category: str) -> tuple:
        """Извлечь компоненты для общего поиска"""
        if semantic_category != "общие товары":
            for category, mapping in self.semantic_mappings.items():
                if mapping["category"] == semantic_category:
                    for keyword in mapping["keywords"]:
                        if keyword in query:
                            return keyword, mapping["context"]
        
        return query, f"товар {query} для дома и интерьера"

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
            import requests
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

    async def search_with_structure(self, original_query: str, limit: int = 5) -> SearchResult:
        """Выполнить поиск с структурным преобразованием"""
        import time
        start_time = time.time()
        
        # Преобразуем запрос
        query_info = self.transform_query_to_structure(original_query)
        
        # Выполняем поиск
        results = await self.search_in_qdrant(query_info["structured_query"], limit)
        
        search_time = time.time() - start_time
        
        return SearchResult(
            original_query=original_query,
            structured_query=query_info["structured_query"],
            query_type=query_info["query_type"],
            semantic_category=query_info["semantic_category"],
            confidence=0.8,  # Простая эвристика
            results=results,
            search_time=search_time
        )

    def print_search_result(self, result: SearchResult):
        """Вывести результат поиска"""
        print(f"\n🔍 РЕЗУЛЬТАТ ПОИСКА")
        print("=" * 60)
        print(f"Исходный запрос: '{result.original_query}'")
        print(f"Структурированный: '{result.structured_query}'")
        print(f"Тип: {result.query_type} | Категория: {result.semantic_category}")
        print(f"Время поиска: {result.search_time:.3f}с")
        print(f"Найдено результатов: {len(result.results)}")
        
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
        
        for query in queries:
            result = await self.search_with_structure(query, limit)
            results.append(result)
            self.print_search_result(result)
        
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
                    "search_version": "integrated_v1.0",
                    "qdrant_url": self.qdrant_url
                },
                "results": []
            }
            
            for result in results:
                export_data["results"].append({
                    "original_query": result.original_query,
                    "structured_query": result.structured_query,
                    "query_type": result.query_type,
                    "semantic_category": result.semantic_category,
                    "confidence": result.confidence,
                    "search_time": result.search_time,
                    "results_count": len(result.results),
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
    print("🔍 ИНТЕГРИРОВАННЫЙ ПОИСК С СТРУКТУРНЫМ ПРЕОБРАЗОВАНИЕМ")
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
    
    # Создаем интегрированный поиск
    searcher = IntegratedVectorSearch()
    
    # Обрабатываем первые 5 запросов для демонстрации
    demo_queries = queries[:5]
    print(f"\n🚀 Начинаем поиск для {len(demo_queries)} запросов...")
    
    results = await searcher.process_batch_queries(demo_queries, limit=3)
    
    # Сохраняем результаты
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f"integrated_search_results_{timestamp}.json"
    
    searcher.save_batch_results(results, output_file)
    
    print(f"\n🎯 ПОИСК ЗАВЕРШЕН!")
    print(f"Всего обработано: {len(results)} запросов")
    print(f"Результаты сохранены в: results/{output_file}")

if __name__ == "__main__":
    asyncio.run(main())
