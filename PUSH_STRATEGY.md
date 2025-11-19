# Стратегия пуша веток в репозиторий

## 📋 Текущая ситуация

- **Текущая ветка:** `feature_mm_v5`
- **Ветки для пуша:** `main`, `feature_mm`, `feature_mm_v1`, `feature_mm_v3`, `feature_mm_v4`, `feature_mm_v5`, `sync-with-upstream`
- **Удаленный репозиторий:** `origin` → `https://github.com/Gryzly73/kd-chat-ai-widget.git`
- **Незакоммиченные изменения:** `README.md`

---

## 🎯 Стратегия

### Шаг 1: Коммит текущих изменений

```powershell
# Добавить изменения в README.md
git add README.md

# Добавить новые файлы документации
git add CHANGELOG.md RELEASE_NOTES.md

# Создать коммит
git commit -m "docs: обновлен README.md с ссылками на документацию, добавлены CHANGELOG и RELEASE_NOTES"
```

### Шаг 2: Пуш текущей ветки (feature_mm_v5)

```powershell
# Пуш текущей ветки
git push origin feature_mm_v5
```

### Шаг 3: Пуш всех остальных веток

```powershell
# Пуш всех локальных веток
git push origin main
git push origin feature_mm
git push origin feature_mm_v1
git push origin feature_mm_v3
git push origin feature_mm_v4
git push origin sync-with-upstream

# Или одной командой (если все ветки существуют локально)
git push origin --all
```

### Шаг 4: Создание Release на GitHub (опционально)

После пуша можно создать Release на GitHub:

1. Перейти на GitHub: https://github.com/Gryzly73/kd-chat-ai-widget
2. Нажать "Releases" → "Create a new release"
3. Выбрать тег: `v1.0.0` или `feature_mm_v5`
4. Выбрать ветку: `feature_mm_v5`
5. Заголовок: `Dialog Extraction Mode & Hybrid Search`
6. Описание: Скопировать из `RELEASE_NOTES.md`

---

## 📝 Описание изменений для Release

### Краткое описание (для GitHub Release):

```
🎉 Основные достижения:
- ✅ Dialog Extraction Mode - умный диалоговый поиск товаров
- ✅ Гибридный поиск (Vector + BM25) - повышение релевантности на 30-40%
- ✅ A/B тестирование - сравнение MySQL vs Vector Search
- ✅ Полная документация (20+ документов)

📊 Статистика:
- 889 файлов изменено
- 351,617 строк добавлено
- Новые компоненты: Dialog Extraction Service, Universal Embedding Service

📚 Документация:
- Инструкции по запуску (Docker и без Docker)
- Руководства по генерации эмбеддингов
- Описание алгоритмов работы
- Полный индекс документации

Подробнее: см. RELEASE_NOTES.md и CHANGELOG.md
```

### Полное описание:

Скопировать содержимое из `RELEASE_NOTES.md`

---

## 🔄 Альтернативная стратегия (если нужна одна ветка)

Если хотите запушить только финальную версию:

```powershell
# 1. Создать новую ветку release от feature_mm_v5
git checkout -b release/v1.0.0 feature_mm_v5

# 2. Закоммитить документацию
git add README.md CHANGELOG.md RELEASE_NOTES.md
git commit -m "docs: финальная документация для релиза v1.0.0"

# 3. Запушить release ветку
git push origin release/v1.0.0

# 4. Создать Pull Request release/v1.0.0 → main (если нужно)
# 5. Создать Release на GitHub из release/v1.0.0
```

---

## 📋 Чек-лист перед пушем

- [ ] Все изменения закоммичены
- [ ] README.md обновлен
- [ ] CHANGELOG.md создан
- [ ] RELEASE_NOTES.md создан
- [ ] Проверено, что проект запускается
- [ ] Проверено, что документация актуальна
- [ ] .gitignore обновлен (уже сделано)

---

## 🚀 Команды для выполнения

### Вариант 1: Пуш всех веток (рекомендуется)

```powershell
# 1. Коммит текущих изменений
git add README.md CHANGELOG.md RELEASE_NOTES.md
git commit -m "docs: финальная документация и описание изменений"

# 2. Пуш текущей ветки
git push origin feature_mm_v5

# 3. Пуш всех остальных веток
git push origin --all

# 4. Пуш тегов (если есть)
git push origin --tags
```

### Вариант 2: Пуш только feature_mm_v5 (если другие ветки не нужны)

```powershell
# 1. Коммит текущих изменений
git add README.md CHANGELOG.md RELEASE_NOTES.md
git commit -m "docs: финальная документация и описание изменений"

# 2. Пуш только feature_mm_v5
git push origin feature_mm_v5
```

---

## 📝 Описание для Pull Request (если создаете PR)

### Заголовок:
```
Dialog Extraction Mode & Hybrid Search - feature_mm_v5
```

### Описание:
```markdown
## 🎯 Основные изменения

Этот PR добавляет:
- ✅ Dialog Extraction Mode - умный диалоговый поиск товаров
- ✅ Гибридный поиск (Vector + BM25)
- ✅ A/B тестирование
- ✅ Полная документация

## 📊 Статистика
- 889 файлов изменено
- 351,617 строк добавлено

## 📚 Документация
- Обновлен README.md с ссылками на всю документацию
- Добавлены CHANGELOG.md и RELEASE_NOTES.md
- Полная документация в папке docs/

## 🔍 Детали
См. RELEASE_NOTES.md для полного описания изменений.
```

---

## ⚠️ Важные замечания

1. **Перед пушем убедитесь:**
   - Все изменения закоммичены
   - Нет конфликтов с удаленными ветками
   - Проект запускается и работает

2. **Если есть конфликты:**
   ```powershell
   # Получить последние изменения
   git fetch origin
   
   # Проверить различия
   git diff origin/feature_mm_v5
   
   # Если нужно, сделать rebase или merge
   git pull origin feature_mm_v5 --rebase
   ```

3. **После пуша:**
   - Создайте Release на GitHub для лучшей видимости
   - Обновите описание репозитория (если нужно)
   - Добавьте теги для версионирования

---

**Рекомендация:** Используйте Вариант 1 для сохранения истории всех веток, или Вариант 2 если нужна только финальная версия.

