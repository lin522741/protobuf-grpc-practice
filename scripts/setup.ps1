# Подготовка окружения (Windows / PowerShell): venv + зависимости + генерация кода.
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path ".venv")) {
    Write-Host "Создаю виртуальное окружение .venv"
    python -m venv .venv
}

$python = Join-Path $root ".venv\Scripts\python.exe"
& $python -m pip install --upgrade pip
& $python -m pip install -r requirements.txt

& (Join-Path $PSScriptRoot "generate.ps1")

Write-Host ""
Write-Host "Готово. Версии:"
& $python -c "import sys, grpc, google.protobuf; print('Python', sys.version.split()[0], '| grpcio', grpc.__version__, '| protobuf', google.protobuf.__version__)"
