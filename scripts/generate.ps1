# Генерация Python-кода из .proto (Windows / PowerShell)
#   protos/      -> gen/                              (части 1-5)
#   microservices/protos -> microservices/<service>/  (часть 6)
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }

New-Item -ItemType Directory -Force gen | Out-Null

$protos = @(
    "protos\library\v1\library.proto",
    "protos\library\v1\library_service.proto",
    "protos\encoding_demo.proto",
    "protos\evolution\v1\user.proto",
    "protos\evolution\v2\user.proto",
    "protos\helloworld.proto",
    "protos\stats.proto"
)

& $python -m grpc_tools.protoc -I protos --python_out=gen --pyi_out=gen --grpc_python_out=gen @protos
if ($LASTEXITCODE -ne 0) { throw "protoc завершился с ошибкой ($LASTEXITCODE) на protos/" }

foreach ($service in @("recommendations", "marketplace")) {
    Push-Location "microservices\$service"
    try {
        & $python -m grpc_tools.protoc -I ../protos --python_out=. --pyi_out=. `
            --grpc_python_out=. ../protos/recommendations.proto
        if ($LASTEXITCODE -ne 0) { throw "protoc завершился с ошибкой ($LASTEXITCODE) на microservices/$service" }
    }
    finally {
        Pop-Location
    }
}

Write-Host "Код сгенерирован:"
Write-Host "  gen\                                  -> $(($protos | ForEach-Object { Split-Path $_ -Leaf }) -join ', ')"
Write-Host "  microservices\recommendations\         -> recommendations_pb2*.py"
Write-Host "  microservices\marketplace\             -> recommendations_pb2*.py"
