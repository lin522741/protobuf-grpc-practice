# Проверка работающего сервиса (Windows / PowerShell).
# Предполагается, что Marketplace уже запущен (scripts/run_microservices.ps1,
# docker compose up или uvicorn вручную).
param(
    [string]$BaseUrl = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }

function Show-Step($title) {
    Write-Host ""
    Write-Host "=== $title ===" -ForegroundColor Cyan
}

Show-Step "GET /api/v1/recommendations (science_fiction, 2 книги)"
$books = Invoke-RestMethod "$BaseUrl/api/v1/recommendations?user_id=1&category=science_fiction&max_results=2"
$books | Format-Table id, title -AutoSize

Show-Step "GET /api/v1/recommendations (self_help, 3 книги)"
Invoke-RestMethod "$BaseUrl/api/v1/recommendations?user_id=7&category=self_help&max_results=3" |
    Format-Table id, title -AutoSize

Show-Step "Валидация FastAPI: max_results=50 -> 422"
try {
    Invoke-WebRequest "$BaseUrl/api/v1/recommendations?user_id=1&max_results=50" -UseBasicParsing | Out-Null
}
catch {
    Write-Host $_.Exception.Response.StatusCode.value__ "Unprocessable Entity"
}

Show-Step "Главная страница GET /"
(Invoke-WebRequest "$BaseUrl/" -UseBasicParsing).Content

Show-Step "Схема OpenAPI: список путей"
(Invoke-RestMethod "$BaseUrl/openapi.json").paths.PSObject.Properties.Name

Show-Step "Тесты"
Push-Location (Join-Path $root "microservices\recommendations")
try { & $python -m pytest -q } finally { Pop-Location }
Push-Location (Join-Path $root "microservices\marketplace")
try { & $python -m pytest -q test_marketplace_integration.py } finally { Pop-Location }
