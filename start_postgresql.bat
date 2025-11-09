@echo off
echo ========================================
echo Запуск PostgreSQL Server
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

echo Проверка статуса PostgreSQL...
sc query postgresql-12 | find "RUNNING" >nul
if %errorLevel% equ 0 (
    echo [INFO] PostgreSQL уже запущен!
) else (
    echo Запуск PostgreSQL...
    net start postgresql-12
    if %errorLevel% equ 0 (
        echo [SUCCESS] PostgreSQL успешно запущен!
    ) else (
        echo [ERROR] Не удалось запустить PostgreSQL
        echo.
        echo Возможные причины:
        echo - Служба postgresql-12 не установлена
        echo - Конфликт портов
        echo - Проблемы с конфигурацией
        echo.
        echo Проверьте службы: services.msc
        pause
        exit /b 1
    )
)

echo.
echo Проверка подключения...
timeout /t 2 /nobreak >nul
python -c "import socket; s = socket.socket(); result = s.connect_ex(('127.0.0.1', 5432)); print('[SUCCESS] PostgreSQL доступен на порту 5432' if result == 0 else '[WARNING] PostgreSQL не отвечает на порту 5432'); s.close()" 2>nul

echo.
echo PostgreSQL должен быть доступен на:
echo   - Host: 127.0.0.1
echo   - Port: 5432
echo.
pause

