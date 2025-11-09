# 🚀 Установка и запуск Nginx для локальной разработки

## 📋 Предварительные требования

1. **Nginx для Windows** - должен быть установлен
2. **Frontend собран** - нужно собрать виджет перед запуском nginx
3. **Backend запущен** - должен работать на порту 8000

---

## 🔧 Установка Nginx

### Вариант 1: Скачать готовую версию (рекомендуется)

1. Скачайте Nginx для Windows: http://nginx.org/en/download.html
2. Распакуйте архив (например, в `C:\nginx`)
3. Добавьте путь к nginx.exe в переменную PATH:
   - Откройте "Переменные среды" (Environment Variables)
   - Добавьте `C:\nginx` в PATH
   - ИЛИ используйте полный путь в скрипте

### Вариант 2: Через Chocolatey

```powershell
choco install nginx
```

---

## 📦 Подготовка Frontend

Перед запуском nginx нужно собрать frontend:

```bash
cd frontend
npm install
npm run build:widget
```

Это создаст файлы в `frontend/dist/`, которые будет раздавать nginx.

---

## 🚀 Запуск Nginx

### Автоматический запуск (рекомендуется):

```bash
.\start_nginx.bat
```

Скрипт:
- Проверит наличие nginx
- Проверит, свободен ли порт 8080
- Запустит nginx с локальной конфигурацией
- Покажет статус

### Ручной запуск:

```bash
cd nginx
nginx.exe -p "%CD%" -c nginx.local.conf
```

---

## 🛑 Остановка Nginx

### Автоматическая остановка:

```bash
.\stop_nginx.bat
```

### Ручная остановка:

```bash
nginx.exe -s quit
```

Или принудительно:
```bash
taskkill /F /IM nginx.exe
```

---

## ✅ Проверка работы

После запуска nginx будет доступен:

- **Frontend**: http://localhost:8080
- **Widget Demo**: http://localhost:8080/widget-demo.html
- **API (через proxy)**: http://localhost:8080/api/v1
- **Health Check**: http://localhost:8080/health
- **Swagger**: http://localhost:8080/api/v1/docs

---

## 🔍 Устранение проблем

### Порт 8080 занят

```bash
# Проверьте, что занимает порт
netstat -ano | findstr :8080

# Остановите процесс или измените порт в nginx.local.conf
```

### Nginx не запускается

1. Проверьте логи: `nginx\logs\error.log`
2. Убедитесь, что backend работает на порту 8000
3. Проверьте синтаксис конфигурации:
   ```bash
   nginx.exe -t -p "%CD%" -c nginx.local.conf
   ```

### Frontend не загружается

1. Убедитесь, что frontend собран: `frontend\dist` существует
2. Проверьте пути в `nginx.local.conf`
3. Проверьте логи nginx: `nginx\logs\error.log`

### WebSocket не работает

1. Убедитесь, что backend работает на `127.0.0.1:8000`
2. Проверьте настройки proxy в `nginx.local.conf`
3. Проверьте, что используется правильный URL: `ws://localhost:8080/api/v1`

---

## 📝 Конфигурация

Локальная конфигурация находится в: `nginx/nginx.local.conf`

Основные настройки:
- **Порт**: 8080
- **Backend upstream**: `127.0.0.1:8000`
- **Static files**: `../frontend/dist`
- **WebSocket proxy**: `/api/v1/ws/`

---

## 🎯 Полный порядок запуска

1. **PostgreSQL** → `start_postgresql.bat` (от администратора)
2. **MySQL** → `start_mysql.bat` (от администратора)
3. **Backend** → `cd backend && python launch.py`
4. **Frontend сборка** → `cd frontend && npm run build:widget`
5. **Nginx** → `.\start_nginx.bat`

После этого все будет доступно через http://localhost:8080

