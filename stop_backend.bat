@echo off
setlocal enabledelayedexpansion
echo ========================================
echo Остановка Backend (FastAPI)
echo ========================================
echo.

set FOUND_PROCESS=0
set KILLED_COUNT=0

REM Ищем все процессы, использующие порт 8000
echo Поиск процессов на порту 8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    set PID=%%a
    set FOUND_PROCESS=1
    echo.
    echo Найден процесс с PID: !PID!
    echo Остановка процесса...
    
    REM Пробуем остановить процесс
    taskkill /PID !PID! /F >nul 2>&1
    if !errorLevel! EQU 0 (
        echo [SUCCESS] Процесс !PID! остановлен
        set /a KILLED_COUNT+=1
    ) else (
        echo [WARNING] Не удалось остановить процесс !PID!
        echo          Возможно, требуются права администратора
        REM Пробуем еще раз с выводом ошибки
        taskkill /PID !PID! /F
    )
)

REM Если процессов не найдено
if !FOUND_PROCESS! EQU 0 (
    echo [INFO] Процессы на порту 8000 не найдены
    echo        Backend, вероятно, не запущен
)

REM Ждем немного для освобождения порта
if !KILLED_COUNT! GTR 0 (
    echo.
    echo Ожидание освобождения порта...
    timeout /t 2 /nobreak >nul
)

REM Проверяем результат
echo.
echo Проверка порта 8000...
netstat -ano | findstr :8000 | findstr LISTENING >nul 2>&1
if !errorLevel! NEQ 0 (
    echo [OK] Порт 8000 свободен
    echo [SUCCESS] Backend успешно остановлен
) else (
    echo [WARNING] Порт 8000 все еще занят
    echo.
    echo Оставшиеся процессы на порту 8000:
    netstat -ano | findstr :8000 | findstr LISTENING
    echo.
    echo Попробуйте остановить процесс вручную:
    echo   taskkill /PID <PID> /F
    echo.
    echo Или запустите скрипт от имени администратора
)

echo.
endlocal
pause

