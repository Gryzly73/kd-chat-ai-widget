@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
echo ========================================
echo Проверка Docker сервисов проекта
echo ========================================
echo.

set ERRORS=0
set WARNINGS=0

echo [1/5] Проверка Docker...
docker --version >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Docker установлен
    docker --version
) else (
    echo [ERROR] Docker не установлен или не доступен
    echo          Установите Docker Desktop: https://www.docker.com/products/docker-desktop
    set /a ERRORS+=1
    goto :summary
)
ver >nul

echo.
echo [2/5] Проверка Docker Compose...
docker-compose --version >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Docker Compose установлен
    docker-compose --version
) else (
    echo [WARNING] Docker Compose не найден
    echo           Попробуйте: docker compose (без дефиса)
    set /a WARNINGS+=1
)
ver >nul

echo.
echo [3/5] Проверка запущенных контейнеров...
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | findstr /C:"chat_" /C:"qdrant" >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Найдены контейнеры проекта:
    docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | findstr /C:"chat_" /C:"qdrant"
) else (
    echo [WARNING] Контейнеры проекта не запущены
    echo           Запустите: docker-compose up -d
    set /a WARNINGS+=1
)
ver >nul

echo.
echo [4/5] Проверка здоровья сервисов...
docker-compose ps 2>nul | findstr /C:"Up" >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Сервисы запущены:
    docker-compose ps --format "table {{.Name}}\t{{.Status}}"
) else (
    echo [WARNING] Не удалось проверить статус через docker-compose
    echo           Убедитесь, что вы находитесь в корне проекта
    set /a WARNINGS+=1
)
ver >nul

echo.
echo [5/5] Проверка доступности сервисов...
echo.
echo Проверка Backend...
curl -s http://localhost:8000/api/v1/health >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Backend доступен: http://localhost:8000
) else (
    echo [ERROR] Backend не доступен: http://localhost:8000
    set /a ERRORS+=1
)
ver >nul

echo Проверка Frontend...
curl -s http://localhost:8080/health >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Frontend доступен: http://localhost:8080
) else (
    echo [WARNING] Frontend не доступен: http://localhost:8080
    set /a WARNINGS+=1
)
ver >nul

echo Проверка Qdrant...
curl -s http://localhost:6333/health >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo [OK] Qdrant доступен: http://localhost:6333
) else (
    echo [WARNING] Qdrant не доступен: http://localhost:6333
    set /a WARNINGS+=1
)
ver >nul

:summary
echo.
echo ========================================
echo ИТОГОВЫЙ СТАТУС
echo ========================================
if !ERRORS! EQU 0 (
    if !WARNINGS! EQU 0 (
        echo [SUCCESS] Все Docker сервисы работают!
        echo.
        echo Доступные URL:
        echo   - Frontend: http://localhost:8080
        echo   - Backend API: http://localhost:8000/api/v1
        echo   - API Docs: http://localhost:8000/api/v1/docs
        echo   - Widget Demo: http://localhost:8080/widget-demo.html
        echo   - A/B Test: http://localhost:8080/ab-test-demo.html
        echo   - Qdrant: http://localhost:6333
    ) else (
        echo [WARNING] Основные сервисы работают
        echo Обнаружено предупреждений: !WARNINGS!
    )
) else (
    echo [ERROR] Обнаружено ошибок: !ERRORS!
    echo.
    echo Команды для управления:
    echo   docker-compose up -d        (запуск всех сервисов)
    echo   docker-compose down         (остановка всех сервисов)
    echo   docker-compose logs -f      (просмотр логов)
    echo   docker-compose ps           (статус контейнеров)
)
echo ========================================
echo.
endlocal
pause

