@echo off
echo ========================================
echo Запуск всех сервисов для проекта YandexGPT
echo ========================================
echo.

REM Проверяем права администратора для MySQL
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [WARNING] Для запуска MySQL могут потребоваться права администратора
    echo.
)

echo [1/2] Запуск MySQL...
call start_mysql.bat
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Не удалось запустить MySQL
    echo.
    echo Возможные причины:
    echo - Требуются права администратора
    echo - Служба MySQL91 не установлена
    echo - Порт 3306 уже занят
    echo.
    pause
    exit /b 1
)

echo.
echo [2/2] Запуск Qdrant...
if not exist "qdrant\qdrant.exe" (
    echo [ERROR] Файл qdrant.exe не найден в папке qdrant\
    echo.
    pause
    exit /b 1
)

cd qdrant
start cmd /k "echo Qdrant запущен. Для остановки закройте это окно. & echo. & qdrant.exe"
cd ..
timeout /t 3 /nobreak >nul

echo.
echo ========================================
echo Все сервисы запущены!
echo ========================================
echo.
echo MySQL: localhost:3306
echo Qdrant: http://localhost:6333
echo.
echo Проверьте работу сервисов:
echo   - Qdrant Dashboard: http://localhost:6333/dashboard
echo   - MySQL: проверьте подключение через Python
echo.
echo Для проверки всех сервисов запустите: check_services.bat
echo.
pause

