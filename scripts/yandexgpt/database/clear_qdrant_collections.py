#!/usr/bin/env python3
"""
Скрипт для очистки коллекций в Qdrant

Использование:
  # Показать все коллекции
  python -m scripts.yandexgpt.clear_qdrant_collections --list

  # Удалить конкретную коллекцию
  python -m scripts.yandexgpt.clear_qdrant_collections --collection product_embeddings_name_category

  # Удалить все наши 3 коллекции
  python -m scripts.yandexgpt.clear_qdrant_collections --all-product-collections

  # Удалить все коллекции (ОПАСНО!)
  python -m scripts.yandexgpt.clear_qdrant_collections --all --confirm
"""

import os
import sys
import argparse
import requests
from typing import List, Dict, Optional

# Настройки Qdrant
QDRANT_URL = os.getenv('QDRANT_URL', 'http://localhost:6333')
QDRANT_URL = QDRANT_URL.rstrip('/')

# Наши коллекции
PRODUCT_COLLECTIONS = [
    'product_embeddings_name_category',
    'product_embeddings_extended',
    'product_embeddings_comprehensive'
]


class QdrantCollectionManager:
    """Менеджер для работы с коллекциями Qdrant"""
    
    def __init__(self, qdrant_url: str = QDRANT_URL):
        self.url = qdrant_url
    
    def list_collections(self) -> List[Dict]:
        """Получить список всех коллекций"""
        try:
            response = requests.get(f"{self.url}/collections", timeout=10)
            if response.status_code == 200:
                data = response.json()
                return data.get('result', {}).get('collections', [])
            else:
                print(f"❌ Ошибка получения списка коллекций: {response.status_code}")
                return []
        except Exception as e:
            print(f"❌ Ошибка подключения к Qdrant: {e}")
            return []
    
    def get_collection_info(self, collection_name: str) -> Optional[Dict]:
        """Получить информацию о коллекции"""
        try:
            response = requests.get(f"{self.url}/collections/{collection_name}", timeout=10)
            if response.status_code == 200:
                return response.json().get('result', {})
            elif response.status_code == 404:
                return None
            else:
                print(f"⚠️ Ошибка получения информации о коллекции: {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ Ошибка: {e}")
            return None
    
    def delete_collection(self, collection_name: str) -> bool:
        """Удалить коллекцию"""
        try:
            # Проверяем, существует ли коллекция
            info = self.get_collection_info(collection_name)
            if info is None:
                print(f"ℹ️ Коллекция '{collection_name}' не существует")
                return False
            
            # Показываем информацию о коллекции
            points_count = info.get('points_count', 0)
            print(f"📊 Коллекция '{collection_name}': {points_count} точек")
            
            # Удаляем
            response = requests.delete(f"{self.url}/collections/{collection_name}", timeout=30)
            if response.status_code == 200:
                print(f"✅ Коллекция '{collection_name}' успешно удалена")
                return True
            else:
                print(f"❌ Ошибка удаления коллекции '{collection_name}': {response.status_code} - {response.text}")
                return False
        except Exception as e:
            print(f"❌ Ошибка удаления коллекции '{collection_name}': {e}")
            return False
    
    def print_collections_list(self):
        """Вывести список всех коллекций"""
        collections = self.list_collections()
        
        if not collections:
            print("ℹ️ Коллекции не найдены")
            return
        
        print(f"\n📋 Найдено коллекций: {len(collections)}\n")
        print(f"{'Коллекция':<50} {'Точек':<10} {'Размер вектора':<15}")
        print("-" * 75)
        
        for col in collections:
            name = col.get('name', 'unknown')
            info = self.get_collection_info(name)
            if info:
                points = info.get('points_count', 0)
                vector_size = info.get('config', {}).get('params', {}).get('vectors', {}).get('size', 'N/A')
                is_ours = "⭐" if name in PRODUCT_COLLECTIONS else "  "
                print(f"{is_ours} {name:<48} {points:<10} {vector_size}")
            else:
                print(f"    {name:<48} {'N/A':<10} {'N/A'}")
        
        print("\n⭐ - наши коллекции (product_embeddings_*)")
    
    def delete_all_product_collections(self):
        """Удалить все наши коллекции"""
        print("\n🗑️ Удаление всех коллекций товаров...\n")
        
        deleted = 0
        for collection_name in PRODUCT_COLLECTIONS:
            if self.delete_collection(collection_name):
                deleted += 1
            print()
        
        print(f"✅ Удалено коллекций: {deleted}/{len(PRODUCT_COLLECTIONS)}")
    
    def delete_all_collections(self, confirm: bool = False):
        """Удалить все коллекции"""
        if not confirm:
            print("⚠️ ВНИМАНИЕ: Это удалит ВСЕ коллекции в Qdrant!")
            print("   Используйте --confirm для подтверждения")
            return
        
        collections = self.list_collections()
        
        if not collections:
            print("ℹ️ Коллекции не найдены")
            return
        
        print(f"\n🗑️ Удаление всех коллекций ({len(collections)})...\n")
        
        deleted = 0
        for col in collections:
            name = col.get('name', '')
            if name and self.delete_collection(name):
                deleted += 1
            print()
        
        print(f"✅ Удалено коллекций: {deleted}/{len(collections)}")


def main():
    parser = argparse.ArgumentParser(
        description='Управление коллекциями Qdrant',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  # Показать все коллекции
  python -m scripts.yandexgpt.clear_qdrant_collections --list

  # Удалить конкретную коллекцию
  python -m scripts.yandexgpt.clear_qdrant_collections --collection product_embeddings_name_category

  # Удалить все наши 3 коллекции
  python -m scripts.yandexgpt.clear_qdrant_collections --all-product-collections

  # Удалить все коллекции (ОПАСНО!)
  python -m scripts.yandexgpt.clear_qdrant_collections --all --confirm
        """
    )
    
    parser.add_argument('--list', action='store_true', help='Показать список всех коллекций')
    parser.add_argument('--collection', type=str, help='Удалить конкретную коллекцию')
    parser.add_argument('--all-product-collections', action='store_true', 
                       help='Удалить все наши коллекции товаров')
    parser.add_argument('--all', action='store_true', 
                       help='Удалить все коллекции')
    parser.add_argument('--confirm', action='store_true',
                       help='Подтвердить удаление всех коллекций')
    parser.add_argument('--qdrant-url', type=str, default=QDRANT_URL,
                       help=f'URL Qdrant (по умолчанию: {QDRANT_URL})')
    
    args = parser.parse_args()
    
    manager = QdrantCollectionManager(qdrant_url=args.qdrant_url)
    
    # Проверяем подключение
    collections = manager.list_collections()
    if collections is None:
        print(f"❌ Не удалось подключиться к Qdrant по адресу: {args.qdrant_url}")
        print("   Проверьте, что Qdrant запущен и доступен")
        return
    
    # Выполняем действия
    if args.list:
        manager.print_collections_list()
    elif args.collection:
        manager.delete_collection(args.collection)
    elif args.all_product_collections:
        manager.delete_all_product_collections()
    elif args.all:
        manager.delete_all_collections(confirm=args.confirm)
    else:
        # По умолчанию показываем список
        manager.print_collections_list()
        print("\n💡 Используйте --help для просмотра всех опций")


if __name__ == "__main__":
    main()

