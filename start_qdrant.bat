@echo off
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

echo Запуск Qdrant...
cd qdrant
start cmd /k "echo Qdrant запущен. Для остановки закройте это окно. & echo. & qdrant.exe"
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

