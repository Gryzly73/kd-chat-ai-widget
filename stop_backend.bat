@echo off
echo ========================================
echo Остановка Backend (FastAPI)
echo ========================================
echo.

REM Ищем процесс, использующий порт 8000
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    set PID=%%a
    echo Найден процесс с PID: %%a
    echo Остановка процесса...
    taskkill /PID %%a /F >nul 2>&1
    if %errorLevel% EQU 0 (
        echo [SUCCESS] Backend остановлен
    ) else (
        echo [ERROR] Не удалось остановить процесс
    )
)

REM Проверяем результат
timeout /t 1 /nobreak >nul
netstat -ano | findstr :8000 >nul 2>&1
if %errorLevel% NEQ 0 (
    echo [OK] Порт 8000 свободен
) else (
    echo [WARNING] Порт 8000 все еще занят
    echo Попробуйте остановить процесс вручную:
    netstat -ano | findstr :8000
)

echo.
pause

