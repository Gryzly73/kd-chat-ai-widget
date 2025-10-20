#!/usr/bin/env python3
"""
Улучшенная версия скрипта для формирования эмбедингов
Использование: python generate_embeddings_v2.py [--limit N] [--batch-size N] [--dry-run]
"""

import os
import sys
import asyncio
import argparse
import json
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
import re
import hashlib

# Добавить путь к backend для импорта AI сервиса
backend_path = os.path.join(os.path.dirname(__file__), 'backend')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

# Импорты
import pymysql
from pymysql.cursors import DictCursor
from backend.app.services.ai_service import AIService
from backend.app.schemas.prompt import Prompt

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('embeddings_generation_v2.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class EmbeddingGeneratorV2:
    """Улучшенный генератор эмбедингов для товаров каталога"""
    
    def __init__(self):
        self.ai_service = AIService()
        self.db_config = {
            'host': 'mysql',
            'port': 3306,
            'user': 'kultura_user',
            'password': 'kultura_password',
            'database': 'kultura',
            'charset': 'utf8mb4',
            'cursorclass': DictCursor
        }
        self.connection = None
        
        # Настройки чанкинга
        self.chunk_size = 1000  # Максимальный размер чанка в символах
        self.chunk_overlap = 200  # Перекрытие между чанками
        
        # Статистика
        self.stats = {
            'total_products': 0,
            'processed_products': 0,
            'total_chunks': 0,
            'successful_chunks': 0,
            'failed_chunks': 0,
            'start_time': None,
            'end_time': None
        }
    
    async def connect_to_database(self) -> bool:
        """Подключиться к базе данных MySQL"""
        try:
            self.connection = pymysql.connect(**self.db_config)
            logger.info("Подключение к базе данных MySQL установлено")
            return True
        except Exception as e:
            logger.error(f"Ошибка подключения к базе данных: {e}")
            return False
    
    def close_database_connection(self):
        """Закрыть соединение с базой данных"""
        if self.connection:
            self.connection.close()
            logger.info("Соединение с базой данных закрыто")
    
    def get_products(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Получить список товаров из таблицы catalog"""
        try:
            with self.connection.cursor() as cursor:
                query = """
                SELECT id, name, short, text 
                FROM catalog 
                WHERE name IS NOT NULL 
                ORDER BY id
                """
                if limit:
                    query += f" LIMIT {limit}"
                
                cursor.execute(query)
                products = cursor.fetchall()
                
                logger.info(f"Получено {len(products)} товаров из базы данных")
                return products
                
        except Exception as e:
            logger.error(f"Ошибка получения товаров: {e}")
            return []
    
    def clean_text(self, text: str) -> str:
        """Очистить текст от лишних символов и нормализовать"""
        if not text:
            return ""
        
        # Удаляем HTML теги
        text = re.sub(r'<[^>]+>', '', text)
        
        # Удаляем лишние пробелы и переносы строк
        text = re.sub(r'\s+', ' ', text)
        
        # Удаляем специальные символы, оставляем только буквы, цифры, пробелы и пунктуацию
        text = re.sub(r'[^\w\s\.,!?;:\-\(\)]', '', text)
        
        return text.strip()
    
    def split_text_into_chunks(self, text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
        """Разделить текст на чанки с перекрытием"""
        if not text:
            return []
        
        chunk_size = chunk_size or self.chunk_size
        overlap = overlap or self.chunk_overlap
        
        # Если текст меньше размера чанка, возвращаем как есть
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Если это не последний чанк, ищем место для разрыва
            if end < len(text):
                # Ищем ближайший пробел или знак препинания
                break_point = text.rfind(' ', start, end)
                if break_point == -1:
                    break_point = text.rfind('.', start, end)
                if break_point == -1:
                    break_point = text.rfind(',', start, end)
                if break_point == -1:
                    break_point = end
                
                end = break_point
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Переходим к следующему чанку с учетом перекрытия
            start = max(start + chunk_size - overlap, end)
        
        return chunks
    
    def create_chunks_for_product(self, product: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Создать чанки для товара из полей name, short, text"""
        chunks = []
        product_id = product['id']
        
        # Очищаем и обрабатываем каждое поле
        fields_data = [
            ('name', product.get('name', '')),
            ('short', product.get('short', '')),
            ('text', product.get('text', ''))
        ]
        
        for field_name, field_value in fields_data:
            if not field_value:
                continue
            
            cleaned_text = self.clean_text(field_value)
            if not cleaned_text:
                continue
            
            # Разделяем на чанки
            text_chunks = self.split_text_into_chunks(cleaned_text)
            
            for i, chunk_text in enumerate(text_chunks):
                chunk_data = {
                    'product_id': product_id,
                    'field_name': field_name,
                    'chunk_index': i,
                    'chunk_text': chunk_text,
                    'chunk_length': len(chunk_text),
                    'chunk_hash': hashlib.md5(chunk_text.encode('utf-8')).hexdigest(),
                    'metadata': {
                        'product_id': product_id,
                        'field_name': field_name,
                        'chunk_index': i,
                        'total_chunks': len(text_chunks),
                        'original_field_length': len(field_value),
                        'chunk_hash': hashlib.md5(chunk_text.encode('utf-8')).hexdigest()
                    }
                }
                chunks.append(chunk_data)
        
        return chunks
    
    def generate_simple_embedding(self, chunk_data: Dict[str, Any]) -> List[float]:
        """Генерировать простой эмбединг на основе хеша текста"""
        # Создаем детерминированный эмбединг на основе хеша текста
        text_hash = chunk_data['chunk_hash']
        
        # Преобразуем хеш в вектор размером 1536
        embedding = []
        for i in range(0, len(text_hash), 2):
            # Берем по 2 символа хеша и конвертируем в число
            hex_pair = text_hash[i:i+2]
            value = int(hex_pair, 16) / 255.0  # Нормализуем к [0, 1]
            embedding.append(value)
        
        # Дополняем до 1536 элементов, повторяя паттерн
        while len(embedding) < 1536:
            embedding.extend(embedding[:min(len(embedding), 1536 - len(embedding))])
        
        return embedding[:1536]
    
    async def generate_embedding_for_chunk(self, chunk_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Сгенерировать эмбединг для чанка"""
        try:
            # Пока используем простой эмбединг на основе хеша
            # В будущем здесь можно будет интегрировать реальный AI сервис
            embedding_vector = self.generate_simple_embedding(chunk_data)
            
            embedding_result = {
                'chunk_id': f"{chunk_data['product_id']}_{chunk_data['field_name']}_{chunk_data['chunk_index']}",
                'embedding': embedding_vector,
                'embedding_type': 'hash_based',  # Тип эмбединга
                'metadata': chunk_data['metadata'],
                'generated_at': datetime.now().isoformat(),
                'embedding_dimension': len(embedding_vector)
            }
            
            logger.debug(f"Эмбединг сгенерирован для чанка {embedding_result['chunk_id']}")
            return embedding_result
            
        except Exception as e:
            logger.error(f"Ошибка генерации эмбединга для чанка {chunk_data.get('product_id', 'unknown')}: {e}")
            return None
    
    async def process_product(self, product: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Обработать один товар и создать эмбединги для всех его чанков"""
        logger.info(f"Обработка товара ID: {product['id']} - {product.get('name', 'Без названия')[:50]}...")
        
        # Создаем чанки для товара
        chunks = self.create_chunks_for_product(product)
        logger.info(f"Создано {len(chunks)} чанков для товара {product['id']}")
        
        embeddings = []
        
        # Генерируем эмбединги для каждого чанка
        for chunk in chunks:
            embedding = await self.generate_embedding_for_chunk(chunk)
            if embedding:
                embeddings.append(embedding)
                self.stats['successful_chunks'] += 1
            else:
                self.stats['failed_chunks'] += 1
            
            self.stats['total_chunks'] += 1
        
        logger.info(f"Обработано {len(embeddings)} эмбедингов для товара {product['id']}")
        return embeddings
    
    def save_embeddings_to_file(self, embeddings: List[Dict[str, Any]], filename: str):
        """Сохранить эмбединги в JSON файл"""
        try:
            # Конвертируем datetime объекты в строки
            stats_copy = self.stats.copy()
            if stats_copy.get('start_time'):
                stats_copy['start_time'] = stats_copy['start_time'].isoformat()
            if stats_copy.get('end_time'):
                stats_copy['end_time'] = stats_copy['end_time'].isoformat()
            
            data = {
                'metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'total_embeddings': len(embeddings),
                    'embedding_dimension': 1536,
                    'embedding_type': 'hash_based',
                    'stats': stats_copy
                },
                'embeddings': embeddings
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"Эмбединги сохранены в файл: {filename}")
            
        except Exception as e:
            logger.error(f"Ошибка сохранения эмбедингов: {e}")
    
    def save_embeddings_to_csv(self, embeddings: List[Dict[str, Any]], filename: str):
        """Сохранить эмбединги в CSV файл"""
        try:
            import csv
            
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Заголовки
                headers = [
                    'chunk_id', 'product_id', 'field_name', 'chunk_index', 
                    'chunk_text', 'chunk_length', 'embedding_type', 
                    'generated_at', 'embedding_dimension'
                ]
                writer.writerow(headers)
                
                # Данные
                for embedding in embeddings:
                    row = [
                        embedding['chunk_id'],
                        embedding['metadata']['product_id'],
                        embedding['metadata']['field_name'],
                        embedding['metadata']['chunk_index'],
                        embedding['metadata'].get('chunk_text', ''),
                        embedding['metadata'].get('chunk_length', 0),
                        embedding['embedding_type'],
                        embedding['generated_at'],
                        embedding['embedding_dimension']
                    ]
                    writer.writerow(row)
            
            logger.info(f"Эмбединги сохранены в CSV файл: {filename}")
            
        except Exception as e:
            logger.error(f"Ошибка сохранения эмбедингов в CSV: {e}")
    
    async def run(self, limit: Optional[int] = None, batch_size: int = 10, dry_run: bool = False):
        """Основная функция запуска генерации эмбедингов"""
        logger.info("Запуск генерации эмбедингов v2")
        self.stats['start_time'] = datetime.now()
        
        # Подключаемся к базе данных
        if not await self.connect_to_database():
            return
        
        try:
            # Получаем товары
            products = self.get_products(limit)
            if not products:
                logger.warning("Товары не найдены")
                return
            
            self.stats['total_products'] = len(products)
            
            if dry_run:
                logger.info("DRY RUN - анализ без генерации эмбедингов")
                total_chunks = 0
                for product in products:
                    chunks = self.create_chunks_for_product(product)
                    total_chunks += len(chunks)
                    logger.info(f"Товар {product['id']}: {len(chunks)} чанков")
                
                logger.info(f"Всего будет создано {total_chunks} чанков для {len(products)} товаров")
                return
            
            # Обрабатываем товары батчами
            all_embeddings = []
            
            for i in range(0, len(products), batch_size):
                batch = products[i:i + batch_size]
                logger.info(f"Обработка батча {i//batch_size + 1}/{(len(products)-1)//batch_size + 1}")
                
                for product in batch:
                    embeddings = await self.process_product(product)
                    all_embeddings.extend(embeddings)
                    self.stats['processed_products'] += 1
                
                # Небольшая пауза между батчами
                await asyncio.sleep(0.1)
            
            # Сохраняем результаты
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            json_filename = f"embeddings_v2_{timestamp}.json"
            csv_filename = f"embeddings_v2_{timestamp}.csv"
            
            self.save_embeddings_to_file(all_embeddings, json_filename)
            self.save_embeddings_to_csv(all_embeddings, csv_filename)
            
        finally:
            self.close_database_connection()
        
        self.stats['end_time'] = datetime.now()
        self.print_final_stats()
    
    def print_final_stats(self):
        """Вывести финальную статистику"""
        duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        
        logger.info("="*80)
        logger.info("ФИНАЛЬНАЯ СТАТИСТИКА")
        logger.info("="*80)
        logger.info(f"Всего товаров: {self.stats['total_products']}")
        logger.info(f"Обработано товаров: {self.stats['processed_products']}")
        logger.info(f"Всего чанков: {self.stats['total_chunks']}")
        logger.info(f"Успешных эмбедингов: {self.stats['successful_chunks']}")
        logger.info(f"Неудачных эмбедингов: {self.stats['failed_chunks']}")
        logger.info(f"Время выполнения: {duration:.2f} секунд")
        
        if self.stats['total_chunks'] > 0:
            success_rate = (self.stats['successful_chunks'] / self.stats['total_chunks']) * 100
            logger.info(f"Процент успеха: {success_rate:.1f}%")
        
        logger.info("="*80)

async def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Генерация эмбедингов для товаров каталога v2')
    parser.add_argument('--limit', type=int, help='Ограничить количество товаров для обработки')
    parser.add_argument('--batch-size', type=int, default=10, help='Размер батча для обработки')
    parser.add_argument('--dry-run', action='store_true', help='Только анализ без генерации эмбедингов')
    
    args = parser.parse_args()
    
    generator = EmbeddingGeneratorV2()
    await generator.run(
        limit=args.limit,
        batch_size=args.batch_size,
        dry_run=args.dry_run
    )

if __name__ == "__main__":
    asyncio.run(main())

