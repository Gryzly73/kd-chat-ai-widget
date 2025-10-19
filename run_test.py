# run_test.py (в корневой директории kd-chat-ai-widget/)

import os
import sys
import subprocess
from datetime import datetime

def main():
    """Run classify_query test"""
    
    # Set environment variables
    os.environ.update({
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
    
    print(f"[INFO] Running classify_query() test...")
    print(f"[INFO] Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    try:
        # Run pytest from project root
        result = subprocess.run([
            sys.executable, '-m', 'pytest',
            'test_classify_query.py::TestClassifyQueryRealLLM::test_single_classify_query',
            '-v', '-s'
        ], cwd=os.getcwd())
        
        print("="*80)
        print(f"[INFO] End time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        if result.returncode == 0:
            print(f"[SUCCESS] Test completed successfully!")
        else:
            print(f"[ERROR] Test failed with exit code: {result.returncode}")
            
    except Exception as e:
        print(f"[ERROR] Error running test: {e}")
        return 1
    
    return result.returncode

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)

