@echo off
setlocal enabledelayedexpansion
echo ========================================
echo Запуск Qdrant
echo ========================================
echo.

REM Проверяем наличие qdrant.exe
if not exist "qdrant\qdrant.exe" (
    echo [ERROR] Файл qdrant.exe не найден в папке qdrant\
    echo.
    echo Убедитесь, что Qdrant установлен в папке qdrant\
    echo.
    pause
    exit /b 1
)

REM Проверяем, не запущен ли уже Qdrant
curl -s http://localhost:6333/health >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [INFO] Qdrant уже запущен на http://localhost:6333
    echo        Dashboard: http://localhost:6333/dashboard
    pause
    exit /b 0
)

echo Запуск Qdrant...
cd qdrant
start cmd /k "title Qdrant Server & echo ======================================== & echo Qdrant Server & echo ======================================== & echo. & echo Qdrant запущен. Для остановки закройте это окно. & echo. & echo Qdrant доступен по адресу: & echo   - Dashboard: http://localhost:6333/dashboard & echo   - API: http://localhost:6333 & echo   - Health: http://localhost:6333/health & echo. & qdrant.exe"
cd ..

timeout /t 2 /nobreak >nul

echo.
echo [SUCCESS] Qdrant запущен в отдельном окне
echo.
echo Qdrant доступен по адресу:
echo   - Dashboard: http://localhost:6333/dashboard
echo   - API: http://localhost:6333
echo   - Health: http://localhost:6333/health
echo.
echo Для остановки закройте окно с Qdrant
echo.
pause

