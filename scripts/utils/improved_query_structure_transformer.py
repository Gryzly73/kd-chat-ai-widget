#!/usr/bin/env python3
"""
Улучшенный скрипт для структурного преобразования пользовательских запросов
Версия 2.0 с улучшенной обработкой коротких запросов и контекстным пониманием
"""

import os
import sys
import json
import re
import logging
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
class QueryAnalysis:
    """Результат анализа запроса"""
    original_query: str
    query_type: str
    product_name: str
    description: str
    structured_query: str
    confidence: float
    semantic_category: str

class ImprovedQueryStructureTransformer:
    """Улучшенный преобразователь запросов в структурированный формат"""
    
    def __init__(self):
        self.template = "Наименование товара - {name}, описание товара - {description}"
        self.embedding_service = UniversalEmbeddingService()
        
        # Расширенные маппинги для лучшего понимания контекста
        self.semantic_mappings = {
            # Посуда и сервировка
            "посуда": {
                "keywords": ["посуда", "тарелка", "блюдо", "салатник", "тортовница", "кружка", "чашка"],
                "context": "столовая посуда сервировка трапеза",
                "category": "посуда"
            },
            "бокалы": {
                "keywords": ["бокал", "фужер", "стакан", "кружка", "чашка"],
                "context": "стеклянная посуда для напитков сервировка",
                "category": "посуда"
            },
            "сервиз": {
                "keywords": ["сервиз", "набор", "комплект"],
                "context": "столовый сервиз для сервировки",
                "category": "посуда"
            },
            
            # Декор и интерьер
            "декор": {
                "keywords": ["декор", "украшение", "интерьер", "украсить"],
                "context": "декоративные изделия для интерьера",
                "category": "декор"
            },
            "ваза": {
                "keywords": ["ваза", "горшок", "сосуд"],
                "context": "декоративная ваза для цветов",
                "category": "декор"
            },
            "свечи": {
                "keywords": ["свеча", "подсвечник", "огонь"],
                "context": "интерьерные свечи для атмосферы",
                "category": "декор"
            },
            "диффузор": {
                "keywords": ["диффузор", "аромат", "запах"],
                "context": "ароматический диффузор для дома",
                "category": "декор"
            },
            
            # Текстиль и спальня
            "текстиль": {
                "keywords": ["носки", "подушка", "одеяло", "постель", "белье"],
                "context": "текстильные изделия для спальни",
                "category": "текстиль"
            },
            "спальня": {
                "keywords": ["спальня", "сон", "кровать", "матрас"],
                "context": "товары для спальни и сна",
                "category": "текстиль"
            },
            
            # Ковры и напольные покрытия
            "ковер": {
                "keywords": ["ковер", "коврик", "покрытие"],
                "context": "напольный ковер для интерьера",
                "category": "текстиль"
            },
            
            # Подарки и сувениры
            "подарок": {
                "keywords": ["подарок", "сувенир", "подарить"],
                "context": "подарочные изделия премиум качества",
                "category": "подарки"
            },
            "скульптура": {
                "keywords": ["скульптура", "статуэтка", "фигурка"],
                "context": "декоративная скульптура для интерьера",
                "category": "декор"
            }
        }
        
        # Контекстные маппинги
        self.context_mappings = {
            "для ужина": "столовая посуда сервировка семейные трапезы",
            "для кухни": "кухонная утварь посуда приготовление",
            "для помещения": "декор интерьер украшение дома",
            "для спальни": "текстиль постельное белье уют комфорт",
            "для гостиной": "декор интерьер украшение",
            "для свадьбы": "подарочные изделия премиум сервировка",
            "для подарка": "подарочные изделия премиум качества"
        }
        
        # Атрибуты товаров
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
        
        # Проверяем на контекстные запросы
        if any(word in query_lower for word in ["подбери", "покажи", "что", "докупить", "нужна"]):
            return "contextual_search"
        
        # Проверяем на категорийные запросы
        if any(word in query_lower for word in ["посуда", "товары", "вещи", "что-нибудь"]):
            return "category_search"
        
        # Проверяем на функциональные запросы
        if any(word in query_lower for word in ["теплые", "электрический", "беспроводные", "большая"]):
            return "functional_search"
        
        # Проверяем на конкретные товары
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

    def extract_query_components(self, query: str, query_type: str) -> Dict[str, str]:
        """Извлечь компоненты запроса"""
        query_lower = query.lower().strip()
        
        if query_type == "specific_product":
            return self._extract_specific_product(query_lower)
        elif query_type == "category_search":
            return self._extract_category_search(query_lower)
        elif query_type == "contextual_search":
            return self._extract_contextual_search(query_lower)
        elif query_type == "functional_search":
            return self._extract_functional_search(query_lower)
        else:
            return self._extract_general_search(query_lower)

    def _extract_specific_product(self, query: str) -> Dict[str, str]:
        """Извлечь компоненты для конкретного товара"""
        # Ищем атрибуты
        attributes = []
        for attr, desc in self.attribute_mappings.items():
            if attr in query:
                attributes.append(desc)
                query = query.replace(attr, "").strip()
        
        # Определяем основной товар
        product_name = query.strip()
        
        # Определяем семантическую категорию
        semantic_category = self.detect_semantic_category(query)
        
        # Создаем описание
        description_parts = []
        
        # Добавляем атрибуты
        if attributes:
            description_parts.extend(attributes)
        
        # Добавляем семантическое описание
        if semantic_category in ["посуда", "декор", "текстиль", "подарки"]:
            for category, mapping in self.semantic_mappings.items():
                if mapping["category"] == semantic_category:
                    for keyword in mapping["keywords"]:
                        if keyword in query:
                            description_parts.append(mapping["context"])
                            break
                    break
        
        # Добавляем общий контекст
        if not description_parts:
            description_parts.append(f"товар {product_name}")
        
        description_parts.append("для дома и интерьера")
        
        return {
            "product_name": product_name,
            "description": " ".join(description_parts),
            "semantic_category": semantic_category
        }

    def _extract_category_search(self, query: str) -> Dict[str, str]:
        """Извлечь компоненты для поиска по категории"""
        # Определяем категорию
        category = "товары"
        for cat, mapping in self.semantic_mappings.items():
            for keyword in mapping["keywords"]:
                if keyword in query:
                    category = keyword
                    break
            if category != "товары":
                break
        
        # Ищем контекст
        context = ""
        for ctx_key, ctx_value in self.context_mappings.items():
            if ctx_key in query:
                context = ctx_value
                break
        
        if not context:
            context = "для дома и интерьера"
        
        return {
            "product_name": category,
            "description": f"{category} {context}",
            "semantic_category": self.detect_semantic_category(query)
        }

    def _extract_contextual_search(self, query: str) -> Dict[str, str]:
        """Извлечь компоненты для контекстного поиска"""
        # Определяем намерение
        intent = "товары"
        if "подбери" in query:
            intent = "подбор товаров"
        elif "покажи" in query:
            intent = "показ товаров"
        elif "докупить" in query:
            intent = "дополнительные товары"
        elif "нужна" in query:
            intent = "необходимые товары"
        
        # Ищем контекст
        context = ""
        for ctx_key, ctx_value in self.context_mappings.items():
            if ctx_key in query:
                context = ctx_value
                break
        
        if not context:
            context = "для дома и интерьера"
        
        return {
            "product_name": intent,
            "description": f"{intent} {context}",
            "semantic_category": self.detect_semantic_category(query)
        }

    def _extract_functional_search(self, query: str) -> Dict[str, str]:
        """Извлечь компоненты для функционального поиска"""
        # Ищем функциональные атрибуты
        functions = []
        for attr, desc in self.attribute_mappings.items():
            if attr in query:
                functions.append(desc)
                query = query.replace(attr, "").strip()
        
        # Определяем основной товар
        product_name = query.strip()
        
        description_parts = functions.copy()
        description_parts.append(f"товар {product_name}")
        description_parts.append("для дома и интерьера")
        
        return {
            "product_name": product_name,
            "description": " ".join(description_parts),
            "semantic_category": self.detect_semantic_category(query)
        }

    def _extract_general_search(self, query: str) -> Dict[str, str]:
        """Извлечь компоненты для общего поиска"""
        semantic_category = self.detect_semantic_category(query)
        
        return {
            "product_name": query,
            "description": f"товар {query} для дома и интерьера",
            "semantic_category": semantic_category
        }

    def create_structured_query(self, components: Dict[str, str]) -> str:
        """Создать структурированный запрос"""
        name = components.get("product_name", "товар")
        description = components.get("description", "для дома и интерьера")
        
        return self.template.format(name=name, description=description)

    def transform_query(self, original_query: str) -> QueryAnalysis:
        """Преобразовать запрос в структурированный формат"""
        try:
            # Классифицируем запрос
            query_type = self.classify_query_type(original_query)
            
            # Извлекаем компоненты
            components = self.extract_query_components(original_query, query_type)
            
            # Создаем структурированный запрос
            structured_query = self.create_structured_query(components)
            
            # Вычисляем уверенность
            confidence = self._calculate_confidence(original_query, query_type, components)
            
            return QueryAnalysis(
                original_query=original_query,
                query_type=query_type,
                product_name=components["product_name"],
                description=components["description"],
                structured_query=structured_query,
                confidence=confidence,
                semantic_category=components.get("semantic_category", "общие товары")
            )
            
        except Exception as e:
            logger.error(f"Ошибка преобразования запроса '{original_query}': {e}")
            return QueryAnalysis(
                original_query=original_query,
                query_type="error",
                product_name=original_query,
                description="товар для дома и интерьера",
                structured_query=self.template.format(name=original_query, description="товар для дома и интерьера"),
                confidence=0.0,
                semantic_category="общие товары"
            )

    def _calculate_confidence(self, original_query: str, query_type: str, components: Dict[str, str]) -> float:
        """Вычислить уверенность в преобразовании"""
        confidence = 0.5  # базовая уверенность
        
        # Бонус за точное соответствие паттернам
        if query_type != "general_search":
            confidence += 0.2
        
        # Бонус за наличие атрибутов
        if any(attr in original_query.lower() for attr in self.attribute_mappings.keys()):
            confidence += 0.1
        
        # Бонус за контекст
        if any(ctx in original_query.lower() for ctx in self.context_mappings.keys()):
            confidence += 0.1
        
        # Бонус за семантическую категорию
        if components.get("semantic_category") != "общие товары":
            confidence += 0.1
        
        # Бонус за длину запроса
        if len(original_query.split()) > 2:
            confidence += 0.1
        
        return min(confidence, 1.0)

    def process_batch_queries(self, queries: List[str]) -> List[QueryAnalysis]:
        """Обработать пакет запросов"""
        results = []
        
        for query in queries:
            analysis = self.transform_query(query)
            results.append(analysis)
        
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
                    "transformer_version": "2.0",
                    "template": self.template
                },
                "results": []
            }
            
            for analysis in results:
                export_data["results"].append({
                    "original_query": analysis.original_query,
                    "query_type": analysis.query_type,
                    "product_name": analysis.product_name,
                    "description": analysis.description,
                    "structured_query": analysis.structured_query,
                    "confidence": analysis.confidence,
                    "semantic_category": analysis.semantic_category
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
        print(f"\n📊 СВОДКА АНАЛИЗА ЗАПРОСОВ (Версия 2.0)")
        print("=" * 60)
        
        # Статистика по типам
        type_counts = {}
        category_counts = {}
        
        for result in results:
            type_counts[result.query_type] = type_counts.get(result.query_type, 0) + 1
            category_counts[result.semantic_category] = category_counts.get(result.semantic_category, 0) + 1
        
        print(f"Всего запросов: {len(results)}")
        print(f"Типы запросов:")
        for query_type, count in type_counts.items():
            print(f"  {query_type}: {count}")
        
        print(f"Семантические категории:")
        for category, count in category_counts.items():
            print(f"  {category}: {count}")
        
        # Средняя уверенность
        avg_confidence = sum(r.confidence for r in results) / len(results)
        print(f"Средняя уверенность: {avg_confidence:.2f}")
        
        print("\n📋 ПРИМЕРЫ ПРЕОБРАЗОВАНИЯ:")
        print("-" * 60)
        
        # Показываем несколько примеров
        for i, result in enumerate(results[:8]):
            print(f"\n{i+1}. Исходный: '{result.original_query}'")
            print(f"   Тип: {result.query_type} | Категория: {result.semantic_category}")
            print(f"   Уверенность: {result.confidence:.2f}")
            print(f"   Структурированный: '{result.structured_query}'")

def main():
    """Главная функция"""
    print("🔧 УЛУЧШЕННОЕ СТРУКТУРНОЕ ПРЕОБРАЗОВАНИЕ ЗАПРОСОВ v2.0")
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
    
    # Создаем улучшенный трансформер
    transformer = ImprovedQueryStructureTransformer()
    
    # Обрабатываем запросы
    print(f"\n🚀 Начинаем обработку запросов...")
    results = transformer.process_batch_queries(queries)
    
    # Выводим сводку
    transformer.print_analysis_summary(results)
    
    # Сохраняем результаты
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f"improved_query_transformation_results_{timestamp}.json"
    
    transformer.save_results(results, output_file)
    
    print(f"\n🎯 ОБРАБОТКА ЗАВЕРШЕНА!")
    print(f"Всего обработано: {len(results)} запросов")
    print(f"Результаты сохранены в: results/{output_file}")

if __name__ == "__main__":
    main()
