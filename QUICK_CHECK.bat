@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
echo ========================================
echo Быстрая проверка статуса сервисов
echo ========================================
echo.

set SERVICES_OK=0
set SERVICES_TOTAL=5

echo [1/5] PostgreSQL...
sc query postgresql-12 | find "RUNNING" >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] PostgreSQL запущен
    set /a SERVICES_OK+=1
) else (
    echo [ ] PostgreSQL не запущен
    echo     Запуск: start_postgresql.bat (от администратора)
)

echo.
echo [2/5] MySQL...
sc query MySQL91 | find "RUNNING" >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] MySQL запущен
    set /a SERVICES_OK+=1
) else (
    echo [ ] MySQL не запущен
    echo     Запуск: start_mysql.bat (от администратора)
)

echo.
echo [3/5] Qdrant...
curl -s http://localhost:6333/health >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Qdrant работает
    set /a SERVICES_OK+=1
) else (
    echo [ ] Qdrant не запущен
    echo     Запуск: docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant
)

echo.
echo [4/5] Backend...
netstat -ano | findstr :8000 >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Backend работает
    set /a SERVICES_OK+=1
) else (
    echo [ ] Backend не запущен
    echo     Запуск: start_backend.bat
)

echo.
echo [5/5] Nginx...
netstat -ano | findstr :8080 >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Nginx работает
    set /a SERVICES_OK+=1
) else (
    echo [ ] Nginx не запущен
    echo     Запуск: start_nginx.bat
)

echo.
echo ========================================
echo Статус: !SERVICES_OK! из !SERVICES_TOTAL! сервисов запущено
echo ========================================
echo.
if !SERVICES_OK! EQU !SERVICES_TOTAL! (
    echo [SUCCESS] Все сервисы работают!
    echo.
    echo Доступные URL:
    echo   - Widget Demo: http://localhost:8080/widget-demo.html
    echo   - A/B Test: http://localhost:8080/ab-test-demo.html
    echo   - API Docs: http://localhost:8000/api/v1/docs
) else (
    echo Для запуска всех сервисов:
    echo   setup_and_check.bat --auto-start
)
echo.
endlocal
pause

