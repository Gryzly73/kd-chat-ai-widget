# ⚡ Быстрый запуск проекта без Docker

## 🚀 Запуск в 5 шагов

### **1. PostgreSQL**
```batch
start_postgresql.bat
```
Или запустите службу Windows вручную.

### **2. MySQL** (от имени администратора)
```batch
start_mysql.bat
```
**Важно:** Правый клик → "Запуск от имени администратора"

### **3. Qdrant** (обязательно для правого виджета)
```batch
start_qdrant.bat
```

### **4. Backend**
```batch
start_backend.bat
```

### **5. Frontend**
```batch
start_simple_server.bat
```

---

## ✅ Проверка

```batch
check_services.bat
```

---

## 🌐 Доступ

- **A/B тестирование:** http://localhost:3000/ab-test-demo.html
- **API документация:** http://localhost:8000/api/v1/docs

---

## 📝 Порядок запуска

1. PostgreSQL → MySQL → Qdrant → Backend → Frontend

**Дополнительная информация:** См. [CHECK_STATUS.md](./CHECK_STATUS.md) для проверки статуса сервисов

