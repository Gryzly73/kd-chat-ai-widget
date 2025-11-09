@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
echo ========================================
echo Запуск проекта Chat AI Widget (без Docker)
echo ========================================
echo.

set ERRORS=0

REM Проверяем, не запущены ли уже сервисы
echo [ПРОВЕРКА] Проверка запущенных сервисов...
netstat -ano | findstr ":8000.*LISTENING" >nul 2>&1
if %errorLevel% EQU 0 (
    echo [INFO] Backend уже запущен на порту 8000
    set BACKEND_RUNNING=1
) else (
    set BACKEND_RUNNING=0
)

netstat -ano | findstr ":8080.*LISTENING" >nul 2>&1
if %errorLevel% EQU 0 (
    echo [INFO] Nginx уже запущен на порту 8080
    set NGINX_RUNNING=1
) else (
    set NGINX_RUNNING=0
)

echo.

REM Запуск PostgreSQL
echo [1/5] PostgreSQL...
sc query postgresql-12 | find "RUNNING" >nul 2>&1
if %errorLevel% EQU 0 (
    echo [OK] PostgreSQL уже запущен
) else (
    echo [ЗАПУСК] Запуск PostgreSQL...
    echo         Требуются права администратора!
    call start_postgresql.bat
    if %errorLevel% NEQ 0 (
        echo [ERROR] Не удалось запустить PostgreSQL
        set /a ERRORS+=1
    )
)
echo.

REM Запуск MySQL
echo [2/5] MySQL...
python -c "import pymysql; pymysql.connect(host='localhost', port=3306, user='root', password='kultura_password', database='kultura')" >nul 2>&1
if %errorLevel% EQU 0 (
    echo [OK] MySQL уже запущен
) else (
    echo [ЗАПУСК] Запуск MySQL...
    echo         Требуются права администратора!
    call start_mysql.bat
    if %errorLevel% NEQ 0 (
        echo [WARNING] Не удалось запустить MySQL (может быть не критично)
    )
)
echo.

REM Запуск Backend
echo [3/5] Backend (FastAPI)...
if !BACKEND_RUNNING! EQU 0 (
    echo [ЗАПУСК] Запуск Backend на порту 8000...
    cd backend
    start cmd /k "echo Backend (FastAPI) запущен. Для остановки закройте это окно. & echo. & echo API: http://localhost:8000 & echo Docs: http://localhost:8000/api/v1/docs & echo. & python launch.py"
    cd ..
    timeout /t 3 /nobreak >nul
    
    REM Проверяем запуск
    netstat -ano | findstr ":8000.*LISTENING" >nul 2>&1
    if %errorLevel% EQU 0 (
        echo [OK] Backend запущен на http://localhost:8000
    ) else (
        echo [ERROR] Не удалось запустить Backend
        set /a ERRORS+=1
    )
) else (
    echo [OK] Backend уже запущен
)
echo.

REM Запуск Nginx (опционально)
echo [4/5] Nginx (опционально)...
if !NGINX_RUNNING! EQU 0 (
    echo [ЗАПУСК] Запуск Nginx на порту 8080...
    cd nginx
    C:\nginx\nginx.exe -p %CD% -c nginx.local.conf
    cd ..
    timeout /t 2 /nobreak >nul
    
    REM Проверяем запуск
    curl -s http://localhost:8080/health >nul 2>&1
    if %errorLevel% EQU 0 (
        echo [OK] Nginx запущен на http://localhost:8080
    ) else (
        echo [WARNING] Nginx не запустился (можно использовать прямой доступ к Backend)
    )
) else (
    echo [OK] Nginx уже запущен
)
echo.

REM Проверка Qdrant (опционально)
echo [5/5] Qdrant (опционально, для поиска товаров)...
curl -s http://localhost:6333/health >nul 2>&1
if %errorLevel% EQU 0 (
    echo [OK] Qdrant уже запущен
) else (
    echo [INFO] Qdrant не запущен (опционально, для расширенных функций)
    echo         Запустите: start_qdrant.bat
)
echo.

echo ========================================
if !ERRORS! EQU 0 (
    echo [SUCCESS] Проект запущен!
    echo.
    echo Доступные URL:
    echo   - Backend API: http://localhost:8000
    echo   - Swagger Docs: http://localhost:8000/api/v1/docs
    echo   - Health Check: http://localhost:8000/health
    if !NGINX_RUNNING! EQU 1 (
        echo   - Frontend (через Nginx): http://localhost:8080
        echo   - Widget Demo: http://localhost:8080/widget-demo.html
    ) else (
        echo   - Frontend: запустите отдельно или используйте прямой доступ к Backend
    )
    echo.
    echo Для проверки всех сервисов: check_services.bat
) else (
    echo [WARNING] Проект запущен с ошибками: !ERRORS!
    echo           Проверьте логи и запустите проблемные сервисы вручную
)
echo ========================================
echo.
endlocal
pause

