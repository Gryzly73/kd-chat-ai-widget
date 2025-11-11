@echo off
echo ========================================
echo Запуск простого HTTP сервера для Frontend
echo ========================================
echo.

REM Проверяем Python
python --version >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] Python не найден!
    echo.
    echo Установите Python или используйте другой способ запуска.
    pause
    exit /b 1
)

echo Запуск HTTP сервера на порту 3000...
echo.
echo Frontend будет доступен по адресу:
echo   - http://localhost:3000/widget-demo.html
echo   - http://localhost:3000/ab-test-demo.html
echo.
echo Для остановки нажмите Ctrl+C
echo.

cd frontend
python -m http.server 3000

