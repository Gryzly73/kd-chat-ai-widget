#!/usr/bin/env python3
"""
Простой поиск по JSON файлам с эмбедингами (без векторной базы данных)
Использование: python search_json_files.py "текст запроса" [--limit N] [--file FILE]
"""

import os
import sys
import argparse
import json
import logging
from typing import List, Dict, Any
import glob
import numpy as np
from datetime import datetime

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class JSONFileSearcher:
    """Поиск по JSON файлам с эмбедингами"""
    
    def __init__(self):
        self.embeddings_data = []
        self.loaded_files = []
    
    def generate_query_embedding(self, query_text: str) -> List[float]:
        """Генерирует эмбединг для поискового запроса"""
        import hashlib
        import struct
        
        # Создаем хеш текста запроса
        text_hash = hashlib.sha256(query_text.encode('utf-8')).digest()
        
        # Генерируем вектор на основе хеша
        embedding = []
        for i in range(1536):
            # Берем байты из хеша циклически
            byte_index = i % len(text_hash)
            hash_bytes = text_hash[byte_index:byte_index + 4]
            if len(hash_bytes) < 4:
                hash_bytes = hash_bytes + text_hash[:4-len(hash_bytes)]
            
            # Конвертируем в float
            hash_int = struct.unpack('>I', hash_bytes)[0]
            # Нормализуем к диапазону [-1, 1]
            normalized = (hash_int / 0xFFFFFFFF) * 2 - 1
            embedding.append(normalized)
        
        return embedding
    
    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Вычисляет косинусное сходство между векторами"""
        try:
            # Конвертируем в numpy массивы
            a = np.array(vec1)
            b = np.array(vec2)
            
            # Проверяем размеры векторов
            if len(a) != len(b):
                logger.warning(f"Разные размеры векторов: {len(a)} vs {len(b)}")
                # Берем минимальный размер
                min_size = min(len(a), len(b))
                a = a[:min_size]
                b = b[:min_size]
            
            # Вычисляем косинусное сходство
            dot_product = np.dot(a, b)
            norm_a = np.linalg.norm(a)
            norm_b = np.linalg.norm(b)
            
            if norm_a == 0 or norm_b == 0:
                return 0.0
            
            similarity = dot_product / (norm_a * norm_b)
            return float(similarity)
            
        except Exception as e:
            logger.error(f"Ошибка вычисления сходства: {e}")
            return 0.0
    
    def load_embeddings_from_file(self, file_path: str) -> bool:
        """Загружает эмбединги из JSON файла"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            embeddings = data.get('embeddings', [])
            if embeddings:
                self.embeddings_data.extend(embeddings)
                self.loaded_files.append(file_path)
                logger.info(f"✅ Загружено {len(embeddings)} эмбедингов из {os.path.basename(file_path)}")
                return True
            else:
                logger.warning(f"⚠️ Файл {file_path} не содержит эмбедингов")
                return False
                
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки файла {file_path}: {e}")
            return False
    
    def load_all_embeddings(self, database_dir: str = "database") -> int:
        """Загружает все эмбединги из каталога database"""
        if not os.path.exists(database_dir):
            logger.error(f"❌ Каталог {database_dir} не найден")
            return 0
        
        # Ищем все JSON файлы с эмбедингами
        pattern = os.path.join(database_dir, "*embeddings*.json")
        json_files = glob.glob(pattern)
        
        if not json_files:
            logger.error(f"❌ JSON файлы с эмбедингами не найдены в {database_dir}")
            return 0
        
        logger.info(f"🔍 Найдено {len(json_files)} файлов с эмбедингами")
        
        total_loaded = 0
        for file_path in sorted(json_files):
            if self.load_embeddings_from_file(file_path):
                total_loaded += len(self.embeddings_data) - total_loaded
        
        logger.info(f"📊 Всего загружено {len(self.embeddings_data)} эмбедингов из {len(self.loaded_files)} файлов")
        return len(self.embeddings_data)
    
    def search_similar_products(self, query_text: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Поиск похожих товаров по JSON файлам"""
        if not self.embeddings_data:
            logger.error("❌ Эмбединги не загружены")
            return []
        
        logger.info(f"🔍 Поиск товаров по запросу: '{query_text}'")
        
        # Генерируем эмбединг для запроса
        query_embedding = self.generate_query_embedding(query_text)
        logger.info(f"✅ Сгенерирован эмбединг запроса размером {len(query_embedding)}")
        
        # Вычисляем сходство с каждым эмбедингом
        similarities = []
        for emb in self.embeddings_data:
            similarity = self.cosine_similarity(query_embedding, emb['embedding'])
            similarities.append({
                'similarity': similarity,
                'embedding': emb
            })
        
        # Сортируем по убыванию сходства
        similarities.sort(key=lambda x: x['similarity'], reverse=True)
        
        # Возвращаем топ результатов
        results = []
        for item in similarities[:limit]:
            result = {
                'score': item['similarity'],
                'payload': item['embedding']['metadata'],
                'chunk_id': item['embedding']['chunk_id'],
                'generated_at': item['embedding']['generated_at']
            }
            results.append(result)
        
        logger.info(f"🎯 Найдено {len(results)} похожих товаров")
        return results
    
    def format_search_results(self, results: List[Dict[str, Any]]) -> None:
        """Форматированный вывод результатов поиска"""
        if not results:
            print("❌ Товары не найдены")
            return
        
        print("\n" + "="*80)
        print("🔍 РЕЗУЛЬТАТЫ ПОИСКА ПО JSON ФАЙЛАМ")
        print("="*80)
        
        for i, result in enumerate(results, 1):
            payload = result.get('payload', {})
            score = result.get('score', 0)
            
            print(f"\n📦 Товар #{i}")
            print(f"   ID товара: {payload.get('product_id', 'N/A')}")
            print(f"   Поле: {payload.get('field_name', 'N/A')}")
            print(f"   Чанк: {payload.get('chunk_index', 'N/A')}")
            print(f"   Схожесть: {score:.4f}")
            print(f"   Текст: {payload.get('chunk_text', 'N/A')[:100]}...")
            print(f"   Тип эмбединга: {payload.get('embedding_type', 'N/A')}")
            print(f"   Создан: {result.get('generated_at', 'N/A')}")
    
    def print_statistics(self):
        """Вывести статистику загруженных данных"""
        if not self.embeddings_data:
            print("❌ Данные не загружены")
            return
        
        print("\n" + "="*60)
        print("📊 СТАТИСТИКА ЗАГРУЖЕННЫХ ДАННЫХ")
        print("="*60)
        print(f"Всего эмбедингов: {len(self.embeddings_data)}")
        print(f"Загружено файлов: {len(self.loaded_files)}")
        
        # Статистика по товарам
        product_ids = set()
        for emb in self.embeddings_data:
            product_ids.add(emb['metadata']['product_id'])
        
        print(f"Уникальных товаров: {len(product_ids)}")
        
        # Статистика по файлам
        print("\n📁 Загруженные файлы:")
        for file_path in self.loaded_files:
            filename = os.path.basename(file_path)
            file_size = os.path.getsize(file_path) / 1024  # KB
            print(f"   - {filename} ({file_size:.1f} KB)")
        
        print("="*60)

def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Поиск товаров по JSON файлам с эмбедингами')
    parser.add_argument('query', help='Текст для поиска')
    parser.add_argument('--limit', type=int, default=10, help='Количество результатов')
    parser.add_argument('--file', help='Конкретный файл для поиска')
    parser.add_argument('--database-dir', default='database', help='Каталог с JSON файлами')
    parser.add_argument('--stats', action='store_true', help='Показать статистику')
    
    args = parser.parse_args()
    
    searcher = JSONFileSearcher()
    
    # Загружаем эмбединги
    if args.file:
        # Загружаем конкретный файл
        if searcher.load_embeddings_from_file(args.file):
            logger.info(f"✅ Загружен файл: {args.file}")
        else:
            print("❌ Не удалось загрузить файл")
            return
    else:
        # Загружаем все файлы из каталога
        total_loaded = searcher.load_all_embeddings(args.database_dir)
        if total_loaded == 0:
            print("❌ Не удалось загрузить эмбединги")
            return
    
    # Показываем статистику если запрошено
    if args.stats:
        searcher.print_statistics()
    
    # Выполняем поиск
    results = searcher.search_similar_products(args.query, args.limit)
    searcher.format_search_results(results)

if __name__ == "__main__":
    main()
