#!/usr/bin/env python3
"""
Скрипт для извлечения структурированных характеристик товаров из полей short и text
Сохраняет результаты в JSON файл в папку results (без генерации эмбеддингов)

Использование: 
  python -m scripts.yandexgpt.extract_product_characteristics [--limit N] [--output-file FILE]
"""

import os
import sys
import argparse
import json
import logging
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional
import requests
import re
import hashlib
from pathlib import Path
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()

# Добавить путь к scripts для импорта
scripts_path = os.path.join(os.path.dirname(__file__), '..')
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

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


class ProductCharacteristicsExtractor:
    """Извлечение структурированных характеристик из товаров"""
    
    def __init__(self):
        # Настройки MySQL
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
        
        # Настройки YandexGPT для извлечения
        self.yandex_api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.yandex_folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.yandex_api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        # Статистика
        self.stats = {
            'total_products': 0,
            'processed_products': 0,
            'successful_extractions': 0,
            'failed_extractions': 0,
            'cached_products': 0,
            'duplicates_found': 0,
            'start_time': None
        }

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

    def _compute_hash(self, text: str) -> str:
        """Вычислить hash для текста"""
        return hashlib.md5(text.encode('utf-8')).hexdigest()

    def load_extracted_data(self, cache_file: Path) -> Dict[str, Any]:
        """Загрузить ранее извлеченные данные из JSON"""
        if not cache_file.exists():
            return {}
        
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                products = data.get('products', {})
                logger.info(f"[CACHE] Загружено {len(products)} записей из кэша")
                return data
        except Exception as e:
            logger.warning(f"[CACHE] Ошибка загрузки кэша: {e}")
            return {}

    def normalize_category(self, llm_category: str, name: str, db_categories: List[str]) -> str:
        """Нормализовать категорию: проверить в БД, найти по синонимам"""
        # 1. Проверяем, есть ли категория из LLM в БД
        if llm_category:
            llm_category_lower = llm_category.lower().strip()
            for db_category in db_categories:
                db_category_lower = db_category.lower()
                if (llm_category_lower == db_category_lower or 
                    llm_category_lower in db_category_lower or 
                    db_category_lower in llm_category_lower):
                    return db_category
        
        # 2. Проверяем, является ли name категорией из БД
        if name:
            name_lower = name.lower()
            for db_category in db_categories:
                if db_category.lower() == name_lower:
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
            if cat in db_categories:
                for syn in synonyms:
                    if syn in search_text:
                        return cat
        
        return llm_category or ""

    def remove_duplicates_by_name(self, products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Удалить дубликаты по полю name, оставляя товар с минимальным id"""
        seen_names = {}
        duplicates = []
        
        for product in products:
            name = product.get('name', '').strip()
            if not name:
                continue
            
            # Нормализуем имя (приводим к нижнему регистру для сравнения)
            name_normalized = name.lower()
            
            if name_normalized in seen_names:
                # Дубликат найден
                existing_product = seen_names[name_normalized]
                duplicates.append(product)
                
                # Оставляем товар с минимальным ID
                if product['id'] < existing_product['id']:
                    seen_names[name_normalized] = product
                    duplicates.append(existing_product)
                else:
                    continue
            else:
                # Новое имя - сохраняем
                seen_names[name_normalized] = product
        
        # Формируем список уникальных товаров
        unique_products = list(seen_names.values())
        self.stats['duplicates_found'] = len(duplicates)
        
        logger.info(f"[DEDUPLICATION] Найдено дубликатов: {len(duplicates)}")
        logger.info(f"[DEDUPLICATION] Уникальных товаров: {len(unique_products)}")
        
        return unique_products

    async def extract_characteristics_from_product(self, product: Dict[str, Any], db_categories: List[str]) -> Dict[str, Any]:
        """
        Извлечь структурированные характеристики из товара (short и text)
        
        Возвращает: {
            "category": "...",
            "name": "...",
            "material": "...",
            "color": "...",
            "size": "...",
            "purpose": "...",
            "style": "...",
            "room": "..."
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
                "size": "",
                "purpose": "",
                "style": "",
                "room": "",
                "occasion": "",
                "design_details": "",
                "features": "",
                "collection": "",
                "quantity": ""
            }
        
        try:
            logger.info(f"[EXTRACTION] Извлекаем характеристики для товара {product_id}: '{name[:50]}...'")
            
            # Промпт для извлечения структурированных данных из неструктурированного текста
            system_prompt = """Ты помощник для извлечения структурированной информации о товаре из неструктурированных описаний.

ТВОЯ ЗАДАЧА: 
Извлеки из текста только важную информацию: название товара, категорию, материал, цвет, размер, назначение, стиль, помещение, повод/событие, детали дизайна, особые свойства, коллекцию и комплектность.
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

6. НАЗНАЧЕНИЕ ТОВАРА (purpose):
   - Извлеки назначение/применение товара (для сервировки, для хранения, декоративное, подарок и т.д.)
   - Ключевые слова для поиска: "для сервировки", "для хранения", "декоративное", "подарочное", "для чаепития", "для кофе", "для завтрака", "для украшения", "для интерьера", "для фотосъемок"
   - Примеры правильных ответов: "сервировка", "хранение", "декоративное", "подарочное", "для чаепития", "для кофе"
   - Если назначение не указано явно, верни пустую строку

7. СТИЛЬ (style):
   - Извлеки стиль товара (классический, современный, модерн, скандинавский, рустик, бохо, минимализм и т.д.)
   - Ключевые слова для поиска: "классический", "современный", "модерн", "скандинавский", "рустик", "бохо", "минимализм", "элегантный", "простоватый", "праздничный"
   - Примеры правильных ответов: "классический", "модерн", "скандинавский", "элегантный"
   - Если стиль не указан явно, верни пустую строку

8. ПОМЕЩЕНИЕ (room):
   - Извлеки, для какого помещения предназначен товар (кухня, гостиная, спальня, ванная, столовая и т.д.)
   - Ключевые слова для поиска: "кухня", "гостиная", "спальня", "ванная", "столовая", "веранда", "терраса", "садовый"
   - Если помещение не указано явно, но можно определить по контексту (например, "для кухни", "в спальню") - укажи его
   - Примеры правильных ответов: "кухня", "гостиная", "спальня", "столовая"
   - Если помещение не указано, верни пустую строку

9. ПОВОД/СОБЫТИЕ (occasion):
   - Извлеки повод или событие, для которого предназначен товар (свадьба, день рождения, подарок, торжество, праздник, именины, годовщина, юбилей и т.д.)
   - Ключевые слова для поиска: "свадьба", "день рождения", "подарок", "торжество", "праздник", "именины", "годовщина", "юбилей", "для подарка", "подарочное"
   - Примеры правильных ответов: "свадьба", "день рождения", "годовщина", "подарок"
   - Если повод не указан явно, верни пустую строку

10. ДЕТАЛИ ДИЗАЙНА (design_details):
    - Извлеки детали оформления или форму товара (квадратный, круглый, прямоугольный, овальный, золотая каемка, ручная роспись, с вышивкой, с кружевом, с узором и т.д.)
    - Ключевые слова для поиска: "квадратный", "круглый", "прямоугольный", "овальный", "золотая каемка", "ручная роспись", "вышивка", "кружево", "узор", "декор"
    - Примеры правильных ответов: "квадратный", "круглый", "золотая каемка", "ручная роспись", "с вышивкой"
    - Если детали дизайна не указаны явно, верни пустую строку

11. ОСОБЫЕ СВОЙСТВА (features):
    - Извлеки функциональные особенности ИЛИ эстетические характеристики товара
    - Функциональные особенности: "сохраняет тепло", "защищает от повреждений", "гипоаллергенный", "водонепроницаемый"
    - Эстетические характеристики: "красивое", "красивый", "стильное", "элегантное", "интересное", "привлекательное"
    - Примеры правильных ответов: "красивое", "стильное", "сохраняет тепло", "гипоаллергенный"
    - Если особые свойства не указаны явно, верни пустую строку

12. КОЛЛЕКЦИЯ (collection):
    - Извлеки название коллекции, если она упомянута явно (названия в кавычках, имена собственные после слова "коллекция" или "серия")
    - Ключевые слова для поиска: "из коллекции", "серия", "коллекция", названия в кавычках
    - Примеры правильных ответов: "Вуаль", "Петербург", "Облачные фантазии"
    - ВАЖНО: Если коллекция не упомянута явно, верни пустую строку (не придумывай)

13. КОМПЛЕКТНОСТЬ (quantity):
    - Извлеки информацию о количестве или составе набора (набор из X штук, комплект, пара, серия, конкретные цифры)
    - Ключевые слова для поиска: "набор из", "комплект", "пара", "серия", конкретные цифры
    - Примеры правильных ответов: "набор 6 шт", "пара", "комплект", "6 штук"
    - Если комплектность не указана, верни пустую строку

ВАЖНО:
- Извлекай только ФАКТИЧЕСКУЮ информацию, игнорируй рекламные фразы
- Если информация не найдена явно, верни пустую строку (не придумывай)
- Верни ответ в формате JSON: {"name": "...", "category": "...", "material": "...", "color": "...", "size": "...", "purpose": "...", "style": "...", "room": "...", "occasion": "...", "design_details": "...", "features": "...", "collection": "...", "quantity": "..."}

ПРИМЕРЫ:
Текст: "Пижама женская из мягкого 100% хлопка, красного цвета, размеры S, M, L. Идеально подходит для отдыха."
→ {"name": "пижама", "category": "текстиль", "material": "хлопок", "color": "красный", "size": "S, M, L", "purpose": "", "style": "", "room": "", "occasion": "", "design_details": "", "features": "", "collection": "", "quantity": ""}

Текст: "Красивая пижама для дома, выполнена из качественного материала, представлена в нескольких размерах"
→ {"name": "пижама", "category": "текстиль", "material": "", "color": "", "size": "", "purpose": "", "style": "", "room": "", "occasion": "", "design_details": "", "features": "красивая", "collection": "", "quantity": ""}

Текст: "Кружка керамическая белая, объем 350мл"
→ {"name": "кружка", "category": "посуда", "material": "керамика", "color": "белый", "size": "350мл", "purpose": "", "style": "", "room": "", "occasion": "", "design_details": "", "features": "", "collection": "", "quantity": ""}

Текст: "Постельное белье из льна, бежевого цвета, размер 50x70"
→ {"name": "постельное белье", "category": "текстиль", "material": "лен", "color": "бежевый", "size": "50x70", "purpose": "", "style": "", "room": "", "occasion": "", "design_details": "", "features": "", "collection": "", "quantity": ""}

Текст: "Набор посуды для сервировки стола в классическом стиле, подходит для столовой"
→ {"name": "набор посуды", "category": "посуда", "material": "", "color": "", "size": "", "purpose": "сервировка", "style": "классический", "room": "столовая", "occasion": "", "design_details": "", "features": "", "collection": "", "quantity": ""}

Текст: "Декоративная ваза в скандинавском стиле для гостиной"
→ {"name": "ваза", "category": "декор", "material": "", "color": "", "size": "", "purpose": "декоративное", "style": "скандинавский", "room": "гостиная", "occasion": "", "design_details": "", "features": "", "collection": "", "quantity": ""}

Текст: "Подарочный набор посуды для чаепития"
→ {"name": "набор посуды", "category": "посуда", "material": "", "color": "", "size": "", "purpose": "для чаепития", "style": "", "room": "", "occasion": "подарок", "design_details": "", "features": "", "collection": "", "quantity": ""}

Текст: "Квадратный поднос с золотой каемкой для подарка на свадьбу"
→ {"name": "поднос", "category": "посуда", "material": "", "color": "", "size": "", "purpose": "подарочное", "style": "", "room": "", "occasion": "свадьба", "design_details": "квадратный, золотая каемка", "features": "", "collection": "", "quantity": ""}

Текст: "Набор из 6 бокалов для вина из коллекции Вуаль"
→ {"name": "набор бокалов для вина", "category": "посуда", "material": "", "color": "", "size": "", "purpose": "для вина", "style": "", "room": "", "occasion": "", "design_details": "", "features": "", "collection": "Вуаль", "quantity": "набор 6 шт"}

Текст: "Стильная и элегантная кружка для подарка"
→ {"name": "кружка", "category": "посуда", "material": "", "color": "", "size": "", "purpose": "подарочное", "style": "", "room": "", "occasion": "подарок", "design_details": "", "features": "стильная, элегантная", "collection": "", "quantity": ""}"""
            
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
                    "maxTokens": 500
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
                    
                    # Проверяем наличие обязательных полей
                    result = {
                        "category": extracted_data.get('category', '') or category_name or "",
                        "name": extracted_data.get('name', '') or name or "",
                        "material": extracted_data.get('material', '').strip(),
                        "color": extracted_data.get('color', '').strip(),
                        "size": extracted_data.get('size', '').strip(),
                        "purpose": extracted_data.get('purpose', '').strip(),
                        "style": extracted_data.get('style', '').strip(),
                        "room": extracted_data.get('room', '').strip(),
                        "occasion": extracted_data.get('occasion', '').strip(),
                        "design_details": extracted_data.get('design_details', '').strip(),
                        "features": extracted_data.get('features', '').strip(),
                        "collection": extracted_data.get('collection', '').strip(),
                        "quantity": extracted_data.get('quantity', '').strip()
                    }
                    
                    # Нормализуем категорию через БД
                    if result["category"]:
                        result["category"] = self.normalize_category(result["category"], result["name"], db_categories)
                    elif category_name:
                        result["category"] = category_name
                    
                    logger.info(f"[EXTRACTION] Извлечено для {product_id}: category='{result['category']}', material='{result['material']}', color='{result['color']}', size='{result['size']}', purpose='{result['purpose']}', style='{result['style']}', room='{result['room']}', occasion='{result['occasion']}', design_details='{result['design_details']}', features='{result['features']}', collection='{result['collection']}', quantity='{result['quantity']}'")
                    return result
                    
                except Exception as e:
                    logger.warning(f"[EXTRACTION] Не удалось распарсить JSON для {product_id}: {e}, текст: '{cleaned_text[:100]}...'")
                    # Пытаемся найти JSON в тексте
                    try:
                        json_match = re.search(r'\{[^}]+\}', cleaned_text)
                        if json_match:
                            json_str = json_match.group(0)
                            extracted_data = json.loads(json_str)
                            result = {
                                "category": extracted_data.get('category', '') or category_name or "",
                                "name": extracted_data.get('name', '') or name or "",
                                "material": extracted_data.get('material', '').strip(),
                                "color": extracted_data.get('color', '').strip(),
                                "size": extracted_data.get('size', '').strip(),
                                "purpose": extracted_data.get('purpose', '').strip(),
                                "style": extracted_data.get('style', '').strip(),
                                "room": extracted_data.get('room', '').strip(),
                                "occasion": extracted_data.get('occasion', '').strip(),
                                "design_details": extracted_data.get('design_details', '').strip(),
                                "features": extracted_data.get('features', '').strip(),
                                "collection": extracted_data.get('collection', '').strip(),
                                "quantity": extracted_data.get('quantity', '').strip()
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
                        "size": "",
                        "purpose": "",
                        "style": "",
                        "room": "",
                        "occasion": "",
                        "design_details": "",
                        "features": "",
                        "collection": "",
                        "quantity": ""
                    }
            else:
                logger.error(f"[EXTRACTION] Ошибка YandexGPT для {product_id}: {response.status_code} - {response.text}")
                return {
                    "category": category_name or "",
                    "name": name or "",
                    "material": "",
                    "color": "",
                    "size": "",
                    "purpose": "",
                    "style": "",
                    "room": "",
                    "occasion": "",
                    "design_details": "",
                    "features": "",
                    "collection": "",
                    "quantity": ""
                }
                
        except Exception as e:
            logger.error(f"[EXTRACTION] Ошибка извлечения для {product_id}: {e}")
            return {
                "category": category_name or "",
                "name": name or "",
                "material": "",
                "color": "",
                "size": "",
                "purpose": "",
                "style": "",
                "room": "",
                "occasion": "",
                "design_details": "",
                "features": "",
                "collection": "",
                "quantity": ""
            }

    async def extract_all_products(self, limit: Optional[int] = None, output_file: Optional[str] = None, use_cache: bool = True, save_readable_report: bool = True):
        """Извлечь характеристики для всех товаров и сохранить в JSON"""
        logger.info("=" * 80)
        logger.info("ИЗВЛЕЧЕНИЕ ХАРАКТЕРИСТИК ТОВАРОВ")
        logger.info("=" * 80)
        
        self.stats['start_time'] = datetime.now()
        
        try:
            # Подключаемся к базе данных
            if not self.connect_to_database():
                return
            
            # Загружаем категории
            db_categories = self.load_categories_from_db()
            
            # Получаем товары из базы
            cursor = self.db_connection.cursor()
            query = """
                SELECT 
                    c.id, 
                    c.name,
                    c.short,
                    c.text,
                    cat.name AS category_name
                FROM catalog c
                LEFT JOIN category cat ON c.category_id = cat.id
                WHERE c.name IS NOT NULL AND c.name != ''
            """
            if limit:
                query += f" LIMIT {limit}"
            
            cursor.execute(query)
            all_products = cursor.fetchall()
            self.stats['total_products'] = len(all_products)
            
            logger.info(f"[INFO] Загружено {len(all_products)} товаров из базы данных")
            
            # Удаляем дубликаты по полю name
            logger.info(f"[INFO] Фильтрация дубликатов по полю name...")
            products = self.remove_duplicates_by_name(all_products)
            
            logger.info(f"[INFO] После фильтрации: {len(products)} уникальных товаров")
            logger.info(f"[INFO] Отфильтровано дубликатов: {self.stats['duplicates_found']}")
            
            # Загружаем кэш, если используется
            cache_file = RESULTS_DIR / 'extracted_characteristics_cache.json'
            cached_data = self.load_extracted_data(cache_file) if use_cache else {}
            cached_products = cached_data.get('products', {})
            
            # Результаты извлечения
            extracted_products = {}
            
            # Обрабатываем товары
            for i, product in enumerate(products, 1):
                product_id = str(product['id'])
                self.stats['processed_products'] = i
                
                # Вычисляем hash для проверки изменений
                source_text = f"{product.get('name', '')} {product.get('short', '')} {product.get('text', '')}"
                source_hash = self._compute_hash(source_text)
                
                # Проверяем кэш
                if use_cache and product_id in cached_products:
                    cached_item = cached_products[product_id]
                    cached_hash = cached_item.get('source_hash', '')
                    
                    if cached_hash == source_hash:
                        # Данные не изменились, используем кэш
                        # Но проверяем наличие новых полей и добавляем их, если их нет
                        if 'purpose' not in cached_item:
                            cached_item['purpose'] = ''
                        if 'style' not in cached_item:
                            cached_item['style'] = ''
                        if 'room' not in cached_item:
                            cached_item['room'] = ''
                        
                        extracted_products[product_id] = {
                            **cached_item,
                            'source_hash': source_hash,
                            'extracted_at': cached_item.get('extracted_at', datetime.now().isoformat()),
                            'updated_at': datetime.now().isoformat()
                        }
                        self.stats['cached_products'] += 1
                        logger.info(f"[CACHE] Использован кэш для товара {product_id}")
                        continue
                
                # Извлекаем характеристики
                try:
                    characteristics = await self.extract_characteristics_from_product(product, db_categories)
                    
                    extracted_products[product_id] = {
                        'product_id': product['id'],
                        'product_name': product.get('name', ''),
                        'original_category': product.get('category_name', ''),
                        **characteristics,
                        'source_hash': source_hash,
                        'extracted_at': datetime.now().isoformat(),
                        'updated_at': datetime.now().isoformat()
                    }
                    
                    self.stats['successful_extractions'] += 1
                    
                    # Небольшая задержка между запросами
                    if i % 10 == 0:
                        await asyncio.sleep(0.5)
                        logger.info(f"[PROGRESS] Обработано {i}/{len(all_products)} товаров")
                    
                except Exception as e:
                    logger.error(f"[ERROR] Ошибка обработки товара {product_id}: {e}")
                    self.stats['failed_extractions'] += 1
                    
                    # Сохраняем базовую структуру при ошибке
                    extracted_products[product_id] = {
                        'product_id': product['id'],
                        'product_name': product.get('name', ''),
                        'original_category': product.get('category_name', ''),
                        'category': product.get('category_name', ''),
                        'name': product.get('name', ''),
                        'material': '',
                        'color': '',
                        'size': '',
                        'source_hash': source_hash,
                        'extracted_at': datetime.now().isoformat(),
                        'updated_at': datetime.now().isoformat(),
                        'error': str(e)
                    }
            
            # Подготавливаем stats для JSON (конвертируем datetime в строки)
            stats_for_json = {}
            for key, value in self.stats.items():
                if isinstance(value, datetime):
                    stats_for_json[key] = value.isoformat()
                elif value is None:
                    stats_for_json[key] = None
                else:
                    stats_for_json[key] = value
            
            # Сохраняем результаты
            output_data = {
                'metadata': {
                    'extraction_date': datetime.now().isoformat(),
                    'total_products': len(extracted_products),
                    'successful_extractions': self.stats['successful_extractions'],
                    'failed_extractions': self.stats['failed_extractions'],
                    'cached_products': self.stats['cached_products'],
                    'stats': stats_for_json
                },
                'products': extracted_products
            }
            
            # Определяем файл для сохранения
            if not output_file:
                output_file = str(RESULTS_DIR / f"extracted_characteristics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
            
            # Сохраняем основной файл
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"[OUTPUT] Результаты сохранены в файл: {output_file}")
            
            # Сохраняем кэш для будущих запусков
            cache_data = {
                'metadata': {
                    'last_update': datetime.now().isoformat(),
                    'total_products': len(extracted_products)
                },
                'products': extracted_products
            }
            
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"[CACHE] Кэш сохранен в файл: {cache_file}")
            
            # Сохраняем читаемый отчет
            if save_readable_report:
                self.save_readable_report(extracted_products, products, output_file)
            
            # Выводим статистику
            self.print_stats()
            
        except Exception as e:
            logger.error(f"[ERROR] Критическая ошибка: {e}", exc_info=True)
        finally:
            self.close_database_connection()

    def save_readable_report(self, extracted_products: Dict[str, Any], original_products: List[Dict[str, Any]], json_output_file: str):
        """
        Сохранить читаемый отчет с исходными данными и извлеченными характеристиками
        
        Args:
            extracted_products: Словарь с извлеченными характеристиками (ключ - product_id)
            original_products: Список исходных товаров из БД
            json_output_file: Путь к JSON файлу (для определения имени отчета)
        """
        try:
            # Определяем имя файла отчета на основе JSON файла
            json_path = Path(json_output_file)
            report_file = json_path.parent / f"{json_path.stem}_readable_report.md"
            
            # Создаем словарь исходных товаров для быстрого доступа
            original_dict = {str(p['id']): p for p in original_products}
            
            with open(report_file, 'w', encoding='utf-8') as f:
                # Заголовок
                f.write("=" * 100 + "\n")
                f.write("ОТЧЕТ ОБ ИЗВЛЕЧЕНИИ ХАРАКТЕРИСТИК ТОВАРОВ\n")
                f.write("=" * 100 + "\n")
                f.write(f"\nДата создания: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Всего товаров: {len(extracted_products)}\n")
                f.write(f"Успешных извлечений: {self.stats['successful_extractions']}\n")
                f.write(f"Неудачных извлечений: {self.stats['failed_extractions']}\n")
                f.write(f"Использовано из кэша: {self.stats['cached_products']}\n")
                f.write("\n" + "=" * 100 + "\n\n")
                
                # Обрабатываем каждый товар
                for product_id, extracted_data in sorted(extracted_products.items(), 
                                                         key=lambda x: int(x[0]) if x[0].isdigit() else 0):
                    original_product = original_dict.get(product_id, {})
                    
                    # Заголовок товара
                    product_name = extracted_data.get('product_name', '') or original_product.get('name', 'Без названия')
                    f.write("=" * 100 + "\n")
                    f.write(f"ТОВАР #{product_id}: {product_name}\n")
                    f.write("=" * 100 + "\n\n")
                    
                    # Исходные данные
                    f.write("ИСХОДНЫЕ ДАННЫЕ:\n")
                    f.write("-" * 100 + "\n")
                    
                    original_name = original_product.get('name', '')
                    original_short = original_product.get('short', '')
                    original_text = original_product.get('text', '')
                    original_category = original_product.get('category_name', '')
                    
                    if original_name:
                        f.write(f"Name:     {self._wrap_text(original_name, 90)}\n")
                    if original_short:
                        f.write(f"Short:    {self._wrap_text(original_short, 90)}\n")
                    if original_text:
                        # Обрезаем длинный текст для читаемости
                        text_preview = original_text[:500] + ("..." if len(original_text) > 500 else "")
                        f.write(f"Text:     {self._wrap_text(text_preview, 90)}\n")
                    if original_category:
                        f.write(f"Category: {original_category}\n")
                    
                    f.write("\n")
                    
                    # Извлеченные характеристики
                    f.write("ИЗВЛЕЧЕННЫЕ ХАРАКТЕРИСТИКИ:\n")
                    f.write("-" * 100 + "\n")
                    
                    fields = [
                        ("Name", "name"),
                        ("Category", "category"),
                        ("Material", "material"),
                        ("Color", "color"),
                        ("Size", "size"),
                        ("Purpose", "purpose"),
                        ("Style", "style"),
                        ("Room", "room"),
                        ("Occasion", "occasion"),
                        ("Design Details", "design_details"),
                        ("Features", "features"),
                        ("Collection", "collection"),
                        ("Quantity", "quantity")
                    ]
                    
                    for field_label, field_key in fields:
                        value = extracted_data.get(field_key, '')
                        if value:
                            f.write(f"{field_label:.<20} {self._wrap_text(str(value), 75)}\n")
                        else:
                            f.write(f"{field_label:.<20} (пусто)\n")
                    
                    # Метаданные
                    f.write("\n")
                    f.write("МЕТАДАННЫЕ:\n")
                    f.write("-" * 100 + "\n")
                    
                    if extracted_data.get('source_hash'):
                        f.write(f"Source Hash: {extracted_data['source_hash'][:20]}...\n")
                    if extracted_data.get('extracted_at'):
                        f.write(f"Extracted At: {extracted_data['extracted_at']}\n")
                    if extracted_data.get('updated_at'):
                        f.write(f"Updated At: {extracted_data['updated_at']}\n")
                    if extracted_data.get('error'):
                        f.write(f"ERROR: {extracted_data['error']}\n")
                    
                    f.write("\n" + "=" * 100 + "\n\n")
            
            logger.info(f"[REPORT] Читаемый отчет сохранен в файл: {report_file}")
            
        except Exception as e:
            logger.error(f"[REPORT] Ошибка создания читаемого отчета: {e}")
    
    def _wrap_text(self, text: str, max_width: int = 90) -> str:
        """
        Переносить текст на новую строку, если он превышает max_width символов
        
        Args:
            text: Текст для переноса
            max_width: Максимальная ширина строки
            
        Returns:
            Текст с переносами строк (если нужен перенос, добавляется отступ)
        """
        if not text:
            return ""
        
        # Если текст помещается в одну строку, возвращаем как есть
        if len(text) <= max_width:
            return text
        
        words = text.split()
        lines = []
        current_line = ""
        
        for word in words:
            # Проверяем, поместится ли слово на текущей строке
            if len(current_line) + len(word) + 1 <= max_width:
                if current_line:
                    current_line += " " + word
                else:
                    current_line = word
            else:
                # Сохраняем текущую строку и начинаем новую
                if current_line:
                    lines.append(current_line)
                current_line = word
        
        # Добавляем последнюю строку
        if current_line:
            lines.append(current_line)
        
        # Если нужен перенос, добавляем отступ для продолжения строк
        if len(lines) > 1:
            return lines[0] + "\n" + " " * 20 + ("\n" + " " * 20).join(lines[1:])
        else:
            return lines[0] if lines else text
    
    def print_stats(self):
        """Вывести статистику"""
        end_time = datetime.now()
        duration = end_time - self.stats['start_time'] if self.stats['start_time'] else None
        
        logger.info("=" * 80)
        logger.info("СТАТИСТИКА ИЗВЛЕЧЕНИЯ")
        logger.info("=" * 80)
        logger.info(f"Всего товаров в базе: {self.stats['total_products']}")
        logger.info(f"Уникальных товаров (после дедупликации): {self.stats['total_products'] - self.stats['duplicates_found']}")
        logger.info(f"Отфильтровано дубликатов: {self.stats['duplicates_found']}")
        logger.info(f"Обработано товаров: {self.stats['processed_products']}")
        logger.info(f"Успешных извлечений: {self.stats['successful_extractions']}")
        logger.info(f"Неудачных извлечений: {self.stats['failed_extractions']}")
        logger.info(f"Использовано из кэша: {self.stats['cached_products']}")
        if duration:
            logger.info(f"Время выполнения: {duration}")
        logger.info("=" * 80)


async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Извлечение характеристик товаров из БД')
    parser.add_argument('--limit', type=int, help='Ограничить количество товаров')
    parser.add_argument('--output-file', type=str, help='Файл для сохранения результатов')
    parser.add_argument('--no-cache', action='store_true', help='Не использовать кэш')
    parser.add_argument('--no-readable-report', action='store_true', help='Не создавать читаемый отчет (Markdown)')
    
    args = parser.parse_args()
    
    extractor = ProductCharacteristicsExtractor()
    
    await extractor.extract_all_products(
        limit=args.limit,
        output_file=args.output_file,
        use_cache=not args.no_cache,
        save_readable_report=not args.no_readable_report
    )

if __name__ == "__main__":
    asyncio.run(main())

