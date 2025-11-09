@echo off
echo ========================================
echo Запуск Nginx (локально)
echo ========================================
echo.

REM Проверяем наличие nginx
set NGINX_PATH=
where nginx >nul 2>&1
if %errorLevel% neq 0 (
    REM Пробуем стандартные пути
    if exist "C:\nginx\nginx.exe" (
        set NGINX_PATH=C:\nginx\nginx.exe
    ) else if exist "C:\Program Files\nginx\nginx.exe" (
        set NGINX_PATH=C:\Program Files\nginx\nginx.exe
    ) else (
        echo [ERROR] Nginx не найден!
        echo.
        echo Установите Nginx для Windows:
        echo 1. Скачайте с: http://nginx.org/en/download.html
        echo 2. Распакуйте в C:\nginx
        echo 3. ИЛИ укажите путь к nginx.exe в переменной NGINX_PATH в этом скрипте
        echo.
        pause
        exit /b 1
    )
) else (
    set NGINX_PATH=nginx.exe
)

REM Проверяем, не запущен ли уже nginx
netstat -ano | findstr :8080 >nul 2>&1
if %errorLevel% EQU 0 (
    echo [WARNING] Порт 8080 уже занят!
    echo.
    echo Проверьте, не запущен ли уже nginx:
    netstat -ano | findstr :8080
    echo.
    echo Для остановки используйте: stop_nginx.bat
    echo.
    pause
    exit /b 1
)

REM Создаем папки для логов и временных файлов
if not exist "nginx\logs" mkdir nginx\logs
if not exist "nginx\temp\client_body_temp" mkdir nginx\temp\client_body_temp
if not exist "nginx\temp\proxy_temp" mkdir nginx\temp\proxy_temp
if not exist "nginx\temp\uwsgi_temp" mkdir nginx\temp\uwsgi_temp
if not exist "nginx\temp\fastcgi_temp" mkdir nginx\temp\fastcgi_temp
if not exist "nginx\temp\scgi_temp" mkdir nginx\temp\scgi_temp

REM Проверяем наличие конфигурации
if not exist "nginx\nginx.local.conf" (
    echo [ERROR] Файл nginx\nginx.local.conf не найден!
    pause
    exit /b 1
)

REM Проверяем, что frontend собран
if not exist "frontend\dist" (
    echo [WARNING] Папка frontend\dist не найдена!
    echo.
    echo Нужно собрать frontend перед запуском nginx:
    echo   cd frontend
    echo   npm run build
    echo.
    echo Продолжить без frontend? (y/n)
    set /p continue=
    if /i not "%continue%"=="y" (
        exit /b 1
    )
)

echo Запуск Nginx на порту 8080...
echo.
echo Конфигурация: nginx\nginx.local.conf
echo Логи: nginx\logs\
echo.

REM Запускаем nginx в фоне через cmd
cd nginx
cmd /c "start /B "" "" %NGINX_PATH% -p %CD% -c nginx.local.conf"
cd ..

timeout /t 2 /nobreak >nul

REM Проверяем, запустился ли nginx
netstat -ano | findstr :8080 >nul 2>&1
if %errorLevel% EQU 0 (
    echo [SUCCESS] Nginx запущен!
    echo.
    echo Nginx доступен по адресу:
    echo   - Frontend: http://localhost:8080
    echo   - Widget Demo: http://localhost:8080/widget-demo.html
    echo   - API (proxy): http://localhost:8080/api/v1
    echo   - Health: http://localhost:8080/health
    echo.
    echo Для остановки используйте: stop_nginx.bat
) else (
    echo [ERROR] Не удалось запустить Nginx
    echo.
    echo Проверьте логи: nginx\logs\error.log
    echo.
    pause
    exit /b 1
)

echo.
pause

