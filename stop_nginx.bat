@echo off
echo ========================================
echo Остановка Nginx
echo ========================================
echo.

REM Ищем процесс nginx
tasklist /FI "IMAGENAME eq nginx.exe" 2>nul | find /I "nginx.exe" >nul
if %errorLevel% neq 0 (
    echo [INFO] Nginx не запущен
    pause
    exit /b 0
)

echo Остановка Nginx...
set NGINX_PATH=
where nginx >nul 2>&1
if %errorLevel% neq 0 (
    if exist "C:\nginx\nginx.exe" (
        set NGINX_PATH=C:\nginx\nginx.exe
    ) else if exist "C:\Program Files\nginx\nginx.exe" (
        set NGINX_PATH=C:\Program Files\nginx\nginx.exe
    ) else (
        echo [ERROR] Nginx не найден для остановки
        pause
        exit /b 1
    )
) else (
    set NGINX_PATH=nginx.exe
)
"%NGINX_PATH%" -s quit

timeout /t 2 /nobreak >nul

REM Проверяем результат
tasklist /FI "IMAGENAME eq nginx.exe" 2>nul | find /I "nginx.exe" >nul
if %errorLevel% neq 0 (
    echo [SUCCESS] Nginx остановлен
) else (
    echo [WARNING] Nginx все еще запущен, принудительная остановка...
    taskkill /F /IM nginx.exe >nul 2>&1
    timeout /t 1 /nobreak >nul
    tasklist /FI "IMAGENAME eq nginx.exe" 2>nul | find /I "nginx.exe" >nul
    if %errorLevel% neq 0 (
        echo [SUCCESS] Nginx остановлен принудительно
    ) else (
        echo [ERROR] Не удалось остановить Nginx
    )
)

echo.
pause

