# 🔧 Исправление PATH в терминале Cursor

## Проблема

В CMD `node` и `npm` работают, но в терминале Cursor (PowerShell) не работают.

---

## ✅ Решение 1: Обновить PATH в текущей сессии

В терминале Cursor выполните:

```powershell
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
```

Затем проверьте:
```powershell
node --version
npm --version
```

---

## ✅ Решение 2: Перезапустить Cursor

**Самый надежный способ:**

1. **Закройте Cursor полностью** (File → Exit или Alt+F4)
2. **Откройте Cursor заново**
3. Откройте терминал в Cursor
4. Проверьте:
   ```powershell
   node --version
   npm --version
   ```

---

## ✅ Решение 3: Использовать полный путь (временно)

Пока PATH не обновится, можно использовать полный путь:

```powershell
# Вместо npm install
C:\nodejs\npm.cmd install

# Или создать алиасы
Set-Alias -Name npm -Value "C:\nodejs\npm.cmd"
Set-Alias -Name node -Value "C:\nodejs\node.exe"
```

Но это работает только для текущей сессии.

---

## ✅ Решение 4: Добавить в PowerShell профиль

Чтобы PATH обновлялся автоматически при открытии PowerShell:

1. Проверьте, есть ли профиль:
   ```powershell
   Test-Path $PROFILE
   ```

2. Если нет - создайте:
   ```powershell
   New-Item -Path $PROFILE -Type File -Force
   ```

3. Откройте профиль:
   ```powershell
   notepad $PROFILE
   ```

4. Добавьте строку:
   ```powershell
   $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
   ```

5. Сохраните и закройте

6. Перезапустите терминал в Cursor

---

## 🎯 Рекомендуемый порядок действий

1. **Попробуйте Решение 1** (обновить PATH в текущей сессии)
2. Если не помогло → **Решение 2** (перезапустить Cursor)
3. Если нужно постоянное решение → **Решение 4** (добавить в профиль)

---

## ✅ Быстрая проверка

После обновления PATH проверьте:

```powershell
# Проверить, что путь есть
$env:Path -split ';' | Select-String nodejs

# Проверить команды
node --version
npm --version
```

---

## 💡 Почему это происходит?

Терминалы в IDE (включая Cursor) могут кэшировать переменные окружения при запуске. Когда вы добавляете путь в PATH через системные настройки, уже запущенные терминалы не видят изменения.

**Решение:** Обновить PATH в текущей сессии или перезапустить IDE.

