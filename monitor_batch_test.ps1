# Мониторинг пакетного тестирования
Write-Host "========================================"
Write-Host "Мониторинг пакетного тестирования"
Write-Host "========================================"
Write-Host ""

# Проверка процессов
$pythonProcesses = Get-Process python -ErrorAction SilentlyContinue
if ($pythonProcesses) {
    Write-Host "[OK] Найдены процессы Python:"
    $pythonProcesses | Format-Table Id, ProcessName, StartTime
} else {
    Write-Host "[INFO] Процессы Python не найдены"
}
Write-Host ""

# Проверка файлов
$charFile = "scripts\yandexgpt\data\batch_characteristics.json"
$resultFile = "scripts\results\batch_search_results.json"

if (Test-Path $charFile) {
    $file = Get-Item $charFile
    Write-Host "[OK] Характеристики:"
    Write-Host "  Файл: $charFile"
    Write-Host "  Размер: $([math]::Round($file.Length/1KB, 2)) KB"
    Write-Host "  Изменен: $($file.LastWriteTime)"
} else {
    Write-Host "[WARNING] Файл характеристик не найден"
}
Write-Host ""

if (Test-Path $resultFile) {
    $file = Get-Item $resultFile
    Write-Host "[OK] Результаты:"
    Write-Host "  Файл: $resultFile"
    Write-Host "  Размер: $([math]::Round($file.Length/1KB, 2)) KB"
    Write-Host "  Изменен: $($file.LastWriteTime)"
} else {
    Write-Host "[INFO] Результаты еще не созданы (тестирование выполняется...)"
}
Write-Host ""

Write-Host "========================================"
Write-Host "Для обновления запустите: powershell -File monitor_batch_test.ps1"
Write-Host "========================================"
