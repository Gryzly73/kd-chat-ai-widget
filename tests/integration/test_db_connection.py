#!/usr/bin/env python3
"""
Диагностический скрипт для проверки подключения к MySQL
"""

import pymysql
from pymysql.cursors import DictCursor
import sys

def test_connection(host, port, user, password, database):
    """Тестировать подключение к базе данных"""
    print(f"🔍 Тестирование подключения:")
    print(f"   Host: {host}")
    print(f"   Port: {port}")
    print(f"   User: {user}")
    print(f"   Database: {database}")
    print(f"   Password: {'*' * len(password)}")
    print("-" * 50)
    
    try:
        connection = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
            charset='utf8mb4',
            cursorclass=DictCursor
        )
        
        print("✅ Подключение успешно!")
        
        # Проверяем таблицу catalog
        with connection.cursor() as cursor:
            cursor.execute("SHOW TABLES LIKE 'catalog'")
            tables = cursor.fetchall()
            
            if tables:
                print("✅ Таблица 'catalog' найдена!")
                
                # Проверяем структуру таблицы
                cursor.execute("DESCRIBE catalog")
                columns = cursor.fetchall()
                print("📋 Структура таблицы catalog:")
                for col in columns:
                    print(f"   - {col['Field']}: {col['Type']}")
                
                # Проверяем количество записей
                cursor.execute("SELECT COUNT(*) as count FROM catalog")
                count = cursor.fetchone()
                print(f"📊 Количество записей в catalog: {count['count']}")
                
                # Показываем первые 3 записи
                cursor.execute("SELECT id, name, short, text FROM catalog LIMIT 3")
                products = cursor.fetchall()
                print("📦 Первые 3 товара:")
                for product in products:
                    print(f"   ID: {product['id']}, Name: {product['name'][:50]}...")
                
            else:
                print("❌ Таблица 'catalog' не найдена!")
                print("📋 Доступные таблицы:")
                cursor.execute("SHOW TABLES")
                tables = cursor.fetchall()
                for table in tables:
                    print(f"   - {list(table.values())[0]}")
        
        connection.close()
        print("🔌 Соединение закрыто")
        return True
        
    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        return False

def main():
    """Главная функция"""
    print("🔧 ДИАГНОСТИКА ПОДКЛЮЧЕНИЯ К MYSQL")
    print("=" * 60)
    
    # Тестируем разные варианты подключения
    test_configs = [
        {
            'name': 'Локальный MySQL (localhost)',
            'host': 'localhost',
            'port': 3306,
            'user': 'root',
            'password': 'kultura_password',
            'database': 'kultura'
        },
        {
            'name': 'Локальный MySQL (127.0.0.1)',
            'host': '127.0.0.1',
            'port': 3306,
            'user': 'root',
            'password': 'kultura_password',
            'database': 'kultura'
        },
        {
            'name': 'Docker MySQL (mysql)',
            'host': 'mysql',
            'port': 3306,
            'user': 'root',
            'password': 'kultura_password',
            'database': 'kultura'
        },
        {
            'name': 'Docker MySQL с пользователем kultura_user',
            'host': 'mysql',
            'port': 3306,
            'user': 'kultura_user',
            'password': 'kultura_password',
            'database': 'kultura'
        }
    ]
    
    for config in test_configs:
        print(f"\n🧪 {config['name']}")
        print("=" * 40)
        success = test_connection(
            config['host'],
            config['port'],
            config['user'],
            config['password'],
            config['database']
        )
        
        if success:
            print(f"\n🎉 РАБОЧАЯ КОНФИГУРАЦИЯ НАЙДЕНА!")
            print(f"Используйте эти параметры в generate_embeddings.py:")
            print(f"   'host': '{config['host']}',")
            print(f"   'port': {config['port']},")
            print(f"   'user': '{config['user']}',")
            print(f"   'password': '{config['password']}',")
            print(f"   'database': '{config['database']}',")
            break
        else:
            print("❌ Не удалось подключиться")
    
    print("\n" + "=" * 60)
    print("🏁 Диагностика завершена")

if __name__ == "__main__":
    main()

