"""
API Keys Diagnostics (Windows Compatible)
Проверяет конфигурацию API ключей
"""

import os
import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

# Set mock database environment variables first (always required)
os.environ.update({
    'postgres_user': 'test_user',
    'postgres_password': 'test_pass',
    'postgres_db': 'test_db',
    'postgres_host': 'localhost',
    'postgres_port': '5432',
    'mysql_user': 'test_user',
    'mysql_password': 'test_pass',
    'mysql_db': 'test_db',
    'mysql_host': 'localhost',
    'mysql_port': '3306',
})

# Check if .env file exists
env_path = Path(backend_dir).parent / ".env"
if env_path.exists():
    print("SUCCESS: .env file found, will use real values")
else:
    print("WARNING: No .env file found, using mock values")
    # Add mock AI values only if .env doesn't exist
    os.environ.update({
        'yandex_gpt_api_key': 'test_key',
        'yandex_gpt_folder_id': 'test_folder',
        'ai_provider': 'yandex',
    })

try:
    from app.core.config import settings
except Exception as e:
    print(f"ERROR: Failed to load settings: {e}")
    sys.exit(1)


def check_api_keys():
    """Check API keys configuration"""
    print("API Keys Diagnostics")
    print("=" * 50)
    
    print(f"AI Provider: {settings.ai.provider}")
    print(f"YandexGPT API Key: {settings.yandexai.api_key[:8]}...{settings.yandexai.api_key[-4:]}")
    print(f"YandexGPT Folder ID: {settings.yandexai.folder_id}")
    print(f"YandexGPT Model: {settings.yandexai.model}")
    
    print(f"\nDatabase Settings:")
    print(f"PostgreSQL: {settings.db.user}@{settings.db.host}:{settings.db.port}/{settings.db.db}")
    print(f"MySQL: {settings.products_db.user}@{settings.products_db.host}:{settings.products_db.port}/{settings.products_db.db}")
    
    print(f"\nEnvironment Variables Check:")
    print("-" * 30)
    
    # Check environment variables directly
    env_vars = [
        'AI_PROVIDER',
        'YANDEX_GPT_API_KEY', 
        'YANDEX_GPT_FOLDER_ID',
        'YANDEX_GPT_MODEL',
        'POSTGRES_USER',
        'POSTGRES_PASSWORD',
        'POSTGRES_DB',
        'POSTGRES_HOST',
        'POSTGRES_PORT',
        'MYSQL_USER',
        'MYSQL_PASSWORD',
        'MYSQL_DB',
        'MYSQL_HOST',
        'MYSQL_PORT',
    ]
    
    for var in env_vars:
        value = os.environ.get(var, 'NOT_SET')
        if 'KEY' in var or 'PASSWORD' in var:
            if value != 'NOT_SET':
                masked_value = f"{value[:8]}...{value[-4:]}" if len(value) > 12 else "***"
                print(f"{var}: {masked_value}")
            else:
                print(f"{var}: NOT_SET")
        else:
            print(f"{var}: {value}")
    
    print(f"\nSummary:")
    print("-" * 30)
    
    # Check if API key looks like a real key
    api_key = settings.yandexai.api_key
    if api_key and not api_key.startswith('your_') and len(api_key) > 20:
        print("SUCCESS: API key looks real")
    else:
        print("WARNING: API key looks like placeholder")
    
    # Check if folder ID looks real
    folder_id = settings.yandexai.folder_id
    if folder_id and not folder_id.startswith('your_') and len(folder_id) > 10:
        print("SUCCESS: Folder ID looks real")
    else:
        print("WARNING: Folder ID looks like placeholder")


def main():
    """Main function"""
    try:
        check_api_keys()
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()