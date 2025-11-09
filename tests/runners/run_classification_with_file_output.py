#!/usr/bin/env python3
"""
python -m tests.runners.run_classification_with_file_output
Script to run classification tests with file output
Usage:
    python run_classification_with_file_output.py [output_filename]
    
Examples:
    python run_classification_with_file_output.py
    python run_classification_with_file_output.py my_test_results.txt
    CLASSIFICATION_TEST_OUTPUT_FILE=my_results.txt python run_classification_with_file_output.py
Скрипт запускает комплексное тестирование AI классификации запросов с использованием настоящего LLM (Yandex GPT).
 
 Он тестирует способность AI правильно понимать и классифицировать пользовательские запросы в интернет-магазине.
скрипт берет промпт из:
Файл: tests/integration/test_interactive_classification.py
Фикстура: mock_prompt (строки 153-200+)
Метод: Хардкодированный текст в коде

"""

import os
import sys
import subprocess
from datetime import datetime
from pathlib import Path

def load_env_file():
    """Load environment variables from .env file"""
    env_file = Path(__file__).parent.parent.parent / '.env'
    print(f"[DEBUG] Looking for .env file at: {env_file}")
    
    if env_file.exists():
        loaded_count = 0
        with open(env_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    
                    # Remove quotes if present
                    if value.startswith('"') and value.endswith('"'):
                        value = value[1:-1]
                    elif value.startswith("'") and value.endswith("'"):
                        value = value[1:-1]
                    
                    os.environ[key] = value
                    loaded_count += 1
                    print(f"[DEBUG] Loaded: {key} = {'*' * len(value) if 'key' in key.lower() or 'password' in key.lower() else value}")
        
        print(f"[INFO] Loaded {loaded_count} environment variables from: {env_file}")
    else:
        print(f"[WARNING] .env file not found at: {env_file}")
        print(f"[DEBUG] Current working directory: {os.getcwd()}")
        print(f"[DEBUG] Script location: {Path(__file__).parent}")

def main():
    """Run classification tests with file output"""
    
    # Load environment variables from .env file
    load_env_file()
    
    # Check for critical environment variables
    critical_vars = ['yandex_gpt_api_key', 'yandex_gpt_folder_id']
    missing_vars = []
    for var in critical_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"[WARNING] Missing critical environment variables: {missing_vars}")
        print(f"[INFO] Setting test values for missing variables...")
        for var in missing_vars:
            os.environ[var] = f"test_{var}"
    
    # Set additional test environment variables
    os.environ.update({
        'ollama_model': 'test_model',
        'ollama_base_url': 'http://localhost:11434',
        'postgres_user': 'test_user',
        'postgres_password': 'test_password',
        'postgres_db': 'test_db',
        'postgres_host': '127.0.0.1',
        'postgres_port': '5432',
        'mysql_user': 'test_user',
        'mysql_password': 'test_password',
        'mysql_db': 'test_db',
        'mysql_host': '127.0.0.1',
        'mysql_port': '3306'
    })
    
    # Get output filename from command line or environment
    if len(sys.argv) > 1:
        output_filename = sys.argv[1]
    else:
        output_filename = os.getenv('CLASSIFICATION_TEST_OUTPUT_FILE')
    
    if output_filename:
        print(f"[INFO] Output will be saved to: {output_filename}")
        os.environ['CLASSIFICATION_TEST_OUTPUT_FILE'] = output_filename
    else:
        print(f"[INFO] Output will be saved to: classification_test_results_YYYYMMDD_HHMMSS.txt")
    
    # Run pytest
    print(f"[INFO] Running classification tests...")
    print(f"[INFO] Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    try:
        # Run the test with environment variables from project root
        project_root = Path(__file__).parent.parent.parent
        result = subprocess.run([
            sys.executable, '-m', 'pytest', 
            'tests/integration/test_interactive_classification.py::TestInteractiveClassification::test_all_queries_classification',
            '-v', '-s'
        ], cwd=project_root, env=os.environ.copy())
        
        print("="*80)
        print(f"[INFO] End time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        if result.returncode == 0:
            print(f"[SUCCESS] Tests completed successfully!")
            if output_filename:
                print(f"[FILE] Results saved to: {output_filename}")
            else:
                print(f"[FILE] Results saved to: classification_test_results_YYYYMMDD_HHMMSS.txt")
        else:
            print(f"[ERROR] Tests failed with exit code: {result.returncode}")
            
    except Exception as e:
        print(f"[ERROR] Error running tests: {e}")
        return 1
    
    return result.returncode

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
