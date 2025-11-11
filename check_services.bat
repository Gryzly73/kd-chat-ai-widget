@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
echo ========================================
echo Проверка сервисов проекта Chat AI Widget
echo ========================================
echo.

REM Определяем Python (из venv или системный)
set PYTHON_CMD=python
if exist "venv\Scripts\python.exe" (
    set PYTHON_CMD=venv\Scripts\python.exe
) else if exist "backend\venv\Scripts\python.exe" (
    set PYTHON_CMD=backend\venv\Scripts\python.exe
)

set ERRORS=0
set WARNINGS=0
REM Сбрасываем ERRORLEVEL в начале
ver >nul

echo [1/6] Проверка PostgreSQL...
REM Читаем учетные данные из .env через Python
%PYTHON_CMD% -c "import os; from pathlib import Path; from dotenv import load_dotenv; env_path = Path('.env'); load_dotenv(env_path) if env_path.exists() else None; print(os.getenv('POSTGRES_PASSWORD', 'your_secure_password_here')); print(os.getenv('POSTGRES_USER', 'postgres')); print(os.getenv('POSTGRES_DB', 'chat_ai'))" > temp_pg_creds.txt 2>nul
if exist temp_pg_creds.txt (
    set /p POSTGRES_PASSWORD=<temp_pg_creds.txt
    set LINE_NUM=0
    for /f "tokens=*" %%a in (temp_pg_creds.txt) do (
        set /a LINE_NUM+=1
        if !LINE_NUM! EQU 2 set POSTGRES_USER=%%a
        if !LINE_NUM! EQU 3 set POSTGRES_DB=%%a
    )
    del temp_pg_creds.txt >nul 2>&1
) else (
    set POSTGRES_PASSWORD=your_secure_password_here
    set POSTGRES_USER=postgres
    set POSTGRES_DB=chat_ai
)

REM Пробуем подключиться через psycopg2 (если установлен)
%PYTHON_CMD% -c "import psycopg2; psycopg2.connect(host='localhost', port=5432, user='!POSTGRES_USER!', password='!POSTGRES_PASSWORD!', database='!POSTGRES_DB!')" >nul 2>&1
set PYTHON_PG_ERROR=!ERRORLEVEL!
if !PYTHON_PG_ERROR! EQU 0 (
    echo [OK] PostgreSQL работает на localhost:5432
    echo       База данных: !POSTGRES_DB!
) else (
    REM Пробуем подключиться к базе postgres (по умолчанию)
    %PYTHON_CMD% -c "import psycopg2; psycopg2.connect(host='localhost', port=5432, user='!POSTGRES_USER!', password='!POSTGRES_PASSWORD!', database='postgres')" >nul 2>&1
    set PYTHON_PG_ERROR=!ERRORLEVEL!
    if !PYTHON_PG_ERROR! EQU 0 (
        echo [WARNING] PostgreSQL работает, но база данных '!POSTGRES_DB!' не найдена
        echo            Создайте базу данных: CREATE DATABASE !POSTGRES_DB!;
        set /a WARNINGS+=1
    ) else (
        echo [ERROR] PostgreSQL не доступен на localhost:5432
        echo          Используемые учетные данные:
        echo            Пользователь: !POSTGRES_USER!
        echo            Пароль: !POSTGRES_PASSWORD!
        echo            База данных: !POSTGRES_DB!
        echo          Проверьте:
        echo          - Запущена ли служба: sc query postgresql-12
        echo          - Правильность учетных данных в .env файле
        echo          - Существует ли база данных: !POSTGRES_DB!
        echo          - Существует ли пользователь: !POSTGRES_USER!
        echo          Запустите: start_postgresql.bat (от имени администратора)
        set /a ERRORS+=1
    )
)
ver >nul

echo.
echo [2/6] Проверка MySQL...
REM Читаем учетные данные из .env через Python
%PYTHON_CMD% -c "import os; from pathlib import Path; from dotenv import load_dotenv; env_path = Path('.env'); load_dotenv(env_path) if env_path.exists() else None; print(os.getenv('MYSQL_PASSWORD', 'kultura_password')); print(os.getenv('MYSQL_USER', 'root')); print(os.getenv('MYSQL_DB', 'kultura'))" > temp_mysql_creds.txt 2>nul
if exist temp_mysql_creds.txt (
    set /p MYSQL_PASSWORD=<temp_mysql_creds.txt
    set LINE_NUM=0
    for /f "tokens=*" %%a in (temp_mysql_creds.txt) do (
        set /a LINE_NUM+=1
        if !LINE_NUM! EQU 2 set MYSQL_USER=%%a
        if !LINE_NUM! EQU 3 set MYSQL_DB=%%a
    )
    del temp_mysql_creds.txt >nul 2>&1
) else (
    set MYSQL_PASSWORD=kultura_password
    set MYSQL_USER=root
    set MYSQL_DB=kultura
)

%PYTHON_CMD% -c "import pymysql; pymysql.connect(host='localhost', port=3306, user='!MYSQL_USER!', password='!MYSQL_PASSWORD!', database='!MYSQL_DB!')" >nul 2>&1
set PYTHON_MYSQL_ERROR=!ERRORLEVEL!
if !PYTHON_MYSQL_ERROR! EQU 0 (
    echo [OK] MySQL работает на localhost:3306
    echo       База данных: !MYSQL_DB!
) else (
    echo [ERROR] MySQL не доступен на localhost:3306
    echo          Используемые учетные данные:
    echo            Пользователь: !MYSQL_USER!
    echo            Пароль: !MYSQL_PASSWORD!
    echo            База данных: !MYSQL_DB!
    echo          Проверьте:
    echo          - Запущена ли служба: sc query MySQL91
    echo          - Правильность учетных данных в .env файле
    echo          - Существует ли база данных: !MYSQL_DB!
    echo          - Существует ли пользователь: !MYSQL_USER!
    echo          Запустите: start_mysql.bat (от имени администратора)
    set /a ERRORS+=1
)
ver >nul

echo.
echo [3/6] Проверка Qdrant...
curl -s http://localhost:6333/health >nul 2>&1
set CURL_QDRANT_ERROR=!ERRORLEVEL!
if !CURL_QDRANT_ERROR! EQU 0 (
    echo [OK] Qdrant работает на http://localhost:6333
    echo       Dashboard: http://localhost:6333/dashboard
    echo       API: http://localhost:6333
) else (
    echo [WARNING] Qdrant не доступен на http://localhost:6333
    echo            Варианты запуска:
    echo            - start_qdrant.bat (если qdrant.exe есть в папке qdrant\)
    echo            - docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant
    echo            Примечание: Vector чат будет использовать MySQL fallback
    set /a WARNINGS+=1
)
ver >nul

echo.
echo [4/6] Проверка Backend (FastAPI)...
curl -s http://localhost:8000/api/v1/health >nul 2>&1
set CURL_BACKEND_ERROR=!ERRORLEVEL!
if !CURL_BACKEND_ERROR! EQU 0 (
    echo [OK] Backend работает на http://localhost:8000
    echo       API: http://localhost:8000/api/v1
    echo       Docs: http://localhost:8000/api/v1/docs
) else (
    echo [ERROR] Backend не доступен на http://localhost:8000
    echo          Запустите: start_backend.bat
    echo          Или: cd backend ^&^& python launch.py
    set /a ERRORS+=1
)
ver >nul

echo.
echo [5/6] Проверка Nginx (Frontend)...
curl -s http://localhost:8080/health >nul 2>&1
set CURL_NGINX_ERROR=!ERRORLEVEL!
if !CURL_NGINX_ERROR! EQU 0 (
    echo [OK] Nginx работает на http://localhost:8080
    echo       Frontend: http://localhost:8080
    echo       Widget Demo: http://localhost:8080/widget-demo.html
    echo       A/B Test: http://localhost:8080/ab-test-demo.html
    echo       API Proxy: http://localhost:8080/api/v1
) else (
    echo [WARNING] Nginx не доступен на http://localhost:8080
    echo            Запустите: start_nginx.bat
    echo            Или используйте прямой доступ к Backend: http://localhost:8000
    set /a WARNINGS+=1
)
ver >nul

echo.
echo [6/6] Проверка переменных окружения...
REM Проверяем .env файл через Python
%PYTHON_CMD% -c "import os; from pathlib import Path; from dotenv import load_dotenv; env_path = Path('.env'); load_dotenv(env_path) if env_path.exists() else None; api_key = os.getenv('YANDEX_GPT_API_KEY'); folder_id = os.getenv('YANDEX_GPT_FOLDER_ID'); print('API_KEY_OK' if api_key and len(api_key) > 10 else 'API_KEY_MISSING'); print('FOLDER_ID_OK' if folder_id and len(folder_id) > 5 else 'FOLDER_ID_MISSING')" > temp_env_check.txt 2>nul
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
echo ИТОГОВЫЙ СТАТУС
echo ========================================
if !ERRORS! EQU 0 (
    if !WARNINGS! EQU 0 (
        echo [SUCCESS] Все сервисы работают!
        echo.
        echo Система готова к использованию:
        echo   - Обычный чат: http://localhost:8080/widget-demo.html
        echo   - A/B тестирование: http://localhost:8080/ab-test-demo.html
        echo   - API документация: http://localhost:8000/api/v1/docs
    ) else (
        echo [WARNING] Основные сервисы работают!
        echo Обнаружено предупреждений: !WARNINGS!
        echo.
        echo Система работает, но некоторые функции могут быть недоступны.
        echo Проверьте предупреждения выше.
    )
) else (
    echo [ERROR] Обнаружено ошибок: !ERRORS!
    if !WARNINGS! GTR 0 (
        echo Обнаружено предупреждений: !WARNINGS!
    )
    echo.
    echo Исправьте ошибки перед использованием проекта.
    echo.
    echo Быстрые команды для запуска:
    echo   start_postgresql.bat  (PostgreSQL)
    echo   start_mysql.bat       (MySQL)
    echo   start_backend.bat     (Backend)
    echo   start_nginx.bat        (Nginx/Frontend)
    if exist "qdrant\qdrant.exe" (
        echo   start_qdrant.bat      (Qdrant - локальный)
    ) else (
        echo   docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant  (Qdrant - Docker)
    )
)
echo ========================================
echo.
endlocal
pause
