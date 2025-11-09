# Скрипт для запуска тестов с сохранением вывода в файл
# Использование: .\run_test_with_log.ps1

param(
    [string]$ScenariosFile = "advanced_test_scenarios.json",
    [string]$OutputFile = "results/test_output.log",
    [string]$ReportFile = "results/advanced_test_report.json"
)

# Устанавливаем кодировку UTF-8 для Python и консоли
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# Создаем папку results, если её нет
if (-not (Test-Path "results")) {
    New-Item -ItemType Directory -Path "results" | Out-Null
}

Write-Host "Запуск тестов..." -ForegroundColor Cyan
Write-Host "  Файл сценариев: $ScenariosFile" -ForegroundColor Gray
Write-Host "  Лог вывода: $OutputFile" -ForegroundColor Gray
Write-Host "  JSON отчет: $ReportFile" -ForegroundColor Gray
Write-Host ""

# Запускаем тест с автоматическим сохранением лога в UTF-8
python scripts/prompts/extraction/batch_test_scenarios.py --file $ScenariosFile --output $ReportFile --log $OutputFile

if ($LASTEXITCODE -eq 0) {
    Write-Host "`nТест завершен успешно!" -ForegroundColor Green
} else {
    Write-Host "`nТест завершен с ошибками (код: $LASTEXITCODE)" -ForegroundColor Red
}

Write-Host "`nРезультаты сохранены в:" -ForegroundColor Yellow
Write-Host "  - Вывод: $OutputFile" -ForegroundColor White
Write-Host "  - JSON отчет: $ReportFile" -ForegroundColor White
Write-Host "`nДля просмотра последних строк: Get-Content $OutputFile -Tail 50" -ForegroundColor Gray

