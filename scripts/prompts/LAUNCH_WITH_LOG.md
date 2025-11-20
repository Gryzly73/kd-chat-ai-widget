# Запуск тестов с сохранением вывода в файл

## Вариант 1: С встроенным сохранением лога (РЕКОМЕНДУЕТСЯ)

```powershell
# Сохраняет лог в UTF-8 автоматически (без эмодзи)
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/advanced_test_scenarios.json --output results/advanced_test_report.json --log results/test_output.log
```

## Вариант 2: PowerShell с перенаправлением

```powershell
# Весь вывод (включая ошибки) в файл, без вывода на экран
$env:PYTHONIOENCODING="utf-8"
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/advanced_test_scenarios.json --output results/advanced_test_report.json *> results/test_output.log

# Весь вывод в файл И на экран одновременно
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/advanced_test_scenarios.json --output results/advanced_test_report.json 2>&1 | Tee-Object -FilePath results/test_output.log
```

## Вариант 3: Использование готового скрипта

```powershell
# PowerShell скрипт
.\scripts\prompts\run_test_with_log.ps1

# Или BAT файл (Windows)
scripts\prompts\run_test_with_log.bat
```

## Вариант 4: Через командную строку (CMD)

```cmd
python scripts\prompts\extraction\batch_test_scenarios.py --file scenarios\advanced_test_scenarios.json --output results\advanced_test_report.json > results\test_output.log 2>&1
```

## Вариант 5: С указанием UTF-8 кодировки (старый способ)

```powershell
$env:PYTHONIOENCODING="utf-8"
python scripts/prompts/extraction/batch_test_scenarios.py --file scenarios/advanced_test_scenarios.json --output results/advanced_test_report.json *> results/test_output.log
```

## Результаты

После запуска будут созданы файлы:
- `results/test_output.log` - весь вывод теста в UTF-8 (без эмодзи, включая ошибки)
- `results/advanced_test_report.json` - структурированный JSON отчет с результатами

**Важно:** При использовании `--log` файл сохраняется автоматически в UTF-8 кодировке без эмодзи. Все важные сообщения используют текстовые метки типа `[PASSED]`, `[FAILED]`, `[OK]` вместо эмодзи.

## Просмотр результатов

```powershell
# Просмотр последних строк лога
Get-Content results/test_output.log -Tail 50

# Просмотр JSON отчета
Get-Content results/advanced_test_report.json | ConvertFrom-Json | Select-Object -Property total_tests, passed, failed
```

