"""Dialog extraction service for accumulating product characteristics in conversation context."""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Tuple
from pathlib import Path
import sys
import numpy as np

from app.core.logging import get_logger
from app.schemas.chat import ProductCard

from .dialog_context import DialogContext

logger = get_logger(__name__)

# Временно импортируем классы из scripts (потом перенесем в backend)
try:
    # Добавляем путь к scripts для импорта
    project_root = Path(__file__).resolve().parent.parent.parent.parent
    scripts_path = project_root / "scripts" / "prompts" / "extraction"
    if str(scripts_path) not in sys.path:
        sys.path.insert(0, str(scripts_path.parent.parent.parent))

    logger.info(f"Attempting to import DialogTester from scripts, project_root: {project_root}")
    from scripts.prompts.extraction.test_dialog_extraction import (
        DialogTester,
        QueryClassifier,
        ContextualIntentAnalyzer,
        CharacteristicsExtractor,
        ClarificationQuestionGenerator,
        CharacteristicsConfirmationGenerator,
        ClarificationAnalyzer,
    )
    logger.info("Successfully imported DialogTester and related classes")
except ImportError as e:
    logger.error(f"Failed to import dialog extraction classes: {e}", exc_info=True)
    DialogTester = None
except Exception as e:
    logger.error(f"Unexpected error importing dialog extraction classes: {e}", exc_info=True)
    DialogTester = None


class DialogExtractionService:
    """Сервис для диалогового извлечения характеристик товаров"""
    
    # Константы для фильтрации полей
    FILTERABLE_FIELDS = ['material', 'color', 'size', 'purpose', 'style', 'design_details', 'features']
    
    # Словарь русских названий полей для предупреждений
    FIELD_NAMES_RU = {
        'material': 'материал',
        'color': 'цвет',
        'size': 'размер',
        'purpose': 'назначение',
        'style': 'стиль',
        'design_details': 'детали дизайна',
        'features': 'особые свойства'
    }

    def __init__(self):
        self._contexts: Dict[str, DialogContext] = {}  # Хранение контекста в памяти
        self._dialog_testers: Dict[str, DialogTester] = {}  # Кэш DialogTester для каждой сессии
        self._cleanup_task: Optional[asyncio.Task] = None
        self._cleanup_interval = 300  # 5 минут в секундах
        self._context_timeout = 300  # 5 минут таймаут для контекста
        
        # Кэш эмбеддингов для оптимизации
        self._embeddings_cache: Dict[str, List[float]] = {}
        self._embedding_service: Optional[Any] = None
        self._is_embedding_async: Optional[bool] = None
        
        # Инициализируем UniversalEmbeddingService один раз
        try:
            from scripts.core.universal_embedding_service import UniversalEmbeddingService
            self._embedding_service = UniversalEmbeddingService()
            # Проверяем, является ли метод асинхронным (один раз при инициализации)
            import inspect
            self._is_embedding_async = inspect.iscoroutinefunction(self._embedding_service.generate_embedding)
        except ImportError:
            logger.warning("UniversalEmbeddingService not available, embeddings will not be cached")
            self._embedding_service = None
            self._is_embedding_async = False

        # Запускаем периодическую очистку
        self._start_cleanup_task()
    
    def _get_category_synonyms(self) -> Dict[str, List[str]]:
        """Получить словарь синонимов категорий для проверки соответствия"""
        return {
            "текстиль": ["текстиль", "постельное белье", "белье", "пижама", "костюм", "носки", "полотенце", "костюмы мужские", "костюмы женские"],
            "посуда": ["посуда", "тарелка", "кружка", "блюдо", "чашка", "чайная пара", "сковорода", "кастрюля", "посуда и сервировка", 
                      "бокалы для вина и шампанского", "бокалы", "фужеры", "салатники", "тарелки", "стаканы и рюмки для напитков",
                      "стаканы", "рюмки", "сервизы", "блюда", "для чая и кофе", "чайники и кофейники", "чайники", "кофейники"],
            "декор": ["декор", "ваза", "свеча", "подсвечник", "панно", "картина", "декор для дома"],
            "аксессуары": ["аксессуары", "сумка", "рюкзак", "кошелек"],
            "мебель": ["мебель", "стол", "стул", "диван", "кровать", "шкаф"],
        }
    
    def _get_category_hierarchy(self) -> Dict[str, str]:
        """Получить маппинг подкатегорий к основным категориям"""
        return {
            # Подкатегории посуды
            "бокалы для вина и шампанского": "посуда",
            "салатники": "посуда",
            "тарелки": "посуда",
            "стаканы и рюмки для напитков": "посуда",
            "блюда": "посуда",
            "сервизы": "посуда",
            "для чая и кофе": "посуда",
            "чайники и кофейники": "посуда",
            "чайники": "посуда",
            "кофейники": "посуда",
            "стаканы и рюмки": "посуда",
            "стаканы": "посуда",
            "рюмки": "посуда",
            # Подкатегории текстиля
            "постельное белье": "текстиль",
            "костюмы мужские": "текстиль",
            "костюмы женские": "текстиль",
            # Подкатегории декора
            "декор для дома": "декор",
        }
    
    def _check_category_match(self, extracted_category: Optional[str], product_category: Optional[str]) -> bool:
        """
        Проверить соответствие категории товара извлеченной категории из запроса.
        
        Args:
            extracted_category: Категория, извлеченная из запроса пользователя
            product_category: Категория товара из базы данных
            
        Returns:
            True если категории совпадают (с учетом синонимов и иерархии), False иначе
        """
        # Если категория не извлечена - пропускаем проверку (разрешаем все товары)
        if not extracted_category or not extracted_category.strip():
            return True
        
        # Если категория товара не указана - пропускаем проверку
        if not product_category or not product_category.strip():
            return True
        
        extracted_lower = extracted_category.lower().strip()
        product_lower = product_category.lower().strip()
        
        # Прямое совпадение (регистронезависимо)
        if extracted_lower == product_lower:
            logger.debug(f"Category match: direct match '{extracted_lower}' == '{product_lower}'")
            return True
        
        # Проверка частичного совпадения - УДАЛЕНО, так как это слишком широкая проверка
        # if extracted_lower in product_lower or product_lower in extracted_lower:
        #     return True
        
        # Нормализуем категории через иерархию (подкатегории → основные категории)
        category_hierarchy = self._get_category_hierarchy()
        
        # Нормализуем извлеченную категорию
        normalized_extracted = extracted_lower
        for subcat, main_cat in category_hierarchy.items():
            if subcat in extracted_lower or extracted_lower in subcat:
                normalized_extracted = main_cat.lower()
                break
        
        # Нормализуем категорию товара
        normalized_product = product_lower
        for subcat, main_cat in category_hierarchy.items():
            if subcat in product_lower or product_lower in subcat:
                normalized_product = main_cat.lower()
                break
        
        # Проверяем совпадение нормализованных категорий
        if normalized_extracted == normalized_product:
            logger.debug(f"Category match: normalized match '{normalized_extracted}' == '{normalized_product}' (from '{extracted_lower}' and '{product_lower}')")
            return True
        
        # Проверка через синонимы
        category_synonyms = self._get_category_synonyms()
        
        # Проверяем, есть ли нормализованная извлеченная категория в словаре синонимов
        for main_category, synonyms in category_synonyms.items():
            # Проверяем точное совпадение (без частичного совпадения через "in")
            extracted_matches = (
                normalized_extracted == main_category.lower() or 
                normalized_extracted in [s.lower() for s in synonyms]
            )
            
            if extracted_matches:
                # Проверяем точное совпадение категории товара (без частичного совпадения)
                product_matches = (
                    normalized_product == main_category.lower() or 
                    normalized_product in [s.lower() for s in synonyms]
                )
                
                if product_matches:
                    logger.debug(f"Category match: synonym match - extracted '{extracted_lower}' (normalized: '{normalized_extracted}') matches product '{product_lower}' (normalized: '{normalized_product}') via main category '{main_category}'")
                    return True
        
        # Обратная проверка: если нормализованная категория товара в словаре синонимов
        for main_category, synonyms in category_synonyms.items():
            product_matches = (
                normalized_product == main_category.lower() or 
                normalized_product in [s.lower() for s in synonyms]
            )
            
            if product_matches:
                # Проверяем точное совпадение извлеченной категории (без частичного совпадения)
                extracted_matches = (
                    normalized_extracted == main_category.lower() or 
                    normalized_extracted in [s.lower() for s in synonyms]
                )
                
                if extracted_matches:
                    logger.debug(f"Category match: reverse synonym match - product '{product_lower}' (normalized: '{normalized_product}') matches extracted '{extracted_lower}' (normalized: '{normalized_extracted}') via main category '{main_category}'")
                    return True
        
        logger.debug(f"Category match: NO MATCH - extracted '{extracted_lower}' (normalized: '{normalized_extracted}') vs product '{product_lower}' (normalized: '{normalized_product}')")
        return False
    
    def _get_name_synonyms(self) -> Dict[str, List[str]]:
        """
        Получить словарь синонимов для названий товаров.
        
        Returns:
            Словарь, где ключ - основное название, значение - список синонимов
        """
        return {
            "сковорода": ["сковородка", "патель", "сковорода", "сковороды"],
            "кастрюля": ["кастрюля", "кастрюли", "кастрюлька"],
            "тарелка": ["тарелка", "тарелки", "тарелочка"],
            "чашка": ["чашка", "чашки", "чашечка", "кружка", "кружки", "чашки для кофе", "кружки для кофе", 
                     "чашки для чая", "кружки для чая", "чашка для кофе", "кружка для кофе"],
            "блюдо": ["блюдо", "блюда", "блюдце"],
            "стакан": ["стакан", "стаканы", "стаканчик"],
            "бокал": ["бокал", "бокалы", "бокалы для вина", "бокалы для шампанского", "фужер", "фужеры", "фужеры или бокалы"],
            "ложка": ["ложка", "ложки", "ложечка"],
            "вилка": ["вилка", "вилки"],
            "нож": ["нож", "ножи", "ножик"],
            "украшение": ["украшение", "украшения", "декор", "декоративный элемент"],
            "подушка": ["подушка", "подушки", "подушечка"],
            "ковер": ["ковер", "ковры", "коврик", "коврики"],
            "мебель": ["мебель", "мебельный", "мебели"],
        }
    
    def _check_name_match(
        self, 
        extracted_name: Optional[str], 
        product_name: Optional[str],
        require_exact: bool = False,
        original_query: Optional[str] = None
    ) -> bool:
        """
        Проверить соответствие названия товара извлеченному названию из запроса.
        
        Args:
            extracted_name: Название, извлеченное из запроса пользователя
            product_name: Название товара из базы данных
            require_exact: Если True, требуется точное совпадение (для строгих проверок)
            
        Returns:
            True если названия совпадают (с учетом синонимов и частичных совпадений), False иначе
        """
        # Если название не извлечено - пропускаем проверку (разрешаем все товары)
        if not extracted_name or not extracted_name.strip():
            return True
        
        # Если название товара не указано - пропускаем проверку
        if not product_name or not product_name.strip():
            return True
        
        extracted_lower = extracted_name.lower().strip()
        product_lower = product_name.lower().strip()
        
        # Проверка гендерных характеристик (мужской/женский)
        # Если в запросе указан гендер, а в товаре - противоположный, это несоответствие
        gender_keywords = {
            'мужской': ['мужской', 'муж', 'для мужчин', 'мужская', 'мужские'],
            'женский': ['женский', 'жен', 'для женщин', 'женская', 'женские']
        }
        
        extracted_gender = None
        product_gender = None
        
        # Определяем гендер из извлеченного названия
        for gender, keywords in gender_keywords.items():
            if any(keyword in extracted_lower for keyword in keywords):
                extracted_gender = gender
                break
        
        # Если гендер не найден в извлеченном названии, проверяем исходный запрос
        if not extracted_gender and original_query:
            original_query_lower = original_query.lower().strip()
            for gender, keywords in gender_keywords.items():
                if any(keyword in original_query_lower for keyword in keywords):
                    extracted_gender = gender
                    logger.debug(f"Name match: Found gender '{gender}' in original query: '{original_query}'")
                    break
        
        # Если гендер все еще не найден, проверяем extracted_fields (features, style, purpose)
        # Это помогает, когда пользователь уточняет "мужской" после "костюм"
        # Используем сохраненные extracted_fields из perform_search
        if not extracted_gender and hasattr(self, '_last_extracted_fields') and self._last_extracted_fields:
            # Проверяем все поля extracted_fields на наличие гендерных слов
            for field_name, field_value in self._last_extracted_fields.items():
                if field_value and isinstance(field_value, str) and field_value.strip():
                    field_lower = field_value.lower().strip()
                    for gender, keywords in gender_keywords.items():
                        if any(keyword in field_lower for keyword in keywords):
                            extracted_gender = gender
                            logger.debug(f"Name match: Found gender '{gender}' in extracted_fields['{field_name}']: '{field_value}'")
                            break
                    if extracted_gender:
                        break
        
        # Определяем гендер из названия товара
        for gender, keywords in gender_keywords.items():
            if any(keyword in product_lower for keyword in keywords):
                product_gender = gender
                break
        
        # Если гендеры указаны и не совпадают - это несоответствие
        # ВАЖНО: Если в запросе указан гендер, а в товаре противоположный - строгое несоответствие
        if extracted_gender and product_gender and extracted_gender != product_gender:
            logger.debug(
                f"Name match: GENDER MISMATCH - extracted '{extracted_lower}' (gender: {extracted_gender}) "
                f"vs product '{product_lower}' (gender: {product_gender})"
            )
            return False
        
        # Если в запросе указан гендер, а в товаре противоположный (даже если в товаре гендер не указан явно)
        # Проверяем наличие противоположных гендерных слов в названии товара
        if extracted_gender:
            opposite_keywords = gender_keywords['женский'] if extracted_gender == 'мужской' else gender_keywords['мужской']
            if any(keyword in product_lower for keyword in opposite_keywords):
                logger.debug(
                    f"Name match: GENDER MISMATCH (opposite found) - extracted '{extracted_lower}' (gender: {extracted_gender}) "
                    f"vs product '{product_lower}' (contains opposite gender)"
                )
                return False
        
        # Прямое совпадение (регистронезависимо)
        if extracted_lower == product_lower:
            logger.debug(f"Name match: direct match '{extracted_lower}' == '{product_lower}'")
            return True
        
        # Если требуется точное совпадение - возвращаем False
        if require_exact:
            logger.debug(f"Name match: NO MATCH (exact required) - extracted '{extracted_lower}' vs product '{product_lower}'")
            return False
        
        # Проверка частичного совпадения (извлеченное название содержится в названии товара или наоборот)
        if extracted_lower in product_lower:
            logger.debug(f"Name match: partial match '{extracted_lower}' in '{product_lower}'")
            return True
        
        if product_lower in extracted_lower:
            logger.debug(f"Name match: partial match '{product_lower}' in '{extracted_lower}'")
            return True
        
        # Специальная обработка для "набор", "коллекция" и подобных слов
        # Если в запросе есть "набор" или "коллекция", проверяем совпадение ключевых слов
        collection_keywords = ["набор", "коллекция", "комплект", "сервиз"]
        has_collection_keyword = any(keyword in extracted_lower for keyword in collection_keywords)
        product_has_collection_keyword = any(keyword in product_lower for keyword in collection_keywords)
        
        if has_collection_keyword or product_has_collection_keyword:
            # Извлекаем ключевые слова из запроса (убираем служебные слова)
            extracted_words = [w for w in extracted_lower.split() 
                              if w not in collection_keywords and len(w) > 2]
            product_words = [w for w in product_lower.split() 
                            if w not in collection_keywords and len(w) > 2]
            
            # Если есть общие ключевые слова - считаем совпадением
            if extracted_words and product_words:
                common_words = set(extracted_words) & set(product_words)
                if common_words:
                    logger.debug(f"Name match: collection match - common words: {common_words} (extracted: '{extracted_lower}', product: '{product_lower}')")
                    return True
        
        # Проверка через синонимы
        name_synonyms = self._get_name_synonyms()
        
        # Нормализуем извлеченное название (находим основное название из словаря)
        # Сначала проверяем точные совпадения и синонимы
        normalized_extracted = extracted_lower
        for main_name, synonyms in name_synonyms.items():
            if extracted_lower == main_name.lower() or extracted_lower in [s.lower() for s in synonyms]:
                normalized_extracted = main_name.lower()
                break

        # Если не нашли точного совпадения, проверяем, содержит ли извлеченное название слово из синонимов
        # Например, "чашки для кофе" содержит "чашки" → нормализуем в "чашка"
        # Также обрабатываем фразы с "или" (например, "фужеры или бокалы")
        if normalized_extracted == extracted_lower:
            # Разбиваем фразу на части по "или" и другим союзам
            # Проверяем каждую часть отдельно
            parts = []
            if " или " in extracted_lower:
                parts = [p.strip() for p in extracted_lower.split(" или ")]
            elif " или" in extracted_lower:
                parts = [p.strip() for p in extracted_lower.split(" или")]
            elif "или " in extracted_lower:
                parts = [p.strip() for p in extracted_lower.split("или ")]
            else:
                parts = [extracted_lower]
            
            # Проверяем каждую часть на совпадение с синонимами
            for part in parts:
                for main_name, synonyms in name_synonyms.items():
                    # Проверяем, содержит ли часть основное слово или синонимы
                    if main_name.lower() in part:
                        normalized_extracted = main_name.lower()
                        logger.debug(f"Name match: extracted part '{part}' contains main name '{main_name}' → normalized to '{normalized_extracted}'")
                        break
                    for syn in synonyms:
                        if syn.lower() in part and len(syn) > 2:  # Игнорируем слишком короткие слова
                            normalized_extracted = main_name.lower()
                            logger.debug(f"Name match: extracted part '{part}' contains synonym '{syn}' → normalized to '{normalized_extracted}'")
                            break
                    if normalized_extracted != extracted_lower:
                        break
                if normalized_extracted != extracted_lower:
                    break
            
            # Если все еще не нашли, проверяем всю фразу целиком (для обратной совместимости)
            if normalized_extracted == extracted_lower:
                for main_name, synonyms in name_synonyms.items():
                    # Проверяем, содержит ли извлеченное название основное слово или синонимы
                    if main_name.lower() in extracted_lower:
                        normalized_extracted = main_name.lower()
                        logger.debug(f"Name match: extracted '{extracted_lower}' contains main name '{main_name}' → normalized to '{normalized_extracted}'")
                        break
                    for syn in synonyms:
                        if syn.lower() in extracted_lower and len(syn) > 2:  # Игнорируем слишком короткие слова
                            normalized_extracted = main_name.lower()
                            logger.debug(f"Name match: extracted '{extracted_lower}' contains synonym '{syn}' → normalized to '{normalized_extracted}'")
                            break
                    if normalized_extracted != extracted_lower:
                        break
        
        # Нормализуем название товара
        normalized_product = product_lower
        for main_name, synonyms in name_synonyms.items():
            # Проверяем, содержит ли название товара основное название или синонимы
            if main_name.lower() in product_lower:
                normalized_product = main_name.lower()
                break
            for syn in synonyms:
                if syn.lower() in product_lower:
                    normalized_product = main_name.lower()
                    break
        
        # Проверяем совпадение нормализованных названий
        if normalized_extracted == normalized_product:
            logger.debug(f"Name match: normalized match '{normalized_extracted}' == '{normalized_product}' (from '{extracted_lower}' and '{product_lower}')")
            return True
        
        # Проверяем, есть ли нормализованное извлеченное название в словаре синонимов
        for main_name, synonyms in name_synonyms.items():
            extracted_matches = (
                normalized_extracted == main_name.lower() or 
                normalized_extracted in [s.lower() for s in synonyms]
            )
            
            if extracted_matches:
                # Проверяем, содержит ли название товара основное название или синонимы
                product_matches = (
                    main_name.lower() in product_lower or
                    any(syn.lower() in product_lower for syn in synonyms)
                )
                
                if product_matches:
                    logger.debug(f"Name match: synonym match - extracted '{extracted_lower}' (normalized: '{normalized_extracted}') matches product '{product_lower}' (normalized: '{normalized_product}') via main name '{main_name}'")
                    return True
        
        logger.debug(f"Name match: NO MATCH - extracted '{extracted_lower}' (normalized: '{normalized_extracted}') vs product '{product_lower}' (normalized: '{normalized_product}')")
        return False
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Вычислить косинусное сходство между двумя векторами"""
        try:
            vec1_array = np.array(vec1)
            vec2_array = np.array(vec2)
            
            dot_product = np.dot(vec1_array, vec2_array)
            norm1 = np.linalg.norm(vec1_array)
            norm2 = np.linalg.norm(vec2_array)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            return float(dot_product / (norm1 * norm2))
        except Exception as e:
            logger.warning(f"Error calculating cosine similarity: {e}")
            return 0.0
    
    def _get_product_characteristics(self, product_card: ProductCard, product_data_map: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, str]:
        """
        Получить характеристики товара из payload или ProductCard.
        
        Args:
            product_card: ProductCard товара
            product_data_map: Словарь с данными из Qdrant (payload содержит характеристики)
        
        Returns:
            Словарь с характеристиками товара
        """
        characteristics = {
            "material": "",
            "color": "",
            "size": "",
            "purpose": "",
            "style": "",
            "design_details": "",
            "features": "",
        }
        
        # Пытаемся получить характеристики из payload (Qdrant)
        if product_data_map:
            product_data = product_data_map.get(str(product_card.id), {})
            payload = product_data.get("payload", {})
            
            if payload:
                characteristics["material"] = payload.get("material", "").strip()
                characteristics["color"] = payload.get("color", "").strip() or (product_card.color or "").strip()
                characteristics["size"] = payload.get("size", "").strip()
                characteristics["purpose"] = payload.get("purpose", "").strip()
                characteristics["style"] = payload.get("style", "").strip()
                characteristics["design_details"] = payload.get("design_details", "").strip()
                characteristics["features"] = payload.get("features", "").strip()
        
        # Если color есть в ProductCard, но нет в payload - используем из ProductCard
        if not characteristics["color"] and product_card.color:
            characteristics["color"] = product_card.color.strip()
        
        return characteristics
    
    async def _check_field_semantic_similarity(
        self,
        extracted_value: str,
        product_value: str,
        field_name: str,
        session_id: str
    ) -> float:
        """
        Проверяет семантическое сходство значений поля.
        
        Args:
            extracted_value: Значение из запроса пользователя
            product_value: Значение из товара
            field_name: Название поля (для логирования)
            session_id: ID сессии
        
        Returns:
            Семантическое сходство (0.0-1.0)
        """
        # Нормализация значений
        extracted_normalized = extracted_value.lower().strip()
        product_normalized = product_value.lower().strip()
        
        # Быстрая проверка: если значения идентичны - возвращаем 1.0
        if extracted_normalized == product_normalized:
            return 1.0
        
        # Быстрая проверка: если одно значение содержится в другом - возвращаем 0.9
        if extracted_normalized in product_normalized or product_normalized in extracted_normalized:
            return 0.9
        
        # Получаем эмбеддинги с кэшированием
        try:
            extracted_embedding = await self._get_text_embedding_cached(extracted_value)
            product_embedding = await self._get_text_embedding_cached(product_value)
            
            if not extracted_embedding or not product_embedding:
                # Fallback: текстовое сравнение
                logger.warning(
                    f"Failed to generate embeddings for field {field_name}, using text comparison fallback",
                    session_id=session_id,
                    extracted_value=extracted_value,
                    product_value=product_value
                )
                # Простое текстовое сравнение
                if extracted_normalized in product_normalized or product_normalized in extracted_normalized:
                    return 0.8
                else:
                    return 0.0
            
            # Проверяем совместимость размеров векторов
            if len(extracted_embedding) != len(product_embedding):
                logger.warning(
                    f"Embedding dimension mismatch for field {field_name}: "
                    f"extracted={len(extracted_embedding)}, product={len(product_embedding)}",
                    session_id=session_id
                )
                # Fallback: текстовое сравнение
                if extracted_normalized in product_normalized or product_normalized in extracted_normalized:
                    return 0.7
                else:
                    return 0.0
            
            # Вычисляем косинусное сходство
            similarity = self._cosine_similarity(extracted_embedding, product_embedding)
            
            logger.debug(
                f"Field semantic similarity: {field_name}",
                session_id=session_id,
                extracted_value=extracted_value,
                product_value=product_value,
                similarity=similarity
            )
            
            return similarity
            
        except Exception as e:
            logger.warning(
                f"Error checking semantic similarity for field {field_name}: {e}",
                session_id=session_id,
                exc_info=True
            )
            # Fallback: текстовое сравнение
            if extracted_normalized in product_normalized or product_normalized in extracted_normalized:
                return 0.7
            else:
                return 0.0
    
    async def _filter_products_by_field_semantics(
        self,
        product_cards: List[ProductCard],
        extracted_fields: Dict[str, str],
        product_data_map: Optional[Dict[str, Dict[str, Any]]] = None,
        session_id: str = "",
        similarity_thresholds: Optional[Dict[str, float]] = None
    ) -> Tuple[List[ProductCard], List[ProductCard]]:
        """
        Фильтрует товары по полям material, color, size, purpose, style, design_details
        с семантической проверкой каждого поля.
        
        Args:
            product_cards: Список ProductCard для фильтрации
            extracted_fields: Извлеченные поля из запроса пользователя
            product_data_map: Словарь с данными из Qdrant (для получения характеристик)
            session_id: ID сессии
            similarity_thresholds: Пороги для каждого поля (по умолчанию используются стандартные)
        
        Returns:
            Tuple: (отфильтрованные товары, исключенные товары)
        """
        if not product_cards:
            return [], []
        
        # Пороги по умолчанию для каждого поля
        default_thresholds = {
            'material': 0.65,
            'color': 0.6,
            'size': 0.7,
            'purpose': 0.55,
            'style': 0.6,
            'design_details': 0.55,
            'features': 0.55
        }
        
        if similarity_thresholds:
            default_thresholds.update(similarity_thresholds)
        
        fields_to_check = self.FILTERABLE_FIELDS
        
        filtered_cards = []
        excluded_cards = []
        
        for card in product_cards:
            # Получаем характеристики товара
            product_characteristics = self._get_product_characteristics(card, product_data_map)
            
            passed_all_filters = True
            failed_field = None
            failed_similarity = None
            
            # Проверяем каждое поле
            for field in fields_to_check:
                extracted_value = extracted_fields.get(field, '').strip()
                product_value = product_characteristics.get(field, '').strip()
                
                # Пропускаем, если поле пустое в запросе ИЛИ в товаре
                if not extracted_value or not product_value:
                    continue
                
                # Семантическая проверка
                threshold = default_thresholds.get(field, 0.6)
                similarity = await self._check_field_semantic_similarity(
                    extracted_value, 
                    product_value, 
                    field,
                    session_id
                )
                
                if similarity < threshold:
                    passed_all_filters = False
                    failed_field = field
                    failed_similarity = similarity
                    logger.debug(
                        f"Product {card.id} failed field filter: {field} "
                        f"(extracted: '{extracted_value}' vs product: '{product_value}', "
                        f"similarity: {similarity:.3f} < threshold: {threshold})",
                        session_id=session_id
                    )
                    break  # Прерываем проверку остальных полей
            
            if passed_all_filters:
                filtered_cards.append(card)
            else:
                excluded_cards.append(card)
                logger.debug(
                    f"Product {card.id} excluded by field filter: {failed_field} "
                    f"(similarity: {failed_similarity:.3f})",
                    session_id=session_id
                )
        
        return filtered_cards, excluded_cards
    
    def _format_fields_for_embedding(
        self, 
        extracted_fields: Dict[str, str], 
        product_fields: Optional[Dict[str, str]] = None,
        include_fields: Optional[List[str]] = None
    ) -> str:
        """
        Формирует текст для генерации эмбеддинга из полей.
        
        Args:
            extracted_fields: Извлеченные поля из запроса
            product_fields: Поля товара (опционально)
            include_fields: Список полей для включения (если None, используются все)
        
        Returns:
            Отформатированный текст для эмбеддинга
        """
        parts = []
        
        # Определяем, какие поля использовать
        if include_fields is None:
            # Для запроса используем name, category, purpose, room, occasion
            include_fields = ['name', 'category', 'purpose', 'room', 'occasion']
        
        # Формируем части из extracted_fields
        field_labels = {
            'name': 'наименование',
            'category': 'категория',
            'purpose': 'назначение',
            'room': 'помещение',
            'occasion': 'повод'
        }
        
        for field in include_fields:
            label = field_labels.get(field, field)
            value = extracted_fields.get(field, '').strip()
            if value:
                parts.append(f"{label}: {value}")
        
        # Если указаны product_fields, добавляем их
        if product_fields:
            for field in include_fields:
                label = field_labels.get(field, field)
                value = product_fields.get(field, '').strip()
                if value:
                    parts.append(f"{label}: {value}")
        
        return ", ".join(parts)
    
    async def _get_text_embedding_cached(self, text: str) -> Optional[List[float]]:
        """
        Получить эмбеддинг текста с кэшированием.
        
        Args:
            text: Текст для получения эмбеддинга
        
        Returns:
            Вектор эмбеддинга или None
        """
        if not text or not text.strip():
            return None
        
        # Проверяем кэш
        text_normalized = text.strip().lower()
        if text_normalized in self._embeddings_cache:
            logger.debug(f"[CACHE] Использован кэш эмбеддинга для текста: '{text[:50]}...'")
            return self._embeddings_cache[text_normalized]
        
        # Если сервис недоступен, возвращаем None
        if not self._embedding_service:
            return None
        
        # Генерируем новый эмбеддинг
        try:
            if self._is_embedding_async:
                embedding_result = await self._embedding_service.generate_embedding(text)
            else:
                embedding_result = self._embedding_service.generate_embedding(text)
            
            if embedding_result and hasattr(embedding_result, 'embedding') and embedding_result.embedding:
                embedding = embedding_result.embedding
                # Сохраняем в кэш
                self._embeddings_cache[text_normalized] = embedding
                # Ограничиваем размер кэша (LRU-подобное поведение)
                if len(self._embeddings_cache) > 1000:
                    # Удаляем первые 100 записей (старые)
                    keys_to_remove = list(self._embeddings_cache.keys())[:100]
                    for key in keys_to_remove:
                        del self._embeddings_cache[key]
                return embedding
            else:
                return None
        except Exception as e:
            logger.warning(f"Error generating embedding for text '{text[:50]}...': {e}", exc_info=True)
            return None
    
    async def _filter_results_by_semantic_match(
        self,
        results: List[Dict[str, Any]],
        extracted_fields: Dict[str, str],
        session_id: str,
        similarity_threshold: float = 0.6
    ) -> List[Dict[str, Any]]:
        """
        Фильтровать результаты поиска по смысловому соответствию полей purpose, room, occasion.
        
        Args:
            results: Список результатов поиска
            extracted_fields: Извлеченные поля из запроса
            session_id: ID сессии
            similarity_threshold: Порог семантической близости (0.0-1.0)
            
        Returns:
            Отфильтрованный список результатов
        """
        if not results:
            return []
        
        # Извлекаем поля для проверки смыслового соответствия
        extracted_name = extracted_fields.get("name", "").strip()
        extracted_category = extracted_fields.get("category", "").strip()
        extracted_purpose = extracted_fields.get("purpose", "").strip()
        extracted_room = extracted_fields.get("room", "").strip()
        extracted_occasion = extracted_fields.get("occasion", "").strip()
        
        # Если нет полей для проверки, возвращаем все результаты
        if not extracted_purpose and not extracted_room and not extracted_occasion and not extracted_name and not extracted_category:
            return results
        
        # Используем предварительно инициализированный сервис
        if not self._embedding_service:
            logger.warning("UniversalEmbeddingService not available, skipping semantic filtering")
            return results
        
        # Формируем текст запроса для сравнения
        query_text = self._format_fields_for_embedding(extracted_fields)
        
        # Генерируем эмбеддинг запроса (используем кэш)
        try:
            query_embedding = await self._get_text_embedding_cached(query_text)
            
            if not query_embedding:
                logger.warning("Failed to generate query embedding, skipping semantic filtering")
                return results
        except Exception as e:
            logger.warning(f"Error generating query embedding: {e}, skipping semantic filtering", exc_info=True)
            return results
        
        # Фильтруем результаты по смысловому соответствию
        filtered_results = []
        for result in results:
            payload = result.get("payload", {})
            
            # Формируем текст товара для сравнения
            product_fields = {
                'name': payload.get("product_name", ""),
                'category': payload.get("category_name", ""),
                'purpose': payload.get("purpose", ""),
                'room': payload.get("room", ""),
                'occasion': payload.get("occasion", "")
            }
            
            # Формируем текст только для полей, которые есть в запросе или в товаре
            product_parts = []
            if extracted_name and product_fields['name']:
                product_parts.append(f"наименование: {product_fields['name']}")
            if extracted_category and product_fields['category']:
                product_parts.append(f"категория: {product_fields['category']}")
            if product_fields['purpose']:
                product_parts.append(f"назначение: {product_fields['purpose']}")
            if product_fields['room']:
                product_parts.append(f"помещение: {product_fields['room']}")
            if product_fields['occasion']:
                product_parts.append(f"повод: {product_fields['occasion']}")
            
            # Если у товара нет полей для сравнения, пропускаем его
            if not product_parts:
                continue
            
            product_text = ", ".join(product_parts)
            
            # Генерируем эмбеддинг товара (используем кэш)
            try:
                product_embedding = await self._get_text_embedding_cached(product_text)
                
                if not product_embedding:
                    continue
                
                # Вычисляем косинусное сходство
                similarity = self._cosine_similarity(query_embedding, product_embedding)
                
                # Если сходство выше порога, добавляем результат
                if similarity >= similarity_threshold:
                    # Сохраняем similarity в результат для логирования
                    result["semantic_similarity"] = similarity
                    filtered_results.append(result)
                    logger.debug(
                        f"Product {payload.get('product_id')} passed semantic filter",
                        session_id=session_id,
                        product_id=payload.get("product_id"),
                        similarity=similarity,
                        query_text=query_text,
                        product_text=product_text,
                    )
            except Exception as e:
                logger.warning(f"Error processing product {payload.get('product_id')} for semantic filtering: {e}")
                continue
        
        return filtered_results

    async def _filter_product_cards_by_semantic_match(
        self,
        product_cards: List[ProductCard],
        extracted_fields: Dict[str, str],
        session_id: str,
        similarity_threshold: float = 0.5
    ) -> List[ProductCard]:
        """
        Фильтровать список ProductCard по семантическому сходству с извлеченными полями.
        
        Args:
            product_cards: Список ProductCard для фильтрации
            extracted_fields: Извлеченные поля из запроса (name, category)
            session_id: ID сессии
            similarity_threshold: Порог семантической близости (0.0-1.0)
            
        Returns:
            Отфильтрованный список ProductCard
        """
        if not product_cards:
            return []
        
        # Извлекаем поля для проверки смыслового соответствия
        extracted_name = extracted_fields.get("name", "").strip()
        extracted_category = extracted_fields.get("category", "").strip()
        
        # Если нет полей для проверки, возвращаем все карточки
        if not extracted_name and not extracted_category:
            return product_cards
        
        # Используем предварительно инициализированный сервис
        if not self._embedding_service:
            logger.warning("UniversalEmbeddingService not available, skipping semantic filtering")
            return product_cards
        
        # Формируем текст запроса для сравнения (только name и category)
        query_text = self._format_fields_for_embedding(
            extracted_fields, 
            include_fields=['name', 'category']
        )
        
        if not query_text:
            return product_cards
        
        # Генерируем эмбеддинг запроса (используем кэш)
        try:
            query_embedding = await self._get_text_embedding_cached(query_text)
            
            if not query_embedding:
                logger.warning("Failed to generate query embedding, skipping semantic filtering")
                return product_cards
        except Exception as e:
            logger.warning(f"Error generating query embedding: {e}, skipping semantic filtering", exc_info=True)
            return product_cards
        
        # Фильтруем карточки по смысловому соответствию
        filtered_cards = []
        for card in product_cards:
            # Формируем текст товара для сравнения
            product_parts = []
            if extracted_name and card.name:
                product_parts.append(f"наименование: {card.name}")
            if extracted_category and card.category:
                product_parts.append(f"категория: {card.category}")
            
            # Если у товара нет полей для сравнения, пропускаем его
            if not product_parts:
                continue
            
            product_text = ", ".join(product_parts)
            
            # Генерируем эмбеддинг товара (используем кэш)
            try:
                product_embedding = await self._get_text_embedding_cached(product_text)
                
                if not product_embedding:
                    continue
                
                # Вычисляем косинусное сходство
                similarity = self._cosine_similarity(query_embedding, product_embedding)
                
                # Если сходство выше порога, добавляем карточку
                if similarity >= similarity_threshold:
                    filtered_cards.append(card)
                    logger.debug(
                        f"ProductCard {card.id} passed semantic filter",
                        session_id=session_id,
                        product_id=card.id,
                        product_name=card.name,
                        product_category=card.category,
                        similarity=similarity,
                        query_text=query_text,
                        product_text=product_text,
                    )
            except Exception as e:
                logger.warning(
                    f"Error processing ProductCard {card.id} for semantic filtering: {e}",
                    session_id=session_id,
                    product_id=card.id,
                    exc_info=True
                )
                continue
        
        logger.info(
            f"Semantic filtering applied to ProductCards",
            session_id=session_id,
            original_count=len(product_cards),
            filtered_count=len(filtered_cards),
            similarity_threshold=similarity_threshold,
        )
        
        return filtered_cards

    def _start_cleanup_task(self):
        """Запустить фоновую задачу для очистки истекших контекстов"""
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(self._cleanup_expired_contexts_loop())

    async def _cleanup_expired_contexts_loop(self):
        """Цикл периодической очистки истекших контекстов (каждые 5 минут)"""
        while True:
            try:
                await asyncio.sleep(self._cleanup_interval)
                await self.cleanup_expired_contexts()
            except asyncio.CancelledError:
                logger.info("Cleanup task cancelled")
                break
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")

    async def cleanup_expired_contexts(self):
        """Очистить истекшие контексты"""
        expired_sessions = []
        for session_id, context in self._contexts.items():
            if context.is_expired(timeout_minutes=self._context_timeout // 60):
                expired_sessions.append(session_id)

        for session_id in expired_sessions:
            del self._contexts[session_id]
            if session_id in self._dialog_testers:
                del self._dialog_testers[session_id]
            logger.info(f"Контекст сессии {session_id} истек и был удален")

    def _get_dialog_tester(self, session_id: str) -> Optional[DialogTester]:
        """Получить или создать DialogTester для сессии"""
        if DialogTester is None:
            logger.error("DialogTester not available - import failed")
            return None

        if session_id not in self._dialog_testers:
            try:
                logger.info(f"Creating new DialogTester for session {session_id}")
                tester = DialogTester()
                # Используем контекст из нашего сервиса
                tester.context = self.get_context(session_id)
                self._dialog_testers[session_id] = tester
                logger.info(f"DialogTester created successfully for session {session_id}")
            except Exception as e:
                logger.error(f"Failed to create DialogTester for session {session_id}: {e}", exc_info=True)
                return None

        return self._dialog_testers[session_id]

    def get_context(self, session_id: str) -> DialogContext:
        """Получить контекст для сессии (создать если не существует)"""
        if session_id not in self._contexts:
            self._contexts[session_id] = DialogContext()
        return self._contexts[session_id]

    def clear_context(self, session_id: str, preserve_last_message: Optional[str] = None, explicit_clear: bool = False):
        """Очистить контекст для сессии
        
        Args:
            session_id: ID сессии
            preserve_last_message: Если указано, сохранить это сообщение для нового контекста
            explicit_clear: Если True, это явная очистка (через /clear_context), 
                          при которой нужно игнорировать всю предыдущую историю
        """
        if session_id in self._contexts:
            context = self._contexts[session_id]
            
            # Сохраняем pending_new_search_message ДО очистки (если не явная очистка)
            pending_message = None
            if not explicit_clear:
                pending_message = context.pending_new_search_message
            
            # При явной очистке НЕ сохраняем pending_new_search_message
            if explicit_clear:
                context.pending_new_search_message = None
                logger.info(f"Explicitly clearing context for session {session_id}, ignoring pending messages")
            
            # Очищаем контекст с указанием типа очистки
            context.clear(explicit_clear=explicit_clear)
            logger.info(f"Контекст сессии {session_id} очищен (explicit={explicit_clear})")
            
            # При явной очистке НЕ сохраняем сообщения в историю
            if explicit_clear:
                # Явная очистка - полностью игнорируем предыдущий контекст
                return
            
            # При обычной очистке восстанавливаем pending_new_search_message после очистки
            if pending_message:
                context.pending_new_search_message = pending_message
                logger.info(
                    f"Restored pending_new_search_message after context clear",
                    session_id=session_id,
                    message_preview=pending_message[:50],
                )
            
            # При обычной очистке (например, при подтверждении нового запроса) сохраняем сообщение
            # Приоритет: pending_new_search_message > preserve_last_message
            message_to_preserve = context.pending_new_search_message or preserve_last_message
            
            # Если есть сохраненное сообщение, добавляем его в историю контекста
            if message_to_preserve:
                # add_to_history принимает (user_message, system_response, intent)
                # Пока добавляем только сообщение пользователя, system_response будет добавлен после обработки
                context.conversation_history.append({
                    "type": "user",
                    "message": message_to_preserve,
                    "timestamp": datetime.now().isoformat(),
                })
                logger.info(
                    f"Preserved message in context after clear",
                    session_id=session_id,
                    message_preview=message_to_preserve[:50] if message_to_preserve else None,
                    source="pending_new_search" if context.pending_new_search_message else "preserve_last_message",
                )
        if session_id in self._dialog_testers:
            # Очищаем контекст в DialogTester
            tester_context = self._dialog_testers[session_id].context
            
            # При явной очистке полностью очищаем DialogTester без сохранения сообщений
            if explicit_clear:
                # Полностью очищаем контекст DialogTester
                if hasattr(tester_context, 'clear'):
                    # Проверяем, поддерживает ли метод explicit_clear
                    import inspect
                    sig = inspect.signature(tester_context.clear)
                    if 'explicit_clear' in sig.parameters:
                        tester_context.clear(explicit_clear=True)
                    else:
                        tester_context.clear()
                logger.info(f"DialogTester context explicitly cleared for session {session_id}")
            else:
                # При обычной очистке сохраняем pending_new_search_message
                pending_message = tester_context.pending_new_search_message if hasattr(tester_context, 'pending_new_search_message') else None
                
                if hasattr(tester_context, 'clear'):
                    tester_context.clear()
                
                # Приоритет: pending_new_search_message > preserve_last_message
                message_to_preserve = pending_message or preserve_last_message
                
                # Если есть сохраненное сообщение, добавляем его в историю DialogTester
                if message_to_preserve and hasattr(tester_context, 'conversation_history'):
                    tester_context.conversation_history.append({
                        "type": "user",
                        "message": message_to_preserve,
                        "timestamp": datetime.now().isoformat(),
                    })

    def _is_clear_command(self, message: str) -> bool:
        """Проверить, является ли сообщение командой очистки"""
        clear_keywords = [
            "очистить",
            "сбросить",
            "начать заново",
            "новый поиск",
            "очистить контекст",
            "сбросить параметры",
            "удалить все",
        ]
        message_lower = message.lower().strip()
        return any(keyword in message_lower for keyword in clear_keywords)

    def _has_new_search_marker(self, message: str) -> bool:
        """Проверить, содержит ли сообщение маркеры нового поиска"""
        new_search_markers = [
            "ищу",
            "хочу",
            "найди",
            "найти",
            "покажи",
            "покажите",
            "нужен",
            "нужна",
            "нужно",
            "нужны",
        ]
        message_lower = message.lower().strip()
        first_words = " ".join(message_lower.split()[:3])
        return any(
            marker in first_words or marker in message_lower for marker in new_search_markers
        )

    async def process_message(
        self, session_id: str, user_message: str
    ) -> Dict[str, Any]:
        """Обработать сообщение пользователя с учетом контекста

        Args:
            session_id: ID сессии
            user_message: Сообщение пользователя

        Returns:
            Результат обработки в формате:
            {
                "type": "ready_for_search" | "needs_clarification" | "confirmation" | "context_cleared" | ...
                "message": "текст ответа",
                "extracted_fields": {...},
                "show_search_button": bool,
                ...
            }
        """
        # Проверка таймаута
        context = self.get_context(session_id)
        if context.is_expired(timeout_minutes=self._context_timeout // 60):
            logger.info(f"Контекст сессии {session_id} истек, очищаем")
            context.clear()

        # Обновление активности
        context.update_activity()

        # Проверка на подтверждение очистки контекста (когда есть pending_new_search_message)
        # Это означает, что система только что спросила подтверждение, и пользователь подтверждает
        # Проверяем как команду очистки, так и явную команду /clear_context
        is_clear_confirmation = (
            context.pending_new_search_message and 
            (self._is_clear_command(user_message) or user_message.strip() == "/clear_context")
        )
        
        if is_clear_confirmation:
            # Пользователь подтвердил очистку - очищаем контекст БЕЗ explicit_clear
            # чтобы сохранить pending_new_search_message для обработки
            pending_message = context.pending_new_search_message
            logger.info(
                f"User confirmed context clear, preserving pending message",
                session_id=session_id,
                pending_message_preview=pending_message[:50],
                user_message=user_message[:50],
            )
            
            # Очищаем контекст БЕЗ explicit_clear, чтобы сохранить pending_new_search_message
            self.clear_context(session_id, explicit_clear=False)
            
            # Обрабатываем сохраненное сообщение после очистки
            if pending_message:
                # Очищаем pending_new_search_message перед обработкой, чтобы избежать повторной обработки
                context.pending_new_search_message = None
                logger.info(
                    f"Processing preserved message after context clear confirmation",
                    session_id=session_id,
                    message_preview=pending_message[:50],
                )
                # Рекурсивно обрабатываем сохраненное сообщение
                return await self.process_message(session_id, pending_message)

        # Проверка на команду очистки (явная команда, когда нет pending_new_search_message)
        if self._is_clear_command(user_message) and not context.pending_new_search_message:
            # Явная очистка контекста - передаем explicit_clear=True
            self.clear_context(session_id, explicit_clear=True)
            return {
                "type": "context_cleared",
                "message": "Контекст очищен. Можете начать новый поиск.",
                "show_search_button": False,
            }

        # ПРИОРИТЕТ: Проверка на ответ на подтверждение характеристик (ПЕРЕД проверкой нового поиска)
        # Если есть ожидаемый ответ на подтверждение - обрабатываем через DialogTester
        # DialogTester сам проверит pending_clarification и обработает изменение характеристик
        if context.pending_clarification:
            logger.info(
                f"Pending clarification detected, processing as confirmation response",
                session_id=session_id,
                pending_type=context.pending_clarification.get("type", "unknown"),
                message_preview=user_message[:50],
            )
            # Получаем DialogTester и передаем ему сообщение для обработки
            # DialogTester.process_message проверит pending_clarification и обработает изменение
            tester = self._get_dialog_tester(session_id)
            if tester:
                result = await tester.process_message(user_message)
                # Обрабатываем результат от DialogTester
                if isinstance(result, dict):
                    # Определяем, нужно ли показывать кнопку поиска
                    show_search_button = result.get("type") in [
                        "ready_for_search",
                        "confirmation",
                        "characteristics_confirmation",
                        "name_confirmation",
                    ]
                    if not show_search_button and context.extracted_fields:
                        has_name = bool(context.extracted_fields.get("name", "").strip())
                        has_category = bool(context.extracted_fields.get("category", "").strip())
                        if has_name or has_category:
                            show_search_button = True
                    result["show_search_button"] = show_search_button
                    return result
            # Если DialogTester не доступен, продолжаем обычную обработку
        
        # Проверка на новый поиск после завершенного поиска
        # Если поиск был завершен и пользователь отправляет новое сообщение - это может быть новый поиск
        if context.search_completed:
            # Проверяем, содержит ли сообщение маркеры нового поиска или это просто характеристика товара
            has_new_search_marker = self._has_new_search_marker(user_message)
            
            # Если есть маркеры нового поиска или сообщение похоже на новый запрос (не уточнение)
            # Предлагаем очистить контекст
            if has_new_search_marker or (context.extracted_fields and len(user_message.split()) <= 5):
                # Сохраняем запрос пользователя для обработки после очистки контекста
                context.pending_new_search_message = user_message
                logger.info(
                    f"New search detected after completed search, asking for confirmation",
                    session_id=session_id,
                    message_preview=user_message[:50],
                    has_marker=has_new_search_marker,
                )
                return {
                    "type": "confirm_clear_context",
                    "message": "У вас есть сохраненные характеристики. Очистить и начать новый поиск?",
                    "extracted_fields": context.extracted_fields.copy(),
                    "show_search_button": False,
                }
        
        # Проверка на маркеры нового поиска (обычная проверка)
        if self._has_new_search_marker(user_message):
            # Если есть активный контекст - спросить подтверждение
            if context.extracted_fields:
                # Сохраняем запрос пользователя для обработки после очистки контекста
                context.pending_new_search_message = user_message
                logger.info(
                    f"Saved pending new search message for processing after context clear",
                    session_id=session_id,
                    message_preview=user_message[:50],
                )
                return {
                    "type": "confirm_clear_context",
                    "message": "У вас есть сохраненные характеристики. Очистить и начать новый поиск?",
                    "extracted_fields": context.extracted_fields.copy(),
                    "show_search_button": False,
                }
            else:
                # Нет контекста - просто очищаем
                context.clear()

        # Получаем DialogTester для обработки сообщения
        tester = self._get_dialog_tester(session_id)
        if tester is None:
            logger.error(f"DialogTester is None for session {session_id}")
            return {
                "type": "error",
                "message": "Ошибка инициализации сервиса диалогового извлечения",
                "show_search_button": False,
            }

        # Если контекст был явно очищен, сбрасываем флаг при обработке нового сообщения
        # Это позволяет начать новый диалог без учета предыдущей истории
        if context.explicitly_cleared:
            logger.info(
                f"Processing message after explicit context clear, ignoring previous history",
                session_id=session_id,
                message_preview=user_message[:50],
            )
            # Флаг будет сброшен после успешной обработки сообщения
        
        # Обрабатываем сообщение через DialogTester
        try:
            # DEBUG: Print to console for immediate visibility
            print(f"\n[DialogExtractionService] Calling tester.process_message")
            print(f"[DialogExtractionService] Session: {session_id}")
            print(f"[DialogExtractionService] Message: {user_message[:100]}")
            if context.explicitly_cleared:
                print(f"[DialogExtractionService] Context was explicitly cleared, ignoring previous history")
            
            logger.info(f"Calling tester.process_message for session {session_id}, message: '{user_message[:100]}...'")
            result = await tester.process_message(user_message)
            
            print(f"[DialogExtractionService] tester.process_message returned")
            print(f"[DialogExtractionService] Result type: {type(result)}")
            if isinstance(result, dict):
                print(f"[DialogExtractionService] Result keys: {list(result.keys())}")
                print(f"[DialogExtractionService] Result['type']: {result.get('type')}")
                print(f"[DialogExtractionService] Result['message']: {result.get('message', 'NOT SET')[:100] if result.get('message') else 'EMPTY'}")
                print(f"[DialogExtractionService] Result['question']: {result.get('question', 'NOT SET')[:100] if result.get('question') else 'EMPTY'}")
            else:
                print(f"[DialogExtractionService] Result is NOT a dict! Type: {type(result)}")
            
            logger.info(
                f"DialogTester.process_message returned result",
                session_id=session_id,
                result_type=result.get("type") if isinstance(result, dict) else type(result).__name__,
                has_message=bool(result.get("message")) if isinstance(result, dict) else False,
                has_question=bool(result.get("question")) if isinstance(result, dict) else False,
                result_keys=list(result.keys()) if isinstance(result, dict) else None,
            )

            # Проверяем, что result - это словарь
            if not isinstance(result, dict):
                logger.error(f"DialogTester.process_message returned non-dict: {type(result)}")
                return {
                    "type": "error",
                    "message": f"Некорректный формат ответа от DialogTester: {type(result)}",
                    "show_search_button": False,
                }

            # Определяем, нужно ли показывать кнопку поиска
            # Кнопка показывается когда есть накопленные характеристики и можно начать поиск
            show_search_button = result.get("type") in [
                "ready_for_search",
                "confirmation",
                "characteristics_confirmation",
                "name_confirmation",  # Показываем кнопку при подтверждении имени товара
            ]
            
            # Дополнительная проверка: если есть extracted_fields с name или category - показываем кнопку
            if not show_search_button and context.extracted_fields:
                has_name = bool(context.extracted_fields.get("name", "").strip())
                has_category = bool(context.extracted_fields.get("category", "").strip())
                if has_name or has_category:
                    show_search_button = True
                    logger.info(
                        f"Enabling search button based on extracted fields",
                        session_id=session_id,
                        has_name=has_name,
                        has_category=has_category,
                    )

            # Добавляем информацию о кнопке поиска
            result["show_search_button"] = show_search_button

            # Добавляем извлеченные поля, если они есть
            if "extracted_fields" not in result and context.extracted_fields:
                result["extracted_fields"] = context.extracted_fields.copy()

            # Если контекст был явно очищен и сообщение успешно обработано, сбрасываем флаг
            # Это позволяет начать новый диалог без учета предыдущей истории
            if context.explicitly_cleared:
                context.explicitly_cleared = False
                logger.info(
                    f"Reset explicitly_cleared flag after successful message processing",
                    session_id=session_id,
                    result_type=result.get("type"),
                )
            
            # Логируем финальный результат перед возвратом
            logger.info(
                f"Final result before return",
                session_id=session_id,
                type=result.get("type"),
                has_message=bool(result.get("message")),
                message_preview=result.get("message", "")[:50] if result.get("message") else None,
                has_question=bool(result.get("question")),
                show_search_button=result.get("show_search_button"),
                has_extracted_fields=bool(result.get("extracted_fields")),
                extracted_fields_keys=list(result.get("extracted_fields", {}).keys()) if result.get("extracted_fields") else [],
            )

            return result

        except Exception as e:
            logger.error(f"Error processing message for session {session_id}: {e}", exc_info=True)
            return {
                "type": "error",
                "message": f"Ошибка обработки сообщения: {str(e)}",
                "show_search_button": False,
            }

    async def perform_search(
        self, session_id: str, limit: int = 4, mysql_db_provider=None
    ) -> tuple[List[ProductCard], Optional[float], Optional[float], Optional[float], Optional[str]]:
        """Выполнить поиск товаров по накопленным характеристикам

        Args:
            session_id: ID сессии
            limit: Количество результатов

        Returns:
            Tuple of (product_cards, search_time, vector_score, bm25_score, warning_message)
            warning_message: Специальное сообщение, если категория/name не найдены
        """
        print(f"\n[DialogExtractionService] perform_search called")
        print(f"[DialogExtractionService] Session: {session_id}")
        print(f"[DialogExtractionService] Limit: {limit}")
        
        logger.info("Starting perform_search", session_id=session_id, limit=limit)
        
        context = self.get_context(session_id)
        print(f"[DialogExtractionService] Context extracted_fields: {context.extracted_fields}")
        
        # УЛУЧШЕНИЕ: Проверка актуальности контекста перед поиском (без timestamp)
        # Проверяем, соответствует ли текущий контекст последнему сообщению пользователя
        tester = self._get_dialog_tester(session_id)
        if tester and context.conversation_history:
            # Получаем последние сообщения пользователя из истории
            recent_user_messages = [
                entry.get("message", "") 
                for entry in context.conversation_history[-5:]  # Последние 5 сообщений
                if entry.get("type") == "user" and entry.get("message", "").strip()
            ]
            
            if recent_user_messages:
                # Берем последнее сообщение пользователя
                last_user_message = recent_user_messages[-1]
                last_message_lower = last_user_message.lower().strip()
                
                # Проверяем маркеры информационных вопросов
                informational_markers = [
                    'у тебя есть', 'есть ли у вас', 'у вас есть', 'продаете ли вы',
                    'есть ли', 'имеются ли', 'представлены ли',
                    'какие материалы используются', 'из какого материала', 'какой материал',
                    'где производится', 'где изготавливается', 'кто производит', 'какой бренд',
                    'что такое', 'расскажи про', 'информация о', 'производство'
                ]
                is_informational = any(marker in last_message_lower for marker in informational_markers)
                
                # Проверяем, соответствует ли текущий контекст последнему сообщению
                # Если последнее сообщение - информационный вопрос, а контекст содержит старые данные - это несоответствие
                context_has_old_data = bool(context.extracted_fields.get("name") or context.extracted_fields.get("category"))
                
                # Проверяем, не является ли последнее сообщение новым запросом
                # Используем ContextualIntentAnalyzer для определения намерения
                try:
                    from scripts.prompts.extraction.test_dialog_extraction import ContextualIntentAnalyzer
                    analyzer = ContextualIntentAnalyzer()
                    
                    # Анализируем последнее сообщение в контексте диалога
                    analysis = await analyzer.analyze(
                        current_query=last_user_message,
                        context=context,  # Передаем объект DialogContext
                        conversation_history=None  # Будет взято из context
                    )
                    
                    is_new_query = analysis.get("is_new_query", False)
                    confidence = analysis.get("confidence", 0.0)
                    
                    logger.info(
                        "Context relevance check before search",
                        session_id=session_id,
                        last_message=last_user_message[:100],
                        is_new_query=is_new_query,
                        is_informational=is_informational,
                        confidence=confidence,
                        context_has_old_data=context_has_old_data,
                        current_context_fields=list(context.extracted_fields.keys())
                    )
                    
                    # Если последнее сообщение - новый запрос или информационный вопрос с высокой уверенностью
                    # И контекст содержит старые данные (не соответствует последнему сообщению)
                    should_reprocess = (
                        (is_new_query and confidence >= 0.7) or 
                        (is_informational and confidence >= 0.8)
                    ) and context_has_old_data
                    
                    if should_reprocess:
                        logger.warning(
                            "Context may be outdated, last message is a new query or informational question",
                            session_id=session_id,
                            last_message=last_user_message[:100],
                            is_new_query=is_new_query,
                            is_informational=is_informational,
                            context_has_old_data=context_has_old_data
                        )
                        # Обрабатываем последнее сообщение перед поиском
                        print(f"[DialogExtractionService] ⚠️  Обнаружено несоответствие контекста последнему сообщению, обрабатываю последнее сообщение перед поиском...")
                        result = await tester.process_message(last_user_message)
                        
                        # Если обработка привела к новому контексту - используем его
                        if result and result.get("type") in ["ready_for_search", "characteristics_confirmation", "needs_clarification"]:
                            logger.info(
                                "Last message processed, context updated",
                                session_id=session_id,
                                result_type=result.get("type"),
                                new_fields=list(context.extracted_fields.keys())
                            )
                            print(f"[DialogExtractionService] ✅ Контекст обновлен после обработки последнего сообщения")
                        else:
                            logger.info(
                                "Last message processed, but no context update needed",
                                session_id=session_id,
                                result_type=result.get("type") if result else None
                            )
                except Exception as e:
                    logger.warning(
                        f"Error checking context relevance: {e}",
                        session_id=session_id,
                        error=str(e)
                    )
                    # Продолжаем поиск с текущим контекстом при ошибке проверки
        
        if not context.extracted_fields:
            logger.warning(f"No extracted fields for session {session_id}")
            print(f"[DialogExtractionService] No extracted fields, returning empty results")
            return [], None, None, None, None

        if tester is None:
            logger.error(f"DialogTester is None for session {session_id}")
            print(f"[DialogExtractionService] DialogTester is None, returning empty results")
            return [], None, None, None, None

        try:
            # Получаем последние сообщения пользователя для проверки гендерных характеристик (один раз для всего поиска)
            # Собираем все последние сообщения пользователя, чтобы найти гендерные характеристики
            # даже если они были указаны в уточнении (например, "мужской" после "костюм")
            original_query = None
            original_query_combined = None
            
            # Сначала проверяем conversation_history
            if context.conversation_history:
                recent_user_messages = [
                    entry.get("message", "") 
                    for entry in context.conversation_history[-5:]
                    if entry.get("type") == "user" and entry.get("message", "").strip()
                ]
                if recent_user_messages:
                    # Берем последнее сообщение как основной запрос
                    original_query = recent_user_messages[-1]
                    # Объединяем последние 2-3 сообщения для более полной проверки гендеров
                    # Это помогает, когда пользователь сначала говорит "костюм", а потом уточняет "мужской"
                    if len(recent_user_messages) >= 2:
                        original_query_combined = " ".join(recent_user_messages[-2:])
                    else:
                        original_query_combined = original_query
            
            # Если в истории нет сообщений, но есть pending_new_search_message - используем его
            if not original_query and context.pending_new_search_message:
                original_query = context.pending_new_search_message
                original_query_combined = original_query
                logger.debug(
                    f"Using pending_new_search_message as original_query: '{original_query}'",
                    session_id=session_id
                )
            
            # Сохраняем для использования в циклах (используем объединенный запрос для лучшей проверки гендеров)
            self._last_original_query = original_query_combined or original_query
            
            logger.debug(
                f"Original query for gender check: '{original_query}', combined: '{original_query_combined}'",
                session_id=session_id
            )
            
            # Извлекаем поля для проверки
            extracted_name = context.extracted_fields.get("name", "").strip()
            extracted_category = context.extracted_fields.get("category", "").strip()
            
            # Сохраняем extracted_fields для использования в проверке гендеров
            # Это нужно, потому что гендер может быть сохранен в разных полях (features, style, purpose)
            self._last_extracted_fields = context.extracted_fields.copy()
            
            # ПРИОРИТЕТ ПОИСКА: если указан name - сначала ищем по name, затем по category
            # Это гарантирует, что мы найдем товары с точным совпадением name, даже если category не совпадает
            search_results = None
            warning_message = None
            
            if extracted_name:
                # Если указан name - сначала выполняем поиск по name (приоритет name над category)
                print(f"[DialogExtractionService] Performing name-first search for name: {extracted_name}")
                logger.info("Performing name-first search", 
                           session_id=session_id,
                           name=extracted_name,
                           category=extracted_category)
                
                # Поиск только по name (без category, чтобы найти все товары с таким name)
                name_only_fields = {k: v for k, v in context.extracted_fields.items() if k != "category"}
                name_search_results = await tester.perform_search(
                    extracted_fields=name_only_fields, limit=limit * 2
                )
                
                if name_search_results and name_search_results.get("results"):
                    name_results = name_search_results.get("results", [])
                    # Проверяем, есть ли товары с совпадением name в результатах
                    name_found = False
                    for result in name_results[:5]:  # Проверяем первые 5 результатов
                        payload = result.get("payload", {})
                        product_name = payload.get("product_name", "")
                        # Используем сохраненный original_query (получен в начале perform_search)
                        if self._check_name_match(extracted_name, product_name, require_exact=False, original_query=self._last_original_query):
                            name_found = True
                            break
                    
                    if name_found:
                        # Найдены товары с совпадением name - используем результаты поиска по name
                        search_results = name_search_results
                        logger.info(
                            "Name-first search found products with name match",
                            session_id=session_id,
                            name=extracted_name,
                            results_count=len(name_results),
                        )
                        print(f"[DialogExtractionService] Name-first search found {len(name_results)} results with name '{extracted_name}'")
            
            # Если указана категория и поиск по name не дал результатов - выполняем поиск по категории
            if not search_results and extracted_category:
                print(f"[DialogExtractionService] Performing category-first search for category: {extracted_category}")
                logger.info("Performing category-first search", 
                           session_id=session_id,
                           category=extracted_category,
                           name=extracted_name)
                
                # Поиск только по категории (без name, чтобы найти все товары из категории)
                category_only_fields = {k: v for k, v in context.extracted_fields.items() if k != "name"}
                category_search_results = await tester.perform_search(
                    extracted_fields=category_only_fields, limit=limit * 2
                )
                
                if category_search_results and category_search_results.get("results"):
                    category_results = category_search_results.get("results", [])
                    # Проверяем, есть ли товары из нужной категории в результатах
                    category_found = False
                    for result in category_results[:5]:  # Проверяем первые 5 результатов
                        payload = result.get("payload", {})
                        product_category = payload.get("category_name", "")
                        if self._check_category_match(extracted_category, product_category):
                            category_found = True
                            break
                    
                    if category_found:
                        # Найдены товары из нужной категории - используем результаты поиска по категории
                        search_results = category_search_results
                        logger.info(
                            "Category-first search found products from target category",
                            session_id=session_id,
                            category=extracted_category,
                            results_count=len(category_results),
                        )
                        print(f"[DialogExtractionService] Category-first search found {len(category_results)} results from category '{extracted_category}'")
            
            # Если поиск по name и category не дал результатов - выполняем общий поиск со всеми полями
            if not search_results:
                print(f"[DialogExtractionService] Performing general search with all fields...")
                logger.info("Performing general search with all fields", 
                           session_id=session_id,
                           category=extracted_category,
                           name=extracted_name,
                           all_fields=list(context.extracted_fields.keys()))
                
                search_results = await tester.perform_search(
                    extracted_fields=context.extracted_fields, limit=limit * 2  # Увеличиваем лимит для последующей фильтрации
                )
            
            print(f"[DialogExtractionService] tester.perform_search returned")
            print(f"[DialogExtractionService] Search results type: {type(search_results)}")
            if isinstance(search_results, dict):
                print(f"[DialogExtractionService] Search results keys: {list(search_results.keys())}")
                print(f"[DialogExtractionService] Results count: {len(search_results.get('results', []))}")
                # Логируем первые несколько результатов для диагностики
                sample_results = search_results.get('results', [])[:3]
                for idx, res in enumerate(sample_results):
                    print(f"[DialogExtractionService] Sample result {idx}: vector_score={res.get('vector_score')}, bm25_score={res.get('bm25_score')}, has_payload={bool(res.get('payload'))}")

            if not search_results:
                return [], None, None, None, warning_message if 'warning_message' in locals() else None

            # Извлекаем метрики
            search_time = search_results.get("search_time")
            results = search_results.get("results", [])
            
            # Логируем структуру результатов
            if results:
                logger.debug(
                    f"First result structure",
                    session_id=session_id,
                    result_keys=list(results[0].keys()) if results else [],
                    has_vector_score="vector_score" in (results[0] if results else {}),
                    has_bm25_score="bm25_score" in (results[0] if results else {}),
                    first_vector_score=results[0].get("vector_score") if results else None,
                    first_bm25_score=results[0].get("bm25_score") if results else None,
                )

            # Вычисляем средние scores
            vector_scores = [
                r.get("vector_score", 0.0) for r in results if r.get("vector_score")
            ]
            bm25_scores = [
                r.get("bm25_score", 0.0) for r in results if r.get("bm25_score")
            ]

            avg_vector_score = (
                sum(vector_scores) / len(vector_scores) if vector_scores else None
            )
            avg_bm25_score = sum(bm25_scores) / len(bm25_scores) if bm25_scores else None

            # Динамический лимит: если есть товары с BM25 Score = 1.0, показываем до 10
            max_bm25_score = max(bm25_scores) if bm25_scores else 0.0
            if max_bm25_score == 1.0:
                # Есть точные совпадения - показываем до 10 товаров (включая все с BM25=1.0)
                results_with_bm25_1_0 = [r for r in results if r.get("bm25_score") == 1.0]
                # Устанавливаем display_limit = 10, чтобы показать все товары с BM25=1.0 (до 10)
                display_limit = 10
                logger.info(
                    f"Found {len(results_with_bm25_1_0)} products with BM25 Score = 1.0, displaying up to {display_limit}",
                    session_id=session_id,
                    original_limit=limit,
                    new_limit=display_limit,
                    total_results=len(results),
                )
                # Ограничиваем результаты для отображения до 10 (чтобы показать все товары с BM25=1.0)
                results_for_display = results[:display_limit]
            else:
                results_for_display = results
                display_limit = limit

            # Собираем ID товаров для запроса в MySQL (из всех результатов, не только для отображения)
            product_ids = []
            product_data_map = {}  # Сохраняем данные из Qdrant для fallback
            for result in results_for_display:  # Используем results_for_display для ограничения количества запросов к MySQL
                payload = result.get("payload", {})
                product_id = payload.get("product_id")
                if product_id:
                    product_ids.append(str(product_id))
                    product_data_map[str(product_id)] = {
                        "payload": payload,
                        "result": result,
                    }
            
            # Конвертируем в ProductCard
            product_cards = []
            exact_match_cards = []  # Товары с точным совпадением name
            alternative_cards = []  # Товары из той же категории, но без точного совпадения name
            category_alternative_cards = []  # Товары из других категорий (для семантической фильтрации)
            
            # Пытаемся получить полные данные из MySQL
            logger.info(
                "Attempting to fetch product data from MySQL",
                session_id=session_id,
                has_mysql_db_provider=bool(mysql_db_provider),
                product_ids=product_ids,
                product_ids_count=len(product_ids),
            )
            print(f"[DialogExtractionService] Attempting MySQL fetch: has_provider={bool(mysql_db_provider)}, ids={product_ids}")
            
            if mysql_db_provider and product_ids:
                try:
                    from sqlalchemy import text
                    from app.services.product_service import product_service
                    
                    # mysql_db_provider - это функция из mysql_connection.mysql_db_provider
                    # Она возвращает функцию _provider, которая при вызове возвращает async generator
                    # Поэтому нужен двойной вызов: mysql_db_provider()()
                    # Это аналогично использованию в ai_worker.py и vector_product_service.py
                    async for mysql_db in mysql_db_provider()():
                        # Строим запрос для получения товаров по ID (аналогично vector_product_service и product_service)
                        placeholders = ",".join([f":id_{i}" for i in range(len(product_ids))])
                        query = f"""
                            SELECT 
                                c.id, c.name, c.price, c.url,
                                gal_first.image_small AS image_url_small,
                                COALESCE(prop_item.name, prop_color.value) AS color,
                                ctg.name AS category
                            FROM catalog c
                            LEFT JOIN category ctg ON c.category_id = ctg.id
                            LEFT JOIN (
                                SELECT ids, SUBSTRING_INDEX(GROUP_CONCAT(gal.image_small ORDER BY gal.id ASC SEPARATOR '||'), '||', 1) AS image_small
                                FROM gallery gal WHERE gal.show = 1 GROUP BY ids
                            ) gal_first ON gal_first.ids = c.id
                            LEFT JOIN catalog_property_value prop_color ON prop_color.catalog_id = c.id AND prop_color.property_id = 4
                            LEFT JOIN catalog_property_item prop_item ON prop_item.id = prop_color.value_id
                            WHERE c.id IN ({placeholders})
                            AND (c.stock > 0 OR c.stock_shops > 0 OR c.other > 0)
                        """
                        params = {f"id_{i}": int(pid) for i, pid in enumerate(product_ids)}
                        
                        logger.info(
                            "Executing MySQL query for products",
                            session_id=session_id,
                            query=query,
                            params=params,
                        )
                        print(f"[DialogExtractionService] Executing MySQL query with params: {params}")
                        
                        result = await mysql_db.execute(text(query), params)
                        rows = result.mappings().all()
                        
                        logger.info(
                            "MySQL query executed",
                            session_id=session_id,
                            rows_found=len(rows),
                            product_ids_requested=len(product_ids),
                        )
                        print(f"[DialogExtractionService] MySQL query returned {len(rows)} rows for {len(product_ids)} requested IDs")
                        
                        # Логируем первые несколько строк для отладки
                        if rows:
                            first_row = dict(rows[0])
                            logger.debug(
                                "Sample MySQL row",
                                session_id=session_id,
                                sample_row=first_row,
                            )
                            print(f"[DialogExtractionService] Sample row: id={first_row.get('id')}, name={first_row.get('name')}, price={first_row.get('price')}, url={first_row.get('url')}, image_url_small={first_row.get('image_url_small')}")
                        
                        # Создаем map полученных товаров
                        # rows уже в формате dict благодаря result.mappings().all()
                        fetched_products = {str(row["id"]): row for row in rows}
                        
                        # Создаем ProductCard, сохраняя порядок из результатов поиска
                        # Разделяем товары на точные совпадения и альтернативные
                        # (exact_match_cards и alternative_cards уже инициализированы выше)
                        
                        for product_id in product_ids:
                            product_data = product_data_map.get(product_id, {})
                            payload = product_data.get("payload", {})
                            result_data = product_data.get("result", {})
                            
                            if product_id in fetched_products:
                                # Используем данные из MySQL (полные данные)
                                row = fetched_products[product_id]
                                
                                # Логируем данные из MySQL перед созданием ProductCard
                                raw_price = row.get("price")
                                raw_url = row.get("url")
                                raw_image = row.get("image_url_small")
                                raw_color = row.get("color")
                                
                                logger.debug(
                                    f"Using MySQL data for product {product_id}",
                                    session_id=session_id,
                                    product_id=product_id,
                                    raw_price=raw_price,
                                    raw_url=raw_url,
                                    raw_image=raw_image,
                                    raw_color=raw_color,
                                )
                                print(f"[DialogExtractionService] MySQL data for {product_id}: price={raw_price}, url={raw_url}, image={raw_image}, color={raw_color}")
                                
                                # Обрабатываем цену
                                mysql_price = row.get("price")
                                if mysql_price is None:
                                    mysql_price = 0.0
                                else:
                                    try:
                                        mysql_price = float(mysql_price)
                                    except (ValueError, TypeError):
                                        mysql_price = 0.0
                                
                                # Обрабатываем URL и изображения
                                processed_image_url = product_service._image_url_handler(row.get("image_url_small"))
                                processed_product_url = product_service._product_url_handler(row.get("url"))
                                
                                logger.debug(
                                    f"Processed URLs for product {product_id}",
                                    session_id=session_id,
                                    product_id=product_id,
                                    processed_image_url=processed_image_url,
                                    processed_product_url=processed_product_url,
                                )
                                print(f"[DialogExtractionService] Processed URLs for {product_id}: image={processed_image_url}, product={processed_product_url}")
                                
                                # Получаем scores из result_data
                                vector_score = result_data.get("vector_score")
                                bm25_score = result_data.get("bm25_score")
                                
                                # Логируем scores для диагностики
                                logger.debug(
                                    f"Extracting scores for product {product_id}",
                                    session_id=session_id,
                                    product_id=product_id,
                                    vector_score=vector_score,
                                    bm25_score=bm25_score,
                                    result_data_keys=list(result_data.keys()) if result_data else [],
                                )
                                
                                # Если vector_score отсутствует или 0, проверяем напрямую из result
                                if vector_score is None or vector_score == 0.0:
                                    # Пробуем извлечь из исходного result
                                    original_result = product_data.get("result", {})
                                    if original_result and "vector_score" in original_result:
                                        vector_score = original_result.get("vector_score")
                                        logger.info(
                                            f"Found vector_score in original result for {product_id}: {vector_score}",
                                            session_id=session_id,
                                            product_id=product_id,
                                        )
                                
                                # Проверка соответствия названия товара извлеченному названию
                                # ПРИОРИТЕТ: сначала проверяем name, затем category
                                # Если name совпадает - это точное совпадение, независимо от category
                                product_name = row.get("name") or payload.get("product_name", "")
                                extracted_name = context.extracted_fields.get("name", "")
                                
                                # Используем сохраненный original_query (получен в начале perform_search)
                                # Если name указан, проверяем его строже (требуем частичного совпадения)
                                # Если name не указан, пропускаем проверку
                                name_match = self._check_name_match(extracted_name, product_name, require_exact=False, original_query=self._last_original_query)
                                
                                logger.debug(
                                    f"Name match check for product {product_id}",
                                    session_id=session_id,
                                    product_id=product_id,
                                    extracted_name=extracted_name,
                                    product_name=product_name,
                                    name_match=name_match,
                                )
                                
                                # Проверка соответствия категории товара извлеченной категории
                                product_category = row.get("category") or payload.get("category_name", "")
                                extracted_category = context.extracted_fields.get("category", "")
                                
                                category_match = self._check_category_match(extracted_category, product_category)
                                
                                logger.debug(
                                    f"Category match check for product {product_id}",
                                    session_id=session_id,
                                    product_id=product_id,
                                    extracted_category=extracted_category,
                                    product_category=product_category,
                                    category_match=category_match,
                                )
                                
                                # Создаем ProductCard (создаем до проверки категории, чтобы использовать для category_alternative_cards)
                                product_card = ProductCard(
                                    id=product_id,
                                    name=row.get("name") or payload.get("product_name", ""),
                                    image_url=processed_image_url,
                                    price=mysql_price,
                                    color=row.get("color") or payload.get("color"),
                                    product_url=processed_product_url,
                                    category=row.get("category") or payload.get("category_name", ""),
                                    vector_score=vector_score,
                                    bm25_score=bm25_score,
                                )
                                
                                # ПРИОРИТЕТ: если name совпадает - это точное совпадение, независимо от category
                                if extracted_name and name_match:
                                    # name совпадает - точное совпадение (приоритет name над category)
                                    exact_match_cards.append(product_card)
                                    logger.info(
                                        f"Product {product_id} added to exact_match: name match (category match: {category_match})",
                                        session_id=session_id,
                                        product_id=product_id,
                                        product_name=product_name,
                                        extracted_name=extracted_name,
                                        product_category=product_category,
                                        extracted_category=extracted_category,
                                        bm25_score=result_data.get("bm25_score", 0.0),
                                    )
                                elif category_match:
                                    # Категория совпадает, но name не совпадает (или не указан)
                                    if extracted_name and not name_match:
                                        # name указан и не совпадает - альтернативный товар из той же категории
                                        alternative_cards.append(product_card)
                                        logger.info(
                                            f"Product {product_id} added to alternatives: name mismatch but category match",
                                            session_id=session_id,
                                            product_id=product_id,
                                            product_name=product_name,
                                            extracted_name=extracted_name,
                                            product_category=product_category,
                                            extracted_category=extracted_category,
                                            bm25_score=result_data.get("bm25_score", 0.0),
                                        )
                                    else:
                                        # name не указан - точное совпадение (только по category)
                                        exact_match_cards.append(product_card)
                                        logger.info(
                                            f"Product {product_id} added to exact_match: category match (name not specified)",
                                            session_id=session_id,
                                            product_id=product_id,
                                            product_name=product_name,
                                            product_category=product_category,
                                            extracted_category=extracted_category,
                                            bm25_score=result_data.get("bm25_score", 0.0),
                                        )
                                else:
                                    # Категория не совпадает - добавляем в category_alternative_cards для последующей семантической фильтрации
                                    category_alternative_cards.append(product_card)
                                    logger.info(
                                        f"Product {product_id} added to category_alternatives: category mismatch (name match: {name_match})",
                                        session_id=session_id,
                                        product_id=product_id,
                                        product_name=row.get("name", ""),
                                        extracted_category=extracted_category,
                                        product_category=product_category,
                                        extracted_name=extracted_name,
                                        name_match=name_match,
                                    )
                                    print(f"[DialogExtractionService] Adding product {product_id} ({row.get('name', '')}) to category_alternatives: category mismatch (extracted: '{extracted_category}', product: '{product_category}')")
                                
                                # Логируем создание ProductCard
                                logger.info(
                                    f"Created ProductCard for product {product_id}",
                                    session_id=session_id,
                                    product_id=product_id,
                                    product_name=product_card.name,
                                    price=product_card.price,
                                    vector_score=vector_score,
                                    bm25_score=bm25_score,
                                    has_image=bool(product_card.image_url),
                                    has_color=bool(product_card.color),
                                    has_url=bool(product_card.product_url),
                                )
                                print(f"[DialogExtractionService] Product {product_id}: Vector Score: {vector_score}, BM25 Score: {bm25_score}")
                                
                                # Ограничиваем количество товаров для отображения (если динамический лимит применен)
                                if len(exact_match_cards) >= display_limit:
                                    break
                            else:
                                # Fallback: используем данные из Qdrant payload
                                # ПРИОРИТЕТ: сначала проверяем name, затем category
                                # Проверка соответствия названия товара извлеченному названию (для fallback)
                                product_name_fallback = payload.get("product_name", "")
                                extracted_name_fallback = context.extracted_fields.get("name", "")
                                
                                name_match_fallback = self._check_name_match(extracted_name_fallback, product_name_fallback, require_exact=False, original_query=self._last_original_query) if extracted_name_fallback else True
                                
                                # Проверка соответствия категории товара извлеченной категории (для fallback тоже)
                                product_category_fallback = payload.get("category_name", "")
                                extracted_category_fallback = context.extracted_fields.get("category", "")
                                
                                category_match_fallback = self._check_category_match(extracted_category_fallback, product_category_fallback)
                                
                                price_value = payload.get("price")
                                if price_value is None:
                                    price_value = 0.0
                                else:
                                    try:
                                        price_value = float(price_value)
                                    except (ValueError, TypeError):
                                        price_value = 0.0
                                
                                # Получаем scores из result_data
                                vector_score = result_data.get("vector_score")
                                bm25_score = result_data.get("bm25_score")
                                
                                product_card = ProductCard(
                                    id=str(product_id),
                                    name=payload.get("product_name", ""),
                                    category=payload.get("category_name", ""),
                                    price=price_value,
                                    product_url=payload.get("url", ""),
                                    vector_score=vector_score,
                                    bm25_score=bm25_score,
                                )
                                
                                # ПРИОРИТЕТ: если name совпадает - это точное совпадение, независимо от category
                                if extracted_name_fallback and name_match_fallback:
                                    # name совпадает - точное совпадение (приоритет name над category)
                                    exact_match_cards.append(product_card)
                                    logger.info(
                                        f"Product {product_id} added to exact_match (fallback): name match (category match: {category_match_fallback})",
                                        session_id=session_id,
                                        product_id=product_id,
                                        product_name=product_name_fallback,
                                        extracted_name=extracted_name_fallback,
                                        product_category=product_category_fallback,
                                        extracted_category=extracted_category_fallback,
                                        bm25_score=result_data.get("bm25_score", 0.0),
                                    )
                                elif category_match_fallback:
                                    # Категория совпадает, но name не совпадает (или не указан)
                                    if extracted_name_fallback and not name_match_fallback:
                                        # name указан и не совпадает - альтернативный товар из той же категории
                                        alternative_cards.append(product_card)
                                        logger.info(
                                            f"Product {product_id} added to alternatives (fallback): name mismatch but category match",
                                            session_id=session_id,
                                            product_id=product_id,
                                            product_name=product_name_fallback,
                                            extracted_name=extracted_name_fallback,
                                            product_category=product_category_fallback,
                                            extracted_category=extracted_category_fallback,
                                            bm25_score=result_data.get("bm25_score", 0.0),
                                        )
                                    else:
                                        # name не указан - точное совпадение (только по category)
                                        exact_match_cards.append(product_card)
                                        logger.info(
                                            f"Product {product_id} added to exact_match (fallback): category match (name not specified)",
                                            session_id=session_id,
                                            product_id=product_id,
                                            product_name=product_name_fallback,
                                            product_category=product_category_fallback,
                                            extracted_category=extracted_category_fallback,
                                            bm25_score=result_data.get("bm25_score", 0.0),
                                        )
                                else:
                                    # Категория не совпадает - добавляем в category_alternative_cards
                                    category_alternative_cards.append(product_card)
                                    logger.info(
                                        f"Product {product_id} added to category_alternatives (fallback): category mismatch (name match: {name_match_fallback})",
                                        session_id=session_id,
                                        product_id=product_id,
                                        product_name=payload.get("product_name", ""),
                                        extracted_category=extracted_category_fallback,
                                        product_category=product_category_fallback,
                                        extracted_name=extracted_name_fallback,
                                        name_match=name_match_fallback,
                                    )
                                
                                logger.info(
                                    f"Created ProductCard for product {product_id} (fallback from Qdrant)",
                                    session_id=session_id,
                                    product_id=product_id,
                                    product_name=product_card.name,
                                    price=product_card.price,
                                    vector_score=vector_score,
                                    bm25_score=bm25_score,
                                    has_image=bool(product_card.image_url),
                                    has_color=bool(product_card.color),
                                    has_url=bool(product_card.product_url),
                                )
                                print(f"[DialogExtractionService] Product {product_id} (Qdrant fallback): Vector Score: {vector_score}, BM25 Score: {bm25_score}")
                            
                            # Ограничиваем количество товаров для отображения (если динамический лимит применен)
                            if len(exact_match_cards) >= display_limit:
                                break
                        break
                except Exception as e:
                    logger.warning(
                        f"Failed to fetch product data from MySQL: {e}, using Qdrant payload data only",
                        session_id=session_id,
                        error=str(e),
                        exc_info=True,
                    )
                    # Fallback: используем только данные из Qdrant
                    for product_id in product_ids:
                        product_data = product_data_map.get(product_id, {})
                        payload = product_data.get("payload", {})
                        result_data = product_data.get("result", {})
                        
                        # Проверка соответствия категории товара извлеченной категории (для exception fallback)
                        product_category_exc = payload.get("category_name", "")
                        extracted_category_exc = context.extracted_fields.get("category", "")
                        
                        category_match_exc = self._check_category_match(extracted_category_exc, product_category_exc)
                        
                        # Если категория не совпадает - добавляем в category_alternative_cards
                        if not category_match_exc:
                            price_value_exc = payload.get("price")
                            if price_value_exc is None:
                                price_value_exc = 0.0
                            else:
                                try:
                                    price_value_exc = float(price_value_exc)
                                except (ValueError, TypeError):
                                    price_value_exc = 0.0
                            
                            vector_score_exc = result_data.get("vector_score")
                            bm25_score_exc = result_data.get("bm25_score")
                            
                            product_card_exc = ProductCard(
                                id=str(product_id),
                                name=payload.get("product_name", ""),
                                category=payload.get("category_name", ""),
                                price=price_value_exc,
                                product_url=payload.get("url", ""),
                                vector_score=vector_score_exc,
                                bm25_score=bm25_score_exc,
                            )
                            
                            category_alternative_cards.append(product_card_exc)
                            logger.info(
                                f"Product {product_id} added to category_alternatives (exception fallback): category mismatch",
                                session_id=session_id,
                                product_id=product_id,
                                product_name=payload.get("product_name", ""),
                                extracted_category=extracted_category_exc,
                                product_category=product_category_exc,
                            )
                            continue  # Пропускаем дальнейшую обработку этого товара
                        
                        # Если категория совпадает, проверяем name
                        # Проверка соответствия названия товара извлеченному названию (для exception fallback)
                        product_name_exc = payload.get("product_name", "")
                        extracted_name_exc = context.extracted_fields.get("name", "")
                        
                        name_match_exc = self._check_name_match(extracted_name_exc, product_name_exc, require_exact=False, original_query=self._last_original_query) if extracted_name_exc else True
                        
                        price_value = payload.get("price")
                        if price_value is None:
                            price_value = 0.0
                        else:
                            try:
                                price_value = float(price_value)
                            except (ValueError, TypeError):
                                price_value = 0.0
                        
                        try:
                            product_card = ProductCard(
                                id=str(product_id),
                                name=payload.get("product_name", ""),
                                category=payload.get("category_name", ""),
                                price=price_value,
                                product_url=payload.get("url", ""),
                                vector_score=result_data.get("vector_score"),
                                bm25_score=result_data.get("bm25_score"),
                            )
                            
                            # Приоритет поиска: сначала по категории, затем по name
                            if extracted_name_exc and not name_match_exc:
                                # Товар из той же категории, но без точного совпадения name - альтернативный
                                alternative_cards.append(product_card)
                                logger.info(
                                    f"Product {product_id} added to alternatives (exception fallback): name mismatch but category match",
                                    session_id=session_id,
                                    product_id=product_id,
                                    product_name=product_name_exc,
                                    extracted_name=extracted_name_exc,
                                    product_category=product_category_exc,
                                    extracted_category=extracted_category_exc,
                                )
                            else:
                                # name совпадает или не указан - точное совпадение
                                exact_match_cards.append(product_card)
                        except Exception as card_error:
                            logger.warning(
                                f"Failed to create ProductCard for product_id {product_id}: {card_error}",
                                session_id=session_id,
                                product_id=product_id,
                                error=str(card_error),
                            )
                            continue
            else:
                # Нет mysql_db_provider - используем только данные из Qdrant
                for product_id in product_ids:
                    product_data = product_data_map.get(product_id, {})
                    payload = product_data.get("payload", {})
                    result_data = product_data.get("result", {})
                    
                    # Проверка соответствия категории товара извлеченной категории
                    product_category_no_mysql = payload.get("category_name", "")
                    extracted_category_no_mysql = context.extracted_fields.get("category", "")
                    
                    category_match_no_mysql = self._check_category_match(extracted_category_no_mysql, product_category_no_mysql)
                    
                    # Если категория не совпадает - добавляем в category_alternative_cards
                    if not category_match_no_mysql:
                        price_value_no_mysql = payload.get("price")
                        if price_value_no_mysql is None:
                            price_value_no_mysql = 0.0
                        else:
                            try:
                                price_value_no_mysql = float(price_value_no_mysql)
                            except (ValueError, TypeError):
                                price_value_no_mysql = 0.0
                        
                        product_card_no_mysql = ProductCard(
                            id=str(product_id),
                            name=payload.get("product_name", ""),
                            category=payload.get("category_name", ""),
                            price=price_value_no_mysql,
                            product_url=payload.get("url", ""),
                            vector_score=result_data.get("vector_score"),
                            bm25_score=result_data.get("bm25_score"),
                        )
                        
                        category_alternative_cards.append(product_card_no_mysql)
                        logger.info(
                            f"Product {product_id} added to category_alternatives (no MySQL): category mismatch",
                            session_id=session_id,
                            product_id=product_id,
                            product_name=payload.get("product_name", ""),
                            extracted_category=extracted_category_no_mysql,
                            product_category=product_category_no_mysql,
                        )
                        continue  # Пропускаем дальнейшую обработку этого товара
                    
                    # Если категория совпадает, проверяем name
                    # Проверка соответствия названия товара извлеченному названию (для no MySQL)
                    product_name_no_mysql = payload.get("product_name", "")
                    extracted_name_no_mysql = context.extracted_fields.get("name", "")
                    
                    name_match_no_mysql = self._check_name_match(extracted_name_no_mysql, product_name_no_mysql, require_exact=False, original_query=self._last_original_query) if extracted_name_no_mysql else True
                    
                    price_value = payload.get("price")
                    if price_value is None:
                        price_value = 0.0
                    else:
                        try:
                            price_value = float(price_value)
                        except (ValueError, TypeError):
                            price_value = 0.0
                    
                    try:
                        product_card = ProductCard(
                            id=str(product_id),
                            name=payload.get("product_name", ""),
                            category=payload.get("category_name", ""),
                            price=price_value,
                            product_url=payload.get("url", ""),
                            vector_score=result_data.get("vector_score"),
                            bm25_score=result_data.get("bm25_score"),
                        )
                        
                        # Приоритет поиска: сначала по категории, затем по name
                        if extracted_name_no_mysql and not name_match_no_mysql:
                            # Товар из той же категории, но без точного совпадения name - альтернативный
                            alternative_cards.append(product_card)
                            logger.info(
                                f"Product {product_id} added to alternatives (no MySQL): name mismatch but category match",
                                session_id=session_id,
                                product_id=product_id,
                                product_name=product_name_no_mysql,
                                extracted_name=extracted_name_no_mysql,
                                product_category=product_category_no_mysql,
                                extracted_category=extracted_category_no_mysql,
                            )
                        else:
                            # name совпадает или не указан - точное совпадение
                            exact_match_cards.append(product_card)
                    except Exception as card_error:
                        logger.warning(
                            f"Failed to create ProductCard for product_id {product_id}: {card_error}",
                            session_id=session_id,
                            product_id=product_id,
                            error=str(card_error),
                        )
                        continue
            
            # Получаем извлеченную категорию для логирования
            extracted_category = context.extracted_fields.get("category", "")
            extracted_name = context.extracted_fields.get("name", "").strip()
            
            # Определяем, какие товары показывать
            # Если есть точные совпадения - показываем их
            # Если точных совпадений нет, но есть альтернативные товары из той же категории - показываем их с предупреждением
            
            # Проверяем, есть ли товары с BM25=1.0 в exact_match_cards для увеличения лимита
            if exact_match_cards:
                # Проверяем, есть ли товары с BM25=1.0
                exact_with_bm25_1 = [card for card in exact_match_cards if hasattr(card, 'bm25_score') and card.bm25_score == 1.0]
                if exact_with_bm25_1:
                    # Есть товары с BM25=1.0 - увеличиваем display_limit до 10 (чтобы показать все товары с BM25=1.0)
                    display_limit = 10
                    logger.info(
                        f"Found {len(exact_with_bm25_1)} exact match products with BM25 Score = 1.0, displaying up to {display_limit}",
                        session_id=session_id,
                        total_exact=len(exact_match_cards),
                        bm25_1_count=len(exact_with_bm25_1),
                        display_limit=display_limit,
                    )
                else:
                    # Нет товаров с BM25=1.0 - используем стандартный лимит
                    display_limit = limit
                
                # Применяем фильтрацию по полям с семантической проверкой
                filtered_exact_cards, excluded_exact_cards = await self._filter_products_by_field_semantics(
                    product_cards=exact_match_cards,
                    extracted_fields=context.extracted_fields,
                    product_data_map=product_data_map,
                    session_id=session_id
                )
                
                if filtered_exact_cards:
                    # Есть результаты после фильтрации - используем их
                    exact_match_cards = filtered_exact_cards
                    logger.info(
                        f"Applied field semantic filtering to exact matches: {len(filtered_exact_cards)} items passed",
                        session_id=session_id,
                        original_count=len(exact_match_cards),
                        filtered_count=len(filtered_exact_cards),
                        excluded_count=len(excluded_exact_cards),
                    )
                else:
                    # Нет результатов после фильтрации - показываем без фильтра с предупреждением
                    exact_match_cards = excluded_exact_cards if excluded_exact_cards else exact_match_cards
                    
                    # Формируем предупреждение о том, какие характеристики не найдены
                    filtered_fields = []
                    for field in self.FILTERABLE_FIELDS:
                        if context.extracted_fields.get(field, '').strip():
                            filtered_fields.append(field)
                    
                    if filtered_fields:
                        field_names_ru = [self.FIELD_NAMES_RU.get(f, f) for f in filtered_fields]
                        warning_message = (
                            f"Товары с такими характеристиками ({', '.join(field_names_ru)}) не найдены. "
                            f"Но мы можем предложить вам следующие товары:"
                        )
                        logger.info(
                            f"No exact matches after field filtering, showing unfiltered results with warning",
                            session_id=session_id,
                            filtered_fields=filtered_fields,
                            unfiltered_count=len(exact_match_cards),
                        )
                
                # Ограничиваем exact_match_cards до display_limit
                product_cards = exact_match_cards[:display_limit]
                logger.info(
                    f"Using exact match products ({len(product_cards)} items, limit: {display_limit})",
                    session_id=session_id,
                    exact_count=len(exact_match_cards),
                    displayed_count=len(product_cards),
                    alternative_count=len(alternative_cards),
                )
            elif alternative_cards:
                # Нет точных совпадений, но есть альтернативные товары из той же категории
                # Проверяем, есть ли товары с BM25=1.0 в alternative_cards для увеличения лимита
                alternative_with_bm25_1 = [card for card in alternative_cards if hasattr(card, 'bm25_score') and card.bm25_score == 1.0]
                if alternative_with_bm25_1:
                    # Есть товары с BM25=1.0 - увеличиваем display_limit до 10 (чтобы показать все товары с BM25=1.0)
                    display_limit = 10
                    logger.info(
                        f"Found {len(alternative_with_bm25_1)} alternative products with BM25 Score = 1.0, displaying up to {display_limit}",
                        session_id=session_id,
                        total_alternative=len(alternative_cards),
                        bm25_1_count=len(alternative_with_bm25_1),
                        display_limit=display_limit,
                    )
                else:
                    # Нет товаров с BM25=1.0 - используем стандартный лимит
                    display_limit = limit
                
                # Применяем фильтрацию по полям с семантической проверкой
                filtered_alternative_cards, excluded_alternative_cards = await self._filter_products_by_field_semantics(
                    product_cards=alternative_cards,
                    extracted_fields=context.extracted_fields,
                    product_data_map=product_data_map,
                    session_id=session_id
                )
                
                if filtered_alternative_cards:
                    # Есть результаты после фильтрации - используем их
                    alternative_cards = filtered_alternative_cards
                    logger.info(
                        f"Applied field semantic filtering to alternatives: {len(filtered_alternative_cards)} items passed",
                        session_id=session_id,
                        original_count=len(alternative_cards),
                        filtered_count=len(filtered_alternative_cards),
                        excluded_count=len(excluded_alternative_cards),
                    )
                else:
                    # Нет результатов после фильтрации - показываем без фильтра с предупреждением
                    alternative_cards = excluded_alternative_cards if excluded_alternative_cards else alternative_cards
                    
                    # Формируем предупреждение о том, какие характеристики не найдены
                    filtered_fields = []
                    for field in self.FILTERABLE_FIELDS:
                        if context.extracted_fields.get(field, '').strip():
                            filtered_fields.append(field)
                    
                    if filtered_fields:
                        field_names_ru = [self.FIELD_NAMES_RU.get(f, f) for f in filtered_fields]
                        warning_message = (
                            f"Точного совпадения по запросу '{extracted_name}' не найдено. "
                            f"Товары с такими характеристиками ({', '.join(field_names_ru)}) не найдены. "
                            f"Но мы можем предложить вам следующие товары из категории '{extracted_category or 'каталога'}':"
                        )
                        logger.info(
                            f"No alternatives after field filtering, showing unfiltered results with warning",
                            session_id=session_id,
                            filtered_fields=filtered_fields,
                            unfiltered_count=len(alternative_cards),
                        )
                    else:
                        warning_message = (
                            f"Точного совпадения по запросу '{extracted_name}' не найдено. "
                            f"Можем предложить следующие товары из категории '{extracted_category or 'каталога'}':"
                        )
                
                # Применяем семантическую фильтрацию для альтернативных товаров (общая семантика)
                if len(alternative_cards) > 1:
                    # Преобразуем ProductCard в формат для семантической фильтрации
                    alternative_results = []
                    for card in alternative_cards:
                        alternative_results.append({
                            "payload": {
                                "product_id": card.id,
                                "product_name": card.name,
                                "category_name": card.category,
                            },
                            "result": {
                                "vector_score": card.vector_score,
                                "bm25_score": card.bm25_score,
                            }
                        })
                    
                    # Применяем семантическую фильтрацию
                    filtered_alternatives = await self._filter_results_by_semantic_match(
                        results=alternative_results,
                        extracted_fields=context.extracted_fields,
                        session_id=session_id,
                        similarity_threshold=0.5  # Немного снижаем порог для альтернативных товаров
                    )
                    
                    # Преобразуем обратно в ProductCard
                    filtered_alternative_cards_semantic = []
                    filtered_ids = {r["payload"]["product_id"] for r in filtered_alternatives}
                    for card in alternative_cards:
                        if card.id in filtered_ids:
                            filtered_alternative_cards_semantic.append(card)
                    
                    if filtered_alternative_cards_semantic:
                        alternative_cards = filtered_alternative_cards_semantic
                        logger.info(
                            f"Applied semantic filtering to alternatives: {len(filtered_alternative_cards_semantic)} items",
                            session_id=session_id,
                            original_count=len(alternative_cards),
                            filtered_count=len(filtered_alternative_cards_semantic),
                        )
                
                product_cards = alternative_cards[:display_limit]  # Ограничиваем количество
                logger.info(
                    f"Using alternative products ({len(product_cards)} items) with warning message",
                    session_id=session_id,
                    extracted_name=extracted_name,
                    extracted_category=extracted_category,
                    alternative_count=len(alternative_cards),
                    displayed_count=len(product_cards),
                )
            # Если product_cards не был установлен выше, проверяем category_alternative_cards
            # (товары из других категорий, которые были собраны для семантической фильтрации)
            if not product_cards and category_alternative_cards:
                logger.info(
                    f"No exact or alternative matches found, checking category_alternatives ({len(category_alternative_cards)} items)",
                    session_id=session_id,
                    extracted_category=extracted_category,
                    extracted_name=extracted_name,
                    category_alternatives_count=len(category_alternative_cards),
                )
                print(f"[DialogExtractionService] No exact/alternative matches, applying semantic filtering to {len(category_alternative_cards)} category_alternatives")
                
                # Сначала применяем фильтрацию по полям с семантической проверкой
                filtered_category_by_fields, excluded_category_by_fields = await self._filter_products_by_field_semantics(
                    product_cards=category_alternative_cards,
                    extracted_fields=context.extracted_fields,
                    product_data_map=product_data_map,
                    session_id=session_id
                )
                
                # Используем отфильтрованные товары для дальнейшей обработки
                category_cards_for_semantic = filtered_category_by_fields if filtered_category_by_fields else category_alternative_cards
                
                if not filtered_category_by_fields and excluded_category_by_fields:
                    # Нет результатов после фильтрации по полям - используем исключенные с предупреждением
                    category_cards_for_semantic = excluded_category_by_fields
                    
                    # Формируем предупреждение о том, какие характеристики не найдены
                    filtered_fields = []
                    for field in self.FILTERABLE_FIELDS:
                        if context.extracted_fields.get(field, '').strip():
                            filtered_fields.append(field)
                    
                    if filtered_fields:
                        field_names_ru = [self.FIELD_NAMES_RU.get(f, f) for f in filtered_fields]
                        logger.info(
                            f"No category alternatives after field filtering, using unfiltered results",
                            session_id=session_id,
                            filtered_fields=filtered_fields,
                            unfiltered_count=len(category_cards_for_semantic),
                        )
                
                # Применяем общую семантическую фильтрацию к товарам из других категорий
                filtered_category_alternatives = await self._filter_product_cards_by_semantic_match(
                    product_cards=category_cards_for_semantic,
                    extracted_fields=context.extracted_fields,
                    session_id=session_id,
                    similarity_threshold=0.5  # Порог для семантической фильтрации
                )
                
                if filtered_category_alternatives:
                    # Проверяем, есть ли товары с BM25=1.0 в filtered_category_alternatives для увеличения лимита
                    category_with_bm25_1 = [card for card in filtered_category_alternatives if hasattr(card, 'bm25_score') and card.bm25_score == 1.0]
                    if category_with_bm25_1:
                        # Есть товары с BM25=1.0 - увеличиваем display_limit до 10 (чтобы показать все товары с BM25=1.0)
                        display_limit = 10
                        logger.info(
                            f"Found {len(category_with_bm25_1)} category alternative products with BM25 Score = 1.0, displaying up to {display_limit}",
                            session_id=session_id,
                            total_category_alternative=len(filtered_category_alternatives),
                            bm25_1_count=len(category_with_bm25_1),
                            display_limit=display_limit,
                        )
                    else:
                        # Нет товаров с BM25=1.0 - используем стандартный лимит
                        display_limit = limit
                    
                    product_cards = filtered_category_alternatives[:display_limit]  # Ограничиваем количество
                    
                    # Формируем предупреждение с учетом фильтрации по полям
                    if not filtered_category_by_fields and excluded_category_by_fields:
                        # Была применена фильтрация по полям, но ничего не найдено
                        filtered_fields = []
                        for field in ['material', 'color', 'size', 'purpose', 'style', 'design_details']:
                            if context.extracted_fields.get(field, '').strip():
                                filtered_fields.append(field)
                        
                        if filtered_fields:
                            field_names = {
                                'material': 'материал',
                                'color': 'цвет',
                                'size': 'размер',
                                'purpose': 'назначение',
                                'style': 'стиль',
                                'design_details': 'детали дизайна'
                            }
                            field_names_ru = [field_names.get(f, f) for f in filtered_fields]
                            warning_message = (
                                f"Точного совпадения по запросу '{extracted_name}' в категории '{extracted_category or 'каталога'}' не найдено. "
                                f"Товары с такими характеристиками ({', '.join(field_names_ru)}) не найдены. "
                                f"Но мы можем предложить вам следующие семантически близкие товары:"
                            )
                        else:
                            warning_message = (
                                f"Точного совпадения по запросу '{extracted_name}' в категории '{extracted_category or 'каталога'}' не найдено. "
                                f"Можем предложить следующие семантически близкие товары:"
                            )
                    else:
                        warning_message = (
                            f"Точного совпадения по запросу '{extracted_name}' в категории '{extracted_category or 'каталога'}' не найдено. "
                            f"Можем предложить следующие семантически близкие товары:"
                        )
                    logger.info(
                        f"Using category_alternative products after semantic filtering ({len(product_cards)} items)",
                        session_id=session_id,
                        extracted_name=extracted_name,
                        extracted_category=extracted_category,
                        original_category_alternatives_count=len(category_alternative_cards),
                        filtered_count=len(filtered_category_alternatives),
                        displayed_count=len(product_cards),
                    )
                else:
                    logger.info(
                        f"Category_alternatives filtered out by semantic matching",
                        session_id=session_id,
                        original_count=len(category_alternative_cards),
                    )
            
            # Проверяем, остались ли товары после фильтрации по категории
            # Если товаров нет и есть альтернативные поля (room, purpose, occasion) - выполняем альтернативный поиск
            if not product_cards:
                # Проверяем наличие альтернативных полей для поиска
                alternative_fields = {
                    "purpose": context.extracted_fields.get("purpose", "").strip(),
                    "room": context.extracted_fields.get("room", "").strip(),
                    "occasion": context.extracted_fields.get("occasion", "").strip(),
                }
                
                has_alternative_fields = any(alternative_fields.values())
                
                # Если есть category/name и они не дали результатов, но есть альтернативные поля - выполняем альтернативный поиск
                if (extracted_category or extracted_name) and has_alternative_fields:
                    logger.info(
                        f"No products found after category filtering, performing alternative search by purpose/room/occasion",
                        session_id=session_id,
                        extracted_category=extracted_category,
                        extracted_name=extracted_name,
                        alternative_fields={k: v for k, v in alternative_fields.items() if v},
                        total_results_before_filter=len(product_ids),
                    )
                    print(f"[DialogExtractionService] No products found after category filtering, performing alternative search by room/purpose/occasion")
                    
                    # Выполняем альтернативный поиск только по purpose, room, occasion
                    search_fields_alternative = {k: v for k, v in alternative_fields.items() if v}
                    
                    # Добавляем другие поля (material, color, style) для улучшения поиска
                    additional_fields = {
                        k: v for k, v in context.extracted_fields.items() 
                        if k in ["material", "color", "style"] and v and v.strip()
                    }
                    search_fields_alternative.update(additional_fields)
                    
                    # Выполняем альтернативный поиск
                    alternative_search_results = await tester.perform_search(
                        extracted_fields=search_fields_alternative, limit=limit * 2
                    )
                    
                    if alternative_search_results:
                        # Обрабатываем результаты альтернативного поиска
                        alternative_results = alternative_search_results.get("results", [])
                        
                        # Фильтруем по смысловому соответствию
                        # Используем все извлеченные поля (включая name и category) для лучшей релевантности
                        if alternative_results:
                            # Создаем расширенные поля для семантической фильтрации
                            # Включаем name и category, даже если они не были найдены в БД
                            semantic_fields = context.extracted_fields.copy()
                            # Добавляем room/purpose/occasion из альтернативных полей, если они есть
                            semantic_fields.update({k: v for k, v in alternative_fields.items() if v})
                            
                            filtered_alternative = await self._filter_results_by_semantic_match(
                                results=alternative_results,
                                extracted_fields=semantic_fields,  # Используем все поля для лучшей релевантности
                                session_id=session_id,
                                similarity_threshold=0.5  # Немного снижаем порог для альтернативного поиска
                            )
                            if filtered_alternative:
                                alternative_results = filtered_alternative
                                logger.info(
                                    f"Filtered alternative search results by semantic match",
                                    session_id=session_id,
                                    original_count=len(alternative_search_results.get("results", [])),
                                    filtered_count=len(alternative_results),
                                )
                        
                        # Если есть результаты альтернативного поиска - используем их
                        if alternative_results:
                            # Обновляем результаты для обработки
                            search_results = {
                                "results": alternative_results,
                                "search_time": alternative_search_results.get("search_time", 0),
                            }
                            
                            # Формируем предупреждающее сообщение
                            warning_parts = []
                            if extracted_category:
                                warning_parts.append(f"категории '{extracted_category}'")
                            if extracted_name:
                                warning_parts.append(f"наименования '{extracted_name}'")
                            
                            warning_message = (
                                f"К сожалению, подходящего товара с указанными {' и '.join(warning_parts) if warning_parts else 'параметрами'} у нас нет. "
                                f"Но мы можем предложить вам следующие товары:"
                            )
                            
                            # Пересчитываем метрики и создаем ProductCard для альтернативных результатов
                            # Нужно повторить обработку результатов
                            search_time = alternative_search_results.get("search_time")
                            results = alternative_results
                            
                            # Вычисляем средние scores
                            vector_scores = [
                                r.get("vector_score", 0.0) for r in results if r.get("vector_score")
                            ]
                            bm25_scores = [
                                r.get("bm25_score", 0.0) for r in results if r.get("bm25_score")
                            ]
                            
                            avg_vector_score = (
                                sum(vector_scores) / len(vector_scores) if vector_scores else None
                            )
                            avg_bm25_score = sum(bm25_scores) / len(bm25_scores) if bm25_scores else None
                            
                            # Динамический лимит
                            max_bm25_score = max(bm25_scores) if bm25_scores else 0.0
                            if max_bm25_score == 1.0:
                                results_with_bm25_1_0 = [r for r in results if r.get("bm25_score") == 1.0]
                                display_limit = min(10, len(results_with_bm25_1_0))
                                if display_limit > limit:
                                    results_for_display = results[:display_limit]
                                else:
                                    results_for_display = results
                            else:
                                results_for_display = results
                                display_limit = limit
                            
                            # Собираем ID товаров для запроса в MySQL
                            product_ids = []
                            product_data_map = {}
                            for result in results_for_display:
                                payload = result.get("payload", {})
                                product_id = payload.get("product_id")
                                if product_id:
                                    product_ids.append(str(product_id))
                                    product_data_map[str(product_id)] = {
                                        "payload": payload,
                                        "result": result,
                                    }
                            
                            # Сбрасываем product_cards для повторной обработки
                            product_cards = []
                            
                            # Пытаемся получить полные данные из MySQL (повторяем логику обработки)
                            if mysql_db_provider and product_ids:
                                try:
                                    from sqlalchemy import text
                                    from app.services.product_service import product_service
                                    
                                    async for mysql_db in mysql_db_provider()():
                                        placeholders = ",".join([f":id_{i}" for i in range(len(product_ids))])
                                        query = f"""
                                            SELECT 
                                                c.id, c.name, c.price, c.url,
                                                gal_first.image_small AS image_url_small,
                                                COALESCE(prop_item.name, prop_color.value) AS color,
                                                ctg.name AS category
                                            FROM catalog c
                                            LEFT JOIN category ctg ON c.category_id = ctg.id
                                            LEFT JOIN (
                                                SELECT ids, SUBSTRING_INDEX(GROUP_CONCAT(gal.image_small ORDER BY gal.id ASC SEPARATOR '||'), '||', 1) AS image_small
                                                FROM gallery gal WHERE gal.show = 1 GROUP BY ids
                                            ) gal_first ON gal_first.ids = c.id
                                            LEFT JOIN catalog_property_value prop_color ON prop_color.catalog_id = c.id AND prop_color.property_id = 4
                                            LEFT JOIN catalog_property_item prop_item ON prop_item.id = prop_color.value_id
                                            WHERE c.id IN ({placeholders})
                                            AND (c.stock > 0 OR c.stock_shops > 0 OR c.other > 0)
                                        """
                                        params = {f"id_{i}": int(pid) for i, pid in enumerate(product_ids)}
                                        
                                        result = await mysql_db.execute(text(query), params)
                                        rows = result.mappings().all()  # Используем mappings() для получения dict
                                        
                                        # Создаем map полученных товаров
                                        # rows уже в формате dict благодаря result.mappings().all()
                                        fetched_products = {str(row["id"]): row for row in rows}
                                        
                                        # Создаем ProductCard для альтернативных результатов
                                        # НЕ применяем фильтр по категории для альтернативного поиска
                                        for product_id in product_ids:
                                            product_data = product_data_map.get(product_id, {})
                                            payload = product_data.get("payload", {})
                                            result_data = product_data.get("result", {})
                                            
                                            if product_id in fetched_products:
                                                row = fetched_products[product_id]
                                                
                                                mysql_price = row.get("price")
                                                if mysql_price is None:
                                                    mysql_price = 0.0
                                                else:
                                                    try:
                                                        mysql_price = float(mysql_price)
                                                    except (ValueError, TypeError):
                                                        mysql_price = 0.0
                                                
                                                processed_image_url = product_service._image_url_handler(row.get("image_url_small"))
                                                processed_product_url = product_service._product_url_handler(row.get("url"))
                                                
                                                vector_score = result_data.get("vector_score")
                                                bm25_score = result_data.get("bm25_score")
                                                
                                                # Для альтернативного поиска НЕ проверяем соответствие категории
                                                product_card = ProductCard(
                                                    id=product_id,
                                                    name=row.get("name") or payload.get("product_name", ""),
                                                    image_url=processed_image_url,
                                                    price=mysql_price,
                                                    color=row.get("color") or payload.get("color"),
                                                    product_url=processed_product_url,
                                                    category=row.get("category") or payload.get("category_name", ""),
                                                    vector_score=vector_score,
                                                    bm25_score=bm25_score,
                                                )
                                                
                                                product_cards.append(product_card)
                                                
                                                if len(product_cards) >= display_limit:
                                                    break
                                        break
                                except Exception as e:
                                    logger.warning(
                                        f"Failed to fetch product data from MySQL for alternative search: {e}",
                                        session_id=session_id,
                                        error=str(e),
                                        exc_info=True,
                                    )
                                    # Fallback: используем данные из Qdrant
                                    for product_id in product_ids[:display_limit]:
                                        product_data = product_data_map.get(product_id, {})
                                        payload = product_data.get("payload", {})
                                        result_data = product_data.get("result", {})
                                        
                                        price_value = payload.get("price")
                                        if price_value is None:
                                            price_value = 0.0
                                        else:
                                            try:
                                                price_value = float(price_value)
                                            except (ValueError, TypeError):
                                                price_value = 0.0
                                        
                                        try:
                                            product_card = ProductCard(
                                                id=str(product_id),
                                                name=payload.get("product_name", ""),
                                                category=payload.get("category_name", ""),
                                                price=price_value,
                                                product_url=payload.get("url", ""),
                                                vector_score=result_data.get("vector_score"),
                                                bm25_score=result_data.get("bm25_score"),
                                            )
                                            product_cards.append(product_card)
                                        except Exception as card_error:
                                            logger.warning(
                                                f"Failed to create ProductCard for product_id {product_id}: {card_error}",
                                                session_id=session_id,
                                                product_id=product_id,
                                                error=str(card_error),
                                            )
                                            continue
                        else:
                            # Нет результатов альтернативного поиска
                            logger.warning(
                                f"No results from alternative search",
                                session_id=session_id,
                            )
                elif not has_alternative_fields:
                    # Нет альтернативных полей
                    logger.warning(
                        f"No products found and no alternative fields (purpose/room/occasion) for search",
                        session_id=session_id,
                        extracted_category=extracted_category,
                        extracted_name=extracted_name,
                        total_results_before_filter=len(product_ids),
                    )
                    return [], None, None, None, "К сожалению, по Вашему запросу ничего не найдено.\nПопробуйте переформулировать запрос."
            
            # Логируем итоговую информацию
            print(f"[DialogExtractionService] Total product cards created: {len(product_cards)}")
            logger.info(
                "Product cards created",
                session_id=session_id,
                total_cards=len(product_cards),
                search_time=search_time,
                avg_vector_score=avg_vector_score,
                avg_bm25_score=avg_bm25_score,
                extracted_category=extracted_category,
                has_warning_message=bool(warning_message),
            )

            # Отмечаем, что поиск завершен
            context.search_completed = True

            return product_cards, search_time, avg_vector_score, avg_bm25_score, warning_message

        except Exception as e:
            logger.error(f"Error performing search for session {session_id}: {e}", exc_info=True)
            return [], None, None, None, None

    def get_extracted_fields(self, session_id: str) -> Dict[str, str]:
        """Получить извлеченные поля для сессии"""
        context = self.get_context(session_id)
        return context.extracted_fields.copy()

    async def update_extracted_fields(
        self, session_id: str, fields: Dict[str, str], remove_empty: bool = False
    ):
        """Обновить извлеченные поля для сессии (для редактирования)"""
        context = self.get_context(session_id)
        tester = self._get_dialog_tester(session_id)
        extractor = tester.extractor if tester else None
        # Обновляем через метод update контекста
        await context.update(fields, remove_empty=remove_empty, extractor=extractor)
        context.update_activity()

    async def shutdown(self):
        """Остановить сервис и очистить ресурсы"""
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass


# Глобальный экземпляр сервиса
dialog_extraction_service = DialogExtractionService()

