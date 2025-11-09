@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
echo ========================================
echo Проверка сервисов проекта YandexGPT
echo ========================================
echo.

set ERRORS=0
set WARNINGS=0
REM Сбрасываем ERRORLEVEL в начале
ver >nul

echo [1/4] Проверка Qdrant...
curl -s http://localhost:6333/health >nul 2>&1
set CURL_ERROR=!ERRORLEVEL!
if !CURL_ERROR! EQU 0 (
    echo [OK] Qdrant работает на http://localhost:6333
    echo       Dashboard: http://localhost:6333/dashboard
) else (
    echo [ERROR] Qdrant не доступен на http://localhost:6333
    echo          Запустите: start_qdrant.bat
    set /a ERRORS+=1
)
ver >nul

echo.
echo [2/4] Проверка MySQL...
python -c "import pymysql; pymysql.connect(host='localhost', port=3306, user='root', password='kultura_password', database='kultura')" >nul 2>&1
set PYTHON_MYSQL_ERROR=!ERRORLEVEL!
if !PYTHON_MYSQL_ERROR! EQU 0 (
    echo [OK] MySQL работает на localhost:3306
    echo       База данных: kultura
) else (
    echo [ERROR] MySQL не доступен на localhost:3306
    echo          Запустите: start_mysql.bat (от имени администратора)
    set /a ERRORS+=1
)
ver >nul

echo.
echo [3/4] Проверка Nginx...
curl -s http://localhost:8080/health >nul 2>&1
set CURL_NGINX_ERROR=!ERRORLEVEL!
if !CURL_NGINX_ERROR! EQU 0 (
    echo [OK] Nginx работает на http://localhost:8080
    echo       Frontend: http://localhost:8080
    echo       API Proxy: http://localhost:8080/api/v1
) else (
    echo [WARNING] Nginx не доступен на http://localhost:8080
    echo            Запустите: start_nginx.bat
    echo            Или используйте прямой доступ к Backend: http://localhost:8000
    set /a WARNINGS+=1
)
ver >nul

echo.
echo [4/4] Проверка переменных окружения...
REM Проверяем .env файл через Python
python -c "import os; from pathlib import Path; from dotenv import load_dotenv; env_path = Path('.env'); load_dotenv(env_path) if env_path.exists() else None; api_key = os.getenv('YANDEX_GPT_API_KEY'); folder_id = os.getenv('YANDEX_GPT_FOLDER_ID'); print('API_KEY_OK' if api_key and len(api_key) > 10 else 'API_KEY_MISSING'); print('FOLDER_ID_OK' if folder_id and len(folder_id) > 5 else 'FOLDER_ID_MISSING')" > temp_env_check.txt 2>nul
if exist temp_env_check.txt (
    findstr /C:"API_KEY_OK" temp_env_check.txt >nul
    if !ERRORLEVEL! EQU 0 (
        echo [OK] YANDEX_GPT_API_KEY найден в .env файле
        set API_KEY_FOUND=1
    ) else (
        echo [WARNING] YANDEX_GPT_API_KEY не найден в .env файле
        echo            Проверьте наличие файла .env и переменной YANDEX_GPT_API_KEY
        set /a WARNINGS+=1
        set API_KEY_FOUND=0
    )
    findstr /C:"FOLDER_ID_OK" temp_env_check.txt >nul
    if !ERRORLEVEL! EQU 0 (
        echo [OK] YANDEX_GPT_FOLDER_ID найден в .env файле
        set FOLDER_ID_FOUND=1
    ) else (
        echo [WARNING] YANDEX_GPT_FOLDER_ID не найден в .env файле
        echo            Проверьте наличие файла .env и переменной YANDEX_GPT_FOLDER_ID
        set /a WARNINGS+=1
        set FOLDER_ID_FOUND=0
    )
    del temp_env_check.txt >nul 2>&1
    REM Сбрасываем ERRORLEVEL после del
    ver >nul
) else (
    echo [WARNING] Не удалось проверить .env файл
    echo            Убедитесь, что установлен python-dotenv: pip install python-dotenv
    set /a WARNINGS+=1
    REM Сбрасываем ERRORLEVEL
    ver >nul
)
REM Сбрасываем ERRORLEVEL перед финальной проверкой
ver >nul

echo.
echo ========================================
if !ERRORS! EQU 0 (
    if !WARNINGS! EQU 0 (
        echo Все сервисы работают!
        echo Система готова к использованию.
    ) else (
        echo Основные сервисы работают!
        echo Обнаружено предупреждений: !WARNINGS!
        echo Проверьте переменные окружения для полной функциональности.
    )
) else (
    echo Обнаружено ошибок: !ERRORS!
    if !WARNINGS! GTR 0 (
        echo Обнаружено предупреждений: !WARNINGS!
    )
    echo.
    echo Исправьте ошибки перед запуском скриптов проекта.
    echo.
    echo Для детальной диагностики используйте:
    echo   python -m scripts.tests_scripts.check_dependencies
)
echo ========================================
echo.
endlocal
pause

