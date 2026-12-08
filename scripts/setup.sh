#!/usr/bin/env bash
# Подготовка окружения (Linux / macOS): venv + зависимости + генерация кода.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

if [ ! -d ".venv" ]; then
    echo "Создаю виртуальное окружение .venv"
    python3 -m venv .venv
fi

python="$root/.venv/bin/python"
"$python" -m pip install --upgrade pip
"$python" -m pip install -r requirements.txt

"$root/scripts/generate.sh"

echo
echo "Готово. Версии:"
"$python" -c "import sys, grpc, google.protobuf; print('Python', sys.version.split()[0], '| grpcio', grpc.__version__, '| protobuf', google.protobuf.__version__)"
