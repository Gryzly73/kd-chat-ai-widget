#!/usr/bin/env python3
"""
Скрипт для векторного поиска товаров с учетом категорий и характеристик (материал, цвет, размер)
Использование: 
  python -m scripts.yandexgpt.search_products_full_characteristics "текст запроса" [--limit N] [--qdrant-url URL]
  python -m scripts.yandexgpt.search_products_full_characteristics --batch [--queries-file FILE] [--output-file FILE]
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
import hashlib
from pathlib import Path
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()

# Добавить путь к scripts для импорта универсального сервиса
scripts_path = os.path.join(os.path.dirname(__file__), '..')
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

from scripts.core.universal_embedding_service import UniversalEmbeddingService, EmbeddingMethod

# Импортируем общую функцию структурирования
try:
    from scripts.core.product_text_structure import structure_product_text
except ImportError:
    # Fallback для относительного импорта
    import sys
    import os
    sys.path.insert(0, os.path.dirname(__file__))
    from scripts.core.product_text_structure import structure_product_text
import pymysql
from pymysql.cursors import DictCursor

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Создаем папку results если её нет
RESULTS_DIR = Path(__file__).parent.parent.parent / 'results'
RESULTS_DIR.mkdir(exist_ok=True)


class FullCharacteristicsProductSearch:
    """Векторный поиск товаров с учетом категорий и характеристик (материал, цвет, размер)"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings_full_characteristics"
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
        
        # Путь к файлу с извлеченными данными
        self.extracted_data_file = RESULTS_DIR / 'extracted_characteristics.json'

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

    def _compute_hash(self, text: str) -> str:
        """Вычислить hash для текста"""
        return hashlib.md5(text.encode('utf-8')).hexdigest()

    def load_extracted_data(self) -> Dict[str, Any]:
        """Загрузить ранее извлеченные данные из JSON"""
        if not self.extracted_data_file.exists():
            return {}
        
        try:
            with open(self.extracted_data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                logger.info(f"[CACHE] Загружено {len(data.get('products', {}))} записей из кэша")
                return data
        except Exception as e:
            logger.warning(f"[CACHE] Ошибка загрузки кэша: {e}")
            return {}

    def save_extracted_data(self, extracted_data: Dict[str, Any]):
        """Сохранить извлеченные данные в JSON"""
        try:
            with open(self.extracted_data_file, 'w', encoding='utf-8') as f:
                json.dump(extracted_data, f, ensure_ascii=False, indent=2)
            logger.info(f"[CACHE] Сохранено {len(extracted_data.get('products', {}))} записей в кэш")
        except Exception as e:
            logger.error(f"[CACHE] Ошибка сохранения кэша: {e}")

    async def extract_characteristics_from_product(self, product: Dict[str, Any]) -> Dict[str, Any]:
        """
        Извлечь структурированные характеристики из товара (short и text)
        
        Возвращает: {
            "category": "...",
            "name": "...",
            "material": "...",
            "color": "...",
            "size": "..."
        }
        """
        product_id = product.get('id')
        name = product.get('name', '')
        short = product.get('short', '')
        text = product.get('text', '')
        category_name = product.get('category_name', '')
        
        # Объединяем short и text для анализа
        combined_text = f"{short} {text}".strip()
        
        if not combined_text and not name:
            return {
                "category": category_name or "",
                "name": "",
                "material": "",
                "color": "",
                "size": ""
            }
        
        try:
            logger.info(f"[EXTRACTION] Извлекаем характеристики для товара {product_id}: '{name[:50]}...'")
            
            # Загружаем категории из БД
            db_categories = self.load_categories_from_db()
            
            # Промпт для извлечения структурированных данных из неструктурированного текста
            system_prompt = """Ты помощник для извлечения структурированной информации о товаре из неструктурированных описаний.

ТВОЯ ЗАДАЧА: 
Извлеки из текста только важную информацию: название товара, категорию, материал, цвет и размер.
Игнорируй рекламные фразы, общие слова и "воду" в описании.

ПРАВИЛА ИЗВЛЕЧЕНИЯ:
1. НАЗВАНИЕ ТОВАРА:
   - Извлеки точное название товара (пижама, костюм, постельное белье и т.д.)
   - Если название указано отдельно, используй его
   - Если название в тексте, найди основное наименование товара

2. КАТЕГОРИЯ:
   - Извлеки категорию товара (текстиль, посуда, декор, аксессуары и т.д.)
   - Если категория явно не указана, но можно определить по названию - укажи её
   - Если категория неизвестна, верни пустую строку

3. МАТЕРИАЛ:
   - Извлеки ТОЛЬКО материал изготовления (хлопок, лен, полиэстер, керамика и т.д.)
   - Игнорируй описательные слова (мягкий, качественный, премиум и т.д.)
   - Если материала нет или не указан явно, верни пустую строку
   - Примеры правильных ответов: "хлопок", "100% хлопок", "лен", "полиэстер", "керамика"
   - Примеры НЕПРАВИЛЬНЫХ: "мягкий материал", "качественная ткань" (слишком общее)

4. ЦВЕТ:
   - Извлеки ТОЛЬКО название цвета (красный, синий, белый, бежевый и т.д.)
   - Игнорируй описательные слова (яркий, нежный, насыщенный и т.д.)
   - Если цвета нет или не указан явно, верни пустую строку
   - Примеры правильных ответов: "красный", "синий", "бежевый", "многоцветный"
   - Примеры НЕПРАВИЛЬНЫХ: "яркий цвет", "красивый оттенок" (слишком общее)

5. РАЗМЕР:
   - Извлеки ТОЛЬКО размер или размеры (S, M, L, XL, 50x70, 40-42 и т.д.)
   - Если размера нет или не указан явно, верни пустую строку
   - Примеры правильных ответов: "M", "S-L", "50x70", "40-42", "универсальный"
   - Примеры НЕПРАВИЛЬНЫХ: "разные размеры" (если не указаны конкретно)

ВАЖНО:
- Извлекай только ФАКТИЧЕСКУЮ информацию, игнорируй рекламные фразы
- Если информация не найдена явно, верни пустую строку (не придумывай)
- Верни ответ в формате JSON: {"name": "...", "category": "...", "material": "...", "color": "...", "size": "..."}

ПРИМЕРЫ:
Текст: "Пижама женская из мягкого 100% хлопка, красного цвета, размеры S, M, L. Идеально подходит для отдыха."
→ {"name": "пижама", "category": "текстиль", "material": "хлопок", "color": "красный", "size": "S, M, L"}

Текст: "Красивая пижама для дома, выполнена из качественного материала, представлена в нескольких размерах"
→ {"name": "пижама", "category": "текстиль", "material": "", "color": "", "size": ""}

Текст: "Кружка керамическая белая, объем 350мл"
→ {"name": "кружка", "category": "посуда", "material": "керамика", "color": "белый", "size": ""}

Текст: "Постельное белье из льна, бежевого цвета, размер 50x70"
→ {"name": "постельное белье", "category": "текстиль", "material": "лен", "color": "бежевый", "size": "50x70"}"""
            
            # Формируем текст для анализа
            analysis_text = name
            if combined_text:
                analysis_text = f"{name}\n\n{combined_text}" if name else combined_text
            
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
                    "maxTokens": 200
                },
                "messages": [
                    {
                        "role": "system",
                        "text": system_prompt
                    },
                    {
                        "role": "user",
                        "text": analysis_text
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
                    # Если LLM вернул список вместо объекта, берем первый элемент
                    if isinstance(extracted_data, list):
                        if len(extracted_data) > 0 and isinstance(extracted_data[0], dict):
                            extracted_data = extracted_data[0]
                        else:
                            extracted_data = {}
                    elif not isinstance(extracted_data, dict):
                        extracted_data = {}
                    
                    # Проверяем наличие обязательных полей
                    result = {
                        "category": (extracted_data.get('category') or '') or category_name or "",
                        "name": (extracted_data.get('name') or '') or name or "",
                        "material": (extracted_data.get('material') or '').strip(),
                        "color": (extracted_data.get('color') or '').strip(),
                        "size": (extracted_data.get('size') or '').strip()
                    }
                    
                    # Нормализуем категорию через БД
                    if result["category"]:
                        result["category"] = self.normalize_category(result["category"], result["name"], db_categories)
                    elif category_name:
                        result["category"] = category_name
                    
                    logger.info(f"[EXTRACTION] Извлечено для {product_id}: category='{result['category']}', material='{result['material']}', color='{result['color']}', size='{result['size']}'")
                    return result
                    
                except Exception as e:
                    logger.warning(f"[EXTRACTION] Не удалось распарсить JSON для {product_id}: {e}, текст: '{cleaned_text[:100]}...'")
                    # Пытаемся найти JSON в тексте
                    try:
                        json_match = re.search(r'\{[^}]+\}', cleaned_text)
                        if json_match:
                            json_str = json_match.group(0)
                            extracted_data = json.loads(json_str)
                            # Если LLM вернул список вместо объекта, берем первый элемент
                            if isinstance(extracted_data, list):
                                if len(extracted_data) > 0 and isinstance(extracted_data[0], dict):
                                    extracted_data = extracted_data[0]
                                else:
                                    extracted_data = {}
                            elif not isinstance(extracted_data, dict):
                                extracted_data = {}
                            
                            result = {
                                "category": (extracted_data.get('category') or '') or category_name or "",
                                "name": (extracted_data.get('name') or '') or name or "",
                                "material": (extracted_data.get('material') or '').strip(),
                                "color": (extracted_data.get('color') or '').strip(),
                                "size": (extracted_data.get('size') or '').strip()
                            }
                            if result["category"]:
                                result["category"] = self.normalize_category(result["category"], result["name"], db_categories)
                            elif category_name:
                                result["category"] = category_name
                            return result
                    except:
                        pass
                    
                    # Fallback: возвращаем базовую структуру
                    logger.info(f"[EXTRACTION] Fallback для {product_id}: используем базовые данные")
                    return {
                        "category": category_name or "",
                        "name": name or "",
                        "material": "",
                        "color": "",
                        "size": ""
                    }
            else:
                logger.error(f"[EXTRACTION] Ошибка YandexGPT для {product_id}: {response.status_code} - {response.text}")
                return {
                    "category": category_name or "",
                    "name": name or "",
                    "material": "",
                    "color": "",
                    "size": ""
                }
                
        except Exception as e:
            logger.error(f"[EXTRACTION] Ошибка извлечения для {product_id}: {e}")
            return {
                "category": category_name or "",
                "name": name or "",
                "material": "",
                "color": "",
                "size": ""
            }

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
        
        return llm_category or ""  # Возвращаем исходную, если не найдена в БД

    # Используем общую функцию из product_text_structure (импортирована выше)
    # structure_product_text уже импортирована как глобальная функция

    async def extract_product_info(self, query: str) -> Tuple[str, str, str, str, str]:
        """
        Извлечь наименование товара, категорию и характеристики из запроса пользователя
        
        Возвращает: (name, category, material, color, size)
        """
        try:
            logger.info(f"[EXTRACTION] Извлекаем информацию из запроса: '{query}'")
            
            # Загружаем категории из БД
            db_categories = self.load_categories_from_db()
            
            # Промпт для извлечения названия, категории и характеристик
            system_prompt = """Ты помощник для извлечения информации о товаре из запросов пользователя.

ТВОЯ ЗАДАЧА: 
Извлеки название товара, категорию и характеристики (материал, цвет, размер) из запроса пользователя.

ПРАВИЛА:
- Извлеки название товара (пижама, костюм, постельное белье и т.д.)
- Извлеки категорию товара (текстиль, посуда, декор, аксессуары и т.д.)
- Извлеки материал (хлопок, лен, керамика и т.д.) - только если явно указан
- Извлеки цвет (красный, синий и т.д.) - только если явно указан
- Извлеки размер (S, M, L, 50x70 и т.д.) - только если явно указан
- Убери служебные слова (найди, покажи, где, мне нужны, ищу, хочу)
- Если категории нет в запросе явно, но можно определить по контексту - укажи её
- Если характеристика не указана, верни пустую строку (не придумывай)
- Верни ответ в формате JSON: {"name": "...", "category": "...", "material": "...", "color": "...", "size": "..."}

ПРИМЕРЫ:
"найди пижаму" → {"name": "пижама", "category": "текстиль", "material": "", "color": "", "size": ""}
"покажи мне красный костюм" → {"name": "костюм", "category": "текстиль", "material": "", "color": "красный", "size": ""}
"хлопковая пижама размера M" → {"name": "пижама", "category": "текстиль", "material": "хлопок", "color": "", "size": "M"}
"красная пижама из хлопка размера L" → {"name": "пижама", "category": "текстиль", "material": "хлопок", "color": "красный", "size": "L"}
"чашки" → {"name": "чашки", "category": "посуда", "material": "", "color": "", "size": ""}
"красный" → {"name": "", "category": "", "material": "", "color": "красный", "size": ""}"""
            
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
                    "maxTokens": 150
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
                    # Если LLM вернул список вместо объекта, берем первый элемент
                    if isinstance(extracted_data, list):
                        if len(extracted_data) > 0 and isinstance(extracted_data[0], dict):
                            extracted_data = extracted_data[0]
                        else:
                            extracted_data = {}
                    elif not isinstance(extracted_data, dict):
                        extracted_data = {}
                    
                    name = (extracted_data.get('name') or '').strip()
                    category = (extracted_data.get('category') or '').strip()
                    material = (extracted_data.get('material') or '').strip()
                    color = (extracted_data.get('color') or '').strip()
                    size = (extracted_data.get('size') or '').strip()
                    
                    # Проверяем и нормализуем категорию через БД
                    if category:
                        category = self.normalize_category(category, name, db_categories)
                    
                    logger.info(f"[EXTRACTION] LLM извлек: name='{name}', category='{category}', material='{material}', color='{color}', size='{size}'")
                    
                    return name, category, material, color, size
                    
                except Exception as e:
                    logger.warning(f"[EXTRACTION] Не удалось распарсить JSON: {e}, текст: '{cleaned_text}'")
                    # Пытаемся найти JSON в тексте
                    try:
                        json_match = re.search(r'\{[^}]+\}', cleaned_text)
                        if json_match:
                            json_str = json_match.group(0)
                            extracted_data = json.loads(json_str)
                            # Если LLM вернул список вместо объекта, берем первый элемент
                            if isinstance(extracted_data, list):
                                if len(extracted_data) > 0 and isinstance(extracted_data[0], dict):
                                    extracted_data = extracted_data[0]
                                else:
                                    extracted_data = {}
                            elif not isinstance(extracted_data, dict):
                                extracted_data = {}
                            
                            name = (extracted_data.get('name') or '').strip()
                            category = (extracted_data.get('category') or '').strip()
                            material = (extracted_data.get('material') or '').strip()
                            color = (extracted_data.get('color') or '').strip()
                            size = (extracted_data.get('size') or '').strip()
                            if category:
                                category = self.normalize_category(category, name, db_categories)
                            return name, category, material, color, size
                    except:
                        pass
                    
                    # Fallback: возвращаем весь текст как название
                    logger.info(f"[EXTRACTION] Fallback: используем весь текст как название: '{cleaned_text}'")
                    return cleaned_text, "", "", "", ""
            else:
                logger.error(f"[EXTRACTION] Ошибка YandexGPT: {response.status_code} - {response.text}")
                return query, "", "", "", ""
                
        except Exception as e:
            logger.error(f"[EXTRACTION] Ошибка извлечения: {e}")
            return query, "", "", "", ""
    
    def structure_query(self, name: str, category: str = "", material: str = "", color: str = "", size: str = "") -> str:
        """Структурировать запрос под формат коллекции (с категорией и характеристиками)"""
        parts = []
        
        if category:
            parts.append(f"Категория: {category}")
        
        if name:
            parts.append(f"\nНаименование товара: {name}")
        
        # Добавляем характеристики только если они есть
        has_characteristics = False
        char_parts = []
        
        if material:
            char_parts.append(f"- Материал: {material}")
            has_characteristics = True
        
        if color:
            char_parts.append(f"- Цвет: {color}")
            has_characteristics = True
        
        if size:
            char_parts.append(f"- Размер: {size}")
            has_characteristics = True
        
        if has_characteristics:
            parts.append("\nОсновные характеристики:")
            parts.extend(char_parts)
        
        return "\n".join(parts) if parts else name or ""
    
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
        """Выполнить поиск с извлечением наименования, категории и характеристик"""
        import time
        start_time = time.time()
        
        logger.info(f"[SEARCH] Оригинальный запрос: '{query}'")
        
        # 1. Извлекаем информацию из запроса
        name, category, material, color, size = await self.extract_product_info(query)
        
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
        structured_query = self.structure_query(name if name else query, category, material, color, size)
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
                    "category_name": payload.get('category_name', ''),
                    "material": payload.get('material', ''),
                    "color": payload.get('color', ''),
                    "size": payload.get('size', '')
                }
            })
        
        return {
            'original_query': query,
            'extracted_name': name,
            'extracted_category': category,
            'extracted_material': material,
            'extracted_color': color,
            'extracted_size': size,
            'structured_query': structured_query,
            'results': formatted_results,
            'results_count': len(formatted_results),
            'search_time': search_time,
            'collection_name': self.collection_name
        }
    
    def format_search_results(self, result: Dict[str, Any]) -> None:
        """Форматированный вывод результатов"""
        print("\n" + "="*80)
        print("РЕЗУЛЬТАТЫ ПОИСКА (С КАТЕГОРИЯМИ И ХАРАКТЕРИСТИКАМИ)")
        print("="*80)
        print(f"Оригинальный запрос: {result['original_query']}")
        print(f"Извлеченное название: {result['extracted_name']}")
        print(f"Извлеченная категория: {result['extracted_category']}")
        print(f"Извлеченный материал: {result['extracted_material']}")
        print(f"Извлеченный цвет: {result['extracted_color']}")
        print(f"Извлеченный размер: {result['extracted_size']}")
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
            if payload.get('material'):
                print(f"   Материал: {payload.get('material')}")
            if payload.get('color'):
                print(f"   Цвет: {payload.get('color')}")
            if payload.get('size'):
                print(f"   Размер: {payload.get('size')}")
    
    def save_results_to_file(self, result: Dict[str, Any], output_file: str):
        """Сохранить результаты в файл (упрощенный формат)"""
        output = {
            "query": result['original_query'],
            "extracted_name": result['extracted_name'],
            "extracted_category": result['extracted_category'],
            "extracted_material": result['extracted_material'],
            "extracted_color": result['extracted_color'],
            "extracted_size": result['extracted_size'],
            "structured_query": result['structured_query'],
            "results_count": result['results_count'],
            "results": [
                {
                    "score": item.get('score', 0),
                    "payload": {
                        "product_id": item['payload'].get('product_id'),
                        "product_name": item['payload'].get('product_name'),
                        "category_name": item['payload'].get('category_name', ''),
                        "material": item['payload'].get('material', ''),
                        "color": item['payload'].get('color', ''),
                        "size": item['payload'].get('size', '')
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
    # Определяем директорию скрипта для поиска файлов по умолчанию
    script_dir = Path(__file__).parent
    default_queries_file = str(script_dir.parent / 'data' / 'sample_queries.json')
    
    parser = argparse.ArgumentParser(description='Поиск товаров с учетом категорий и характеристик')
    parser.add_argument('query', nargs='?', help='Текст запроса для поиска')
    parser.add_argument('--limit', type=int, default=4, help='Количество результатов')
    parser.add_argument('--qdrant-url', type=str, default='http://localhost:6333', help='URL Qdrant')
    parser.add_argument('--batch', action='store_true', help='Пакетный режим')
    parser.add_argument('--queries-file', type=str, default=default_queries_file, help='Файл с запросами (для batch)')
    parser.add_argument('--output-file', type=str, help='Файл для сохранения результатов')
    
    args = parser.parse_args()
    
    searcher = FullCharacteristicsProductSearch(qdrant_url=args.qdrant_url)
    
    # Проверяем подключение к Qdrant
    if not searcher.test_connection():
        logger.error("[ERROR] Не удалось подключиться к Qdrant")
        return
    
    # Подключаемся к БД для загрузки категорий
    searcher.connect_to_database()
    
    try:
        if args.batch:
            # Пакетный режим
            if not args.output_file:
                output_file = str(RESULTS_DIR / f"search_full_characteristics_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
                logger.info(f"[BATCH] Файл для сохранения результатов не указан, будет использован: {output_file}")
            else:
                output_file = args.output_file
            
            # Проверяем существование файла запросов
            queries_file_path = Path(args.queries_file)
            if not queries_file_path.exists():
                logger.error(f"[ERROR] Файл с запросами не найден: {args.queries_file}")
                logger.info(f"[INFO] Попробуйте указать файл явно: --queries-file путь/к/файлу.json")
                return
            
            await searcher.run_batch_search(str(queries_file_path), output_file, args.limit)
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

