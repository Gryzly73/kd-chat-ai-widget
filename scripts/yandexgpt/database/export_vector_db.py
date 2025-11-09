#!/usr/bin/env python3
"""
Скрипт для выгрузки содержимого векторной базы Qdrant
Выгружает все поля из payload (кроме эмбеддингов) в текстовый или CSV файл

Использование:
  python -m scripts.yandexgpt.export_vector_db
  python -m scripts.yandexgpt.export_vector_db --collection yandex
  python -m scripts.yandexgpt.export_vector_db --collection name_short
  python -m scripts.yandexgpt.export_vector_db --collection name_only
  python -m scripts.yandexgpt.export_vector_db --collection name_category
  python -m scripts.yandexgpt.export_vector_db --output-file products.txt
  python -m scripts.yandexgpt.export_vector_db --limit 100
  python -m scripts.yandexgpt.export_vector_db --csv
  python -m scripts.yandexgpt.export_vector_db --no-deduplicate  # Выгрузить все точки, включая дубликаты
"""

import os
import sys
import argparse
import logging
import json
import requests
from typing import List, Dict, Any
from datetime import datetime

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class VectorDBExporter:
    """Экспортер содержимого векторной базы Qdrant"""
    
    def __init__(self, qdrant_url: str = "http://localhost:6333", collection: str = "yandex"):
        self.qdrant_url = qdrant_url.rstrip('/')
        
        # Поддержка разных коллекций
        collection_map = {
            'yandex': 'product_embeddings_yandex',
            'name_short': 'product_embeddings_name_short',
            'name_only': 'product_embeddings_name_only',
            'name_category': 'product_embeddings_name_category'
        }
        self.collection_name = collection_map.get(collection, f"product_embeddings_{collection}")
    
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
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Получить статистику коллекции"""
        try:
            response = requests.get(
                f"{self.qdrant_url}/collections/{self.collection_name}",
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                return data.get('result', {})
            else:
                logger.error(f"[ERROR] Ошибка получения статистики: {response.status_code}")
                return {}
        except Exception as e:
            logger.error(f"[ERROR] Ошибка получения статистики: {e}")
            return {}
    
    def export_points(self, limit: int = None, deduplicate: bool = True) -> List[Dict[str, Any]]:
        """
        Экспортировать точки из Qdrant
        Возвращает все поля payload, исключая векторы
        """
        try:
            logger.info(f"[EXPORT] Экспортируем точки из коллекции '{self.collection_name}'...")
            
            # Получаем статистику для определения total
            stats = self.get_collection_stats()
            total_points = stats.get('points_count', 0)
            logger.info(f"[INFO] Всего точек в коллекции: {total_points}")
            
            if limit and limit > 0:
                logger.info(f"[INFO] Ограничение экспорта до {limit} точек")
            
            # Получаем точки из коллекции
            payload = {
                "limit": limit if limit else total_points,
                "with_payload": True,
                "with_vectors": False  # НЕ выгружаем векторы (эмбеддинги)
            }
            
            response = requests.post(
                f"{self.qdrant_url}/collections/{self.collection_name}/points/scroll",
                json=payload,
                timeout=60
            )
            
            if response.status_code == 200:
                data = response.json()
                points = data.get('result', {}).get('points', [])
                logger.info(f"[SUCCESS] Получено {len(points)} точек")
                
                # Извлекаем все поля из payload, исключая векторы
                seen_ids = set()
                exported_data = []
                all_fields = set()  # Для сбора информации о всех полях
                
                for point in points:
                    point_id = point.get('id')
                    payload_data = point.get('payload', {})
                    
                    # Исключаем векторы из payload если они там есть
                    payload_clean = {k: v for k, v in payload_data.items() if k != 'vector' and not k.endswith('_vector')}
                    
                    # Добавляем point ID в payload для полноты
                    payload_clean['qdrant_point_id'] = point_id
                    
                    # Собираем информацию о всех полях
                    all_fields.update(payload_clean.keys())
                    
                    # Дедупликация по product_id (если есть)
                    if deduplicate and 'product_id' in payload_clean:
                        product_id = payload_clean['product_id']
                        if product_id not in seen_ids:
                            seen_ids.add(product_id)
                            exported_data.append(payload_clean)
                    else:
                        # Если нет product_id или дедупликация отключена - добавляем все точки
                        exported_data.append(payload_clean)
                
                logger.info(f"[INFO] Извлечено {len(exported_data)} записей")
                logger.info(f"[INFO] Найдено полей в payload: {sorted(all_fields)}")
                
                # Сортируем по названию (если есть) или по ID
                if exported_data:
                    sort_key = 'product_name' if 'product_name' in exported_data[0] else ('name' if 'name' in exported_data[0] else 'qdrant_point_id')
                    exported_data.sort(key=lambda x: str(x.get(sort_key, '')).lower())
                
                return exported_data
            else:
                logger.error(f"[ERROR] Ошибка получения точек: {response.status_code} - {response.text}")
                return []
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка экспорта точек: {e}")
            return []
    
    def save_to_file(self, data: List[Dict[str, Any]], output_file: str):
        """Сохранить данные в файл - простой текстовый формат (все поля)"""
        try:
            if not data:
                logger.warning("[WARNING] Нет данных для сохранения")
                return
            
            # Создаем папку results если её нет
            results_dir = str(RESULTS_DIR)
            if not os.path.exists(results_dir):
                os.makedirs(results_dir)
            
            output_path = os.path.join(results_dir, output_file)
            
            # Определяем все уникальные поля из всех записей
            all_fields = set()
            for item in data:
                all_fields.update(item.keys())
            all_fields = sorted(all_fields)
            
            # Сохраняем в формат: все поля через запятую
            with open(output_path, 'w', encoding='utf-8') as f:
                # Заголовок (опционально)
                header = " | ".join(all_fields)
                f.write(f"# {header}\n")
                f.write(f"# Total records: {len(data)}\n\n")
                
                # Данные
                for item in data:
                    values = []
                    for field in all_fields:
                        value = item.get(field, '')
                        # Экранируем значения с запятыми и переносами
                        if isinstance(value, (list, dict)):
                            value = str(value)
                        value = str(value).replace('\n', ' ').replace('\r', ' ')
                        values.append(value)
                    f.write(" | ".join(values) + "\n")
            
            logger.info(f"[SUCCESS] Данные сохранены в файл: {output_path}")
            print(f"\n✅ Экспорт завершен!")
            print(f"📁 Файл: {output_path}")
            print(f"📊 Записей: {len(data)}")
            print(f"📋 Поля: {len(all_fields)} ({', '.join(all_fields[:5])}{'...' if len(all_fields) > 5 else ''})")
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка сохранения файла: {e}")
            print(f"❌ Ошибка сохранения: {e}")
    
    def save_to_csv(self, data: List[Dict[str, Any]], output_file: str):
        """Сохранить данные в CSV формат (все поля)"""
        try:
            import csv
            
            if not data:
                logger.warning("[WARNING] Нет данных для сохранения")
                return
            
            results_dir = str(RESULTS_DIR)
            if not os.path.exists(results_dir):
                os.makedirs(results_dir)
            
            output_path = os.path.join(results_dir, output_file)
            
            # Определяем все уникальные поля из всех записей
            all_fields = set()
            for item in data:
                all_fields.update(item.keys())
            all_fields = sorted(all_fields)
            
            with open(output_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                
                # Заголовки
                writer.writerow(all_fields)
                
                # Данные
                for item in data:
                    row = []
                    for field in all_fields:
                        value = item.get(field, '')
                        # Конвертируем сложные типы в строку
                        if isinstance(value, (list, dict)):
                            value = json.dumps(value, ensure_ascii=False)
                        elif value is None:
                            value = ''
                        row.append(value)
                    writer.writerow(row)
            
            logger.info(f"[SUCCESS] CSV данные сохранены в файл: {output_path}")
            print(f"\n✅ CSV экспорт завершен!")
            print(f"📁 Файл: {output_path}")
            print(f"📊 Записей: {len(data)}")
            print(f"📋 Поля: {len(all_fields)} ({', '.join(all_fields[:5])}{'...' if len(all_fields) > 5 else ''})")
            
        except ImportError:
            logger.error("[ERROR] CSV модуль не доступен")
        except Exception as e:
            logger.error(f"[ERROR] Ошибка сохранения CSV: {e}")


def main():
    """Главная функция"""
    parser = argparse.ArgumentParser(description='Экспорт векторной базы Qdrant')
    parser.add_argument('--qdrant-url', default='http://localhost:6333', help='URL Qdrant сервера')
    parser.add_argument('--collection', default='yandex', help='Коллекция: yandex, name_short, name_only, name_category')
    parser.add_argument('--output-file', default=None, help='Имя файла для сохранения')
    parser.add_argument('--limit', type=int, help='Ограничить количество записей')
    parser.add_argument('--csv', action='store_true', help='Экспорт в CSV формате')
    parser.add_argument('--stats-only', action='store_true', help='Показать только статистику')
    parser.add_argument('--no-deduplicate', action='store_true', help='Отключить дедупликацию по product_id')
    
    args = parser.parse_args()
    
    exporter = VectorDBExporter(qdrant_url=args.qdrant_url, collection=args.collection)
    
    # Проверяем подключение
    if not exporter.test_connection():
        print("[ERROR] Не удалось подключиться к Qdrant")
        return
    
    # Получаем статистику
    stats = exporter.get_collection_stats()
    if stats:
        config = stats.get('config', {})
        vectors_config = config.get('params', {}).get('vectors', {})
        
        print("\n" + "="*60)
        print("СТАТИСТИКА КОЛЛЕКЦИИ")
        print("="*60)
        print(f"Название: {exporter.collection_name}")
        print(f"Количество точек: {stats.get('points_count', 'N/A')}")
        print(f"Размер вектора: {vectors_config.get('size', 'N/A')}")
        print(f"Метрика расстояния: {vectors_config.get('distance', 'N/A')}")
        print("="*60 + "\n")
    
    # Если только статистика - выходим
    if args.stats_only:
        return
    
    # Экспортируем данные
    data = exporter.export_points(limit=args.limit, deduplicate=not args.no_deduplicate)
    
    if not data:
        print("[ERROR] Не удалось получить данные из коллекции")
        return
    
    # Формируем имя файла
    if not args.output_file:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        file_ext = '.csv' if args.csv else '.txt'
        args.output_file = f"vector_db_export_{timestamp}{file_ext}"
    
    # Сохраняем в файл
    if args.csv:
        exporter.save_to_csv(data, args.output_file)
    else:
        exporter.save_to_file(data, args.output_file)


if __name__ == "__main__":
    main()

