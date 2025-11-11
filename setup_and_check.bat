@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
echo ========================================
echo Настройка и проверка зависимостей проекта
echo ========================================
echo.

set ERRORS=0
set WARNINGS=0
set AUTO_START=0

REM Проверяем аргументы
if "%1"=="--auto-start" (
    set AUTO_START=1
    echo [INFO] Режим автоматического запуска включен
    echo.
)

echo ========================================
echo ЭТАП 1: Проверка зависимостей
echo ========================================
echo.

REM Сбрасываем ERRORLEVEL
ver >nul

echo [1/5] Проверка Python...
python --version >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
    echo [OK] Python установлен: !PYTHON_VERSION!
) else (
    echo [ERROR] Python не установлен или не найден в PATH
    echo          Установите Python 3.10+ с https://www.python.org/
    set /a ERRORS+=1
)
ver >nul

echo.
echo [2/5] Проверка Node.js...
node --version >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    for /f %%i in ('node --version 2^>^&1') do set NODE_VERSION=%%i
    echo [OK] Node.js установлен: !NODE_VERSION!
) else (
    echo [WARNING] Node.js не установлен или не найден в PATH
    echo            Установите Node.js 18+ с https://nodejs.org/
    echo            Требуется для сборки frontend
    set /a WARNINGS+=1
)
ver >nul

echo.
echo [3/5] Проверка Docker...
docker --version >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    for /f "tokens=3" %%i in ('docker --version 2^>^&1') do set DOCKER_VERSION=%%i
    echo [OK] Docker установлен: !DOCKER_VERSION!
) else (
    echo [WARNING] Docker не установлен или не найден в PATH
    echo            Установите Docker Desktop с https://www.docker.com/
    echo            Требуется для запуска Qdrant
    set /a WARNINGS+=1
)
ver >nul

echo.
echo [4/5] Проверка виртуального окружения Python...
if exist "backend\venv\Scripts\activate.bat" (
    echo [OK] Виртуальное окружение найдено: backend\venv
) else (
    echo [WARNING] Виртуальное окружение не найдено
    echo            Создайте его: cd backend ^&^& python -m venv venv
    set /a WARNINGS+=1
)
ver >nul

echo.
echo [5/5] Проверка файла .env...
if exist ".env" (
    echo [OK] Файл .env найден
) else (
    echo [WARNING] Файл .env не найден
    echo            Создайте его на основе env.example
    echo            Команда: copy env.example .env
    set /a WARNINGS+=1
)
ver >nul

echo.
echo ========================================
echo ЭТАП 2: Проверка статуса сервисов
echo ========================================
echo.

echo [1/5] Проверка PostgreSQL...
set PG_RUNNING=0
sc query postgresql-12 | find "RUNNING" >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] PostgreSQL запущен (служба postgresql-12)
    set PG_RUNNING=1
    REM Проверка подключения к PostgreSQL
    netstat -ano | findstr :5432 >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
        echo [OK] PostgreSQL слушает порт 5432
    ) else (
        echo [WARNING] Служба запущена, но порт 5432 не слушается
        set /a WARNINGS+=1
    )
) else (
    echo [ ] PostgreSQL не запущен
    set PG_RUNNING=0
    if !AUTO_START! EQU 1 (
        echo     Попытка запуска через службу...
        REM Пробуем запустить службу напрямую (требуются права администратора)
        net start postgresql-12 >nul 2>&1
        if !ERRORLEVEL! EQU 0 (
            timeout /t 2 /nobreak >nul
            sc query postgresql-12 | find "RUNNING" >nul 2>&1
            if !ERRORLEVEL! EQU 0 (
                echo [SUCCESS] PostgreSQL запущен автоматически
                set PG_RUNNING=1
                netstat -ano | findstr :5432 >nul 2>&1
                if !ERRORLEVEL! EQU 0 (
                    echo [OK] PostgreSQL слушает порт 5432
                )
            ) else (
                echo [WARNING] Служба запущена, но не отвечает
                set /a WARNINGS+=1
            )
        ) else (
            echo [WARNING] Не удалось запустить PostgreSQL автоматически
            echo            Требуются права администратора
            echo            Запустите вручную: start_postgresql.bat (от администратора)
            set /a WARNINGS+=1
        )
    ) else (
        echo     Запуск: start_postgresql.bat (от администратора)
    )
)
ver >nul

echo.
echo [2/5] Проверка MySQL...
set MYSQL_RUNNING=0
sc query MySQL91 | find "RUNNING" >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] MySQL запущен (служба MySQL91)
    set MYSQL_RUNNING=1
    REM Проверка подключения к MySQL
    netstat -ano | findstr :3306 >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
        echo [OK] MySQL слушает порт 3306
    ) else (
        echo [WARNING] Служба запущена, но порт 3306 не слушается
        set /a WARNINGS+=1
    )
) else (
    echo [ ] MySQL не запущен
    set MYSQL_RUNNING=0
    if !AUTO_START! EQU 1 (
        echo     Попытка запуска через службу...
        REM Пробуем запустить службу напрямую (требуются права администратора)
        net start MySQL91 >nul 2>&1
        if !ERRORLEVEL! EQU 0 (
            timeout /t 2 /nobreak >nul
            sc query MySQL91 | find "RUNNING" >nul 2>&1
            if !ERRORLEVEL! EQU 0 (
                echo [SUCCESS] MySQL запущен автоматически
                set MYSQL_RUNNING=1
                netstat -ano | findstr :3306 >nul 2>&1
                if !ERRORLEVEL! EQU 0 (
                    echo [OK] MySQL слушает порт 3306
                )
            ) else (
                echo [WARNING] Служба запущена, но не отвечает
                set /a WARNINGS+=1
            )
        ) else (
            echo [WARNING] Не удалось запустить MySQL автоматически
            echo            Требуются права администратора
            echo            Запустите вручную: start_mysql.bat (от администратора)
            set /a WARNINGS+=1
        )
    ) else (
        echo     Запуск: start_mysql.bat (от администратора)
    )
)
ver >nul

echo.
echo [3/5] Проверка Qdrant...
set QDRANT_RUNNING=0
curl -s http://localhost:6333/health >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Qdrant работает на http://localhost:6333
    set QDRANT_RUNNING=1
) else (
    echo [ ] Qdrant не запущен
    set QDRANT_RUNNING=0
    if !AUTO_START! EQU 1 (
        echo     Попытка запуска через Docker...
        docker ps -a | findstr qdrant >nul 2>&1
        if !ERRORLEVEL! EQU 0 (
            echo     Запуск существующего контейнера...
            docker start qdrant >nul 2>&1
        ) else (
            echo     Создание нового контейнера...
            docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant >nul 2>&1
        )
        timeout /t 3 /nobreak >nul
        curl -s http://localhost:6333/health >nul 2>&1
        if !ERRORLEVEL! EQU 0 (
            echo [SUCCESS] Qdrant запущен автоматически
            set QDRANT_RUNNING=1
        ) else (
            echo [WARNING] Не удалось запустить Qdrant автоматически
            echo            Запустите вручную: docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant
            set /a WARNINGS+=1
        )
    ) else (
        echo     Запуск: docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant
    )
)
ver >nul

echo.
echo [4/5] Проверка Backend (FastAPI)...
set BACKEND_RUNNING=0
netstat -ano | findstr :8000 >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Backend работает на http://localhost:8000
    set BACKEND_RUNNING=1
) else (
    echo [ ] Backend не запущен
    set BACKEND_RUNNING=0
    if !AUTO_START! EQU 1 (
        echo     Попытка запуска...
        REM Запускаем backend в фоне без блокировки
        cd backend
        start /B cmd /c "python launch.py >nul 2>&1"
        cd ..
        timeout /t 5 /nobreak >nul
        curl -s http://localhost:8000/api/v1/health >nul 2>&1
        if !ERRORLEVEL! EQU 0 (
            echo [SUCCESS] Backend запущен автоматически
            set BACKEND_RUNNING=1
        ) else (
            echo [WARNING] Не удалось запустить Backend автоматически
            echo            Запустите вручную: start_backend.bat
            set /a WARNINGS+=1
        )
    ) else (
        echo     Запуск: start_backend.bat
    )
)
ver >nul

echo.
echo [5/5] Проверка Nginx (Frontend)...
set NGINX_RUNNING=0
netstat -ano | findstr :8080 >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Nginx работает на http://localhost:8080
    set NGINX_RUNNING=1
) else (
    echo [ ] Nginx не запущен
    set NGINX_RUNNING=0
    if !AUTO_START! EQU 1 (
        echo     Попытка запуска...
        REM Запускаем nginx в фоне без блокировки
        if exist "C:\nginx\nginx.exe" (
            cd nginx
            start /B "" "C:\nginx\nginx.exe" -p "%CD%" -c nginx.local.conf >nul 2>&1
            cd ..
        ) else (
            REM Пробуем найти nginx в PATH
            where nginx >nul 2>&1
            if !ERRORLEVEL! EQU 0 (
                cd nginx
                start /B nginx -p "%CD%" -c nginx.local.conf >nul 2>&1
                cd ..
            )
        )
        timeout /t 2 /nobreak >nul
        curl -s http://localhost:8080/health >nul 2>&1
        if !ERRORLEVEL! EQU 0 (
            echo [SUCCESS] Nginx запущен автоматически
            set NGINX_RUNNING=1
        ) else (
            echo [WARNING] Не удалось запустить Nginx автоматически
            echo            Запустите вручную: start_nginx.bat
            echo            Или используйте прямой доступ к Backend: http://localhost:8000
            set /a WARNINGS+=1
        )
    ) else (
        echo     Запуск: start_nginx.bat
    )
)
ver >nul

echo.
echo ========================================
echo ЭТАП 3: Проверка переменных окружения
echo ========================================
echo.

if exist ".env" (
    python -c "import os; from pathlib import Path; from dotenv import load_dotenv; env_path = Path('.env'); load_dotenv(env_path) if env_path.exists() else None; api_key = os.getenv('YANDEX_GPT_API_KEY'); folder_id = os.getenv('YANDEX_GPT_FOLDER_ID'); print('API_KEY_OK' if api_key and len(api_key) > 10 else 'API_KEY_MISSING'); print('FOLDER_ID_OK' if folder_id and len(folder_id) > 5 else 'FOLDER_ID_MISSING')" > temp_env_check.txt 2>nul
    if exist temp_env_check.txt (
        findstr /C:"API_KEY_OK" temp_env_check.txt >nul
        if !ERRORLEVEL! EQU 0 (
            echo [OK] YANDEX_GPT_API_KEY найден в .env
        ) else (
            echo [WARNING] YANDEX_GPT_API_KEY не найден в .env
            set /a WARNINGS+=1
        )
        findstr /C:"FOLDER_ID_OK" temp_env_check.txt >nul
        if !ERRORLEVEL! EQU 0 (
            echo [OK] YANDEX_GPT_FOLDER_ID найден в .env
        ) else (
            echo [WARNING] YANDEX_GPT_FOLDER_ID не найден в .env
            set /a WARNINGS+=1
        )
        del temp_env_check.txt >nul 2>&1
    )
) else (
    echo [WARNING] Файл .env не найден
    set /a WARNINGS+=1
)
ver >nul

echo.
echo ========================================
echo ИТОГОВЫЙ СТАТУС
echo ========================================
echo.

set SERVICES_OK=0
set SERVICES_TOTAL=5

if !PG_RUNNING! EQU 1 set /a SERVICES_OK+=1
if !MYSQL_RUNNING! EQU 1 set /a SERVICES_OK+=1
if !QDRANT_RUNNING! EQU 1 set /a SERVICES_OK+=1
if !BACKEND_RUNNING! EQU 1 set /a SERVICES_OK+=1
if !NGINX_RUNNING! EQU 1 set /a SERVICES_OK+=1

echo Запущено сервисов: !SERVICES_OK! из !SERVICES_TOTAL!
echo.
echo Статус сервисов:
echo   PostgreSQL: !PG_RUNNING! (1=OK, 0=не запущен)
echo   MySQL:      !MYSQL_RUNNING! (1=OK, 0=не запущен)
echo   Qdrant:     !QDRANT_RUNNING! (1=OK, 0=не запущен)
echo   Backend:    !BACKEND_RUNNING! (1=OK, 0=не запущен)
echo   Nginx:      !NGINX_RUNNING! (1=OK, 0=не запущен)
echo.

if !ERRORS! EQU 0 (
    if !WARNINGS! EQU 0 (
        if !SERVICES_OK! EQU !SERVICES_TOTAL! (
            echo [SUCCESS] Все сервисы запущены и работают!
            echo.
            echo Система готова к использованию:
            echo   - Обычный чат: http://localhost:8080/widget-demo.html
            echo   - A/B тестирование: http://localhost:8080/ab-test-demo.html
            echo   - API документация: http://localhost:8000/api/v1/docs
        ) else (
            echo [INFO] Основные зависимости установлены
            echo Обнаружено предупреждений: !WARNINGS!
            echo.
            echo Для запуска всех сервисов используйте:
            echo   setup_and_check.bat --auto-start
            echo.
            echo Или запустите сервисы вручную:
            echo   start_postgresql.bat  (требуются права администратора)
            echo   start_mysql.bat       (требуются права администратора)
            echo   start_backend.bat
            echo   start_nginx.bat
            echo   docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant
        )
    ) else (
        echo [WARNING] Обнаружено предупреждений: !WARNINGS!
        echo.
        echo Система может работать, но проверьте предупреждения выше.
    )
) else (
    echo [ERROR] Обнаружено ошибок: !ERRORS!
    if !WARNINGS! GTR 0 (
        echo Обнаружено предупреждений: !WARNINGS!
    )
    echo.
    echo Исправьте ошибки перед использованием проекта.
)

echo.
echo ========================================
echo.
echo Для автоматического запуска всех сервисов:
echo   setup_and_check.bat --auto-start
echo.
echo Для проверки статуса:
echo   check_services.bat
echo.
endlocal
pause

