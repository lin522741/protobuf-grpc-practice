#!/usr/bin/env bash
# Генерация Python-кода из .proto (Linux / macOS)
#   protos/      -> gen/                              (части 1-5)
#   microservices/protos -> microservices/<service>/  (часть 6)
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

python="${PYTHON:-$root/.venv/bin/python}"
[ -x "$python" ] || python="python3"

mkdir -p gen

python -m grpc_tools.protoc -I protos --python_out=gen --pyi_out=gen --grpc_python_out=gen \
    protos/library/v1/library.proto \
    protos/library/v1/library_service.proto \
    protos/encoding_demo.proto \
    protos/evolution/v1/user.proto \
    protos/evolution/v2/user.proto \
    protos/helloworld.proto \
    protos/stats.proto

for service in recommendations marketplace; do
    (cd "microservices/$service" && python -m grpc_tools.protoc -I ../protos \
        --python_out=. --pyi_out=. --grpc_python_out=. ../protos/recommendations.proto)
done

echo "Код сгенерирован: gen/ и microservices/{recommendations,marketplace}/"
