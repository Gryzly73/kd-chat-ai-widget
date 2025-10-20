#!/usr/bin/env python3
"""
Скрипт проверки зависимостей для работы с Orbant
"""

import sys
import os

def check_python_version():
    """Проверить версию Python"""
    print("🐍 Проверка версии Python...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"✅ Python {version.major}.{version.minor}.{version.micro} - OK")
        return True
    else:
        print(f"❌ Python {version.major}.{version.minor}.{version.micro} - требуется Python 3.8+")
        return False

def check_required_modules():
    """Проверить необходимые модули"""
    print("\n📦 Проверка модулей...")
    
    required_modules = [
        ('requests', 'HTTP клиент для Orbant'),
        ('pymysql', 'MySQL клиент'),
        ('asyncio', 'Асинхронное программирование'),
        ('json', 'JSON обработка'),
        ('logging', 'Логирование'),
        ('datetime', 'Работа с датами'),
        ('typing', 'Типизация'),
        ('re', 'Регулярные выражения'),
        ('hashlib', 'Хеширование'),
        ('struct', 'Бинарные данные')
    ]
    
    all_ok = True
    for module_name, description in required_modules:
        try:
            __import__(module_name)
            print(f"✅ {module_name} - {description}")
        except ImportError:
            print(f"❌ {module_name} - {description} - НЕ УСТАНОВЛЕН")
            all_ok = False
    
    return all_ok

def check_backend_structure():
    """Проверить структуру backend"""
    print("\n🏗️ Проверка структуры backend...")
    
    backend_path = os.path.join(os.path.dirname(__file__), 'backend')
    if not os.path.exists(backend_path):
        print(f"❌ Каталог backend не найден: {backend_path}")
        return False
    
    required_files = [
        'app/services/ai_service.py',
        'app/schemas/prompt.py'
    ]
    
    all_ok = True
    for file_path in required_files:
        full_path = os.path.join(backend_path, file_path)
        if os.path.exists(full_path):
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path} - НЕ НАЙДЕН")
            all_ok = False
    
    return all_ok

def check_database_connection():
    """Проверить подключение к базе данных"""
    print("\n🗄️ Проверка подключения к MySQL...")
    
    try:
        import pymysql
        from pymysql.cursors import DictCursor
        
        db_config = {
            'host': 'localhost',
            'port': 3306,
            'user': 'root',
            'password': 'kultura_password',
            'database': 'kultura',
            'charset': 'utf8mb4',
            'cursorclass': DictCursor
        }
        
        connection = pymysql.connect(**db_config)
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as count FROM catalog")
            result = cursor.fetchone()
            count = result['count']
        
        connection.close()
        print(f"✅ MySQL подключение - OK (найдено {count} товаров)")
        return True
        
    except Exception as e:
        print(f"❌ MySQL подключение - ОШИБКА: {e}")
        return False

def check_orbant_connection():
    """Проверить подключение к Orbant"""
    print("\n🔍 Проверка подключения к Orbant...")
    
    try:
        import requests
        
        # Проверяем разные возможные URL
        orbant_urls = [
            'http://localhost:8000',
            'http://127.0.0.1:8000',
            'http://localhost:6333',  # Qdrant по умолчанию
            'http://127.0.0.1:6333'
        ]
        
        for url in orbant_urls:
            try:
                response = requests.get(f"{url}/health", timeout=2)
                if response.status_code == 200:
                    print(f"✅ Orbant доступен: {url}")
                    return True
            except:
                continue
        
        print("❌ Orbant недоступен (можно использовать режим --no-orbant)")
        return False
        
    except ImportError:
        print("❌ Модуль requests не установлен")
        return False

def check_env_file():
    """Проверить файл .env"""
    print("\n⚙️ Проверка файла .env...")
    
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    if os.path.exists(env_path):
        print("✅ Файл .env найден")
        
        # Проверяем ключевые переменные
        with open(env_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        required_vars = ['YANDEX_API_KEY', 'YANDEX_FOLDER_ID']
        for var in required_vars:
            if var in content:
                print(f"✅ {var} - настроен")
            else:
                print(f"⚠️ {var} - не найден")
        
        return True
    else:
        print("❌ Файл .env не найден")
        return False

def main():
    """Главная функция проверки"""
    print("🔧 ПРОВЕРКА ЗАВИСИМОСТЕЙ ДЛЯ ORBANT")
    print("=" * 50)
    
    checks = [
        check_python_version(),
        check_required_modules(),
        check_backend_structure(),
        check_database_connection(),
        check_env_file(),
        check_orbant_connection()
    ]
    
    print("\n" + "=" * 50)
    print("📊 ИТОГОВЫЙ РЕЗУЛЬТАТ")
    print("=" * 50)
    
    passed = sum(checks)
    total = len(checks)
    
    if passed == total:
        print("🎉 ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ! Скрипт готов к запуску.")
        print("\n🚀 Команды для запуска:")
        print("   python generate_embeddings_orbant.py --limit 10")
        print("   python search_products_orbant.py \"красивая посуда\" --limit 5")
    elif passed >= total - 1:  # Все кроме Orbant
        print("✅ ОСНОВНЫЕ ПРОВЕРКИ ПРОЙДЕНЫ! Можно запускать без Orbant.")
        print("\n🚀 Команды для запуска:")
        print("   python generate_embeddings_orbant.py --no-orbant --limit 10")
        print("   python search_products_orbant.py \"красивая посуда\" --limit 5")
    else:
        print("❌ ЕСТЬ ПРОБЛЕМЫ! Исправьте ошибки перед запуском.")
        print("\n🛠️ Рекомендации:")
        print("   1. Установите зависимости: pip install -r requirements_orbant.txt")
        print("   2. Проверьте подключение к MySQL")
        print("   3. Создайте файл .env с API ключами")
        print("   4. Запустите Orbant сервер (опционально)")

if __name__ == "__main__":
    main()
