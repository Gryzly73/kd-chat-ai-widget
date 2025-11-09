@echo off
REM Скрипт для запуска nginx в фоне
REM Вызывается из start_nginx.bat

cd /d "%~dp0"
"C:\nginx\nginx.exe" -p "%CD%" -c nginx.local.conf

