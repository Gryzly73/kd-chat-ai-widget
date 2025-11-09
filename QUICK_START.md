# 🚀 Быстрый запуск проекта без Docker

## ✅ Текущий статус

Все сервисы уже запущены:
- ✅ **PostgreSQL** (порт 5432) - запущен
- ✅ **MySQL** (порт 3306) - запущен  
- ✅ **Backend** (порт 8000) - запущен
- ✅ **Nginx** (порт 8080) - запущен

---

## 🎯 Быстрый запуск

### Вариант 1: Автоматический запуск (рекомендуется)

Просто запустите:
```bash
.\START_PROJECT.bat
```

Скрипт автоматически:
- Проверит, какие сервисы уже запущены
- Запустит недостающие сервисы
- Покажет все доступные URL

### Вариант 2: Ручной запуск

Если нужно запустить все заново:

1. **PostgreSQL** (от администратора):
   ```bash
   .\start_postgresql.bat
   ```

2. **MySQL** (от администратора):
   ```bash
   .\start_mysql.bat
   ```

3. **Backend**:
   ```bash
   cd backend
   python launch.py
   ```
   Или в отдельном окне:
   ```bash
   .\start_backend.bat
   ```

4. **Nginx** (опционально):
   ```bash
   cd nginx
   C:\nginx\nginx.exe -p %CD% -c nginx.local.conf
   ```

---

## 🔍 Проверка всех сервисов

```bash
.\check_services.bat
```

---

## 🌐 Доступные URL

### Через Nginx (рекомендуется):
- **Frontend**: http://localhost:8080
- **Widget Demo**: http://localhost:8080/widget-demo.html
- **API**: http://localhost:8080/api/v1
- **Health**: http://localhost:8080/health
- **Swagger**: http://localhost:8080/api/v1/docs

### Прямой доступ к Backend:
- **API**: http://localhost:8000
- **Swagger**: http://localhost:8000/api/v1/docs
- **Health**: http://localhost:8000/health

---

## 🛑 Остановка сервисов

### Остановить все:

1. **Backend**: Закройте окно с `python launch.py` или:
   ```bash
   .\stop_backend.bat
   ```

2. **Nginx**:
   ```bash
   .\stop_nginx.bat
   ```

3. **PostgreSQL** (остановка службы Windows):
   ```bash
   net stop postgresql-12
   ```
   (требуются права администратора)

4. **MySQL** (остановка службы Windows):
   ```bash
   net stop MySQL91
   ```
   (требуются права администратора)

---

## ⚠️ Нужно ли останавливать перед перезапуском?

**НЕТ, не обязательно!**

Скрипт `START_PROJECT.bat` автоматически:
- Проверяет, какие сервисы уже запущены
- Запускает только те, которые не работают
- Не создает дубликаты

**Останавливать нужно только если:**
- Хотите перезапустить с чистыми настройками
- Есть проблемы с портами
- Нужно обновить конфигурацию

---

## 📝 Порядок запуска (если все остановлено)

1. PostgreSQL → `start_postgresql.bat` (от админа)
2. MySQL → `start_mysql.bat` (от админа)
3. Backend → `cd backend && python launch.py`
4. Nginx → `cd nginx && C:\nginx\nginx.exe -p %CD% -c nginx.local.conf`

---

## 🎉 Готово!

После запуска откройте в браузере:
- http://localhost:8080/widget-demo.html - для тестирования виджета
- http://localhost:8000/api/v1/docs - для API документации

