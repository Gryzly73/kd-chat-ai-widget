@echo off
echo ========================================
echo Запуск Backend (FastAPI)
echo ========================================
echo.

REM Проверяем, не запущен ли уже backend
netstat -ano | findstr :8000 >nul 2>&1
if %errorLevel% EQU 0 (
    echo [WARNING] Порт 8000 уже занят!
    echo.
    echo Проверьте, не запущен ли уже backend:
    netstat -ano | findstr :8000
    echo.
    echo Для остановки используйте: stop_backend.bat
    echo.
    pause
    exit /b 1
)

echo Запуск Backend на http://localhost:8000...
echo.
echo Backend будет запущен в отдельном окне.
echo Для остановки закройте окно с Backend или используйте: stop_backend.bat
echo.

cd backend
start cmd /k "echo Backend (FastAPI) запущен. Для остановки закройте это окно. & echo. & echo API доступен на: http://localhost:8000 & echo Документация: http://localhost:8000/api/v1/docs & echo. & python launch.py"
cd ..

timeout /t 3 /nobreak >nul

echo.
echo [SUCCESS] Backend запущен в отдельном окне
echo.
echo Backend доступен по адресу:
echo   - API: http://localhost:8000
echo   - Health: http://localhost:8000/health
echo   - Docs: http://localhost:8000/api/v1/docs
echo.
echo Для остановки закройте окно с Backend
echo.

