@echo off
chcp 65001 >nul
echo.
echo ============================================================
echo 🚀 ТЕСТИРОВАНИЕ DEEPPAVLOV МОДЕЛИ
echo ============================================================
echo Специализированная модель для русского языка
echo DeepPavlov/rubert-base-cased-sentence
echo ============================================================
echo.

:menu
echo 📋 МЕНЮ ВЫБОРА:
echo 1. 🧪 Тестирование модели (без Qdrant)
echo 2. 🗄️ Генерация векторной базы
echo 3. 🔍 Поиск по векторной базе
echo 4. 🎯 Быстрый тест поиска
echo 5. 📊 Полное тестирование
echo 6. 🚪 Выход
echo.
set /p choice="Выберите опцию (1-6): "

if "%choice%"=="1" goto test_model
if "%choice%"=="2" goto generate_vectors
if "%choice%"=="3" goto search_vectors
if "%choice%"=="4" goto quick_test
if "%choice%"=="5" goto full_test
if "%choice%"=="6" goto exit
echo ❌ Неверный выбор, попробуйте снова
goto menu

:test_model
echo.
echo ============================================================
echo 🧪 ТЕСТИРОВАНИЕ МОДЕЛИ
echo ============================================================
python scripts/test_vb/test_deep_pavlov_model.py
pause
goto menu

:generate_vectors
echo.
echo ============================================================
echo 🗄️ ГЕНЕРАЦИЯ ВЕКТОРНОЙ БАЗЫ
echo ============================================================
python scripts/test_vb/generate_deep_pavlov_vectors.py
pause
goto menu

:search_vectors
echo.
echo ============================================================
echo 🔍 ПОИСК ПО ВЕКТОРНОЙ БАЗЕ
echo ============================================================
set /p query="Введите поисковый запрос: "
if "%query%"=="" (
    echo ❌ Пустой запрос
    pause
    goto menu
)
set /p limit="Количество результатов (по умолчанию 5): "
if "%limit%"=="" set limit=5
set /p threshold="Минимальный порог релевантности (по умолчанию 0.0): "
if "%threshold%"=="" set threshold=0.0
set /p save="Сохранить результаты в файл? (y/n): "
if /i "%save%"=="y" (
    python scripts/test_vb/search_deep_pavlov_vectors.py "%query%" --limit %limit% --score-threshold %threshold% --save-results
) else (
    python scripts/test_vb/search_deep_pavlov_vectors.py "%query%" --limit %limit% --score-threshold %threshold%
)
pause
goto menu

:quick_test
echo.
echo ============================================================
echo 🎯 БЫСТРЫЙ ТЕСТ ПОИСКА
echo ============================================================
echo Тестируем запросы: кот, погода, машина, солнце, привет
echo.
python scripts/test_vb/search_deep_pavlov_vectors.py "кот" --limit 3
echo.
python scripts/test_vb/search_deep_pavlov_vectors.py "погода" --limit 3
echo.
python scripts/test_vb/search_deep_pavlov_vectors.py "машина" --limit 3
echo.
python scripts/test_vb/search_deep_pavlov_vectors.py "солнце" --limit 3
echo.
python scripts/test_vb/search_deep_pavlov_vectors.py "привет" --limit 3
pause
goto menu

:full_test
echo.
echo ============================================================
echo 📊 ПОЛНОЕ ТЕСТИРОВАНИЕ
echo ============================================================
echo Этап 1: Тестирование модели
python scripts/test_vb/test_deep_pavlov_model.py
echo.
echo Этап 2: Генерация векторной базы
python scripts/test_vb/generate_deep_pavlov_vectors.py
echo.
echo Этап 3: Тестирование поиска
python scripts/test_vb/search_deep_pavlov_vectors.py "кот" --save-results
python scripts/test_vb/search_deep_pavlov_vectors.py "погода" --save-results
python scripts/test_vb/search_deep_pavlov_vectors.py "машина" --save-results
echo.
echo ✅ Полное тестирование завершено!
pause
goto menu

:exit
echo.
echo 👋 До свидания!
pause
