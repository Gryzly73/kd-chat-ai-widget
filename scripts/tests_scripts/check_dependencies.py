#!/usr/bin/env python3
"""
Скрипт проверки зависимостей для работы с YandexGPT и Qdrant

Назначение: Проверка зависимостей и окружения
Ресурсы: Python версия, модули, API ключи, БД соединения
Функции проверяет:
✅ Версию Python (3.8+)
✅ Установленные модули из requirements файлов
✅ API ключи YandexGPT
✅ Подключение к MySQL
✅ Доступность Qdrant сервера
Использование: python -m scripts.tests_scripts.check_dependencies
"""

import sys
import os
import re
from pathlib import Path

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

def parse_requirements_file(file_path: Path) -> list:
    """Парсить requirements файл и вернуть список модулей"""
    modules = []
    if not file_path.exists():
        return modules
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                # Пропускаем комментарии и пустые строки
                if not line or line.startswith('#'):
                    continue
                
                # Убираем версии и опции (>=, ==, [extra])
                # Примеры: "requests>=2.28.0" -> "requests", "python-dotenv==1.1.1" -> "python-dotenv"
                match = re.match(r'^([a-zA-Z0-9_-]+(?:\[[^\]]+\])?)', line)
                if match:
                    module_name = match.group(1)
                    # Убираем [extra] опции
                    module_name = re.sub(r'\[.*?\]', '', module_name)
                    modules.append(module_name.lower())
    except Exception as e:
        print(f"⚠️ Ошибка чтения {file_path}: {e}")
    
    return modules

def check_required_modules():
    """Проверить необходимые модули из requirements файлов"""
    print("\n📦 Проверка модулей...")
    
    # Определяем пути к requirements файлам
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    
    requirements_files = [
        project_root / 'requirements_qdrant.txt',
        project_root / 'requirements_embeddings.txt',
        project_root / 'backend' / 'requirements.txt'
    ]
    
    # Собираем все модули из requirements файлов
    all_required_modules = set()
    for req_file in requirements_files:
        modules = parse_requirements_file(req_file)
        all_required_modules.update(modules)
    
    # Добавляем критически важные модули (если их нет в requirements)
    critical_modules = {
        'requests': 'HTTP клиент для YandexGPT API и Qdrant',
        'pymysql': 'MySQL клиент',
        'python-dotenv': 'Загрузка .env файлов',
        'yandexcloud': 'YandexGPT API клиент'
    }
    
    # Встроенные модули Python (всегда доступны)
    builtin_modules = {
        'asyncio': 'Асинхронное программирование',
        'json': 'JSON обработка',
        'logging': 'Логирование',
        'datetime': 'Работа с датами',
        'typing': 'Типизация',
        're': 'Регулярные выражения',
        'hashlib': 'Хеширование',
        'struct': 'Бинарные данные',
        'pathlib': 'Работа с путями'
    }
    
    all_ok = True
    
    # Проверяем критически важные модули
    print("\n🔑 Критически важные модули:")
    for module_name, description in critical_modules.items():
        # Преобразуем имя модуля для импорта
        # python-dotenv -> dotenv (не python_dotenv!)
        if module_name == 'python-dotenv':
            import_name = 'dotenv'
        else:
            import_name = module_name.replace('-', '_')
        
        try:
            __import__(import_name)
            print(f"✅ {module_name} - {description}")
        except ImportError:
            print(f"❌ {module_name} - {description} - НЕ УСТАНОВЛЕН")
            all_ok = False
    
    # Проверяем модули из requirements (кроме критических и встроенных)
    print("\n📋 Модули из requirements файлов:")
    checked_modules = set()
    for module_name in sorted(all_required_modules):
        # Пропускаем встроенные модули
        if module_name in builtin_modules:
            continue
        
        # Пропускаем уже проверенные критические
        if module_name in critical_modules or module_name.replace('-', '_') in [m.replace('-', '_') for m in critical_modules]:
            continue
        
        if module_name in checked_modules:
            continue
        
        checked_modules.add(module_name)
        # Специальные случаи для модулей с нестандартными именами импорта
        if module_name == 'pytest-xdist':
            import_name = 'xdist'
        elif module_name == 'python-jose':
            import_name = 'jose'
        else:
            import_name = module_name.replace('-', '_')
        
        try:
            __import__(import_name)
            print(f"✅ {module_name}")
        except ImportError:
            print(f"⚠️ {module_name} - не установлен (может быть опциональным)")
    
    return all_ok

def check_backend_structure():
    """Проверить структуру backend"""
    print("\n🏗️ Проверка структуры backend...")
    
    # Определяем путь к backend (на уровень выше scripts/)
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    backend_path = project_root / 'backend'
    
    if not backend_path.exists():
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


def check_qdrant_connection():
    """Проверить подключение к Qdrant"""
    print("\n🔍 Проверка подключения к Qdrant...")
    
    try:
        import requests
        
        # Проверяем Qdrant по умолчанию на порту 6333
        qdrant_urls = [
            'http://localhost:6333',
            'http://127.0.0.1:6333'
        ]
        
        for url in qdrant_urls:
            try:
                # Проверяем доступность коллекций
                response = requests.get(f"{url}/collections", timeout=2)
                if response.status_code == 200:
                    data = response.json()
                    collections = data.get('result', {}).get('collections', [])
                    collections_count = len(collections)
                    print(f"✅ Qdrant доступен: {url}")
                    if collections_count > 0:
                        print(f"   Найдено коллекций: {collections_count}")
                        # Показываем наши коллекции
                        our_collections = [
                            'product_embeddings_name_category',
                            'product_embeddings_extended',
                            'product_embeddings_comprehensive'
                        ]
                        found_our = [c['name'] for c in collections if c.get('name') in our_collections]
                        if found_our:
                            print(f"   Наши коллекции: {', '.join(found_our)}")
                    else:
                        print("   Коллекции не найдены")
                    return True
            except requests.exceptions.RequestException:
                continue
        
        print("❌ Qdrant недоступен на порту 6333")
        print("   Убедитесь, что Qdrant запущен (qdrant/qdrant.exe)")
        return False
        
    except ImportError:
        print("❌ Модуль requests не установлен")
        return False

def check_mysql_connection():
    """Проверить подключение к MySQL"""
    print("\n🗄️ Проверка подключения к MySQL...")
    
    try:
        import pymysql
        from pymysql.cursors import DictCursor
        
        # Пробуем получить настройки из переменных окружения
        db_host = os.getenv('DB_HOST', 'localhost')
        db_port = int(os.getenv('DB_PORT', 3306))
        db_user = os.getenv('DB_USER', 'root')
        db_password = os.getenv('DB_PASSWORD', 'kultura_password')
        db_name = os.getenv('DB_NAME', 'kultura')
        
        db_config = {
            'host': db_host,
            'port': db_port,
            'user': db_user,
            'password': db_password,
            'database': db_name,
            'charset': 'utf8mb4',
            'cursorclass': DictCursor
        }
        
        connection = pymysql.connect(**db_config)
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as count FROM catalog")
            result = cursor.fetchone()
            count = result['count']
        
        connection.close()
        print(f"✅ MySQL подключение - OK")
        print(f"   Хост: {db_host}:{db_port}")
        print(f"   База данных: {db_name}")
        print(f"   Найдено товаров: {count}")
        return True
        
    except Exception as e:
        print(f"❌ MySQL подключение - ОШИБКА: {e}")
        print("   Проверьте:")
        print("   1. MySQL сервер запущен")
        print("   2. Настройки в .env файле (DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME)")
        print("   3. База данных 'kultura' существует")
        return False

def check_env_file():
    """Проверить файл .env"""
    print("\n⚙️ Проверка файла .env...")
    
    # Ищем .env в корне проекта
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    env_path = project_root / '.env'
    
    if env_path.exists():
        print(f"✅ Файл .env найден: {env_path}")
        
        # Проверяем ключевые переменные
        try:
            with open(env_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            required_vars = {
                'YANDEX_GPT_API_KEY': 'YandexGPT API ключ',
                'YANDEX_GPT_FOLDER_ID': 'YandexGPT Folder ID',
                'DB_HOST': 'MySQL хост (опционально)',
                'DB_PORT': 'MySQL порт (опционально)',
                'DB_USER': 'MySQL пользователь (опционально)',
                'DB_PASSWORD': 'MySQL пароль (опционально)',
                'DB_NAME': 'MySQL база данных (опционально)'
            }
            
            for var, description in required_vars.items():
                # Проверяем наличие переменной (может быть в формате VAR=value или VAR = value)
                pattern = rf'^{var}\s*[=:]'
                if re.search(pattern, content, re.MULTILINE | re.IGNORECASE):
                    # Проверяем, что значение не пустое
                    match = re.search(rf'^{var}\s*[=:]\s*(.+)$', content, re.MULTILINE | re.IGNORECASE)
                    if match and match.group(1).strip():
                        print(f"✅ {var} - {description}")
                    else:
                        print(f"⚠️ {var} - {description} - пустое значение")
                else:
                    if var.startswith('DB_'):
                        print(f"ℹ️ {var} - {description} - используется значение по умолчанию")
                    else:
                        print(f"⚠️ {var} - {description} - не найден")
            
            return True
        except Exception as e:
            print(f"⚠️ Ошибка чтения .env файла: {e}")
            return False
    else:
        print(f"❌ Файл .env не найден: {env_path}")
        print("   Создайте .env файл на основе env.example")
        return False

def main():
    """Главная функция проверки"""
    print("🔧 ПРОВЕРКА ЗАВИСИМОСТЕЙ ДЛЯ YANDEXGPT И QDRANT")
    print("=" * 60)
    
    checks = [
        check_python_version(),
        check_required_modules(),
        check_backend_structure(),
        check_env_file(),
        check_mysql_connection(),
        check_qdrant_connection()
    ]
    
    print("\n" + "=" * 60)
    print("📊 ИТОГОВЫЙ РЕЗУЛЬТАТ")
    print("=" * 60)
    
    passed = sum(checks)
    total = len(checks)
    
    # Определяем, какие проверки провалились
    mysql_ok = checks[4] if len(checks) > 4 else False
    qdrant_ok = checks[5] if len(checks) > 5 else False
    
    if passed == total:
        print("🎉 ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ! Система готова к работе.")
        print("\n🚀 Команды для запуска:")
        print("   # Извлечение характеристик:")
        print("   python -m scripts.yandexgpt.extract_product_characteristics")
        print("\n   # Генерация эмбеддингов:")
        print("   python -m scripts.yandexgpt.generate_embeddings_name_category")
        print("   python -m scripts.yandexgpt.generate_embeddings_extended")
        print("   python -m scripts.yandexgpt.generate_embeddings_comprehensive")
    elif mysql_ok and qdrant_ok:
        # MySQL и Qdrant работают, но есть другие проблемы
        print("✅ ОСНОВНЫЕ СЕРВИСЫ РАБОТАЮТ! Можно работать с эмбеддингами.")
        print("\n⚠️ Есть незначительные проблемы (см. выше)")
    elif qdrant_ok:
        print("✅ QDRANT ДОСТУПЕН! Можно работать с эмбеддингами.")
        print("\n⚠️ MySQL не доступен - нельзя извлекать характеристики из БД")
        print("   Запустите MySQL сервер для полной функциональности")
    elif mysql_ok:
        print("✅ MYSQL ДОСТУПЕН! Можно извлекать характеристики.")
        print("\n⚠️ Qdrant не доступен - эмбеддинги не будут сохранены")
        print("   Запустите Qdrant: cd qdrant && qdrant.exe")
    else:
        print("✅ ОСНОВНЫЕ ПРОВЕРКИ ПРОЙДЕНЫ! Можно работать без MySQL и Qdrant.")
        print("\n⚠️ MySQL и Qdrant не доступны:")
        print("   - MySQL: для извлечения характеристик из БД")
        print("   - Qdrant: для сохранения эмбеддингов")
    
    # Если есть критические проблемы, показываем рекомендации
    if passed < total - 2:  # Провалено больше 2 проверок
        print("\n🛠️ Рекомендации:")
        if not checks[0]:  # Python версия
            print("   - Обновите Python до версии 3.8+")
        if not checks[1]:  # Модули
            print("   1. Установите зависимости:")
            print("      pip install -r requirements_qdrant.txt")
            print("      pip install -r requirements_embeddings.txt")
            print("      pip install -r backend/requirements.txt")
        if not checks[2]:  # Backend структура
            print("   - Проверьте структуру проекта")
        if not checks[3]:  # .env файл
            print("   2. Создайте файл .env с API ключами:")
            print("      YANDEX_GPT_API_KEY=...")
            print("      YANDEX_GPT_FOLDER_ID=...")
        if not mysql_ok:
            print("   3. Проверьте подключение к MySQL:")
            print("      - Запустите MySQL сервер")
            print("      - Проверьте настройки в .env (DB_*)")
        if not qdrant_ok:
            print("   4. Запустите Qdrant (опционально):")
            print("      cd qdrant && qdrant.exe")

if __name__ == "__main__":
    main()
