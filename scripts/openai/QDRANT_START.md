# 🚀 Запуск Qdrant без Docker

## Вариант 1: Прямой запуск бинарника (Windows)

### 1. Скачать Qdrant
Скачайте последнюю версию Qdrant для Windows:  
https://github.com/qdrant/qdrant/releases

Выберите файл `qdrant-x.x.x-windows-amd64.exe` или `qdrant-x.x.x-windows-amd64.zip`

### 2. Распаковать и запустить

Если `.zip` - распакуйте и найдите `qdrant.exe`  
Если `.exe` - можно запустить напрямую

### 3. Запуск

```powershell
# Перейдите в папку с qdrant.exe
cd путь\к\qdrant

# Запустите Qdrant
.\qdrant.exe

# Или с указанием конфигурации
.\qdrant.exe --config-path config.yaml
```

### 4. Проверка
Откройте браузер: http://localhost:6333/dashboard

---

## Вариант 2: Через Chocolatey (Windows)

```powershell
# Установите Chocolatey (если не установлен)
Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# Установите Qdrant
choco install qdrant

# Запустите
qdrant
```

---

## Вариант 3: Через cargo (если установлен Rust)

```powershell
# Установите через cargo
cargo install qdrant

# Запустите
qdrant
```

---

## Вариант 4: Готовый batch-файл для Windows

Создайте файл `start_qdrant.bat` в корне проекта:

```batch
@echo off
echo Запуск Qdrant...
echo.

REM Проверяем наличие qdrant.exe
if exist "C:\qdrant\qdrant.exe" (
    cd C:\qdrant
    start cmd /k qdrant.exe
    echo Qdrant запущен на http://localhost:6333
) else if exist "%USERPROFILE%\qdrant\qdrant.exe" (
    cd %USERPROFILE%\qdrant
    start cmd /k qdrant.exe
    echo Qdrant запущен на http://localhost:6333
) else (
    echo Ошибка: qdrant.exe не найден
    echo Установите Qdrant: https://github.com/qdrant/qdrant/releases
    pause
)

pause
```

---

## Вариант 5: Docker (если другие варианты не подходят)

Если у вас установлен Docker Desktop:

```bash
docker run -d -p 6333:6333 -p 6334:6334 -v qdrant_storage:/qdrant/storage:z --name qdrant qdrant/qdrant
```

---

## 🎯 Рекомендуемый вариант для Windows

**Самый простой способ:**

1. Скачайте бинарник: https://github.com/qdrant/qdrant/releases/latest
2. Распакуйте в `C:\qdrant\`
3. Создайте ярлык для запуска или запускайте из командной строки:

```powershell
C:\qdrant\qdrant.exe
```

### Проверка запуска

После запуска откройте в браузере:
- **Dashboard:** http://localhost:6333/dashboard
- **Health check:** http://localhost:6333/health
- **Collections:** http://localhost:6333/collections

---

## 📝 Примечания

- Порт по умолчанию: **6333**
- Config файл (опционально): создайте `config.yaml` рядом с бинарником
- Данные хранятся в папке `storage` рядом с бинарником
- Для остановки: Ctrl+C или закройте окно командной строки

---

## 🔗 Полезные ссылки

- Официальная документация: https://qdrant.tech/documentation/
- GitHub releases: https://github.com/qdrant/qdrant/releases
- Configuration: https://qdrant.tech/documentation/guides/configuration/

