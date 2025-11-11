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

REM Получаем абсолютный путь к корню проекта
set PROJECT_ROOT=%~dp0
set PROJECT_ROOT=%PROJECT_ROOT:~0,-1%

REM Проверяем наличие venv в корне проекта
if exist "%PROJECT_ROOT%\venv\Scripts\activate.bat" (
    start cmd /k "cd /d %PROJECT_ROOT% && call venv\Scripts\activate.bat && cd backend && echo Backend (FastAPI) запущен. Для остановки закройте это окно. & echo. & echo API доступен на: http://localhost:8000 & echo Документация: http://localhost:8000/api/v1/docs & echo. && python launch.py"
) else if exist "%PROJECT_ROOT%\backend\venv\Scripts\activate.bat" (
    start cmd /k "cd /d %PROJECT_ROOT%\backend && call venv\Scripts\activate.bat && echo Backend (FastAPI) запущен. Для остановки закройте это окно. & echo. & echo API доступен на: http://localhost:8000 & echo Документация: http://localhost:8000/api/v1/docs & echo. && python launch.py"
) else (
    echo [WARNING] Виртуальное окружение не найдено!
    echo          Создайте venv в корне проекта: python -m venv venv
    echo          Активируйте: venv\Scripts\activate
    echo          Установите зависимости: cd backend ^&^& pip install -r requirements.txt
    echo.
    start cmd /k "cd /d %PROJECT_ROOT%\backend && echo Backend (FastAPI) запущен. Для остановки закройте это окно. & echo. & echo API доступен на: http://localhost:8000 & echo Документация: http://localhost:8000/api/v1/docs & echo. && python launch.py"
)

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

