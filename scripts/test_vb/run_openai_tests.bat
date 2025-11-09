@echo off
REM Быстрый запуск тестов OpenAI Embeddings для Windows

echo ================================================
echo ТЕСТИРОВАНИЕ OPENAI EMBEDDINGS
echo ================================================
echo text-embedding-ada-002
echo ================================================

REM Проверяем наличие Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ОШИБКА: Python не найден в PATH
    pause
    exit /b 1
)

REM Проверяем наличие .env файла
if not exist ".env" (
    echo ОШИБКА: Файл .env не найден
    echo Создайте файл .env с переменной OPENAI_API_KEY
    pause
    exit /b 1
)

echo.
echo Выберите действие:
echo 1. Тест модели
echo 2. Генерация векторов
echo 3. Поиск (интерактивный)
echo 4. Быстрый тест
echo 5. Интерактивный режим
echo 0. Выход
echo.

set /p choice="Введите номер (0-5): "

if "%choice%"=="1" (
    echo.
    echo Запуск теста модели...
    python scripts/test_vb/test_openai_model.py
    goto end
)

if "%choice%"=="2" (
    echo.
    echo Запуск генерации векторов...
    python scripts/test_vb/generate_openai_vectors.py
    goto end
)

if "%choice%"=="3" (
    echo.
    echo Запуск интерактивного поиска...
    python scripts/test_vb/search_openai_vectors.py
    goto end
)

if "%choice%"=="4" (
    echo.
    echo Запуск быстрого теста...
    python scripts/test_vb/quick_openai.py quick
    goto end
)

if "%choice%"=="5" (
    echo.
    echo Запуск интерактивного режима...
    python scripts/test_vb/run_openai_tests.py
    goto end
)

if "%choice%"=="0" (
    echo До свидания!
    goto end
)

echo Неверный выбор!

:end
echo.
pause
