# Локальный запуск двух микросервисов без Docker (Windows / PowerShell).
# Recommendations слушает 50051, Marketplace — http://127.0.0.1:8000
# Остановка — Ctrl+C в этом окне (или закройте окно).
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }

$recommendations = Start-Process -FilePath $python -ArgumentList "recommendations.py" `
    -WorkingDirectory (Join-Path $root "microservices\recommendations") -PassThru
Write-Host "Recommendations запущен, PID $($recommendations.Id)"

# Адрес gRPC-сервиса для Marketplace: локально localhost
$env:RECOMMENDATIONS_HOST = "localhost"
$marketplace = Start-Process -FilePath $python `
    -ArgumentList "-m", "uvicorn", "marketplace:app", "--port", "8000" `
    -WorkingDirectory (Join-Path $root "microservices\marketplace") -PassThru
Write-Host "Marketplace запущен, PID $($marketplace.Id)"

try {
    $deadline = (Get-Date).AddSeconds(30)
    while ((Get-Date) -lt $deadline) {
        try {
            Invoke-WebRequest "http://127.0.0.1:8000/openapi.json" -TimeoutSec 1 -UseBasicParsing | Out-Null
            break
        }
        catch {
            Start-Sleep -Milliseconds 300
        }
    }
    Write-Host ""
    Write-Host "Оба сервиса работают:"
    Write-Host "  REST API :  http://127.0.0.1:8000/api/v1/recommendations?user_id=1&category=mystery&max_results=3"
    Write-Host "  Swagger  :  http://127.0.0.1:8000/docs"
    Write-Host "  Главная  :  http://127.0.0.1:8000/"
    Write-Host ""
    Write-Host "Ctrl+C — остановить оба процесса."
    Wait-Process -Id $marketplace.Id
}
finally {
    foreach ($process in @($marketplace, $recommendations)) {
        if ($process -and -not $process.HasExited) {
            Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
        }
    }
    Write-Host "Сервисы остановлены."
}
