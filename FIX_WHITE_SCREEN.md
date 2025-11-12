# Исправление белого экрана на левом виджете (MySQL)

## Проблема
Левый виджет показывает белый экран после отправки сообщения.

## Причина
Frontend проверял `data.metadata`, но backend отправляет `data.message_metadata`.

## Решение

### 1. Пересоберите frontend
```powershell
cd frontend
npm run build:widget
```

### 2. Очистите кэш браузера
**Важно!** Браузер может использовать старую версию из кэша.

**Способ 1: Жесткая перезагрузка**
- Нажмите `Ctrl + Shift + R` (Windows/Linux)
- Или `Cmd + Shift + R` (Mac)

**Способ 2: Очистка кэша**
1. Откройте DevTools (F12)
2. Правой кнопкой на кнопку обновления страницы
3. Выберите "Очистить кэш и жесткая перезагрузка"

**Способ 3: Инкогнито режим**
- Откройте страницу в режиме инкогнито (Ctrl+Shift+N)

### 3. Проверьте консоль браузера
1. Откройте DevTools (F12)
2. Перейдите на вкладку "Console"
3. Отправьте сообщение в левый виджет
4. Проверьте логи:
   - `[ChatWidget] Raw WebSocket message received` - сообщение получено?
   - `[ChatWidget] Parsed WebSocket message` - сообщение распарсено?
   - `[ChatWidget] Received ai_response` - обрабатывается?
   - `[ChatWidget] Processing complete message` - входит в блок complete?
   - `[ChatWidget] Adding new message (no streaming)` - добавляется сообщение?

### 4. Что искать в логах

**Если НЕТ логов:**
- Frontend не пересобран → выполните шаг 1
- Браузер использует кэш → выполните шаг 2
- WebSocket не подключен → проверьте Network → WS

**Если есть `Received ai_response`, но НЕТ `Processing complete message`:**
- Проверьте `has_message_metadata` в логе
- Если `false`, значит backend не отправляет `message_metadata`

**Если есть `Processing complete message`, но НЕТ `Adding new message`:**
- Проверьте `metadata_complete` в логе
- Должно быть `true`

## Проверка исправления

После пересборки и очистки кэша:
1. Откройте страницу
2. Отправьте сообщение в левый виджет
3. Должно появиться сообщение с товарами
4. В консоли должны быть логи `[ChatWidget] Adding new message (no streaming)`

## Если проблема осталась

Пришлите:
1. Логи из консоли браузера (F12 → Console)
2. Время последней пересборки frontend
3. Какой браузер используете

