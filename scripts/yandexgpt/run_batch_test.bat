@echo off
REM Полный цикл пакетного тестирования: извлечение + поиск
REM Использование: run_batch_test.bat

echo ============================================================
echo ПОЛНЫЙ ЦИКЛ ПАКЕТНОГО ТЕСТИРОВАНИЯ
echo ============================================================
echo.

set QUERIES_FILE=scripts\yandexgpt\data\sample_queries.json
set CHARACTERISTICS_FILE=scripts\yandexgpt\data\batch_characteristics_from_sample.json
set RESULTS_FILE=scripts\results\batch_search_results_%date:~-4,4%%date:~-7,2%%date:~-10,2%_%time:~0,2%%time:~3,2%%time:~6,2%.json
set RESULTS_FILE=%RESULTS_FILE: =0%

echo Файл с запросами: %QUERIES_FILE%
echo Файл характеристик: %CHARACTERISTICS_FILE%
echo Файл результатов: %RESULTS_FILE%
echo.

REM Создаем папку results если её нет
if not exist scripts\results mkdir scripts\results

echo Запуск полного цикла (извлечение + поиск)...
python -m scripts.yandexgpt.batch.batch_test_with_external_characteristics --full --queries-file %QUERIES_FILE% --output-characteristics %CHARACTERISTICS_FILE% --output-results %RESULTS_FILE% --limit 5

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ============================================================
    echo УСПЕШНО ЗАВЕРШЕНО
    echo ============================================================
    echo Характеристики: %CHARACTERISTICS_FILE%
    echo Результаты: %RESULTS_FILE%
) else (
    echo.
    echo ============================================================
    echo ОШИБКА ПРИ ВЫПОЛНЕНИИ
    echo ============================================================
)

pause

