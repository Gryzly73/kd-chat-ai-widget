@echo off
echo ========================================
echo Запуск MySQL Server 9.1
echo ========================================
echo.

REM Проверяем права администратора
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [ОШИБКА] Требуются права администратора!
    echo.
    echo Запустите этот файл от имени администратора:
    echo 1. Правый клик на файле
    echo 2. "Запуск от имени администратора"
    echo.
    pause
    exit /b 1
)

echo Проверка статуса MySQL91...
sc query MySQL91 | find "RUNNING" >nul
if %errorLevel% equ 0 (
    echo [INFO] MySQL уже запущен!
) else (
    echo Запуск MySQL91...
    net start MySQL91
    if %errorLevel% equ 0 (
        echo [SUCCESS] MySQL успешно запущен!
    ) else (
        echo [ERROR] Не удалось запустить MySQL
        echo.
        echo Возможные причины:
        echo - Служба MySQL91 не установлена
        echo - Конфликт портов
        echo - Проблемы с конфигурацией
        pause
        exit /b 1
    )
)

echo.
echo Проверка подключения...
timeout /t 2 /nobreak >nul
python -c "import pymysql; pymysql.connect(host='localhost', port=3306, user='root', password='kultura_password', database='kultura'); print('[SUCCESS] Подключение к MySQL работает!')" 2>nul
if %errorLevel% neq 0 (
    echo [WARNING] Не удалось подключиться к MySQL
    echo Проверьте настройки в .env файле
)

echo.
pause

