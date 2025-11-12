#!/usr/bin/env python3
"""
Универсальный сервис эмбеддингов с поддержкой разных методов
Автоматически выбирает лучший доступный метод
"""

import os
import sys
import asyncio
import logging
import time
import requests
import hashlib
import struct
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
from dotenv import load_dotenv

# Загружаем переменные из .env файла
load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmbeddingMethod(Enum):
    SENTENCE_TRANSFORMERS = "sentence_transformers"
    OPENAI = "openai"
    YANDEX_GPT = "yandex_gpt"
    HASH_FALLBACK = "hash_fallback"

@dataclass
class EmbeddingResult:
    embedding: List[float]
    method: EmbeddingMethod
    model_name: str
    dimensions: int
    generation_time: float

class UniversalEmbeddingService:
    """Универсальный сервис эмбеддингов (Singleton)"""
    
    _instance = None
    _lock = None
    
    def __new__(cls):
        """Singleton pattern - создаем только один экземпляр"""
        if cls._instance is None:
            if cls._lock is None:
                import threading
                cls._lock = threading.Lock()
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(UniversalEmbeddingService, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Инициализация выполняется только один раз"""
        if self._initialized:
            return
        self.methods = []
        self.primary_method = None
        self._initialize_methods()
        self._initialized = True
    
    def _initialize_methods(self):
        """Инициализировать доступные методы"""
        
        # 1. Пробуем Sentence Transformers
        try:
            from sentence_transformers import SentenceTransformer
            self.sentence_model = SentenceTransformer('cointegrated/rubert-tiny2')
            self.methods.append(EmbeddingMethod.SENTENCE_TRANSFORMERS)
            logger.info("[OK] Sentence Transformers доступен")
        except ImportError:
            logger.warning("[WARN] Sentence Transformers не установлен")
        except Exception as e:
            logger.warning(f"[WARN] Ошибка загрузки Sentence Transformers: {e}")
        
        # 2. Пробуем OpenAI
        try:
            from openai import AsyncOpenAI
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                self.openai_client = AsyncOpenAI(api_key=api_key)
                self.methods.append(EmbeddingMethod.OPENAI)
                logger.info("[OK] OpenAI Embeddings доступен")
            else:
                logger.warning("[WARN] OPENAI_API_KEY не установлен")
        except ImportError:
            logger.warning("[WARN] OpenAI не установлен")
        except Exception as e:
            logger.warning(f"[WARN] Ошибка инициализации OpenAI: {e}")
        
        # 3. Пробуем YandexGPT
        try:
            api_key = os.getenv("YANDEX_GPT_API_KEY")
            folder_id = os.getenv("YANDEX_GPT_FOLDER_ID")
            if api_key and folder_id:
                self.yandex_api_key = api_key
                self.yandex_folder_id = folder_id
                self.methods.append(EmbeddingMethod.YANDEX_GPT)
                logger.info("[OK] YandexGPT Embeddings доступен")
            else:
                logger.warning("[WARN] YANDEX_GPT_API_KEY или YANDEX_GPT_FOLDER_ID не установлены")
        except Exception as e:
            logger.warning(f"[WARN] Ошибка инициализации YandexGPT: {e}")
        
        # 4. Всегда доступен хеш-метод
        self.methods.append(EmbeddingMethod.HASH_FALLBACK)
        logger.info("[OK] Hash fallback доступен")
        
        # Выбираем основной метод (приоритет: YandexGPT для совместимости с векторными базами)
        if EmbeddingMethod.YANDEX_GPT in self.methods:
            self.primary_method = EmbeddingMethod.YANDEX_GPT
        elif EmbeddingMethod.SENTENCE_TRANSFORMERS in self.methods:
            self.primary_method = EmbeddingMethod.SENTENCE_TRANSFORMERS
        elif EmbeddingMethod.OPENAI in self.methods:
            self.primary_method = EmbeddingMethod.OPENAI
        else:
            self.primary_method = EmbeddingMethod.HASH_FALLBACK
        
        logger.info(f"[TARGET] Основной метод: {self.primary_method.value}")
    
    async def generate_embedding(self, text: str, method: Optional[EmbeddingMethod] = None) -> EmbeddingResult:
        """Генерировать эмбеддинг выбранным методом"""
        if method is None:
            method = self.primary_method
        
        start_time = time.time()
        
        try:
            if method == EmbeddingMethod.SENTENCE_TRANSFORMERS:
                return await self._generate_sentence_transformer_embedding(text, start_time)
            elif method == EmbeddingMethod.OPENAI:
                return await self._generate_openai_embedding(text, start_time)
            elif method == EmbeddingMethod.YANDEX_GPT:
                return await self._generate_yandex_embedding(text, start_time)
            else:
                return self._generate_hash_embedding(text, start_time)
        except Exception as e:
            error_msg = str(e)
            error_type = type(e).__name__
            logger.error(f"❌ Ошибка генерации эмбеддинга методом {method.value}")
            logger.error(f"   Тип: {error_type}")
            logger.error(f"   Детали: {error_msg}")
            # Fallback на хеш-метод
            logger.warning(f"⚠️ Используется fallback метод: {EmbeddingMethod.HASH_FALLBACK.value}")
            return self._generate_hash_embedding(text, start_time)
    
    async def _generate_sentence_transformer_embedding(self, text: str, start_time: float) -> EmbeddingResult:
        """Генерация через Sentence Transformers"""
        embedding = self.sentence_model.encode(text)
        generation_time = time.time() - start_time
        
        return EmbeddingResult(
            embedding=embedding.tolist(),
            method=EmbeddingMethod.SENTENCE_TRANSFORMERS,
            model_name="cointegrated/rubert-tiny2",
            dimensions=len(embedding),
            generation_time=generation_time
        )
    
    async def _generate_openai_embedding(self, text: str, start_time: float) -> EmbeddingResult:
        """Генерация через OpenAI"""
        response = await self.openai_client.embeddings.create(
            model="text-embedding-3-small",
            input=text
        )
        embedding = response.data[0].embedding
        generation_time = time.time() - start_time
        
        return EmbeddingResult(
            embedding=embedding,
            method=EmbeddingMethod.OPENAI,
            model_name="text-embedding-3-small",
            dimensions=len(embedding),
            generation_time=generation_time
        )
    
    async def _generate_yandex_embedding(self, text: str, start_time: float) -> EmbeddingResult:
        """Генерация через YandexGPT"""
        # Используем правильный API эндпоинт для YandexGPT Embeddings
        model_uri = f"emb://{self.yandex_folder_id}/text-search-doc/latest"
        
        try:
            # Очищаем переменные прокси из окружения для этого запроса
            original_proxies = {}
            for proxy_var in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
                if proxy_var in os.environ:
                    original_proxies[proxy_var] = os.environ[proxy_var]
                    del os.environ[proxy_var]
            
            response = requests.post(
                "https://llm.api.cloud.yandex.net/foundationModels/v1/textEmbedding",
                headers={
                    "Authorization": f"Bearer {self.yandex_api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "modelUri": model_uri,
                    "text": text
                },
                timeout=30,
                proxies={"http": None, "https": None}  # Отключаем прокси явно
            )
            
            # Восстанавливаем переменные прокси
            for proxy_var, value in original_proxies.items():
                os.environ[proxy_var] = value
            
            if response.status_code == 200:
                data = response.json()
                embedding = data.get("embedding", [])
                generation_time = time.time() - start_time
                
                return EmbeddingResult(
                    embedding=embedding,
                    method=EmbeddingMethod.YANDEX_GPT,
                    model_name="yandex-gpt-text-search-doc",
                    dimensions=len(embedding),
                    generation_time=generation_time
                )
            else:
                error_detail = response.text[:500] if response.text else "No error details"
                raise Exception(
                    f"YandexGPT API error: HTTP {response.status_code}\n"
                    f"URL: https://llm.api.cloud.yandex.net/foundationModels/v1/textEmbedding\n"
                    f"Response: {error_detail}"
                )
                
        except requests.exceptions.ProxyError as e:
            error_msg = str(e)
            raise Exception(
                f"YandexGPT Proxy Error: Не удалось подключиться через прокси\n"
                f"Детали: {error_msg}\n"
                f"Решение: Отключите прокси для Python или используйте VPN"
            )
        except requests.exceptions.ConnectionError as e:
            error_msg = str(e)
            raise Exception(
                f"YandexGPT Connection Error: Не удалось установить соединение\n"
                f"Детали: {error_msg}\n"
                f"Решение: Проверьте интернет-соединение, файрвол или используйте VPN"
            )
        except requests.exceptions.Timeout as e:
            raise Exception(
                f"YandexGPT Timeout: Превышено время ожидания (30 сек)\n"
                f"Детали: {e}\n"
                f"Решение: Проверьте скорость интернета или увеличьте timeout"
            )
        except requests.exceptions.RequestException as e:
            error_msg = str(e)
            raise Exception(
                f"YandexGPT Request Error: Ошибка HTTP запроса\n"
                f"Детали: {error_msg}\n"
                f"Тип ошибки: {type(e).__name__}"
            )
    
    def _generate_hash_embedding(self, text: str, start_time: float) -> EmbeddingResult:
        """Генерация хеш-эмбеддинга (fallback)"""
        text_hash = hashlib.sha256(text.encode('utf-8')).digest()
        embedding = []
        
        for i in range(1536):  # Стандартный размер
            byte_index = i % len(text_hash)
            hash_bytes = text_hash[byte_index:byte_index + 4]
            if len(hash_bytes) < 4:
                hash_bytes = hash_bytes + text_hash[:4-len(hash_bytes)]
            
            hash_int = struct.unpack('>I', hash_bytes)[0]
            normalized = (hash_int / 0xFFFFFFFF) * 2 - 1
            embedding.append(normalized)
        
        generation_time = time.time() - start_time
        
        return EmbeddingResult(
            embedding=embedding,
            method=EmbeddingMethod.HASH_FALLBACK,
            model_name="sha256-hash",
            dimensions=1536,
            generation_time=generation_time
        )
    
    def get_qdrant_config(self) -> Dict[str, Any]:
        """Получить конфигурацию для Qdrant"""
        if self.primary_method == EmbeddingMethod.SENTENCE_TRANSFORMERS:
            return {
                "vector_size": 312,
                "distance": "Cosine"
            }
        elif self.primary_method == EmbeddingMethod.OPENAI:
            return {
                "vector_size": 1536,
                "distance": "Cosine"
            }
        elif self.primary_method == EmbeddingMethod.YANDEX_GPT:
            return {
                "vector_size": 256,  # YandexGPT text-search-doc возвращает 256 измерений
                "distance": "Cosine"
            }
        else:
            return {
                "vector_size": 1536,
                "distance": "Cosine"
            }
    
    def print_status(self):
        """Вывести статус доступных методов"""
        print("\n" + "="*60)
        print("СТАТУС СЕРВИСА ЭМБЕДДИНГОВ")
        print("="*60)
        print(f"Основной метод: {self.primary_method.value}")
        print(f"Доступные методы:")
        
        for method in self.methods:
            status = "[X]" if method == self.primary_method else "[ ]"
            print(f"   {status} {method.value}")
        
        config = self.get_qdrant_config()
        print(f"\nКонфигурация Qdrant:")
        print(f"   Размер вектора: {config['vector_size']}")
        print(f"   Метрика расстояния: {config['distance']}")
        print("="*60)

# Пример использования
async def main():
    """Демонстрация работы сервиса"""
    service = UniversalEmbeddingService()
    service.print_status()
    
    # Тестируем генерацию эмбеддингов
    test_texts = [
        "теплые носки",
        "зимняя обувь",
        "детская одежда"
    ]
    
    print(f"\n[TEST] Тестирование генерации эмбеддингов:")
    for text in test_texts:
        result = await service.generate_embedding(text)
        print(f"   '{text}' -> {result.method.value} ({result.dimensions}D, {result.generation_time:.3f}s)")

if __name__ == "__main__":
    asyncio.run(main())
