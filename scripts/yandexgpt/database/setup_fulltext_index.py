#!/usr/bin/env python3
"""
Создание FULLTEXT индексов в MySQL для BM25 поиска
Выполняет: ALTER TABLE catalog ADD FULLTEXT INDEX idx_fulltext (name, short, text)
"""

import os
import sys
import logging
import pymysql
from dotenv import load_dotenv
from pymysql.cursors import DictCursor

# Загружаем переменные из .env файла
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class FulltextIndexSetup:
    """Настройка FULLTEXT индексов для гибридного поиска"""
    
    def __init__(self):
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', 3306)),
            'user': os.getenv('DB_USER', 'root'),
            'password': os.getenv('DB_PASSWORD', 'kultura_password'),
            'database': os.getenv('DB_NAME', 'kultura'),
            'charset': 'utf8mb4',
            'cursorclass': DictCursor
        }
        self.connection = None
    
    def connect(self) -> bool:
        """Подключиться к MySQL"""
        try:
            self.connection = pymysql.connect(**self.db_config)
            logger.info(f"[SUCCESS] Подключение к MySQL установлено")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Ошибка подключения к MySQL: {e}")
            return False
    
    def close(self):
        """Закрыть подключение"""
        if self.connection:
            self.connection.close()
            logger.info("[INFO] Подключение закрыто")
    
    def check_existing_index(self) -> bool:
        """Проверить существование FULLTEXT индекса"""
        try:
            cursor = self.connection.cursor()
            sql = "SHOW INDEX FROM catalog WHERE Key_name = 'idx_fulltext'"
            cursor.execute(sql)
            result = cursor.fetchone()
            
            if result:
                logger.info("[INFO] FULLTEXT индекс уже существует")
                return True
            else:
                logger.info("[INFO] FULLTEXT индекс не найден")
                return False
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка проверки индекса: {e}")
            return False
    
    def check_table_columns(self) -> bool:
        """Проверить существование колонок name, short, text"""
        try:
            cursor = self.connection.cursor()
            sql = "SHOW COLUMNS FROM catalog WHERE Field IN ('name', 'short', 'text')"
            cursor.execute(sql)
            results = cursor.fetchall()
            
            if len(results) == 3:
                logger.info("[SUCCESS] Все необходимые колонки найдены")
                for row in results:
                    logger.info(f"   - {row['Field']} ({row['Type']})")
                return True
            else:
                found = [row['Field'] for row in results]
                missing = set(['name', 'short', 'text']) - set(found)
                logger.error(f"[ERROR] Отсутствующие колонки: {missing}")
                return False
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка проверки колонок: {e}")
            return False
    
    def create_fulltext_index(self, force: bool = False) -> bool:
        """Создать FULLTEXT индекс"""
        try:
            cursor = self.connection.cursor()
            
            # Проверяем существование индекса
            if not force and self.check_existing_index():
                logger.info("[INFO] Индекс уже существует, используйте --force для пересоздания")
                return True
            
            # Если индекс существует и force=True, удаляем его
            if force and self.check_existing_index():
                logger.info("[INFO] Удаление существующего индекса...")
                sql_drop = "ALTER TABLE catalog DROP INDEX idx_fulltext"
                cursor.execute(sql_drop)
                logger.info("[SUCCESS] Старый индекс удален")
            
            # Создаем новый индекс
            logger.info("[INFO] Создание FULLTEXT индекса...")
            sql_create = """
            ALTER TABLE catalog 
            ADD FULLTEXT INDEX idx_fulltext (name, short, text)
            """
            
            cursor.execute(sql_create)
            self.connection.commit()
            
            logger.info("[SUCCESS] FULLTEXT индекс успешно создан")
            
            # Показываем информацию об индексе
            cursor.execute("SHOW INDEX FROM catalog WHERE Key_name = 'idx_fulltext'")
            indexes = cursor.fetchall()
            
            logger.info(f"\n[INFO] Детали индекса:")
            for idx in indexes:
                logger.info(f"   Колонка: {idx['Column_name']}, Тип: {idx['Index_type']}")
            
            return True
            
        except Exception as e:
            logger.error(f"[ERROR] Ошибка создания индекса: {e}")
            
            # Полезная информация для отладки
            if "Duplicate" in str(e):
                logger.info("[INFO] Индекс уже существует")
            elif "syntax" in str(e).lower():
                logger.info("[INFO] Возможно, используется старый MySQL (< 5.6)")
                logger.info("[INFO] FULLTEXT индексы доступны только для InnoDB в MySQL 5.6+")
            
            return False
    
    def test_fulltext_search(self) -> bool:
        """Протестировать FULLTEXT поиск"""
        try:
            logger.info("[TEST] Тестирование FULLTEXT поиска...")
            
            cursor = self.connection.cursor()
            
            # Проверяем поиск по тестовому запросу
            test_query = "салатник"
            
            sql = """
            SELECT 
                id, 
                name, 
                MATCH(name, short, text) AGAINST(%s IN NATURAL LANGUAGE MODE) AS score
            FROM catalog
            WHERE MATCH(name, short, text) AGAINST(%s IN NATURAL LANGUAGE MODE)
            LIMIT 5
            """
            
            cursor.execute(sql, (test_query, test_query))
            results = cursor.fetchall()
            
            if results:
                logger.info(f"[SUCCESS] FULLTEXT поиск работает! Найдено {len(results)} результатов")
                
                for i, row in enumerate(results, 1):
                    logger.info(f"   {i}. ID: {row['id']}, Название: {row['name']}, Score: {row['score']:.4f}")
                
                return True
            else:
                logger.warning(f"[WARNING] Поиск по '{test_query}' не дал результатов")
                return True  # Сам поиск работает, просто нет результатов
                
        except Exception as e:
            logger.error(f"[ERROR] Ошибка тестирования: {e}")
            return False
    
    def run(self, force: bool = False, test: bool = False):
        """Запустить настройку"""
        logger.info("="*60)
        logger.info("НАСТРОЙКА FULLTEXT ИНДЕКСОВ ДЛЯ ГИБРИДНОГО ПОИСКА")
        logger.info("="*60)
        
        # Подключаемся
        if not self.connect():
            return
        
        # Проверяем колонки
        logger.info("\n[Шаг 1] Проверка колонок...")
        if not self.check_table_columns():
            logger.error("[ERROR] Таблица catalog не имеет необходимых колонок")
            self.close()
            return
        
        # Создаем индекс
        logger.info("\n[Шаг 2] Создание FULLTEXT индекса...")
        if not self.create_fulltext_index(force):
            logger.error("[ERROR] Не удалось создать индекс")
            self.close()
            return
        
        # Тестируем поиск
        if test:
            logger.info("\n[Шаг 3] Тестирование...")
            self.test_fulltext_search()
        
        logger.info("\n" + "="*60)
        logger.info("✅ НАСТРОЙКА ЗАВЕРШЕНА")
        logger.info("="*60)
        logger.info("\nТеперь можно использовать гибридный поиск:")
        logger.info("  python -m scripts.yandexgpt.search_products_hybrid \"салатник\"")
        
        self.close()

def main():
    """Главная функция"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Создание FULLTEXT индексов для гибридного поиска')
    parser.add_argument('--force', action='store_true', help='Пересоздать индекс если существует')
    parser.add_argument('--test', action='store_true', help='Протестировать поиск после создания')
    
    args = parser.parse_args()
    
    setup = FulltextIndexSetup()
    setup.run(force=args.force, test=args.test)

if __name__ == "__main__":
    main()

