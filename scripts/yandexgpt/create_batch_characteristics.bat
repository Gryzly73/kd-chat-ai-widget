@echo off
REM Скрипт для создания файла характеристик из sample_queries.json
REM Использование: create_batch_characteristics.bat

echo ============================================================
echo ИЗВЛЕЧЕНИЕ ХАРАКТЕРИСТИК ДЛЯ ВСЕХ ЗАПРОСОВ
echo ============================================================
echo.

set QUERIES_FILE=scripts\yandexgpt\data\sample_queries.json
set OUTPUT_FILE=scripts\yandexgpt\data\batch_characteristics_from_sample.json

echo Файл с запросами: %QUERIES_FILE%
echo Выходной файл: %OUTPUT_FILE%
echo.

echo Запуск извлечения характеристик...
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics --extract --queries-file %QUERIES_FILE% --output-characteristics %OUTPUT_FILE%

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ============================================================
    echo УСПЕШНО ЗАВЕРШЕНО
    echo ============================================================
    echo Характеристики сохранены в: %OUTPUT_FILE%
    echo.
    echo Для выполнения поиска используйте:
    echo python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics --search --characteristics-file %OUTPUT_FILE% --output-results scripts\results\batch_search_results.json
) else (
    echo.
    echo ============================================================
    echo ОШИБКА ПРИ ИЗВЛЕЧЕНИИ
    echo ============================================================
)

pause

