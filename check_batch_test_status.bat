@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
echo ========================================
echo Проверка статуса пакетного тестирования
echo ========================================
echo.

REM Проверка запущенных процессов Python
echo [ПРОВЕРКА] Запущенные процессы Python:
tasklist /FI "IMAGENAME eq python.exe" 2>nul | findstr /I "python.exe" >nul
if %ERRORLEVEL% EQU 0 (
    echo [OK] Найдены запущенные процессы Python:
    tasklist /FI "IMAGENAME eq python.exe" /FO TABLE | findstr /I "python.exe"
    echo.
    echo [INFO] Пакетное тестирование выполняется...
) else (
    echo [INFO] Процессы Python не найдены - тестирование завершено или не запущено
)
echo.

REM Проверка файлов результатов
echo [ПРОВЕРКА] Файлы результатов:
echo.

if exist "scripts\yandexgpt\data\batch_characteristics.json" (
    for %%A in ("scripts\yandexgpt\data\batch_characteristics.json") do (
        echo [OK] Характеристики: scripts\yandexgpt\data\batch_characteristics.json
        echo       Размер: %%~zA байт
        echo       Изменен: %%~tA
    )
) else (
    echo [WARNING] Файл характеристик не найден
)
echo.

if exist "scripts\results\batch_search_results.json" (
    for %%A in ("scripts\results\batch_search_results.json") do (
        echo [OK] Результаты: scripts\results\batch_search_results.json
        echo       Размер: %%~zA байт
        echo       Изменен: %%~tA
    )
) else (
    echo [INFO] Файл результатов не найден (возможно, тестирование еще выполняется)
    echo.
    echo [INFO] Доступные файлы результатов:
    dir /B /O-D "scripts\results\batch_search_results*.json" 2>nul
    if !ERRORLEVEL! EQU 0 (
        for %%F in ("scripts\results\batch_search_results*.json") do (
            echo   - %%~F (%%~tF)
        )
    )
)
echo.

REM Показываем последние строки лога, если есть
if exist "batch_test.log" (
    echo [ЛОГ] Последние 10 строк лога:
    echo ----------------------------------------
    powershell -Command "Get-Content batch_test.log -Tail 10 -ErrorAction SilentlyContinue"
    echo ----------------------------------------
) else (
    echo [INFO] Лог-файл не найден
)

echo.
echo ========================================
echo Для просмотра результатов используйте:
echo   python -m scripts.yandexgpt.batch.view_batch_results
echo ========================================
pause

