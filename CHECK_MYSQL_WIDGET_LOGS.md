# Как проверить логи для левого виджета (MySQL)

## 1. Проверка логов в реальном времени

**Важно:** Команды нужно запускать из корневой папки проекта `kd-chat-ai-widget`.

Откройте терминал и перейдите в корневую папку проекта:
```powershell
cd C:\Users\Asus\Documents\Job\kd-chat-ai-widget
```

Затем выполните:

```powershell
# Просмотр последних 50 строк логов WebSocket
Get-Content backend\logs\websocket.log -Tail 50 -Wait

# Или только ошибки
Get-Content backend\logs\websocket.log -Tail 100 | Select-String -Pattern "error|Exception|mysql" -Context 3
```

## 2. Поиск конкретных ошибок для MySQL виджета

**Важно:** Команды нужно запускать из корневой папки проекта `kd-chat-ai-widget`.

```powershell
# Найти все ошибки для MySQL сессий
Get-Content backend\logs\websocket.log | Select-String -Pattern "ab_test.*_mysql.*error|AI generation error" -Context 5

# Найти все сообщения для конкретной MySQL сессии
Get-Content backend\logs\websocket.log | Select-String -Pattern "ab_test_1762776166641_b6frpkab8_mysql" -Context 3
```

## 3. Проверка при отправке сообщения

**Важно:** Команды нужно запускать из корневой папки проекта `kd-chat-ai-widget`.

1. Откройте страницу с виджетами
2. Отправьте сообщение в левом виджете (MySQL)
3. В другом терминале (в корневой папке проекта) выполните:

```powershell
# Смотреть логи в реальном времени
Get-Content backend\logs\websocket.log -Tail 20 -Wait
```

## 4. Что искать в логах

- `"search_mode":"mysql"` - подтверждение, что режим MySQL активен
- `"Starting AI task"` - начало обработки запроса
- `"Starting _run_ai_task"` - начало выполнения AI задачи (новое логирование)
- `"Calling generate_and_persist_ai"` - вызов функции генерации ответа
- `"generate_and_persist_ai completed"` - завершение генерации
- `"Formatting AI message"` - форматирование ответа
- `"Sending AI response message"` - отправка ответа
- `"AI response message sent successfully"` - успешная отправка
- `"AI generation error"` - ошибка генерации ответа
- `"AI response timed out"` - таймаут ответа
- `"Exception"` - исключения
- `"error"` - общие ошибки

## 5. Проверка консоли backend

Если backend запущен в терминале, проверьте вывод консоли на наличие ошибок при отправке сообщения в левом виджете.

## 6. Типичные проблемы

- **Белый экран**: Обычно означает, что ответ не был отправлен во frontend
  - Проверьте последовательность логов:
    1. `"Starting _run_ai_task"` - задача запущена
    2. `"Calling generate_and_persist_ai"` - начата генерация
    3. `"generate_and_persist_ai completed"` - генерация завершена
    4. `"Formatting AI message"` - форматирование начато
    5. `"Sending AI response message"` - отправка начата
    6. `"AI response message sent successfully"` - отправка завершена
  - Если какой-то шаг отсутствует - проблема на этом этапе
  - Проверьте, нет ли ошибок между шагами

- **Ошибка "format_ai_message"**: Уже исправлено, но проверьте, что изменения применены

- **Таймаут**: Проверьте, нет ли `"AI response timed out"` в логах
  - Если таймаут - возможно, `generate_and_persist_ai` выполняется слишком долго

- **Задача зависает**: Если есть `"Starting _run_ai_task"`, но нет дальнейших логов
  - Возможно, проблема в `get_prompts()` или `generate_and_persist_ai()`
  - Проверьте консоль backend на наличие ошибок

