# 🔨 Простая инструкция по сборке виджета

## ⚠️ Важно: НЕ нужен Python venv!

Для сборки виджета нужен только **Node.js и npm** (не Python).

---

## 📋 Что нужно:

1. **Node.js** (версия 18 или выше)
   - Скачать: https://nodejs.org/
   - Установить (включить опцию "Add to PATH")
   - Перезапустить PowerShell/терминал

2. **Проверка установки:**
   ```powershell
   node --version
   npm --version
   ```

---

## 🚀 Сборка виджета:

### Шаг 1: Перейти в папку frontend
```powershell
cd frontend
```

### Шаг 2: Установить зависимости (только первый раз)
```powershell
npm install
```

Это создаст папку `node_modules` с зависимостями.

### Шаг 3: Собрать виджет
```powershell
npm run build:widget
```

Это создаст файл `frontend/dist/chat-widget.js`

### Шаг 4: Вернуться в корень проекта
```powershell
cd ..
```

### Шаг 5: Перезапустить Nginx (если запущен)
```powershell
.\stop_nginx.bat
.\start_nginx.bat
```

---

## ✅ Проверка:

После сборки проверьте:
```powershell
Test-Path frontend\dist\chat-widget.js
```

Должно вернуть `True`.

---

## 🔄 Если нужно пересобрать:

Если вы изменили код виджета, просто выполните:
```powershell
cd frontend
npm run build:widget
cd ..
```

---

## ❓ Частые вопросы:

**Q: Нужно ли активировать venv?**  
A: НЕТ! Venv нужен только для Python backend, не для frontend.

**Q: Где находится собранный файл?**  
A: `frontend/dist/chat-widget.js`

**Q: Нужно ли пересобирать после каждого изменения?**  
A: Да, если вы меняете код в `frontend/src/`. HTML файлы в `frontend/public/` не требуют пересборки.

**Q: Можно ли использовать React dev server вместо сборки?**  
A: Да, но для production лучше собрать виджет через `npm run build:widget`.

