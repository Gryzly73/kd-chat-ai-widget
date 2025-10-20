@echo off
REM Script to run classification tests with file output
REM Usage: run_classification_with_file_output.bat [output_filename]

setlocal

REM Get output filename from command line
if "%~1"=="" (
    echo [INFO] Output will be saved to: classification_test_results_YYYYMMDD_HHMMSS.txt
) else (
    echo [INFO] Output will be saved to: %~1
    set CLASSIFICATION_TEST_OUTPUT_FILE=%~1
)

echo [INFO] Running classification tests...
echo [INFO] Start time: %date% %time%
echo ================================================================================

REM Run pytest
python -m pytest backend/tests/test_interactive_classification.py::TestInteractiveClassification::test_all_queries_classification -v -s

echo ================================================================================
echo [INFO] End time: %date% %time%

if %ERRORLEVEL%==0 (
    echo [SUCCESS] Tests completed successfully!
    if "%~1"=="" (
        echo [FILE] Results saved to: classification_test_results_YYYYMMDD_HHMMSS.txt
    ) else (
        echo [FILE] Results saved to: %~1
    )
) else (
    echo [ERROR] Tests failed with exit code: %ERRORLEVEL%
)

pause
