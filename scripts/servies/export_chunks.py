#!/usr/bin/env python3
"""
Скрипт для экспорта чанков из Qdrant векторной базы данных
Использование: python export_chunks.py [--limit N] [--output-file FILE] [--format json|csv|txt]
"""

import os
import sys
import argparse
import json
import csv
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
import requests

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ChunkExporter:
    """Экспортер чанков из Qdrant"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333"):
        self.qdrant_url = qdrant_url.rstrip('/')
        self.collection_name = "product_embeddings"
    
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
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Получить информацию о коллекции"""
        try:
            response = requests.get(f"{self.qdrant_url}/collections/{self.collection_name}", timeout=5)
            if response.status_code == 200:
                return response.json().get('result', {})
            else:
                logger.error(f"[ERROR] Ошибка получения информации о коллекции: {response.status_code}")
                return {}
        except Exception as e:
            logger.error(f"[ERROR] Ошибка получения информации о коллекции: {e}")
            return {}
    
    def get_chunks(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """Получить чанки из коллекции"""
        try:
            # Используем scroll для получения точек
            scroll_data = {
                "limit": limit,
                "offset": offset,
                "with_payload": True,
                "with_vector": False  # Не включаем векторы для экономии места
            }
            
            response = requests.post(
                f"{self.qdrant_url}/collections/{self.collection_name}/points/scroll",
                json=scroll_data,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                points = data.get('result', {}).get('points', [])
                logger.info(f"[SUCCESS] Получено {len(points)} чанков")
                return points
            else:
                logger.error(f"[ERROR] Ошибка получения чанков: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка получения чанков: {e}")
            return []
    
    def format_chunk_for_export(self, point: Dict[str, Any]) -> Dict[str, Any]:
        """Форматировать чанк для экспорта"""
        payload = point.get('payload', {})
        
        return {
            'id': point.get('id'),
            'product_id': payload.get('product_id'),
            'product_name': payload.get('product_name', ''),
            'category': payload.get('category', ''),
            'field_name': payload.get('field_name', ''),
            'chunk_index': payload.get('chunk_index'),
            'total_chunks': payload.get('total_chunks'),
            'chunk_text': payload.get('chunk_text', ''),
            'original_text_length': payload.get('original_text_length'),
            'embedding_type': payload.get('embedding_type', ''),
            'generated_at': payload.get('generated_at', ''),
            'similarity_score': point.get('score', 0) if 'score' in point else None
        }
    
    def export_to_json(self, chunks: List[Dict[str, Any]], output_file: str) -> bool:
        """Экспорт в JSON формат"""
        try:
            formatted_chunks = [self.format_chunk_for_export(chunk) for chunk in chunks]
            
            export_data = {
                'metadata': {
                    'exported_at': datetime.now().isoformat(),
                    'total_chunks': len(formatted_chunks),
                    'collection_name': self.collection_name,
                    'qdrant_url': self.qdrant_url
                },
                'chunks': formatted_chunks
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"[SUCCESS] Экспорт в JSON завершен: {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка экспорта в JSON: {e}")
            return False
    
    def export_to_csv(self, chunks: List[Dict[str, Any]], output_file: str) -> bool:
        """Экспорт в CSV формат"""
        try:
            formatted_chunks = [self.format_chunk_for_export(chunk) for chunk in chunks]
            
            if not formatted_chunks:
                logger.warning("[WARN] Нет данных для экспорта")
                return False
            
            # Получаем все возможные ключи
            all_keys = set()
            for chunk in formatted_chunks:
                all_keys.update(chunk.keys())
            
            fieldnames = sorted(list(all_keys))
            
            with open(output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(formatted_chunks)
            
            logger.info(f"[SUCCESS] Экспорт в CSV завершен: {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка экспорта в CSV: {e}")
            return False
    
    def export_to_txt(self, chunks: List[Dict[str, Any]], output_file: str) -> bool:
        """Экспорт в текстовый формат"""
        try:
            formatted_chunks = [self.format_chunk_for_export(chunk) for chunk in chunks]
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write("ЭКСПОРТ ЧАНКОВ ИЗ ВЕКТОРНОЙ БАЗЫ ДАННЫХ\n")
                f.write("=" * 80 + "\n")
                f.write(f"Дата экспорта: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Коллекция: {self.collection_name}\n")
                f.write(f"Qdrant URL: {self.qdrant_url}\n")
                f.write(f"Всего чанков: {len(formatted_chunks)}\n")
                f.write("=" * 80 + "\n\n")
                
                for i, chunk in enumerate(formatted_chunks, 1):
                    f.write(f"ЧАНК #{i}\n")
                    f.write("-" * 40 + "\n")
                    f.write(f"ID: {chunk['id']}\n")
                    f.write(f"ID товара: {chunk['product_id']}\n")
                    f.write(f"Название товара: {chunk['product_name']}\n")
                    f.write(f"Категория: {chunk['category']}\n")
                    f.write(f"Поле: {chunk['field_name']}\n")
                    f.write(f"Индекс чанка: {chunk['chunk_index']}\n")
                    f.write(f"Всего чанков: {chunk['total_chunks']}\n")
                    f.write(f"Тип эмбеддинга: {chunk['embedding_type']}\n")
                    f.write(f"Создан: {chunk['generated_at']}\n")
                    f.write(f"Длина текста: {chunk['original_text_length']}\n")
                    f.write(f"Текст чанка:\n{chunk['chunk_text']}\n")
                    f.write("\n" + "=" * 80 + "\n\n")
            
            logger.info(f"[SUCCESS] Экспорт в TXT завершен: {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка экспорта в TXT: {e}")
            return False
    
    def print_chunks_preview(self, chunks: List[Dict[str, Any]], limit: int = 5):
        """Показать превью чанков"""
        if not chunks:
            print("[INFO] Нет чанков для отображения")
            return
        
        print(f"\n[PREVIEW] Показываем первые {min(limit, len(chunks))} чанков:")
        print("=" * 80)
        
        for i, chunk in enumerate(chunks[:limit], 1):
            payload = chunk.get('payload', {})
            print(f"\nЧАНК #{i}")
            print(f"ID: {chunk.get('id')}")
            print(f"Товар: {payload.get('product_name', 'N/A')} (ID: {payload.get('product_id', 'N/A')})")
            print(f"Категория: {payload.get('category', 'N/A')}")
            print(f"Чанк: {payload.get('chunk_index', 'N/A')}/{payload.get('total_chunks', 'N/A')}")
            print(f"Текст: {payload.get('chunk_text', 'N/A')[:100]}...")
            print("-" * 40)

def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Экспорт чанков из Qdrant векторной базы данных')
    parser.add_argument('--limit', type=int, default=50, help='Количество чанков для экспорта')
    parser.add_argument('--offset', type=int, default=0, help='Смещение для пагинации')
    parser.add_argument('--output-file', default=None, help='Имя выходного файла')
    parser.add_argument('--format', choices=['json', 'csv', 'txt'], default='json', help='Формат экспорта')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--preview', action='store_true', help='Показать только превью без экспорта')
    parser.add_argument('--info', action='store_true', help='Показать информацию о коллекции')
    
    args = parser.parse_args()
    
    exporter = ChunkExporter(qdrant_url=args.qdrant_url)
    
    # Проверяем подключение
    if not exporter.test_connection():
        print("[ERROR] Не удалось подключиться к Qdrant")
        return
    
    # Показываем информацию о коллекции
    if args.info:
        collection_info = exporter.get_collection_info()
        if collection_info:
            print("\n" + "=" * 60)
            print("ИНФОРМАЦИЯ О КОЛЛЕКЦИИ")
            print("=" * 60)
            print(f"Название: {exporter.collection_name}")
            print(f"Количество точек: {collection_info.get('points_count', 'N/A')}")
            print(f"Статус: {collection_info.get('status', 'N/A')}")
            
            config = collection_info.get('config', {})
            vectors_config = config.get('params', {}).get('vectors', {})
            print(f"Размер вектора: {vectors_config.get('size', 'N/A')}")
            print(f"Метрика расстояния: {vectors_config.get('distance', 'N/A')}")
            print("=" * 60)
    
    # Получаем чанки
    chunks = exporter.get_chunks(limit=args.limit, offset=args.offset)
    
    if not chunks:
        print("[ERROR] Не удалось получить чанки")
        return
    
    # Показываем превью
    exporter.print_chunks_preview(chunks)
    
    # Если только превью - выходим
    if args.preview:
        return
    
    # Определяем имя файла
    if not args.output_file:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        args.output_file = f"chunks_export_{timestamp}.{args.format}"
    
    # Экспортируем
    success = False
    if args.format == 'json':
        success = exporter.export_to_json(chunks, args.output_file)
    elif args.format == 'csv':
        success = exporter.export_to_csv(chunks, args.output_file)
    elif args.format == 'txt':
        success = exporter.export_to_txt(chunks, args.output_file)
    
    if success:
        print(f"\n[SUCCESS] Экспорт завершен успешно!")
        print(f"Файл: {args.output_file}")
        print(f"Формат: {args.format}")
        print(f"Количество чанков: {len(chunks)}")
    else:
        print(f"\n[ERROR] Ошибка экспорта")

if __name__ == "__main__":
    main()
