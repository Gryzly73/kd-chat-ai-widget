# backend/tests/run_classify_query_test.py
"""
Скрипт для запуска тестов classify_query() с реальным LLM

Скрипт запускает комплексное тестирование AI классификации запросов 
с использованием настоящего LLM (Yandex GPT). 
Он тестирует способность AI правильно понимать и классифицировать 
пользовательские запросы в интернет-магазине. 

Фикстура: mock_prompt (строки 153-200+)
Метод: Хардкодированный текст в коде

Скрипт берет промпт из:
Файл: tests/integration/test_interactive_classification.py
Фикстура: mock_prompt (строки 153-200+)
Метод: Хардкодированный текст в коде
"""

def main():
    """Run classify_query tests with real LLM"""
    
    # Get output filename from command line or environment
    if len(sys.argv) > 1:
        output_filename = sys.argv[1]
    else:
        output_filename = os.getenv('CLASSIFY_QUERY_OUTPUT_FILE')
    
    if output_filename:
        print(f"[INFO] Output will be saved to: {output_filename}")
        os.environ['CLASSIFICATION_TEST_OUTPUT_FILE'] = output_filename
    else:
        print(f"[INFO] Output will be saved to: classify_query_results_YYYYMMDD_HHMMSS.txt")
    
    print(f"[INFO] Running classify_query() tests with real LLM...")
    print(f"[INFO] Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    try:
        # Run the test
        result = subprocess.run([
            sys.executable, '-m', 'pytest',
            'test_classify_query_real_llm.py::TestClassifyQueryRealLLM::test_classify_query_with_real_llm',
            '-v', '-s'
        ], cwd=os.path.dirname(os.path.abspath(__file__)))
        
        print("="*80)
        print(f"[INFO] End time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        if result.returncode == 0:
            print(f"[SUCCESS] Tests completed successfully!")
            if output_filename:
                print(f"[FILE] Results saved to: {output_filename}")
            else:
                print(f"[FILE] Results saved to: classify_query_results_YYYYMMDD_HHMMSS.txt")
        else:
            print(f"[ERROR] Tests failed with exit code: {result.returncode}")
            
    except Exception as e:
        print(f"[ERROR] Error running tests: {e}")
        return 1
    
    return result.returncode

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)