# 🔄 Инструкция по остановке и перезапуску проекта (без Docker)

## ⚠️ Важно: Синтаксис для PowerShell

В PowerShell нужно использовать `.\` перед именем скрипта:

```powershell
.\stop_backend.bat
.\start_backend.bat
```

Или можно использовать полный путь:
```powershell
.\stop_backend.bat
```

---

## 🛑 Остановка проекта

### 1. Остановить Backend

**В PowerShell:**
```powershell
.\stop_backend.bat
```

**В CMD (Command Prompt):**
```cmd
stop_backend.bat
```

### 2. Остановить Nginx (опционально)

**В PowerShell:**
```powershell
.\stop_nginx.bat
```

**В CMD:**
```cmd
stop_nginx.bat
```

### 3. Остановить базы данных (если нужно)

Обычно базы данных не требуют остановки при изменении кода Backend.

**PostgreSQL:**
```cmd
net stop postgresql-12
```
*(Требуются права администратора)*

**MySQL:**
```cmd
net stop MySQL91
```
*(Требуются права администратора)*

**Qdrant:**
```bash
docker stop qdrant
```

---

## ▶️ Перезапуск проекта

### 1. Проверить статус сервисов

**В PowerShell:**
```powershell
.\QUICK_CHECK.bat
```

**В CMD:**
```cmd
QUICK_CHECK.bat
```

### 2. Запустить Backend

**В PowerShell:**
```powershell
.\start_backend.bat
```

**В CMD:**
```cmd
start_backend.bat
```

Backend откроется в отдельном окне.

### 3. Запустить Nginx (если нужен)

**В PowerShell:**
```powershell
.\start_nginx.bat
```

**В CMD:**
```cmd
start_nginx.bat
```

### 4. Проверить, что все работает

**В PowerShell:**
```powershell
.\QUICK_CHECK.bat
```

**В CMD:**
```cmd
QUICK_CHECK.bat
```

---

## ⚡ Быстрый перезапуск Backend (только код)

Если вы изменили только код Backend:

### В PowerShell:
```powershell
# 1. Остановить
.\stop_backend.bat

# 2. Подождать 2-3 секунды (пока порт освободится)

# 3. Запустить
.\start_backend.bat
```

### В CMD:
```cmd
# 1. Остановить
stop_backend.bat

# 2. Подождать 2-3 секунды

# 3. Запустить
start_backend.bat
```

---

## 🔄 Полный перезапуск всех сервисов

Если нужно перезапустить все:

### В PowerShell:
```powershell
# 1. Остановить
.\stop_backend.bat
.\stop_nginx.bat

# 2. Запустить
.\start_backend.bat
.\start_nginx.bat

# 3. Проверить
.\QUICK_CHECK.bat
```

### В CMD:
```cmd
# 1. Остановить
stop_backend.bat
stop_nginx.bat

# 2. Запустить
start_backend.bat
start_nginx.bat

# 3. Проверить
QUICK_CHECK.bat
```

---

## 📝 Альтернативный способ (прямой запуск в PowerShell)

Если скрипты не работают, можно запустить Backend напрямую:

```powershell
# Перейти в папку backend
cd backend

# Активировать виртуальное окружение (если нужно)
.\venv\Scripts\Activate.ps1

# Запустить Backend
python launch.py
```

Для остановки нажмите `Ctrl+C` в окне терминала.

---

## ✅ После перезапуска

Откройте в браузере:
- **A/B тестирование**: `http://localhost:8080/ab-test-demo.html`
- **Обычный чат**: `http://localhost:8080/widget-demo.html`
- **API документация**: `http://localhost:8000/api/v1/docs`

---

## 🔍 Проверка статуса

Всегда можно проверить статус всех сервисов:

**В PowerShell:**
```powershell
.\QUICK_CHECK.bat
```

**В CMD:**
```cmd
QUICK_CHECK.bat
```

Или более подробная проверка:
```powershell
.\check_services.bat
```

