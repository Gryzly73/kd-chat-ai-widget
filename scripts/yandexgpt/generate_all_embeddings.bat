@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
echo ========================================
echo Генерация всех эмбеддингов для проекта YandexGPT
echo ========================================
echo.

REM Проверка подключений перед запуском
echo [ПРОВЕРКА] Проверка необходимых подключений...
echo.

REM Проверка Qdrant
echo [ПРОВЕРКА] Qdrant...
curl -s http://localhost:6333/health >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Qdrant не доступен на http://localhost:6333
    echo            Запустите: start_qdrant.bat
    echo            Продолжаем выполнение - скрипты проверят подключение сами
) else (
    echo [OK] Qdrant доступен на http://localhost:6333
)

REM Проверка MySQL
echo [ПРОВЕРКА] MySQL...
python -c "import sys; import pymysql; conn = pymysql.connect(host='localhost', port=3306, user='root', password='kultura_password', database='kultura'); conn.close(); sys.exit(0)" >nul 2>&1
if errorlevel 1 (
    echo [WARNING] MySQL не доступен на localhost:3306
    echo            Запустите: start_mysql.bat (от имени администратора)
    echo            Продолжаем выполнение - скрипты проверят подключение сами
) else (
    echo [OK] MySQL доступен на localhost:3306
)

REM Проверка наличия файла extracted_characteristics
echo [ПРОВЕРКА] Файл extracted_characteristics...
python -c "from pathlib import Path; import sys; results_dir = Path('scripts/results'); files = list(results_dir.glob('extracted_characteristics_*.json')) + ([results_dir / 'extracted_characteristics_cache.json'] if (results_dir / 'extracted_characteristics_cache.json').exists() else []); sys.exit(0 if files else 1)" >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Файл extracted_characteristics не найден в scripts/results/
    echo            Сначала выполните извлечение характеристик:
    echo            python -m scripts.yandexgpt.extraction.extract_product_characteristics
    echo            Продолжаем выполнение - скрипты найдут файл автоматически
) else (
    echo [OK] Найден файл extracted_characteristics в scripts/results/
)

echo.
echo ========================================
echo Запуск генерации эмбеддингов...
echo ========================================
echo.

set ERRORS=0

echo ========================================
echo [1/3] Генерация эмбеддингов: name_category
echo Коллекция: product_embeddings_name_category
echo ========================================
python -m scripts.yandexgpt.embeddings.generate_embeddings_name_category
if errorlevel 1 (
    echo [ERROR] Ошибка при генерации эмбеддингов name_category
    set /a ERRORS+=1
) else (
    echo.
    echo [OK] Коллекция product_embeddings_name_category успешно создана!
)

echo.
echo ========================================
echo [2/3] Генерация эмбеддингов: extended
echo Коллекция: product_embeddings_extended
echo ========================================
python -m scripts.yandexgpt.embeddings.generate_embeddings_extended
if errorlevel 1 (
    echo [ERROR] Ошибка при генерации эмбеддингов extended
    set /a ERRORS+=1
) else (
    echo.
    echo [OK] Коллекция product_embeddings_extended успешно создана!
)

echo.
echo ========================================
echo [3/3] Генерация эмбеддингов: comprehensive
echo Коллекция: product_embeddings_comprehensive
echo ========================================
python -m scripts.yandexgpt.embeddings.generate_embeddings_comprehensive
if errorlevel 1 (
    echo [ERROR] Ошибка при генерации эмбеддингов comprehensive
    set /a ERRORS+=1
) else (
    echo.
    echo [OK] Коллекция product_embeddings_comprehensive успешно создана!
)

echo.
echo ========================================
if !ERRORS! EQU 0 (
    echo Все эмбеддинги успешно сгенерированы!
    echo.
    echo Доступные коллекции в Qdrant:
    echo   - product_embeddings_name_category
    echo   - product_embeddings_extended
    echo   - product_embeddings_comprehensive
    echo.
    echo Для просмотра коллекций используйте:
    echo   python -m scripts.yandexgpt.database.list_collections
) else (
    echo Обнаружено ошибок: !ERRORS!
    echo.
    echo Проверьте логи выше для диагностики проблем.
)
echo ========================================
echo.
endlocal
pause
