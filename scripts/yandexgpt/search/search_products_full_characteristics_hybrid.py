#!/usr/bin/env python3
"""
Гибридный поиск с полными характеристиками: YandexGPT Embeddings (структурированный запрос)
+ MySQL BM25, на основе логики:
- Векторная часть: извлечение всех 13 полей (name, category, material, color, size, purpose, style, room, 
  occasion, design_details, features, collection, quantity), структурирование запроса, поиск в Qdrant
- Выбор коллекции: автоматический выбор между name_category, extended, comprehensive на основе извлеченных полей
- Гибрид: BM25 MATCH AGAINST по структурированным данным, объединение с весами

Использование:
  python -m scripts.yandexgpt.search_products_full_characteristics_hybrid "текст запроса" [--limit N] [--vector-weight W] [--bm25-weight W] [--qdrant-url URL]
  python -m scripts.yandexgpt.search_products_full_characteristics_hybrid --batch [--queries-file FILE] [--output-file FILE]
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
from pathlib import Path
from dotenv import load_dotenv
import pymysql
from pymysql.cursors import DictCursor

# Для исправления опечаток
try:
    from Levenshtein import distance as levenshtein_distance
except ImportError:
    # Fallback на простую реализацию, если библиотека не установлена
    def levenshtein_distance(s1: str, s2: str) -> int:
        """Простая реализация расстояния Левенштейна"""
        if len(s1) < len(s2):
            return levenshtein_distance(s2, s1)
        if len(s2) == 0:
            return len(s1)
        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        return previous_row[-1]

# Загружаем переменные
load_dotenv()

# Добавляем путь к scripts для универсального эмбеддинга
scripts_path = os.path.join(os.path.dirname(__file__), '..')
if scripts_path not in sys.path:
    sys.path.insert(0, scripts_path)

from scripts.core.universal_embedding_service import UniversalEmbeddingService, EmbeddingMethod

# Импортируем функции структурирования (один раз на уровне модуля)
try:
    from scripts.core.product_text_structure import (
        structure_product_text,
        structure_product_text_basic,
        structure_product_text_extended,
        structure_product_text_comprehensive
    )
except ImportError:
    # Fallback для относительного импорта
    import sys
    import os
    sys.path.insert(0, os.path.dirname(__file__))
    from scripts.core.product_text_structure import (
        structure_product_text,
        structure_product_text_basic,
        structure_product_text_extended,
        structure_product_text_comprehensive
    )

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

RESULTS_DIR = Path(__file__).parent.parent.parent / 'results'
RESULTS_DIR.mkdir(exist_ok=True)

class FullCharacteristicsHybridSearch:
    """Гибридный поиск на основе извлеченных характеристик (вектор) + BM25"""

    def __init__(self, qdrant_url: str = "http://localhost:6333", vector_weight: float = 0.7, bm25_weight: float = 0.3, semantic_threshold: float = 0.6):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings_extended"  # Дефолтная коллекция (промежуточная)
        self.embedding_service = UniversalEmbeddingService()
        self.vector_weight = vector_weight
        self.bm25_weight = bm25_weight
        self.semantic_threshold = semantic_threshold  # Порог семантической близости для фильтрации BM25 результатов

        # MySQL для BM25 и категорий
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

        # YandexGPT для извлечения полных характеристик из запроса
        self.yandex_api_key = os.getenv('YANDEX_GPT_API_KEY')
        self.yandex_folder_id = os.getenv('YANDEX_GPT_FOLDER_ID')
        self.yandex_api_url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
        
        # Путь к файлу с извлеченными характеристиками (будет искать последний файл)
        self._extracted_characteristics_cache: Dict[int, Dict[str, Any]] = {}
        self._characteristics_loaded = False
        self._characteristics_file_path: Optional[Path] = None  # Кэш пути к файлу характеристик
        # Кэш категорий и их векторов
        self._db_categories: Optional[List[str]] = None
        self._category_vectors: Dict[str, List[float]] = {}
        # Файл кэша векторов категорий
        self._category_vectors_cache_file = RESULTS_DIR / 'category_vectors_cache.json'
        # Загружаем кэш векторов категорий при инициализации
        self._load_category_vectors_cache()
        
        # Кэш эмбеддингов для структурированных текстов товаров (для семантической фильтрации)
        # Ключ: hash структурированного текста, Значение: embedding
        self._product_embeddings_cache: Dict[str, List[float]] = {}
        # Файл кэша эмбеддингов товаров
        self._product_embeddings_cache_file = RESULTS_DIR / 'product_embeddings_cache.json'
        # Загружаем кэш эмбеддингов товаров при инициализации
        self._load_product_embeddings_cache()

    # ------------ инфраструктура -------------
    @staticmethod
    def _safe_str(value: Any) -> str:
        try:
            return (value or "").strip()
        except Exception:
            return ""

    # ------------ категории из БД и нормализация -------------
    def _find_category_with_typos(self, category: str, db_categories: List[str], max_distance: int = 3) -> Optional[str]:
        """
        Найти категорию в БД с учетом опечаток (расстояние Левенштейна)
        
        Args:
            category: Категория для поиска
            db_categories: Список категорий из БД
            max_distance: Максимальное расстояние Левенштейна (2-3 символа)
            
        Returns:
            Найденная категория из БД или None
        """
        if not category:
            return None
        
        category_lower = category.lower().strip()
        best_match = None
        min_distance = float('inf')
        
        for db_cat in db_categories:
            db_cat_lower = db_cat.lower()
            
            # Точное совпадение (с учетом регистра)
            if category_lower == db_cat_lower:
                return db_cat
            
            # Проверка вхождения
            if category_lower in db_cat_lower or db_cat_lower in category_lower:
                return db_cat
            
            # Проверка расстояния Левенштейна
            distance = levenshtein_distance(category_lower, db_cat_lower)
            if distance <= max_distance and distance < min_distance:
                min_distance = distance
                best_match = db_cat
        
        if best_match:
            logger.info(f"[CATEGORY] Категория '{category}' найдена с опечаткой как '{best_match}' (расстояние: {min_distance})")
            return best_match
        
        return None
    
    def _get_category_synonyms(self) -> Dict[str, List[str]]:
        """Получить словарь синонимов категорий"""
        return {
            "текстиль": ["текстиль", "постельное белье", "белье", "пижама", "костюм", "носки", "полотенце"],
            "посуда": ["посуда", "тарелка", "кружка", "блюдо", "чашка", "чайная пара", "сковорода", "кастрюля"],
            "декор": ["декор", "ваза", "свеча", "подсвечник", "панно", "картина"],
            "аксессуары": ["аксессуары", "сумка", "рюкзак", "кошелек"],
            "мебель": ["мебель", "стол", "стул", "диван", "кровать", "шкаф"],
            "Блюда": ["блюдо", "блюда", "тарелка", "сервиз"],
            "Бокалы для вина и шампанского": ["бокал", "бокалы", "фужер", "фужеры", "вино", "шампанское"],
        }
    
    def normalize_category(self, llm_category: str, name: str, db_categories: List[str]) -> str:
        """
        Нормализовать категорию: проверить в БД, найти по синонимам, определить по name
        (как в search_products_full_characteristics.py)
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
        category_synonyms = self._get_category_synonyms()
        
        search_text = (llm_category + " " + name).lower()
        for cat, synonyms in category_synonyms.items():
            if cat in db_categories:  # Проверяем, что категория есть в БД
                for syn in synonyms:
                    if syn in search_text:
                        logger.info(f"[CATEGORY] Определена категория '{cat}' по синониму '{syn}'")
                        return cat
        
        return llm_category or ""  # Возвращаем исходную, если не найдена в БД
    
    def load_categories_from_db(self) -> List[str]:
        """Загрузить список категорий из БД (кэшируется)"""
        if self._db_categories is not None:
            return self._db_categories
        if not self.db_connection and not self.connect_to_database():
            return []
        try:
            cursor = self.db_connection.cursor()
            cursor.execute("SELECT DISTINCT name FROM category WHERE name IS NOT NULL ORDER BY name")
            self._db_categories = [row['name'] for row in cursor.fetchall()]
            logger.info(f"[CATEGORIES] Загружено {len(self._db_categories)} категорий из БД")
            return self._db_categories
        except Exception as e:
            logger.error(f"[CATEGORIES] Ошибка загрузки категорий: {e}")
            return []
    
    def _load_category_vectors_cache(self):
        """Загрузить кэш векторов категорий из файла"""
        if self._category_vectors_cache_file.exists():
            try:
                with open(self._category_vectors_cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Преобразуем ключи обратно в lowercase для консистентности
                    self._category_vectors = {k.lower(): v for k, v in data.items()}
                logger.info(f"[CACHE] Загружено {len(self._category_vectors)} векторов категорий из кэша")
            except Exception as e:
                logger.warning(f"[CACHE] Ошибка загрузки кэша векторов категорий: {e}")
                self._category_vectors = {}
        else:
            self._category_vectors = {}
            logger.debug("[CACHE] Файл кэша векторов категорий не найден, начнем с пустого кэша")
    
    def _save_category_vectors_cache(self):
        """Сохранить кэш векторов категорий в файл"""
        try:
            self._category_vectors_cache_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self._category_vectors_cache_file, 'w', encoding='utf-8') as f:
                json.dump(self._category_vectors, f, ensure_ascii=False, indent=2)
            logger.debug(f"[CACHE] Сохранено {len(self._category_vectors)} векторов категорий в кэш")
        except Exception as e:
            logger.warning(f"[CACHE] Ошибка сохранения кэша векторов категорий: {e}")
    
    def _load_product_embeddings_cache(self):
        """Загрузить кэш эмбеддингов товаров из файла"""
        if self._product_embeddings_cache_file.exists():
            try:
                with open(self._product_embeddings_cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self._product_embeddings_cache = data
                logger.info(f"[CACHE] Загружено {len(self._product_embeddings_cache)} эмбеддингов товаров из кэша")
            except Exception as e:
                logger.warning(f"[CACHE] Ошибка загрузки кэша эмбеддингов товаров: {e}")
                self._product_embeddings_cache = {}
        else:
            self._product_embeddings_cache = {}
            logger.debug("[CACHE] Файл кэша эмбеддингов товаров не найден, начнем с пустого кэша")
    
    def _save_product_embeddings_cache(self):
        """Сохранить кэш эмбеддингов товаров в файл"""
        try:
            self._product_embeddings_cache_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self._product_embeddings_cache_file, 'w', encoding='utf-8') as f:
                json.dump(self._product_embeddings_cache, f, ensure_ascii=False, indent=2)
            logger.debug(f"[CACHE] Сохранено {len(self._product_embeddings_cache)} эмбеддингов товаров в кэш")
        except Exception as e:
            logger.warning(f"[CACHE] Ошибка сохранения кэша эмбеддингов товаров: {e}")
    
    def _get_text_hash(self, text: str) -> str:
        """Получить hash текста для использования в качестве ключа кэша"""
        import hashlib
        return hashlib.md5(text.encode('utf-8')).hexdigest()
    
    async def _get_text_embedding_cached(self, text: str) -> List[float]:
        """
        Получить эмбеддинг текста с кэшированием
        
        Args:
            text: Текст для получения эмбеддинга
            
        Returns:
            Вектор эмбеддинга или пустой список
        """
        if not text or not text.strip():
            return []
        
        # Получаем hash текста
        text_hash = self._get_text_hash(text)
        
        # Проверяем кэш в памяти
        if text_hash in self._product_embeddings_cache:
            logger.debug(f"[CACHE] Использован кэш эмбеддинга для текста (hash: {text_hash[:8]}...)")
            return self._product_embeddings_cache[text_hash]
        
        # Генерируем новый эмбеддинг
        logger.debug(f"[CACHE] Генерация нового эмбеддинга для текста (hash: {text_hash[:8]}...)")
        embedding = await self._get_text_embedding(text)
        
        if embedding:
            # Сохраняем в кэш
            self._product_embeddings_cache[text_hash] = embedding
            # Сохраняем в файл (периодически, не после каждого)
            # Можно оптимизировать: сохранять только при достижении определенного размера или при завершении
            if len(self._product_embeddings_cache) % 10 == 0:  # Сохраняем каждые 10 новых эмбеддингов
                self._save_product_embeddings_cache()
        
        return embedding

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
        """
        Получить вектор категории (с кэшированием в файл)
        
        Args:
            category_name: Название категории
            
        Returns:
            Вектор категории или пустой список
        """
        key = (category_name or '').strip().lower()
        if not key:
            return []
        
        # Проверяем кэш в памяти
        if key in self._category_vectors:
            return self._category_vectors[key]
        
        # Генерируем новый вектор через API
        logger.debug(f"[CACHE] Генерация вектора для категории: {category_name}")
        vec = await self._get_text_embedding(f"Категория: {category_name}")
        
        if vec:
            # Сохраняем в кэш (и в память, и в файл)
            self._category_vectors[key] = vec
            # Сохраняем в файл после каждого нового вектора
            self._save_category_vectors_cache()
            logger.debug(f"[CACHE] Вектор категории '{category_name}' сохранен в кэш")
        
        return vec

    async def _predict_category_by_vectors(self, base_text: str, db_categories: List[str], limit: int = 20) -> Tuple[str, float]:
        """
        Предсказать категорию по векторам (оптимизированная версия)
        
        Args:
            base_text: Текст для поиска категории
            db_categories: Список категорий из БД
            limit: Максимальное количество категорий для проверки (по умолчанию 20)
                    Ограничиваем для ускорения - проверяем только топ категории
            
        Returns:
            Кортеж (название категории, score)
        """
        if not base_text:
            return "", 0.0
        
        q_vec = await self._get_text_embedding(base_text)
        if not q_vec:
            return "", 0.0
        
        # Ограничиваем количество категорий для проверки
        # Проверяем только первые N категорий (обычно самые популярные)
        categories_to_check = db_categories[:limit] if len(db_categories) > limit else db_categories
        
        best_cat, best_score = "", 0.0
        for cat in categories_to_check:
            c_vec = await self._get_category_vector(cat)
            if not c_vec:
                continue
            score = self._cosine_similarity(q_vec, c_vec)
            if score > best_score:
                best_score = score
                best_cat = cat
        
        logger.debug(f"[CATEGORY] Проверено {len(categories_to_check)} категорий из {len(db_categories)}, лучшая: {best_cat} (score={best_score:.4f})")
        return best_cat, best_score

    async def _validate_category_with_vectors(self, name: str, llm_category: str, db_categories: List[str], fallback_text: str) -> str:
        """
        Валидация категории с оптимизацией (сначала точное совпадение, потом векторы):
        1. Сначала быстрая проверка точного совпадения
        2. Только при необходимости - векторная валидация (ограниченная)
        """
        min_conf = 0.30
        margin = 0.07
        base_text = (name or fallback_text or '').strip()
        
        # ОПТИМИЗАЦИЯ 1: Быстрая проверка - есть ли категория из LLM в БД (точное совпадение)
        llm_cat_norm = ""
        if llm_category:
            ll = llm_category.strip().lower()
            for db_cat in db_categories:
                if db_cat.lower() == ll:
                    llm_cat_norm = db_cat
                    logger.debug(f"[CATEGORY] Категория '{llm_category}' найдена в БД (точное совпадение): '{db_cat}'")
                    break
        
        # ОПТИМИЗАЦИЯ 3: Если категория найдена точным совпадением и есть name - можно вернуть сразу
        # (векторная валидация не нужна, если категория точно совпадает)
        if llm_cat_norm and name:
            # Категория найдена и есть название товара - возвращаем найденную категорию
            # Векторная валидация не требуется для точных совпадений
            return llm_cat_norm
        
        # Если категория не найдена точным совпадением - используем векторную валидацию
        if not llm_cat_norm and not base_text:
            return llm_category or ""
        
        # ОПТИМИЗАЦИЯ 2: Векторная валидация только если нужно
        # Ограничиваем количество категорий для проверки (топ-20 вместо всех 107)
        pred_cat, pred_score = await self._predict_category_by_vectors(base_text, db_categories, limit=20)
        
        llm_score = 0.0
        if llm_cat_norm:
            # Векторная проверка для найденной категории (только если не вернули выше)
            c_vec = await self._get_category_vector(llm_cat_norm)
            if c_vec:
                q_vec = await self._get_text_embedding(base_text)
                llm_score = self._cosine_similarity(q_vec, c_vec)
                logger.debug(f"[CATEGORY] Векторная проверка для '{llm_cat_norm}': score={llm_score:.4f}")
        
        # Принимаем решение на основе scores
        if pred_score < min_conf and llm_score < min_conf:
            return ""
        
        if llm_cat_norm:
            if pred_score >= llm_score + margin:
                return pred_cat
            else:
                return llm_cat_norm
        else:
            return pred_cat if pred_score >= min_conf else ""

    def connect_to_database(self) -> bool:
        """Подключение к MySQL с переиспользованием существующего соединения"""
        # ОПТИМИЗАЦИЯ: Проверяем существующее соединение перед созданием нового
        if self.db_connection:
            try:
                # Проверяем, что соединение еще активно
                self.db_connection.ping(reconnect=False)
                return True
            except Exception:
                # Соединение разорвано, закрываем и создаем новое
                try:
                    self.db_connection.close()
                except:
                    pass
                self.db_connection = None
        
        try:
            self.db_connection = pymysql.connect(**self.db_config)
            logger.info("[SUCCESS] Подключение к MySQL установлено")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к MySQL: {e}")
            return False

    def close_database_connection(self):
        if self.db_connection:
            self.db_connection.close()
            logger.info("[INFO] Подключение к MySQL закрыто")

    def test_qdrant_connection(self) -> bool:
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

    # ------------ загрузка характеристик из внешних источников -------------
    def load_characteristics_from_json(self, file_path: str) -> Dict[str, str]:
        """
        Загрузить характеристики из JSON файла
        
        Args:
            file_path: Путь к JSON файлу
            
        Returns:
            Словарь с характеристиками (все поля могут быть пустыми строками)
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Если это список, берем первый элемент
            if isinstance(data, list) and len(data) > 0:
                data = data[0]
            
            # Нормализуем: все значения в строки, None -> ""
            characteristics = {}
            expected_fields = [
                'name', 'category', 'material', 'color', 'size', 
                'purpose', 'style', 'room', 'occasion', 'design_details', 
                'features', 'collection', 'quantity'
            ]
            
            for field in expected_fields:
                value = data.get(field, '')
                characteristics[field] = self._safe_str(value)
            
            logger.info(f"[EXTERNAL] Загружены характеристики из файла: {file_path}")
            return characteristics
            
        except FileNotFoundError:
            logger.error(f"[EXTERNAL] Файл не найден: {file_path}")
            return {}
        except json.JSONDecodeError as e:
            logger.error(f"[EXTERNAL] Ошибка парсинга JSON файла {file_path}: {e}")
            return {}
        except Exception as e:
            logger.error(f"[EXTERNAL] Ошибка загрузки характеристик из файла {file_path}: {e}")
            return {}
    
    async def load_characteristics_from_script(self, script_path: str, query: str = "") -> Dict[str, str]:
        """
        Запустить внешний скрипт для получения характеристик
        
        Скрипт должен:
        1. Принимать запрос как аргумент командной строки (если query передан)
        2. Выводить JSON в stdout в формате:
           {"name": "...", "category": "...", "material": "...", ...}
        
        Args:
            script_path: Путь к Python скрипту
            query: Запрос пользователя (передается как аргумент скрипту)
            
        Returns:
            Словарь с характеристиками
        """
        import subprocess
        
        try:
            # Формируем команду для запуска скрипта
            cmd = [sys.executable, script_path]
            if query:
                cmd.append(query)
            
            # Запускаем скрипт и получаем вывод
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding='utf-8',
                timeout=60
            )
            
            if result.returncode != 0:
                logger.error(f"[EXTERNAL] Скрипт {script_path} завершился с ошибкой (код {result.returncode})")
                logger.error(f"[EXTERNAL] stderr: {result.stderr}")
                return {}
            
            # Парсим JSON из stdout
            output_text = result.stdout.strip()
            
            # Убираем возможные markdown блоки
            if output_text.startswith('```'):
                parts = output_text.split('```')
                if len(parts) >= 2:
                    output_text = parts[1].strip()
                    if output_text.startswith('json'):
                        output_text = output_text[4:].strip()
            
            # Парсим JSON
            data = json.loads(output_text)
            
            # Если это список, берем первый элемент
            if isinstance(data, list) and len(data) > 0:
                data = data[0]
            
            # Нормализуем: все значения в строки, None -> ""
            characteristics = {}
            expected_fields = [
                'name', 'category', 'material', 'color', 'size', 
                'purpose', 'style', 'room', 'occasion', 'design_details', 
                'features', 'collection', 'quantity'
            ]
            
            for field in expected_fields:
                value = data.get(field, '')
                characteristics[field] = self._safe_str(value)
            
            logger.info(f"[EXTERNAL] Загружены характеристики из скрипта: {script_path}")
            return characteristics
            
        except subprocess.TimeoutExpired:
            logger.error(f"[EXTERNAL] Скрипт {script_path} превысил время ожидания (60 сек)")
            return {}
        except json.JSONDecodeError as e:
            logger.error(f"[EXTERNAL] Ошибка парсинга JSON из скрипта {script_path}: {e}")
            logger.error(f"[EXTERNAL] Вывод скрипта: {result.stdout[:500] if 'result' in locals() else 'N/A'}")
            return {}
        except FileNotFoundError:
            logger.error(f"[EXTERNAL] Скрипт не найден: {script_path}")
            return {}
        except Exception as e:
            logger.error(f"[EXTERNAL] Ошибка запуска скрипта {script_path}: {e}")
            return {}
    
    def _characteristics_to_tuple(self, characteristics: Dict[str, str]) -> Tuple[str, str, str, str, str, str, str, str, str, str, str, str, str]:
        """
        Преобразовать словарь характеристик в кортеж для совместимости
        
        Returns:
            Tuple из 13 полей: name, category, material, color, size, purpose, style, room, 
            occasion, design_details, features, collection, quantity
        """
        return (
            characteristics.get('name', ''),
            characteristics.get('category', ''),
            characteristics.get('material', ''),
            characteristics.get('color', ''),
            characteristics.get('size', ''),
            characteristics.get('purpose', ''),
            characteristics.get('style', ''),
            characteristics.get('room', ''),
            characteristics.get('occasion', ''),
            characteristics.get('design_details', ''),
            characteristics.get('features', ''),
            characteristics.get('collection', ''),
            characteristics.get('quantity', '')
        )

    # ------------ извлечение из запроса -------------
    async def extract_product_info(self, query: str) -> Tuple[str, str, str, str, str, str, str, str, str, str, str, str, str]:
        """LLM извлечение всех 13 полей: name, category, material, color, size, purpose, style, room, occasion, design_details, features, collection, quantity"""
        
        # Загружаем системный промпт из файла для единообразия
        try:
            prompt_path = Path(__file__).parent.parent.parent / 'prompts' / 'prompts' / 'dialog_extraction_prompt.txt'
            if prompt_path.exists():
                with open(prompt_path, 'r', encoding='utf-8') as f:
                    system_prompt = f.read()
            else:
                # Fallback промпт если файл не найден
                system_prompt = """Ты помощник для извлечения информации о товаре из запросов пользователя.

Извлеки все характеристики: name, category, material, color, size, purpose, style, room, occasion, design_details, features, collection, quantity.

Верни ответ в формате JSON:
{"name": "...", "category": "...", "material": "...", "color": "...", "size": "...", "purpose": "...", "style": "...", "room": "...", "occasion": "...", "design_details": "...", "features": "...", "collection": "...", "quantity": "..."}"""
        except Exception as e:
            logger.warning(f"[EXTRACTION] Не удалось загрузить промпт из файла: {e}, используем упрощенный")
            system_prompt = """Ты помощник для извлечения информации о товаре.

Извлеки: name, category, material, color, size, purpose, style, room, occasion, design_details, features, collection, quantity.

Верни JSON: {"name": "...", "category": "...", "material": "...", "color": "...", "size": "...", "purpose": "...", "style": "...", "room": "...", "occasion": "...", "design_details": "...", "features": "...", "collection": "...", "quantity": "..."}"""
        headers = {
            "Authorization": f"Bearer {self.yandex_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "modelUri": f"gpt://{self.yandex_folder_id}/yandexgpt/latest",
            "completionOptions": {"stream": False, "temperature": 0.1, "maxTokens": 500},
            "messages": [{"role": "system", "text": system_prompt}, {"role": "user", "text": query}],
        }
        try:
            resp = requests.post(self.yandex_api_url, headers=headers, json=payload, timeout=30, proxies={"http": None, "https": None})
            if resp.status_code != 200:
                logger.error(f"[EXTRACTION] HTTP {resp.status_code}: {resp.text}")
                return query, "", "", "", "", "", "", "", "", "", "", "", ""
            data = resp.json()
            extracted_text = data['result']['alternatives'][0]['message']['text'].strip()
            cleaned_text = extracted_text
            if cleaned_text.startswith('```'):
                cleaned_text = cleaned_text.split('```')[1].strip()
                if cleaned_text.startswith('json'):
                    cleaned_text = cleaned_text[4:].strip()
            cleaned_text = cleaned_text.replace('\n', '').replace('\\n', '')
            try:
                obj = json.loads(cleaned_text)
                # Если LLM вернул список вместо объекта, берем первый элемент
                if isinstance(obj, list):
                    if len(obj) > 0 and isinstance(obj[0], dict):
                        obj = obj[0]
                    else:
                        obj = {}
                elif not isinstance(obj, dict):
                    obj = {}
            except Exception:
                m = re.search(r'\{[^}]+\}', cleaned_text)
                if m:
                    try:
                        obj = json.loads(m.group(0))
                        if isinstance(obj, list) and len(obj) > 0 and isinstance(obj[0], dict):
                            obj = obj[0]
                        elif not isinstance(obj, dict):
                            obj = {}
                    except:
                        obj = {}
                else:
                    obj = {}
            # Извлекаем все 13 полей
            name = self._safe_str(obj.get('name') if isinstance(obj, dict) else '')
            category = self._safe_str(obj.get('category') if isinstance(obj, dict) else '')
            material = self._safe_str(obj.get('material') if isinstance(obj, dict) else '')
            color = self._safe_str(obj.get('color') if isinstance(obj, dict) else '')
            size = self._safe_str(obj.get('size') if isinstance(obj, dict) else '')
            purpose = self._safe_str(obj.get('purpose') if isinstance(obj, dict) else '')
            style = self._safe_str(obj.get('style') if isinstance(obj, dict) else '')
            room = self._safe_str(obj.get('room') if isinstance(obj, dict) else '')
            occasion = self._safe_str(obj.get('occasion') if isinstance(obj, dict) else '')
            design_details = self._safe_str(obj.get('design_details') if isinstance(obj, dict) else '')
            features = self._safe_str(obj.get('features') if isinstance(obj, dict) else '')
            collection = self._safe_str(obj.get('collection') if isinstance(obj, dict) else '')
            quantity = self._safe_str(obj.get('quantity') if isinstance(obj, dict) else '')
            
            # Нормализуем категорию через синонимы (как в search_products_full_characteristics.py)
            if category:
                db_categories = self.load_categories_from_db()
                category = self.normalize_category(category, name, db_categories)
            
            return name, category, material, color, size, purpose, style, room, occasion, design_details, features, collection, quantity
        except Exception as e:
            logger.error(f"[EXTRACTION] Ошибка: {e}")
            return query, "", "", "", "", "", "", "", "", "", "", "", ""

    # ------------ выбор коллекции -------------
    def select_collection(self, name: str, category: str, material: str, color: str, size: str, 
                         purpose: str, style: str, room: str, occasion: str = "", design_details: str = "", 
                         features: str = "", collection: str = "", quantity: str = "") -> str:
        """
        Выбрать коллекцию на основе извлеченных полей
        
        Правила:
        - name_category: только name/category (нет материальных, контекстных и дополнительных полей)
        - extended: есть material/color/size ИЛИ purpose/style/room (промежуточная коллекция)
        - comprehensive: есть occasion/design_details/features/collection/quantity (комплексная коллекция со всеми полями)
        
        Возвращает имя коллекции
        """
        # Подсчитываем заполненные поля
        material_fields_count = sum([bool(material), bool(color), bool(size)])
        context_fields_count = sum([bool(purpose), bool(style), bool(room)])
        additional_fields_count = sum([bool(occasion), bool(design_details), bool(features), bool(collection), bool(quantity)])
        
        # Правила выбора
        if additional_fields_count > 0:
            # Есть дополнительные поля (occasion, design_details, features, collection, quantity) → comprehensive
            return "product_embeddings_comprehensive"
        
        elif material_fields_count == 0 and context_fields_count == 0:
            # Только name/category → базовая коллекция
            return "product_embeddings_name_category"
        
        elif material_fields_count > 0 or context_fields_count > 0:
            # Есть материальные ИЛИ контекстные поля → extended
            return "product_embeddings_extended"
        
        else:
            # Fallback на базовую
            return "product_embeddings_name_category"
    
    def structure_query_for_collection(self, collection_name: str, name: str, category: str = "", 
                                       material: str = "", color: str = "", size: str = "",
                                       purpose: str = "", style: str = "", room: str = "",
                                       occasion: str = "", design_details: str = "", 
                                       features: str = "", collection: str = "", quantity: str = "") -> str:
        """
        Структурировать запрос в зависимости от коллекции
        """
        # Формируем словарь характеристик со всеми полями
        characteristics = {
            'name': name,
            'category': category,
            'material': material,
            'color': color,
            'size': size,
            'purpose': purpose,
            'style': style,
            'room': room,
            'occasion': occasion,
            'design_details': design_details,
            'features': features,
            'collection': collection,
            'quantity': quantity
        }
        
        # Выбираем функцию структурирования в зависимости от коллекции
        if collection_name == "product_embeddings_name_category":
            return structure_product_text_basic(characteristics)
        elif collection_name == "product_embeddings_extended":
            return structure_product_text_extended(characteristics)
        elif collection_name == "product_embeddings_comprehensive":
            return structure_product_text_comprehensive(characteristics)
        else:
            # Fallback на базовую
            return structure_product_text_basic(characteristics)
    
    # ------------ структурирование и эмбеддинг -------------
    def structure_query(self, name: str, category: str = "", material: str = "", color: str = "", size: str = "") -> str:
        parts: List[str] = []
        if category:
            parts.append(f"Категория: {category}")
        if name:
            parts.append(f"\nНаименование товара: {name}")
        has = False
        char_parts: List[str] = []
        if material:
            char_parts.append(f"- Материал: {material}")
            has = True
        if color:
            char_parts.append(f"- Цвет: {color}")
            has = True
        if size:
            char_parts.append(f"- Размер: {size}")
            has = True
        if has:
            parts.append("\nОсновные характеристики:")
            parts.extend(char_parts)
        return "\n".join(parts) if parts else name or ""

    async def generate_query_embedding(self, query_text: str) -> List[float]:
        try:
            emb = await self.embedding_service.generate_embedding(query_text, method=EmbeddingMethod.YANDEX_GPT)
            return emb.embedding
        except Exception as e:
            logger.error(f"[EMBEDDING] Ошибка генерации эмбединга: {e}")
            return []

    async def vector_search(self, query: str, limit: int = 10, collection_name: Optional[str] = None, 
                          category_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Векторный поиск в указанной коллекции с возможностью фильтрации по категории
        
        Args:
            query: Структурированный запрос для поиска
            limit: Максимальное количество результатов
            collection_name: Имя коллекции (если None, используется self.collection_name)
            category_filter: Категория для фильтрации (с учетом вариаций и синонимов)
        """
        try:
            emb = await self.generate_query_embedding(query)
            if not emb:
                return []
            
            # Используем указанную коллекцию или дефолтную
            target_collection = collection_name or self.collection_name
            
            search_data = {"vector": emb, "limit": limit * 2, "with_payload": True}
            
            # Добавляем фильтр по категории, если указан
            if category_filter:
                # Получаем список категорий из БД для проверки синонимов
                db_categories = self.load_categories_from_db()
                category_synonyms = self._get_category_synonyms()
                
                # Нормализуем категорию (с учетом синонимов и опечаток)
                normalized_category = self.normalize_category(category_filter, "", db_categories)
                
                if normalized_category:
                    # Собираем все возможные варианты категории (сама категория + синонимы)
                    category_variants = [normalized_category]
                    if normalized_category in category_synonyms:
                        category_variants.extend(category_synonyms[normalized_category])
                    
                    # Создаем фильтр для Qdrant (должна совпадать хотя бы одна из вариаций)
                    # Используем should для "или" условия
                    filter_conditions = []
                    for variant in category_variants:
                        filter_conditions.append({
                            "key": "category_name",
                            "match": {"value": variant}
                        })
                    
                    if filter_conditions:
                        # Если одна категория - используем must, если несколько - should
                        if len(filter_conditions) == 1:
                            search_data["filter"] = {
                                "must": filter_conditions
                            }
                        else:
                            search_data["filter"] = {
                                "should": filter_conditions,
                                "min_count": 1  # Хотя бы одно условие должно выполниться
                            }
                        logger.info(f"[VECTOR] Применен фильтр по категории: {normalized_category} (варианты: {category_variants})")
                        logger.debug(f"[VECTOR] Filter data: {search_data.get('filter')}")
            
            resp = requests.post(f"{self.qdrant_url}/collections/{target_collection}/points/search", json=search_data, timeout=10)
            resp_data = resp.json() if resp.status_code == 200 else {}
            results = resp_data.get('result', [])
            logger.debug(f"[VECTOR] Qdrant response status: {resp.status_code}, results count: {len(results)}")
            
            # Логируем информацию о фильтре и результатах
            if category_filter:
                logger.info(f"[VECTOR] Поиск с фильтром по категории '{category_filter}' в коллекции '{target_collection}': найдено {len(results)} результатов")
                if results:
                    # Логируем первые несколько результатов для диагностики
                    for idx, item in enumerate(results[:3]):
                        score = item.get('score', 0.0)
                        payload = item.get('payload', {})
                        pid = payload.get('product_id')
                        cat_name = payload.get('category_name', 'N/A')
                        logger.debug(f"[VECTOR] Result {idx}: product_id={pid}, score={score:.4f}, category={cat_name}")
                else:
                    logger.warning(f"[VECTOR] Фильтр по категории '{category_filter}' не вернул результатов. Пробуем поиск без фильтра как fallback.")
                    # Fallback: пробуем поиск без фильтра по категории
                    search_data_fallback = {"vector": emb, "limit": limit * 2, "with_payload": True}
                    resp_fallback = requests.post(f"{self.qdrant_url}/collections/{target_collection}/points/search", json=search_data_fallback, timeout=10)
                    if resp_fallback.status_code == 200:
                        results_fallback = resp_fallback.json().get('result', [])
                        logger.info(f"[VECTOR] Fallback поиск без фильтра вернул {len(results_fallback)} результатов")
                        if results_fallback:
                            results = results_fallback
                            resp = resp_fallback
                    else:
                        logger.warning(f"[VECTOR] Fallback поиск также не удался: {resp_fallback.status_code}")
            
            if resp.status_code != 200:
                if resp.status_code == 404:
                    logger.warning(f"[VECTOR] Коллекция {target_collection} не найдена (404)")
                else:
                    logger.warning(f"[VECTOR] Ошибка поиска в коллекции {target_collection}: {resp.status_code} - {resp.text}")
                return []
            
            seen = set()
            uniq = []
            for item in results:
                pid = item.get('payload', {}).get('product_id')
                if pid and pid not in seen:
                    seen.add(pid)
                    # Сохраняем score из Qdrant в поле score (будет использовано как vector_score)
                    uniq.append(item)
            return uniq[:limit]
        except Exception as e:
            logger.error(f"[VECTOR] Ошибка поиска: {e}")
            return []

    # ------------ Загрузка характеристик -------------
    def load_extracted_characteristics(self) -> Dict[int, Dict[str, Any]]:
        """Загрузить извлеченные характеристики из JSON (обязательно)"""
        if self._characteristics_loaded:
            return self._extracted_characteristics_cache
        
        # ОПТИМИЗАЦИЯ: Используем кэшированный путь к файлу
        if self._characteristics_file_path is None:
            # Пытаемся найти последний файл с характеристиками
            extracted_files = list(RESULTS_DIR.glob('extracted_characteristics_*.json'))
            if not extracted_files:
                logger.error(f"[BM25] КРИТИЧЕСКАЯ ОШИБКА: Файлы с характеристиками не найдены в {RESULTS_DIR}")
                logger.error(f"[BM25] Необходимо сначала запустить: python -m scripts.yandexgpt.extract_product_characteristics")
                raise FileNotFoundError(f"Файлы extracted_characteristics_*.json не найдены в {RESULTS_DIR}")
            
            # Берем последний файл (по дате в имени)
            self._characteristics_file_path = max(extracted_files, key=lambda p: p.stat().st_mtime)
            logger.info(f"[BM25] Используем файл: {self._characteristics_file_path.name}")
        
        try:
            with open(self._characteristics_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                products = data.get('products', {})
                
                # Преобразуем в словарь product_id -> characteristics
                for product_id_str, product_data in products.items():
                    try:
                        product_id = int(product_id_str)
                        self._extracted_characteristics_cache[product_id] = product_data
                    except (ValueError, TypeError):
                        continue
                
                logger.info(f"[BM25] Загружено {len(self._extracted_characteristics_cache)} товаров с характеристиками")
                self._characteristics_loaded = True
                return self._extracted_characteristics_cache
        except Exception as e:
            logger.error(f"[BM25] Ошибка загрузки характеристик: {e}")
            raise
    
    def structure_product_text_for_bm25(self, characteristics: Dict[str, Any], collection_name: str = "product_embeddings_extended") -> str:
        """
        Структурировать текст товара для BM25 поиска (точно такой же формат как для векторных эмбеддингов)
        Использует ту же функцию структурирования, что и для выбранной коллекции
        """
        # Выбираем функцию структурирования в зависимости от коллекции
        if collection_name == "product_embeddings_name_category":
            return structure_product_text_basic(characteristics)
        elif collection_name == "product_embeddings_extended":
            return structure_product_text_extended(characteristics)
        elif collection_name == "product_embeddings_comprehensive":
            return structure_product_text_comprehensive(characteristics)
        else:
            # По умолчанию используем extended (промежуточная коллекция)
            return structure_product_text_extended(characteristics)
    
    # ------------ Автоматизированные правила проверки релевантности -------------
    
    def _check_product_name_relevance(self, query_lower: str, product_name: str, validated_category: str) -> float:
        """
        Автоматическая проверка соответствия названия товара запросу
        Возвращает множитель штрафа (0.0-1.0)
        """
        multiplier = 1.0
        
        # Список ключевых слов для типов товаров и их синонимы/исключения
        product_type_keywords = {
            'чашк': ['чашк', 'кружк', 'чаш', 'круж'],
            'кружк': ['чашк', 'кружк', 'чаш', 'круж'],
            'тарелк': ['тарелк', 'блюд'],
            'блюд': ['тарелк', 'блюд'],
            'чайник': ['чайник', 'кофейник'],
            'посуда': ['тарелк', 'блюд', 'чашк', 'кружк', 'сервиз', 'набор'],
        }
        
        # Проверяем наличие ключевых слов запроса в названии
        for keyword, synonyms in product_type_keywords.items():
            if keyword in query_lower:
                # Если запрос содержит ключевое слово, проверяем наличие синонимов в названии
                found = any(syn in product_name for syn in synonyms)
                if not found:
                    # Штраф если ключевое слово есть в запросе, но нет синонимов в названии
                    multiplier *= 0.5
                break
        
        # Специальные правила исключения (автоматизированные) - УСИЛЕНЫ
        # Если запрос про "чашки/кружки", исключаем "чайник" - КРИТИЧЕСКОЕ ИСКЛЮЧЕНИЕ
        if any(kw in query_lower for kw in ['чашк', 'кружк']) and 'чайник' in product_name:
            multiplier *= 0.05  # ОЧЕНЬ сильный штраф (почти исключение)
        
        # Если запрос про "посуду" (общий термин), исключаем мелкие аксессуары
        if 'посуда' in query_lower or 'посуду' in query_lower or 'посуду' in query_lower:
            if any(acc in product_name for acc in ['перечниц', 'солонк', 'сливочник', 'розетк']):
                multiplier *= 0.15  # Сильный штраф для мелких аксессуаров
        
        # Если запрос про "декор для гостиной", предпочтение вазам над шкатулками
        if 'декор' in query_lower and ('гостин' in query_lower or 'комнат' in query_lower):
            if 'шкатулк' in product_name and 'ваз' not in product_name:
                multiplier *= 0.4  # Усиленный штраф для шкатулок в гостиной
        
        # Если запрос "не просто посуда", исключаем обычную посуду
        if 'не просто посуда' in query_lower or ('кухн' in query_lower and 'не просто' in query_lower):
            if any(prod in product_name for prod in ['тарелк', 'блюд']) and 'ваз' not in product_name:
                multiplier *= 0.2  # Усиленный штраф
        
        # Если запрос про "сервировочные доски", исключаем перечницы
        if 'доск' in query_lower or 'сервировочн' in query_lower:
            if 'перечниц' in product_name or 'солонк' in product_name:
                multiplier *= 0.1  # Критическое исключение
        
        # Если запрос про "посуду для пикников", исключаем мелкие аксессуары
        if 'пикник' in query_lower or 'посуду для' in query_lower:
            if any(acc in product_name for acc in ['перечниц', 'солонк', 'сливочник']):
                multiplier *= 0.15
        
        return multiplier
    
    def _check_category_relevance(self, validated_category: str, product_category: str, query_lower: str) -> float:
        """
        Проверка категориальной релевантности
        Возвращает множитель (0.0-1.5)
        """
        if not validated_category or not product_category:
            return 1.0
        
        multiplier = 1.0
        
        # Точное совпадение категорий
        if validated_category.lower() == product_category.lower():
            multiplier = 1.2  # Буст
        else:
            # Проверка семантической близости категорий
            category_groups = {
                'посуда': ['Посуда и сервировка'],
                'текстиль': ['текстиль'],
                'декор': ['Декор для дома'],
                'сувениры': ['Офисные аксессуары и сувениры'],
            }
            
            # Определяем группу валидированной категории
            validated_group = None
            for group, cats in category_groups.items():
                if validated_category in cats or validated_category.lower() in [c.lower() for c in cats]:
                    validated_group = group
                    break
            
            # Определяем группу категории товара
            product_group = None
            for group, cats in category_groups.items():
                if product_category in cats or product_category.lower() in [c.lower() for c in cats]:
                    product_group = group
                    break
            
            # Если группы не совпадают, штраф
            if validated_group and product_group and validated_group != product_group:
                # Дополнительная проверка: если запрос явно указывает категорию
                if validated_group in query_lower:
                    multiplier = 0.5  # Сильный штраф за несоответствие
        
        return multiplier
    
    # ------------ BM25 поиск по структурированным данным -------------
    def _create_temp_table_for_bm25(self, characteristics_map: Dict[int, Dict[str, Any]], collection_name: str = "product_embeddings_extended") -> bool:
        """Создать временную таблицу MySQL с структурированными текстами для FULLTEXT поиска"""
        try:
            # ОПТИМИЗАЦИЯ: Переиспользование MySQL соединения
            if not self.connect_to_database():
                return False
            
            cursor = self.db_connection.cursor()
            
            # Удаляем таблицу если существует
            cursor.execute("DROP TEMPORARY TABLE IF EXISTS temp_product_structured_text")
            
            # Создаем временную таблицу с FULLTEXT индексом
            cursor.execute("""
                CREATE TEMPORARY TABLE temp_product_structured_text (
                    product_id INT PRIMARY KEY,
                    structured_text TEXT,
                    category_name VARCHAR(255),
                    product_name VARCHAR(255),
                    FULLTEXT INDEX ft_idx (structured_text)
                ) ENGINE=MyISAM
            """)
            
            # Заполняем таблицу структурированными текстами
            # Используем переданную collection_name для структурирования
            insert_data = []
            for product_id, char in characteristics_map.items():
                structured_text = self.structure_product_text_for_bm25(char, collection_name=collection_name)
                # Для FULLTEXT убираем переносы строк
                structured_text_clean = structured_text.replace('\n', ' ').replace('  ', ' ').strip()
                insert_data.append((
                    product_id,
                    structured_text_clean,
                    char.get('category', ''),
                    char.get('name', '')
                ))
            
            cursor.executemany(
                "INSERT INTO temp_product_structured_text (product_id, structured_text, category_name, product_name) VALUES (%s, %s, %s, %s)",
                insert_data
            )
            
            self.db_connection.commit()
            logger.info(f"[BM25] Создана временная таблица с {len(insert_data)} товарами для FULLTEXT поиска")
            return True
            
        except Exception as e:
            logger.error(f"[BM25] Ошибка создания временной таблицы: {e}")
            return False
    
    def bm25_search(self, structured_query: str, validated_category: str, limit: int = 10, collection_name: str = "product_embeddings_extended") -> List[Dict[str, Any]]:
        """
        BM25 поиск по структурированным данным из extracted_characteristics.json
        Использует временную таблицу MySQL с FULLTEXT индексом
        """
        try:
            # Загружаем характеристики (обязательно, без fallback)
            characteristics_map = self.load_extracted_characteristics()
            
            if not characteristics_map:
                logger.error("[BM25] Нет характеристик для поиска. BM25 поиск невозможен.")
                return []
            
            # ОПТИМИЗАЦИЯ: Переиспользование MySQL соединения
            # Подключаемся к БД (проверяет и переиспользует существующее соединение)
            if not self.connect_to_database():
                return []
            
            # Создаем временную таблицу с структурированными текстами
            # Используем переданную collection_name для структурирования
            if not self._create_temp_table_for_bm25(characteristics_map, collection_name):
                logger.error("[BM25] Не удалось создать временную таблицу для поиска")
                return []
            
            cursor = self.db_connection.cursor()
            
            # Подготавливаем запрос (убираем переносы строк для FULLTEXT)
            query_terms = structured_query.replace('\n', ' ').replace('  ', ' ').strip()
            
            # Формируем SQL с учетом категории и правил
            sql = """
            SELECT 
                product_id,
                product_name,
                category_name,
                structured_text,
                MATCH(structured_text) AGAINST(%s IN NATURAL LANGUAGE MODE) AS bm25_score
            FROM temp_product_structured_text
            WHERE MATCH(structured_text) AGAINST(%s IN NATURAL LANGUAGE MODE)
            """
            params = [query_terms, query_terms]
            
            # Если есть валидированная категория - добавляем жесткий фильтр по категории
            # Нормализуем категорию для сравнения с БД
            if validated_category:
                db_categories = self.load_categories_from_db()
                normalized_category = self.normalize_category(validated_category, "", db_categories)
                
                # Если нормализация не дала результата, пробуем найти категорию по частичному совпадению
                if not normalized_category:
                    validated_lower = validated_category.lower().strip()
                    for db_cat in db_categories:
                        if validated_lower in db_cat.lower() or db_cat.lower() in validated_lower:
                            normalized_category = db_cat
                            logger.info(f"[BM25] Категория '{validated_category}' найдена по частичному совпадению: '{normalized_category}'")
                            break
                
                if normalized_category:
                    # Получаем синонимы категории
                    category_synonyms = self._get_category_synonyms()
                    category_variants = [normalized_category]
                    if normalized_category in category_synonyms:
                        category_variants.extend(category_synonyms[normalized_category])
                    
                    # Создаем условие для фильтрации по категории (с учетом синонимов)
                    # Используем LIKE для частичного совпадения (регистронезависимо)
                    category_conditions = []
                    for variant in category_variants:
                        # Точное совпадение (регистронезависимо)
                        category_conditions.append("LOWER(category_name) = LOWER(%s)")
                        params.append(variant)
                        # Частичное совпадение (на случай, если в БД категория записана по-другому)
                        category_conditions.append("LOWER(category_name) LIKE LOWER(%s)")
                        params.append(f"%{variant}%")
                    
                    if category_conditions:
                        sql += " AND (" + " OR ".join(category_conditions) + ")"
                        logger.info(f"[BM25] Применен фильтр по категории: {normalized_category} (варианты: {category_variants})")
                        logger.debug(f"[BM25] SQL with filter: {sql[:200]}...")
                        logger.debug(f"[BM25] Filter params: {params[-len(category_conditions)*2:]}")
            
            sql += " ORDER BY bm25_score DESC LIMIT %s"
            params.append(limit * 2)
            
            cursor.execute(sql, params)
            results = cursor.fetchall()
            
            logger.debug(f"[BM25] Query returned {len(results)} results")
            if validated_category and normalized_category:
                logger.debug(f"[BM25] Filtered by category: {normalized_category}, found {len(results)} results")
            
            # Нормализуем BM25 score и применяем правила
            if not results:
                logger.warning(f"[BM25] No results found for query: {structured_query[:100]}... with category filter: {normalized_category if validated_category else 'none'}")
                # Если фильтр по категории не дал результатов, пробуем без фильтра (fallback)
                if validated_category and normalized_category:
                    logger.info(f"[BM25] Retrying search without category filter as fallback")
                    # Повторяем запрос без фильтра по категории
                    sql_no_filter = """
                    SELECT 
                        product_id,
                        product_name,
                        category_name,
                        structured_text,
                        MATCH(structured_text) AGAINST(%s IN NATURAL LANGUAGE MODE) AS bm25_score
                    FROM temp_product_structured_text
                    WHERE MATCH(structured_text) AGAINST(%s IN NATURAL LANGUAGE MODE)
                    ORDER BY bm25_score DESC LIMIT %s
                    """
                    cursor.execute(sql_no_filter, [query_terms, query_terms, limit * 2])
                    results = cursor.fetchall()
                    logger.info(f"[BM25] Fallback search (without category filter) returned {len(results)} results")
                if not results:
                    return []
            
            max_score = float(results[0].get('bm25_score', 1) or 1)
            if max_score == 0:
                max_score = 1
            
            enriched_results = []
            for row in results:
                product_id = row.get('product_id')
                char = characteristics_map.get(product_id, {})
                
                # Нормализуем score к [0..1]
                raw_score = float(row.get('bm25_score', 0) or 0)
                normalized_score = raw_score / max_score if max_score > 0 else 0
                
                # Применяем автоматизированные правила
                product_name = row.get('product_name', '').lower()
                query_lower = structured_query.lower()
                row_category = row.get('category_name', '')
                
                # 1. Проверка соответствия ключевых слов запроса названию товара
                penalty_multiplier = self._check_product_name_relevance(query_lower, product_name, validated_category)
                normalized_score *= penalty_multiplier
                
                # 2. Категориальная релевантность
                category_multiplier = self._check_category_relevance(validated_category, row_category, query_lower)
                normalized_score *= category_multiplier
                
                # 3. Штраф/Буст для наборов
                set_query_keywords = ['набор', 'комплект', 'сервиз']
                set_product_keywords = ['набор', 'комплект', 'сервиз']
                has_set_in_query = any(keyword in query_lower for keyword in set_query_keywords)
                has_set_in_product = any(keyword in product_name for keyword in set_product_keywords)
                
                if has_set_in_query:
                    if has_set_in_product:
                        # Буст для наборов при запросе про наборы
                        normalized_score *= 1.4
                        logger.debug(f"[BM25] Буст для набора: {product_name} получает буст 1.4x")
                    else:
                        # Усиленный штраф для одиночных товаров при запросе про наборы
                        normalized_score *= 0.4
                        logger.debug(f"[BM25] Штраф для одиночного товара при запросе про набор: {product_name} получает штраф 0.4x")
                
                # ФИЛЬТРАЦИЯ: Полностью исключаем товары с критическими несоответствиями
                if normalized_score < 0.05:  # Если после всех штрафов score < 5%, исключаем
                    logger.debug(f"[BM25] Товар {product_id} ({product_name}) исключен: критическое несоответствие (score={normalized_score:.4f})")
                    continue
                
                enriched_results.append({
                    'id': product_id,
                    'name': row.get('product_name', ''),
                    'structured_text': row.get('structured_text', ''),
                    'bm25_score': normalized_score,
                    'characteristics': char
                })
            
            # Сортируем по нормализованному score
            enriched_results.sort(key=lambda x: x['bm25_score'], reverse=True)
            
            logger.info(f"[BM25] Найдено {len(enriched_results)} товаров по структурированным данным (после фильтрации)")
            return enriched_results[:limit]
            
        except FileNotFoundError:
            # Файл характеристик не найден - критическая ошибка
            logger.error("[BM25] BM25 поиск невозможен без extracted_characteristics.json")
            return []
        except Exception as e:
            logger.error(f"[BM25] Ошибка BM25 поиска: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return []

    def _detect_composite_query(self, structured_query: str, original_query: str = "") -> bool:
        """
        Определяет, является ли запрос составным (содержит несколько типов товаров).
        
        Args:
            structured_query: Структурированный запрос
            original_query: Оригинальный запрос пользователя (для дополнительного анализа)
            
        Returns:
            True если запрос составной (нужен более мягкий порог)
        """
        query_lower = (original_query or structured_query).lower()
        
        # Признаки составного запроса
        composite_indicators = [
            ' и ', ' или ', ', ', 'всё для', 'все для', 'для чая', 'для кофе',
            'набор для', 'комплект для', 'чашки и', 'кружки и', 'блюдца и',
            'чайники,', 'кружки,', 'подносы', 'всё в', 'все в'
        ]
        
        # Проверяем наличие индикаторов
        for indicator in composite_indicators:
            if indicator in query_lower:
                return True
        
        # Проверяем множественное число в ключевых словах
        plural_words = ['чашки', 'кружки', 'блюдца', 'тарелки', 'подушки', 'пледы', 'вазы']
        plural_count = sum(1 for word in plural_words if word in query_lower)
        if plural_count >= 2:
            return True
        
        return False
    
    async def _filter_bm25_results_by_semantics(
        self, 
        bm25_results: List[Dict[str, Any]], 
        structured_query: str,
        similarity_threshold: float = 0.6,
        original_query: str = "",
        use_fallback: bool = True
    ) -> Tuple[List[Dict[str, Any]], bool]:
        """
        Фильтрует BM25 результаты по семантической близости к структурированному запросу.
        
        Для каждого товара:
        1. Генерирует эмбеддинг структурированного текста товара
        2. Сравнивает с эмбеддингом запроса через cosine similarity
        3. Исключает товары с similarity < threshold
        
        Использует адаптивный порог для составных запросов.
        
        Args:
            bm25_results: Список BM25 результатов с полями 'characteristics' и 'structured_text'
            structured_query: Структурированный запрос для сравнения
            similarity_threshold: Базовый порог семантической близости (0.0-1.0), по умолчанию 0.6
            original_query: Оригинальный запрос для определения составности
            use_fallback: Если True, возвращает исходные результаты если после фильтрации ничего не осталось
            
        Returns:
            Tuple: (отфильтрованный список результатов, использовался ли fallback)
            Каждый результат содержит поле 'semantic_similarity'
        """
        if not bm25_results:
            return [], False
        
        try:
            # Определяем, является ли запрос составным (нужен более мягкий порог)
            is_composite = self._detect_composite_query(structured_query, original_query)
            adaptive_threshold = similarity_threshold * 0.85 if is_composite else similarity_threshold
            
            if is_composite:
                logger.debug(f"[SEMANTIC_FILTER] Обнаружен составной запрос, используем адаптивный порог: {adaptive_threshold:.3f} (базовый: {similarity_threshold:.3f})")
            
            # Генерируем эмбеддинг для структурированного запроса (один раз, с кэшированием)
            query_embedding = await self._get_text_embedding_cached(structured_query)
            if not query_embedding:
                logger.warning("[SEMANTIC_FILTER] Не удалось получить эмбеддинг запроса, пропускаем семантическую фильтрацию")
                return bm25_results, False
            
            filtered_results = []
            excluded_count = 0
            
            # ОПТИМИЗАЦИЯ: Подготавливаем список текстов для батчинга эмбеддингов
            texts_to_embed = []
            result_text_map = []  # Маппинг: (индекс результата, результат, нужно ли пропустить)
            
            for idx, result in enumerate(bm25_results):
                # Получаем структурированный текст товара
                product_structured_text = result.get('structured_text', '')
                
                # Если structured_text отсутствует, пытаемся сформировать из characteristics
                if not product_structured_text:
                    char = result.get('characteristics', {})
                    product_structured_text = structure_product_text(char)
                
                if not product_structured_text:
                    # Если структурированный текст недоступен, пропускаем семантическую проверку
                    result['semantic_similarity'] = None
                    result['skip_semantic'] = True
                    continue
                
                # Добавляем текст в список для батчинга
                texts_to_embed.append(product_structured_text)
                result_text_map.append((idx, result))
            
            # БАТЧИНГ: Генерируем эмбеддинги параллельно для всех товаров
            if texts_to_embed:
                logger.debug(f"[SEMANTIC_FILTER] Генерация эмбеддингов для {len(texts_to_embed)} товаров (батчинг)")
                embedding_tasks = [self._get_text_embedding_cached(text) for text in texts_to_embed]
                product_embeddings = await asyncio.gather(*embedding_tasks, return_exceptions=True)
            else:
                product_embeddings = []
            
            # Сначала добавляем товары без структурированного текста (они пропускают семантическую проверку)
            for result in bm25_results:
                if result.get('skip_semantic'):
                    filtered_results.append(result)
            
            # Обрабатываем результаты с вычислением similarity
            for text_idx, (result_idx, result) in enumerate(result_text_map):
                # Получаем эмбеддинг из батча
                product_embedding = product_embeddings[text_idx]
                
                if isinstance(product_embedding, Exception):
                    logger.debug(f"[SEMANTIC_FILTER] Ошибка получения эмбеддинга для товара {result.get('id')}: {product_embedding}")
                    product_embedding = None
                
                if not product_embedding:
                    # Если не удалось получить эмбеддинг, оставляем товар (лучше показать, чем исключить)
                    logger.debug(f"[SEMANTIC_FILTER] Не удалось получить эмбеддинг для товара {result.get('id')}, оставляем в результатах")
                    filtered_results.append(result)
                    continue
                
                # Вычисляем семантическую близость
                similarity = self._cosine_similarity(query_embedding, product_embedding)
                
                # Добавляем similarity в результат для отладки/анализа
                result['semantic_similarity'] = similarity
                
                # Фильтруем по адаптивному порогу
                if similarity >= adaptive_threshold:
                    filtered_results.append(result)
                else:
                    excluded_count += 1
                    product_name = result.get('name', result.get('characteristics', {}).get('name', 'unknown'))
                    logger.debug(
                        f"[SEMANTIC_FILTER] Товар {result.get('id')} ({product_name}) исключен: "
                        f"semantic similarity={similarity:.4f} < threshold={adaptive_threshold:.4f}"
                    )
            
            if excluded_count > 0:
                logger.info(
                    f"[SEMANTIC_FILTER] Семантическая фильтрация: исключено {excluded_count} товаров, "
                    f"осталось {len(filtered_results)} из {len(bm25_results)}"
                )
            else:
                logger.debug(f"[SEMANTIC_FILTER] Все {len(bm25_results)} товаров прошли семантическую проверку")
            
            # Fallback: если после фильтрации ничего не осталось, возвращаем топ-3 исходных результатов
            used_fallback = False
            if use_fallback and len(filtered_results) == 0 and len(bm25_results) > 0:
                logger.warning(
                    f"[SEMANTIC_FILTER] После фильтрации не осталось результатов, используем fallback уровня 1 (топ-3 без фильтрации)"
                )
                # Берем топ-3 по BM25 score, добавляем им semantic_similarity = None для обозначения fallback
                for result in bm25_results[:3]:
                    result['semantic_similarity'] = None  # None означает, что фильтрация не применялась
                    result['used_fallback'] = True
                    result['fallback_level'] = 1  # Уровень 1: fallback на этапе семантической фильтрации
                filtered_results = bm25_results[:3]
                used_fallback = True
            
            return filtered_results, used_fallback
            
        except Exception as e:
            logger.error(f"[SEMANTIC_FILTER] Ошибка семантической фильтрации: {e}")
            import traceback
            logger.error(traceback.format_exc())
            # В случае ошибки возвращаем исходные результаты
            return bm25_results, False

    def _check_if_set_query(self, query_lower: str) -> bool:
        """Проверяет, является ли запрос про набор/комплект/сервиз"""
        set_keywords = ['набор', 'комплект', 'сервиз']
        return any(keyword in query_lower for keyword in set_keywords)
    
    def _check_if_set_product(self, product_name: str) -> bool:
        """Проверяет, является ли товар набором/комплектом/сервизом"""
        product_lower = product_name.lower()
        set_keywords = ['набор', 'комплект', 'сервиз']
        return any(keyword in product_lower for keyword in set_keywords)
    
    def _should_exclude_product(self, product_characteristics: Dict[str, Any], exclude_fields: Dict[str, str]) -> bool:
        """
        Проверить, должен ли товар быть исключен на основе exclude_* полей
        
        Args:
            product_characteristics: Характеристики товара (из payload или extracted_characteristics)
            exclude_fields: Словарь с exclude_* полями (exclude_color, exclude_material и т.д.)
        
        Returns:
            True если товар должен быть исключен, False если нет
        """
        if not exclude_fields:
            return False
        
        # Проверяем каждое exclude_* поле
        exclude_mappings = {
            'exclude_color': 'color',
            'exclude_material': 'material',
            'exclude_size': 'size',
            'exclude_style': 'style',
            'exclude_room': 'room',
            'exclude_purpose': 'purpose'
        }
        
        for exclude_field, product_field in exclude_mappings.items():
            exclude_value = exclude_fields.get(exclude_field, '').strip()
            if not exclude_value:
                continue
            
            # Получаем значение характеристики товара
            product_value = product_characteristics.get(product_field, '').strip()
            if not product_value:
                continue
            
            # exclude_value может содержать несколько значений через запятую
            # Например: "красный, синий"
            exclude_list = [x.strip().lower() for x in exclude_value.split(',')]
            product_value_lower = product_value.lower()
            
            # Проверяем, содержит ли значение товара любое из исключаемых значений
            for exclude_item in exclude_list:
                if exclude_item in product_value_lower or product_value_lower in exclude_item:
                    logger.debug(f"[EXCLUDE] Товар исключен: {product_field}='{product_value}' совпадает с exclude_{product_field}='{exclude_value}'")
                    return True
        
        return False
    
    def merge_results(self, vector_results: List[Dict[str, Any]], bm25_results: List[Dict[str, Any]], limit: int = 10, query_lower: str = "", exclude_fields: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
        """Объединить результаты с весами, дедупликация по product_id + фильтрация несоответствий"""
        combined: Dict[int, Dict[str, Any]] = {}
        
        # Проверяем, является ли запрос про набор
        is_set_query = self._check_if_set_query(query_lower) if query_lower else False
        
        # Извлекаем exclude_* поля для фильтрации
        exclude_fields_dict = exclude_fields or {}
        
        # ОПТИМИЗАЦИЯ: Загружаем характеристики один раз в начале метода
        characteristics_cache = None
        if exclude_fields_dict:
            try:
                characteristics_cache = self.load_extracted_characteristics()
            except Exception as e:
                logger.debug(f"[MERGE] Не удалось загрузить характеристики для exclude фильтрации: {e}")
                characteristics_cache = {}
        
        # Векторные
        for it in vector_results:
            payload = it.get('payload', {})
            pid = payload.get('product_id')
            if not pid:
                continue
            
            # Проверка exclude_* полей для векторных результатов
            if exclude_fields_dict:
                # Формируем словарь характеристик товара из payload
                # Если в payload нет полных характеристик, загружаем из extracted_characteristics
                product_chars = {
                    'color': payload.get('color', ''),
                    'material': payload.get('material', ''),
                    'size': payload.get('size', ''),
                    'style': payload.get('style', ''),
                    'room': payload.get('room', ''),
                    'purpose': payload.get('purpose', '')
                }
                
                # Если в payload нет характеристик, используем загруженный кэш
                if not any(product_chars.values()) and characteristics_cache:
                    if pid in characteristics_cache:
                        char_data = characteristics_cache[pid]
                        product_chars = {
                            'color': char_data.get('color', ''),
                            'material': char_data.get('material', ''),
                            'size': char_data.get('size', ''),
                            'style': char_data.get('style', ''),
                            'room': char_data.get('room', ''),
                            'purpose': char_data.get('purpose', '')
                        }
                
                if self._should_exclude_product(product_chars, exclude_fields_dict):
                    logger.debug(f"[EXCLUDE] Товар {pid} исключен из векторных результатов по exclude_* полям")
                    continue
            
            product_name = payload.get('product_name', '').lower()
            vector_score = it.get('score', 0.0)
            
            # Применяем проверку релевантности к векторным результатам тоже
            if query_lower:
                relevance_mult = self._check_product_name_relevance(query_lower, product_name, "")
                # Если критическое несоответствие, полностью исключаем из результатов
                if relevance_mult < 0.1:
                    logger.debug(f"[MERGE] Товар {pid} ({product_name}) исключен из векторных: критическое несоответствие (mult={relevance_mult:.4f})")
                    continue  # Полное исключение вместо снижения score
                elif relevance_mult < 0.3:
                    vector_score *= 0.2  # Очень сильное снижение для серьезных несоответствий
                
                # БУСТ: Если запрос про набор и товар - набор, увеличиваем score
                if is_set_query and self._check_if_set_product(product_name):
                    vector_score *= 1.5  # Буст 50% для наборов при запросе про наборы
                    logger.debug(f"[MERGE] Буст для набора: товар {pid} ({product_name}) получает буст 1.5x")
                # ШТРАФ: Если запрос про набор, а товар - не набор (применяется всегда, кроме критических несоответствий)
                elif is_set_query and not self._check_if_set_product(product_name) and relevance_mult >= 0.1:
                    # Усиленный штраф для одиночных товаров при запросе про наборы
                    # Если уже был штраф relevance_mult < 0.3, дополнительно штрафуем еще больше
                    if relevance_mult < 0.3:
                        vector_score *= 0.3  # Очень сильный штраф для нерелевантных + не наборов
                    else:
                        vector_score *= 0.5  # Штраф 50% для релевантных, но не наборов
                    logger.debug(f"[MERGE] Штраф для одиночного товара при запросе про набор: товар {pid} ({product_name}) получает штраф (mult={relevance_mult:.4f})")
            
            combined[pid] = {
                'vector_score': vector_score,
                'bm25_score': 0.0,
                'combined_score': self.vector_weight * vector_score,
                'semantic_similarity': None,  # Для векторных результатов semantic_similarity не применим
                'payload': {
                    'product_id': pid,
                    'product_name': payload.get('product_name'),
                    'category_name': payload.get('category_name', ''),
                    'material': payload.get('material', ''),
                    'color': payload.get('color', ''),
                    'size': payload.get('size', ''),
                }
            }
        # BM25 (теперь с характеристиками из extracted_characteristics.json)
        for row in bm25_results:
            pid = row.get('id')
            bm = float(row.get('bm25_score', 0.0) or 0.0)
            char = row.get('characteristics', {})
            if not pid:
                continue
            
            # Проверка exclude_* полей для BM25 результатов
            if exclude_fields_dict:
                # Формируем словарь характеристик товара из extracted_characteristics
                product_chars = {
                    'color': char.get('color', ''),
                    'material': char.get('material', ''),
                    'size': char.get('size', ''),
                    'style': char.get('style', ''),
                    'room': char.get('room', ''),
                    'purpose': char.get('purpose', '')
                }
                if self._should_exclude_product(product_chars, exclude_fields_dict):
                    logger.debug(f"[EXCLUDE] Товар {pid} исключен из BM25 результатов по exclude_* полям")
                    continue
            # Получаем semantic_similarity и fallback_level из BM25 результата (если есть)
            semantic_sim = row.get('semantic_similarity')
            used_fallback_flag = row.get('used_fallback', False)
            fallback_level = row.get('fallback_level')
            
            product_name_bm25 = (row.get('name') or char.get('name', '')).lower()
            
            if pid in combined:
                # Товар есть в обоих - обогащаем категорией из BM25 если её нет в векторных
                combined[pid]['bm25_score'] = bm
                combined[pid]['combined_score'] += self.bm25_weight * bm
                
                # БУСТ для наборов в BM25 результатах тоже
                if is_set_query and self._check_if_set_product(product_name_bm25):
                    # Применяем буст к BM25 части combined_score
                    additional_bm25_boost = self.bm25_weight * bm * 0.5  # Дополнительный буст 50% от BM25 части
                    combined[pid]['combined_score'] += additional_bm25_boost
                    logger.debug(f"[MERGE] Буст для BM25 набора: товар {pid} получает дополнительный буст {additional_bm25_boost:.4f}")
                
                # Сохраняем semantic_similarity из BM25 (если есть, перезаписываем None из векторных)
                if semantic_sim is not None:
                    combined[pid]['semantic_similarity'] = semantic_sim
                if used_fallback_flag:
                    combined[pid]['used_fallback'] = True
                # Сохраняем fallback_level из BM25 (если есть)
                if fallback_level is not None:
                    combined[pid]['fallback_level'] = fallback_level
                # Дополняем payload категорией из характеристик если её не было
                if not combined[pid]['payload'].get('category_name') and char.get('category'):
                    combined[pid]['payload']['category_name'] = char.get('category')
            else:
                # Товар только в BM25 - используем полные характеристики
                bm_score = self.bm25_weight * bm
                
                # БУСТ для наборов в BM25 результатах
                if is_set_query and self._check_if_set_product(product_name_bm25):
                    bm_score *= 1.5  # Буст 50% для наборов при запросе про наборы
                    logger.debug(f"[MERGE] Буст для BM25 набора: товар {pid} ({product_name_bm25}) получает буст 1.5x")
                
                combined[pid] = {
                    'vector_score': 0.0,
                    'bm25_score': bm,
                    'combined_score': bm_score,
                    'semantic_similarity': semantic_sim,  # Сохраняем semantic_similarity
                    'payload': {
                        'product_id': pid,
                        'product_name': row.get('name') or char.get('name', ''),
                        'category_name': char.get('category', ''),
                        'material': char.get('material', ''),
                        'color': char.get('color', ''),
                        'size': char.get('size', ''),
                    }
                }
                if used_fallback_flag:
                    combined[pid]['used_fallback'] = True
                # Сохраняем fallback_level из BM25
                if fallback_level is not None:
                    combined[pid]['fallback_level'] = fallback_level
        # Сортировка и top-k
        sorted_items = sorted(combined.items(), key=lambda x: x[1]['combined_score'], reverse=True)
        out: List[Dict[str, Any]] = []
        seen = set()
        for pid, data in sorted_items:
            if pid in seen:
                continue
            seen.add(pid)
            item = {
                'product_id': pid,
                'vector_score': data['vector_score'],
                'bm25_score': data['bm25_score'],
                'combined_score': data['combined_score'],
                'semantic_similarity': data.get('semantic_similarity'),
                'used_fallback': data.get('used_fallback', False),
                'payload': data['payload'],
            }
            # Сохраняем fallback_level если есть
            if 'fallback_level' in data:
                item['fallback_level'] = data['fallback_level']
            out.append(item)
            if len(out) >= limit:
                break
        return out

    # ------------ основной поиск -------------
    async def search(self, user_query: str, limit: int = 10, 
                    external_characteristics: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Выполнить гибридный поиск
        
        Args:
            user_query: Запрос пользователя (используется если external_characteristics не указан)
            limit: Количество результатов
            external_characteristics: Словарь с характеристиками из внешнего источника (опционально)
                Если указан, используется вместо LLM извлечения
        """
        import time
        t0 = time.time()
        
        # 1) Получение характеристик: из внешнего источника или через LLM
        exclude_fields_dict = {}  # Словарь для exclude_* полей
        if external_characteristics:
            # Используем внешние характеристики
            logger.info("[EXTERNAL] Используются характеристики из внешнего источника")
            name, category, material, color, size, purpose, style, room, occasion, design_details, features, collection, quantity = self._characteristics_to_tuple(external_characteristics)
            
            # Извлекаем exclude_* поля из external_characteristics
            exclude_fields_dict = {
                'exclude_color': external_characteristics.get('exclude_color', '').strip(),
                'exclude_material': external_characteristics.get('exclude_material', '').strip(),
                'exclude_size': external_characteristics.get('exclude_size', '').strip(),
                'exclude_style': external_characteristics.get('exclude_style', '').strip(),
                'exclude_room': external_characteristics.get('exclude_room', '').strip(),
                'exclude_purpose': external_characteristics.get('exclude_purpose', '').strip()
            }
            # Удаляем пустые exclude_* поля
            exclude_fields_dict = {k: v for k, v in exclude_fields_dict.items() if v}
            
            if exclude_fields_dict:
                logger.info(f"[EXCLUDE] Обнаружены exclude_* поля: {list(exclude_fields_dict.keys())}")
        else:
            # LLM извлечение всех 13 полей (exclude_* не извлекаются через LLM)
            name, category, material, color, size, purpose, style, room, occasion, design_details, features, collection, quantity = await self.extract_product_info(user_query)
        
        # 1.1) Векторная валидация категории по БД (как в search_products_full_characteristics)
        # Валидация выполняется независимо от источника характеристик (LLM или внешний)
        try:
            db_categories = self.load_categories_from_db()
            validated_category = await self._validate_category_with_vectors(
                name=name,
                llm_category=category,
                db_categories=db_categories,
                fallback_text=user_query if user_query else (name or ""),
            )
            if validated_category != category:
                logger.info(f"[CATEGORY] Категория скорректирована: '{category}' -> '{validated_category}'")
            category = validated_category
        except Exception as e:
            logger.warning(f"[CATEGORY] Ошибка векторной валидации категории: {e}")
        
        # 1.2) Выбор коллекции на основе извлеченных полей
        selected_collection = self.select_collection(
            name, category, material, color, size, purpose, style, room, 
            occasion, design_details, features, collection, quantity
        )
        logger.info(f"[COLLECTION] Выбрана коллекция: {selected_collection}")
        
        # 1.3) Структурирование запроса для выбранной коллекции
        structured_query = self.structure_query_for_collection(
            selected_collection, 
            name if name else user_query, 
            category, material, color, size, purpose, style, room,
            occasion, design_details, features, collection, quantity
        )
        
        # 2) Параллельно: вектор + BM25 (оба используют структурированный запрос)
        # 2.1) Векторный поиск в выбранной коллекции с fallback (async)
        async def _vector_search_with_fallback(initial_collection: str, initial_query: str):
            """Внутренняя функция для векторного поиска с fallback"""
            nonlocal selected_collection, structured_query
            vector_results = []
            collection_found = False
            current_collection = initial_collection
            current_query = initial_query
            
            # Список коллекций для fallback (от специфичной к общей)
            fallback_collections = []
            if current_collection == "product_embeddings_comprehensive":
                # Если выбрана comprehensive, пробуем extended, потом name_category
                fallback_collections = ["product_embeddings_extended", "product_embeddings_name_category"]
            elif current_collection == "product_embeddings_extended":
                # Если выбрана extended, пробуем name_category
                fallback_collections = ["product_embeddings_name_category"]
            # Если выбрана name_category, fallback не нужен (самая общая)
            
            # Пробуем основную коллекцию
            try:
                test_resp = requests.get(f"{self.qdrant_url}/collections/{current_collection}", timeout=5)
                if test_resp.status_code == 200:
                    collection_found = True
                    # Передаем категорию для фильтрации, если она определена
                    vector_results = await self.vector_search(
                        current_query, limit, collection_name=current_collection, 
                        category_filter=category if category else None
                    )
                else:
                    logger.warning(f"[VECTOR] Коллекция {current_collection} не доступна ({test_resp.status_code})")
            except Exception as e:
                logger.warning(f"[VECTOR] Ошибка проверки коллекции {current_collection}: {e}")
            
            # Fallback: пробуем более общие коллекции
            # ОПТИМИЗАЦИЯ: Параллельная проверка коллекций Qdrant
            if not collection_found and not vector_results and fallback_collections:
                def check_collection_sync(collection_name: str) -> Tuple[str, bool, Optional[str]]:
                    """Синхронная проверка одной коллекции, возвращает (имя, доступна, None или ошибка)"""
                    try:
                        test_resp = requests.get(f"{self.qdrant_url}/collections/{collection_name}", timeout=5)
                        if test_resp.status_code == 200:
                            return (collection_name, True, None)
                        else:
                            return (collection_name, False, f"status_code={test_resp.status_code}")
                    except Exception as e:
                        return (collection_name, False, str(e))
                
                # Параллельно проверяем все fallback коллекции (оборачиваем синхронные запросы в threads)
                check_tasks = [asyncio.to_thread(check_collection_sync, coll) for coll in fallback_collections]
                check_results = await asyncio.gather(*check_tasks, return_exceptions=True)
                
                # Ищем первую доступную коллекцию
                for result in check_results:
                    if isinstance(result, Exception):
                        continue
                    coll_name, is_available, error = result
                    if is_available:
                        logger.info(f"[FALLBACK] Используем коллекцию {coll_name} вместо {current_collection}")
                        # Для fallback используем только поля, которые поддерживает коллекция
                        fallback_query = self.structure_query_for_collection(
                            coll_name,
                            name if name else user_query,
                            category,
                            material if coll_name in ["product_embeddings_extended", "product_embeddings_comprehensive"] else "",
                            color if coll_name in ["product_embeddings_extended", "product_embeddings_comprehensive"] else "",
                            size if coll_name in ["product_embeddings_extended", "product_embeddings_comprehensive"] else "",
                            purpose if coll_name in ["product_embeddings_extended", "product_embeddings_comprehensive"] else "",
                            style if coll_name in ["product_embeddings_extended", "product_embeddings_comprehensive"] else "",
                            room if coll_name in ["product_embeddings_extended", "product_embeddings_comprehensive"] else "",
                            occasion if coll_name == "product_embeddings_comprehensive" else "",
                            design_details if coll_name == "product_embeddings_comprehensive" else "",
                            features if coll_name == "product_embeddings_comprehensive" else "",
                            collection if coll_name == "product_embeddings_comprehensive" else "",
                            quantity if coll_name == "product_embeddings_comprehensive" else ""
                        )
                        # Передаем категорию для фильтрации, если она определена
                        vector_results = await self.vector_search(
                            fallback_query, limit, collection_name=coll_name,
                            category_filter=category if category else None
                        )
                        if vector_results:
                            # Обновляем выбранную коллекцию и структурированный запрос
                            selected_collection = coll_name
                            structured_query = fallback_query
                            collection_found = True
                            break
            
            if not collection_found:
                logger.warning(f"[VECTOR] Ни одна коллекция не найдена, векторный поиск пропущен")
            
            return vector_results, selected_collection, structured_query
        
        # 2.2) BM25 поиск (синхронный, оборачиваем в thread)
        def _bm25_search_sync():
            """Синхронная обертка для BM25 поиска"""
            return self.bm25_search(structured_query, category, limit, collection_name=selected_collection)
        
        # Параллельное выполнение векторного и BM25 поиска
        logger.info("[PARALLEL] Запуск параллельного поиска: векторный + BM25")
        vector_task = _vector_search_with_fallback(selected_collection, structured_query)
        bm25_task = asyncio.to_thread(_bm25_search_sync)
        
        # Выполняем оба поиска параллельно
        results = await asyncio.gather(
            vector_task,
            bm25_task,
            return_exceptions=True
        )
        
        # Обработка результатов векторного поиска
        vector_result = results[0]
        if isinstance(vector_result, Exception):
            logger.error(f"[VECTOR] Ошибка векторного поиска: {vector_result}")
            vector_results = []
        else:
            vector_results, selected_collection, structured_query = vector_result
        
        # Обработка результатов BM25 поиска
        bm25_raw_results = results[1]
        if isinstance(bm25_raw_results, Exception):
            logger.error(f"[BM25] Ошибка BM25 поиска: {bm25_raw_results}")
            bm25_raw_results = []
        elif not isinstance(bm25_raw_results, list):
            bm25_raw_results = []
        # 2.1) Семантическая фильтрация BM25 результатов с адаптивным порогом и fallback (уровень 1)
        bm25_results, used_fallback_level1 = await self._filter_bm25_results_by_semantics(
            bm25_raw_results.copy(),  # Используем копию для фильтрации
            structured_query, 
            similarity_threshold=self.semantic_threshold,
            original_query=user_query,
            use_fallback=True
        )
        # 3) Объединение
        query_lower = user_query.lower()
        merged = self.merge_results(vector_results, bm25_results, limit, query_lower=query_lower, exclude_fields=exclude_fields_dict)
        
        # 3.1) Fallback уровень 2: если после merge нет результатов
        # ОПТИМИЗАЦИЯ: Загружаем характеристики один раз для fallback уровня 2
        fallback_characteristics_cache = None
        if exclude_fields_dict:
            try:
                fallback_characteristics_cache = self.load_extracted_characteristics()
            except Exception as e:
                logger.debug(f"[FALLBACK_L2] Не удалось загрузить характеристики для exclude фильтрации: {e}")
                fallback_characteristics_cache = {}
        
        used_fallback_level2 = False
        if len(merged) == 0:
            logger.warning(f"[FALLBACK_L2] После merge нет результатов, применяем fallback уровня 2")
            # Пробуем векторные результаты без фильтрации релевантности
            if vector_results:
                logger.info(f"[FALLBACK_L2] Используем топ-{min(3, len(vector_results))} векторных результатов без фильтрации")
                for item in vector_results[:3]:
                    payload = item.get('payload', {})
                    pid = payload.get('product_id')
                    
                    # Проверка exclude_* полей даже в fallback режиме
                    if exclude_fields_dict:
                        product_chars = {
                            'color': payload.get('color', ''),
                            'material': payload.get('material', ''),
                            'size': payload.get('size', ''),
                            'style': payload.get('style', ''),
                            'room': payload.get('room', ''),
                            'purpose': payload.get('purpose', '')
                        }
                        # Если в payload нет характеристик, используем загруженный кэш
                        if not any(product_chars.values()) and fallback_characteristics_cache:
                            if pid in fallback_characteristics_cache:
                                char_data = fallback_characteristics_cache[pid]
                                product_chars = {
                                    'color': char_data.get('color', ''),
                                    'material': char_data.get('material', ''),
                                    'size': char_data.get('size', ''),
                                    'style': char_data.get('style', ''),
                                    'room': char_data.get('room', ''),
                                    'purpose': char_data.get('purpose', '')
                                }
                        
                        if self._should_exclude_product(product_chars, exclude_fields_dict):
                            logger.debug(f"[EXCLUDE] Товар {pid} исключен из fallback результатов по exclude_* полям")
                            continue
                    
                    merged.append({
                        'product_id': pid,
                        'vector_score': item.get('score', 0.0),
                        'bm25_score': 0.0,
                        'combined_score': item.get('score', 0.0),
                        'semantic_similarity': None,
                        'used_fallback': True,
                        'fallback_level': 2,
                        'payload': payload
                    })
                used_fallback_level2 = True
            # Если векторных нет, пробуем исходные BM25 без фильтрации
            elif bm25_raw_results:
                logger.info(f"[FALLBACK_L2] Используем топ-{min(3, len(bm25_raw_results))} BM25 результатов без семантической фильтрации")
                for item in bm25_raw_results[:3]:
                    pid = item.get('id')
                    char = item.get('characteristics', {})
                    
                    # Проверка exclude_* полей для BM25 fallback
                    if exclude_fields_dict:
                        product_chars = {
                            'color': char.get('color', ''),
                            'material': char.get('material', ''),
                            'size': char.get('size', ''),
                            'style': char.get('style', ''),
                            'room': char.get('room', ''),
                            'purpose': char.get('purpose', '')
                        }
                        if self._should_exclude_product(product_chars, exclude_fields_dict):
                            logger.debug(f"[EXCLUDE] Товар {pid} исключен из BM25 fallback результатов по exclude_* полям")
                            continue
                    
                    merged.append({
                        'product_id': pid,
                        'vector_score': 0.0,
                        'bm25_score': float(item.get('bm25_score', 0.0) or 0.0),
                        'combined_score': float(item.get('bm25_score', 0.0) or 0.0) * self.bm25_weight,
                        'semantic_similarity': None,
                        'used_fallback': True,
                        'fallback_level': 2,
                        'payload': {
                            'product_id': pid,
                            'product_name': item.get('name') or char.get('name', ''),
                            'category_name': char.get('category', ''),
                            'material': char.get('material', ''),
                            'color': char.get('color', ''),
                            'size': char.get('size', ''),
                        }
                    })
                used_fallback_level2 = True
        elapsed = time.time() - t0
        
        # Сохраняем кэш эмбеддингов товаров (если были новые добавления)
        if len(self._product_embeddings_cache) > 0:
            self._save_product_embeddings_cache()
        
        # 4) Формирование вывода
        return {
            'original_query': user_query,
            'extracted_name': name,
            'extracted_category': category,
            'extracted_material': material,
            'extracted_color': color,
            'extracted_size': size,
            'extracted_purpose': purpose,
            'extracted_style': style,
            'extracted_room': room,
            'extracted_occasion': occasion,
            'extracted_design_details': design_details,
            'extracted_features': features,
            'extracted_collection': collection,
            'extracted_quantity': quantity,
            'structured_query': structured_query,
            'selected_collection': selected_collection,  # Используем выбранную коллекцию
            'results': [
                {
                    'score': item.get('combined_score', 0.0),
                    'vector_score': item.get('vector_score', 0.0),
                    'bm25_score': item.get('bm25_score', 0.0),
                    'semantic_similarity': item.get('semantic_similarity'),  # Сохраняем для анализа
                    'used_fallback': item.get('used_fallback', False),  # Флаг использования fallback
                    'fallback_level': item.get('fallback_level'),  # Уровень fallback (1 или 2), если применялся
                    'payload': item.get('payload', {}),
                }
                for item in merged
            ],
            'semantic_filtering_fallback_used': used_fallback_level1,  # Флаг использования fallback уровня 1 (семантическая фильтрация)
            'merge_fallback_used': used_fallback_level2,  # Флаг использования fallback уровня 2 (после merge)
            'results_count': len(merged),
            'search_time': elapsed,
            'collection_name': selected_collection,  # Используем выбранную коллекцию вместо дефолтной
            'vector_weight': self.vector_weight,
            'bm25_weight': self.bm25_weight,
        }

    def format_search_results(self, result: Dict[str, Any]) -> None:
        print("\n" + "="*80)
        print("ГИБРИДНЫЙ ПОИСК (полные характеристики): ВЕКТОР + BM25")
        print("="*80)
        print(f"Оригинальный запрос: {result['original_query']}")
        print(f"Извлеченное название: {result['extracted_name']}")
        print(f"Извлеченная категория: {result['extracted_category']}")
        print(f"Материал: {result.get('extracted_material', '')}")
        print(f"Цвет: {result.get('extracted_color', '')}")
        print(f"Размер: {result.get('extracted_size', '')}")
        if result.get('extracted_purpose'):
            print(f"Назначение: {result['extracted_purpose']}")
        if result.get('extracted_style'):
            print(f"Стиль: {result['extracted_style']}")
        if result.get('extracted_room'):
            print(f"Помещение: {result['extracted_room']}")
        if result.get('extracted_occasion'):
            print(f"Повод/событие: {result['extracted_occasion']}")
        if result.get('extracted_design_details'):
            print(f"Детали дизайна: {result['extracted_design_details']}")
        if result.get('extracted_features'):
            print(f"Особые свойства: {result['extracted_features']}")
        if result.get('extracted_collection'):
            print(f"Коллекция: {result['extracted_collection']}")
        if result.get('extracted_quantity'):
            print(f"Комплектность: {result['extracted_quantity']}")
        print(f"Структурированный запрос: {result['structured_query']}")
        print(f"Выбранная коллекция: {result.get('selected_collection', result.get('collection_name', 'unknown'))}")
        print(f"Веса: vector={result.get('vector_weight')}, bm25={result.get('bm25_weight')}")
        print(f"Найдено: {result['results_count']}")
        print(f"Время: {result['search_time']:.3f}с")
        for i, item in enumerate(result.get('results', []), 1):
            p = item.get('payload', {})
            print(f"\n[{i}] score={item.get('score', 0):.4f} (vec={item.get('vector_score', 0):.4f}, bm25={item.get('bm25_score', 0):.4f})")
            print(f"   ID: {p.get('product_id')}")
            print(f"   Название: {p.get('product_name')}")
            if p.get('category_name'): print(f"   Категория: {p.get('category_name')}")
            if p.get('material'): print(f"   Материал: {p.get('material')}")
            if p.get('color'): print(f"   Цвет: {p.get('color')}")
            if p.get('size'): print(f"   Размер: {p.get('size')}")

    # ------------ Batch I/O -------------
    def load_queries_from_file(self, file_path: str) -> List[str]:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                if file_path.endswith('.json'):
                    data = json.load(f)
                    return data if isinstance(data, List) else data.get('queries', [])
                else:
                    return [line.strip() for line in f if line.strip() and not line.startswith('#')]
        except Exception as e:
            logger.error(f"Ошибка загрузки файла {file_path}: {e}")
            return []

    def save_results(self, results: List[Dict[str, Any]], output_file: str) -> None:
        try:
            os.makedirs(RESULTS_DIR, exist_ok=True)
            out_path = RESULTS_DIR / output_file
            with open(out_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            logger.info(f"[OUTPUT] Результаты сохранены: {out_path}")
            print(f"\n✅ Результаты сохранены: {out_path}")
        except Exception as e:
            logger.error(f"Ошибка сохранения: {e}")

    async def run_batch(self, queries: List[str], limit: int = 4, 
                       external_characteristics: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
        """
        Пакетная обработка запросов
        
        Args:
            queries: Список запросов
            limit: Количество результатов для каждого запроса
            external_characteristics: Внешние характеристики (применяются ко всем запросам, если указаны)
        """
        all_results: List[Dict[str, Any]] = []
        for i, q in enumerate(queries, 1):
            logger.info(f"[{i}/{len(queries)}] Обработка: '{q}'")
            try:
                res = await self.search(q, limit, external_characteristics=external_characteristics)
                all_results.append(res)
            except Exception as e:
                logger.error(f"Ошибка обработки запроса '{q}': {e}")
        return all_results

async def main():
    parser = argparse.ArgumentParser(description='Гибридный поиск (полные характеристики): вектор + BM25')
    parser.add_argument('query', nargs='?', help='Текст для поиска')
    parser.add_argument('--limit', type=int, default=4, help='Количество результатов')
    parser.add_argument('--vector-weight', type=float, default=0.7, help='Вес векторов (0-1)')
    parser.add_argument('--bm25-weight', type=float, default=0.3, help='Вес BM25 (0-1)')
    parser.add_argument('--semantic-threshold', type=float, default=0.6, help='Порог семантической близости для фильтрации BM25 результатов (0-1, по умолчанию 0.6)')
    parser.add_argument('--qdrant-url', type=str, default='http://localhost:6333', help='URL Qdrant')
    parser.add_argument('--batch', action='store_true', help='Пакетный режим')
    # по умолчанию queries в папке data
    default_queries_file = str(Path(__file__).parent.parent / 'data' / 'sample_queries.json')
    parser.add_argument('--queries-file', default=default_queries_file, help='Файл с запросами (batch)')
    parser.add_argument('--output-file', help='Файл для результатов (batch)')
    
    # Параметры для внешних источников характеристик
    parser.add_argument('--characteristics-file', help='JSON файл с характеристиками (вместо LLM извлечения)')
    parser.add_argument('--characteristics-script', help='Путь к скрипту для получения характеристик (вместо LLM извлечения)')

    args = parser.parse_args()

    # Нормализуем веса если нужно
    if args.vector_weight + args.bm25_weight != 1.0:
        total = args.vector_weight + args.bm25_weight
        if total == 0:
            args.vector_weight, args.bm25_weight = 0.7, 0.3
        else:
            args.vector_weight /= total
            args.bm25_weight /= total

    searcher = FullCharacteristicsHybridSearch(
        qdrant_url=args.qdrant_url, 
        vector_weight=args.vector_weight, 
        bm25_weight=args.bm25_weight,
        semantic_threshold=args.semantic_threshold
    )

    if not searcher.test_qdrant_connection():
        print('[ERROR] Не удалось подключиться к Qdrant')
        return

    # Определяем источник характеристик
    external_characteristics = None
    if args.characteristics_file:
        # Загружаем из JSON файла
        external_characteristics = searcher.load_characteristics_from_json(args.characteristics_file)
        if not external_characteristics:
            print(f"[ERROR] Не удалось загрузить характеристики из файла: {args.characteristics_file}")
            return
        print(f"✅ Загружены характеристики из файла: {args.characteristics_file}")
    elif args.characteristics_script:
        # Загружаем из внешнего скрипта
        if not args.query:
            print('[ERROR] Для использования --characteristics-script необходимо указать запрос (query)')
            return
        external_characteristics = await searcher.load_characteristics_from_script(args.characteristics_script, args.query)
        if not external_characteristics:
            print(f"[ERROR] Не удалось получить характеристики из скрипта: {args.characteristics_script}")
            return
        print(f"✅ Загружены характеристики из скрипта: {args.characteristics_script}")
    
    if args.batch:
        queries_file = Path(args.queries_file)
        if not queries_file.exists():
            print(f"[ERROR] Файл с запросами не найден: {queries_file}")
            return
        queries = searcher.load_queries_from_file(str(queries_file))
        print(f"✅ Загружено {len(queries)} запросов")
        
        # Для batch режима с внешними характеристиками нужен отдельный файл для каждого запроса
        # или один файл с массивом характеристик
        if external_characteristics:
            print("[WARNING] В batch режиме внешние характеристики применяются ко всем запросам")
        
        results = await searcher.run_batch(queries, args.limit, external_characteristics=external_characteristics)
        # Определяем выходной файл
        if args.output_file:
            output_name = args.output_file
        else:
            ts = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_name = f"search_full_characteristics_hybrid_{ts}.json"
        searcher.save_results(results, output_name)
        return

    # одиночный запрос
    if not args.query and not external_characteristics:
        print('[ERROR] Необходимо указать текст для поиска (query) или источник характеристик (--characteristics-file/--characteristics-script)')
        return
    
    # Для одиночного запроса используем query если есть, иначе пустую строку
    query_text = args.query if args.query else ""
    
    result = await searcher.search(query_text, args.limit, external_characteristics=external_characteristics)
    searcher.format_search_results(result)

if __name__ == "__main__":
    asyncio.run(main())
