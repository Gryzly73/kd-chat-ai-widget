#!/usr/bin/env python3
"""
Script to run classification tests with file output
Usage:
    python run_classification_with_file_output.py [output_filename]
    
Examples:
    python run_classification_with_file_output.py
    python run_classification_with_file_output.py my_test_results.txt
    CLASSIFICATION_TEST_OUTPUT_FILE=my_results.txt python run_classification_with_file_output.py
"""

import os
import sys
import subprocess
from datetime import datetime

def main():
    """Run classification tests with file output"""
    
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
        # Run the test
        result = subprocess.run([
            sys.executable, '-m', 'pytest', 
            'test_interactive_classification.py::TestInteractiveClassification::test_all_queries_classification',
            '-v', '-s'
        ], cwd=os.path.dirname(os.path.abspath(__file__)))
        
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
