#!/usr/bin/env python3
"""
Скрипт для структурного преобразования пользовательских запросов
Преобразует запросы в формат, аналогичный структуре чанков в векторной базе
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

class QueryStructureTransformer:
    """Преобразователь запросов в структурированный формат"""
    
    def __init__(self):
        self.template = "Наименование товара - {name}, описание товара - {description}"
        self.embedding_service = UniversalEmbeddingService()
        
        # Паттерны для классификации запросов
        self.patterns = {
            "specific_product": [
                r"^(?:красные|белые|большая|маленькая|теплые|электрический|беспроводные)\s+\w+",
                r"^\w+\s+(?:для|с|в)\s+\w+",
                r"^\w+\s+\w+\s+\w+$"  # три слова подряд
            ],
            "category_search": [
                r"(?:посуда|товары|вещи|что-нибудь)\s+(?:для|в)",
                r"(?:подбери|покажи)\s+(?:товары|что-нибудь)"
            ],
            "functional_search": [
                r"(?:теплые|электрический|беспроводные|большая|маленькая)",
                r"(?:для\s+\w+|с\s+\w+)"
            ],
            "contextual_search": [
                r"(?:подбери|покажи|что.*докупить|мне нужна)",
                r"(?:для\s+\w+|в\s+\w+)"
            ],
            "attribute_search": [
                r"(?:размер|цвет|материал|стиль)",
                r"(?:красные|белые|большая|маленькая)"
            ]
        }
        
        # Словари для расширения запросов
        self.category_mappings = {
            "посуда": "столовая посуда сервировка",
            "кухня": "кухонная утварь посуда",
            "ужин": "столовая посуда сервировка трапеза",
            "помещение": "декор интерьер украшение",
            "спальня": "текстиль постельное белье уют",
            "гостиная": "декор интерьер украшение"
        }
        
        self.product_mappings = {
            "носок": "носки домашние теплые",
            "носки": "носки домашние теплые",
            "сковорода": "сковорода кухонная посуда",
            "чайник": "чайник электрический кухонный",
            "лампа": "лампа настольная освещение",
            "ковер": "ковер напольный декор",
            "плет": "плетеные изделия корзины декор",
            "плеттт": "плетеные изделия корзины декор"
        }
        
        self.context_mappings = {
            "для ужина": "столовая посуда сервировка семейные трапезы",
            "для кухни": "кухонная утварь посуда приготовление",
            "для помещения": "декор интерьер украшение дома",
            "для спальни": "текстиль постельное белье уют комфорт",
            "для гостиной": "декор интерьер украшение"
        }

    def classify_query_type(self, query: str) -> str:
        """Классифицировать тип запроса"""
        query_lower = query.lower().strip()
        
        for query_type, patterns in self.patterns.items():
            for pattern in patterns:
                if re.search(pattern, query_lower):
                    return query_type
        
        return "general_search"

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
        if "красные" in query:
            attributes.append("красные")
        if "белые" in query:
            attributes.append("белые")
        if "большая" in query:
            attributes.append("большая")
        if "теплые" in query:
            attributes.append("теплые")
        if "электрический" in query:
            attributes.append("электрический")
        if "беспроводные" in query:
            attributes.append("беспроводные")
        
        # Извлекаем основной товар
        product_name = query
        for attr in attributes:
            product_name = product_name.replace(attr, "").strip()
        
        # Убираем предлоги
        product_name = re.sub(r'\s+(для|с|в)\s+.*$', '', product_name).strip()
        
        # Расширяем описание
        description_parts = []
        if attributes:
            description_parts.extend(attributes)
        
        # Добавляем функциональное описание
        if product_name in self.product_mappings:
            description_parts.append(self.product_mappings[product_name])
        else:
            description_parts.append(f"товар {product_name}")
        
        description_parts.append("для дома и интерьера")
        
        return {
            "product_name": product_name,
            "description": " ".join(description_parts)
        }

    def _extract_category_search(self, query: str) -> Dict[str, str]:
        """Извлечь компоненты для поиска по категории"""
        # Ищем категорию
        category = "товары"
        if "посуда" in query:
            category = "посуда"
        elif "товары" in query:
            category = "товары"
        elif "вещи" in query:
            category = "вещи"
        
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
            "description": f"{category} {context}"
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
            "description": f"{intent} {context}"
        }

    def _extract_functional_search(self, query: str) -> Dict[str, str]:
        """Извлечь компоненты для функционального поиска"""
        # Ищем функциональные атрибуты
        functions = []
        if "теплые" in query:
            functions.append("теплые")
        if "электрический" in query:
            functions.append("электрический")
        if "беспроводные" in query:
            functions.append("беспроводные")
        if "большая" in query:
            functions.append("большая")
        
        # Извлекаем основной товар
        product_name = query
        for func in functions:
            product_name = product_name.replace(func, "").strip()
        
        description_parts = functions.copy()
        description_parts.append(f"товар {product_name}")
        description_parts.append("для дома и интерьера")
        
        return {
            "product_name": product_name,
            "description": " ".join(description_parts)
        }

    def _extract_general_search(self, query: str) -> Dict[str, str]:
        """Извлечь компоненты для общего поиска"""
        return {
            "product_name": query,
            "description": f"товар {query} для дома и интерьера"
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
            
            # Вычисляем уверенность (простая эвристика)
            confidence = self._calculate_confidence(original_query, query_type, components)
            
            return QueryAnalysis(
                original_query=original_query,
                query_type=query_type,
                product_name=components["product_name"],
                description=components["description"],
                structured_query=structured_query,
                confidence=confidence
            )
            
        except Exception as e:
            logger.error(f"Ошибка преобразования запроса '{original_query}': {e}")
            return QueryAnalysis(
                original_query=original_query,
                query_type="error",
                product_name=original_query,
                description="товар для дома и интерьера",
                structured_query=self.template.format(name=original_query, description="товар для дома и интерьера"),
                confidence=0.0
            )

    def _calculate_confidence(self, original_query: str, query_type: str, components: Dict[str, str]) -> float:
        """Вычислить уверенность в преобразовании"""
        confidence = 0.5  # базовая уверенность
        
        # Бонус за точное соответствие паттернам
        if query_type != "general_search":
            confidence += 0.2
        
        # Бонус за наличие атрибутов
        if any(attr in original_query.lower() for attr in ["красные", "белые", "большая", "теплые"]):
            confidence += 0.1
        
        # Бонус за контекст
        if any(ctx in original_query.lower() for ctx in ["для", "в", "с"]):
            confidence += 0.1
        
        # Бонус за длину запроса (более информативные запросы)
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
                    "transformer_version": "1.0",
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
                    "confidence": analysis.confidence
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
        print(f"\n📊 СВОДКА АНАЛИЗА ЗАПРОСОВ")
        print("=" * 60)
        
        # Статистика по типам
        type_counts = {}
        for result in results:
            type_counts[result.query_type] = type_counts.get(result.query_type, 0) + 1
        
        print(f"Всего запросов: {len(results)}")
        print(f"Типы запросов:")
        for query_type, count in type_counts.items():
            print(f"  {query_type}: {count}")
        
        # Средняя уверенность
        avg_confidence = sum(r.confidence for r in results) / len(results)
        print(f"Средняя уверенность: {avg_confidence:.2f}")
        
        print("\n📋 ПРИМЕРЫ ПРЕОБРАЗОВАНИЯ:")
        print("-" * 60)
        
        # Показываем несколько примеров
        for i, result in enumerate(results[:5]):
            print(f"\n{i+1}. Исходный: '{result.original_query}'")
            print(f"   Тип: {result.query_type}")
            print(f"   Уверенность: {result.confidence:.2f}")
            print(f"   Структурированный: '{result.structured_query}'")

def main():
    """Главная функция"""
    print("🔧 СТРУКТУРНОЕ ПРЕОБРАЗОВАНИЕ ЗАПРОСОВ")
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
    
    # Создаем трансформер
    transformer = QueryStructureTransformer()
    
    # Обрабатываем запросы
    print(f"\n🚀 Начинаем обработку запросов...")
    results = transformer.process_batch_queries(queries)
    
    # Выводим сводку
    transformer.print_analysis_summary(results)
    
    # Сохраняем результаты
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f"query_transformation_results_{timestamp}.json"
    
    transformer.save_results(results, output_file)
    
    print(f"\n🎯 ОБРАБОТКА ЗАВЕРШЕНА!")
    print(f"Всего обработано: {len(results)} запросов")
    print(f"Результаты сохранены в: results/{output_file}")

if __name__ == "__main__":
    main()
