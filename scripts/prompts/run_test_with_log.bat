@echo off
REM Скрипт для запуска тестов с сохранением вывода в файл
REM Использование: run_test_with_log.bat [файл_сценариев]

set SCENARIOS_FILE=advanced_test_scenarios.json
if not "%1"=="" set SCENARIOS_FILE=%1

set OUTPUT_FILE=results\test_output.log
set REPORT_FILE=results\advanced_test_report.json

if not exist results mkdir results

echo Запуск тестов...
echo   Файл сценариев: %SCENARIOS_FILE%
echo   Лог вывода: %OUTPUT_FILE%
echo   JSON отчет: %REPORT_FILE%
echo.

set PYTHONIOENCODING=utf-8
python scripts\prompts\batch_test_scenarios.py --file %SCENARIOS_FILE% --output %REPORT_FILE% > %OUTPUT_FILE% 2>&1

if %ERRORLEVEL% EQU 0 (
    echo.
    echo Тест завершен успешно!
) else (
    echo.
    echo Тест завершен с ошибками (код: %ERRORLEVEL%)
)

echo.
echo Результаты сохранены в:
echo   - Вывод: %OUTPUT_FILE%
echo   - JSON отчет: %REPORT_FILE%
echo.
pause

