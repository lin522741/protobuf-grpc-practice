"""Часть 3. Демонстрация ошибки: в метод передано сообщение ответа вместо запроса.

Вызов завершается успешно — и это плохо: двоичное сообщение не содержит имени типа,
а у MyNameReply и MyNameRequest поле 1 — строка, поэтому байты совпадают.

Запуск (при работающем greeter_server.py):

    .venv\\Scripts\\python.exe 02_grpc_basics\\wrong_type_client.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gen"))

import grpc                       # noqa: E402

import helloworld_pb2             # noqa: E402
import helloworld_pb2_grpc        # noqa: E402

ADDRESS = sys.argv[1] if len(sys.argv) > 1 else "localhost:50051"

with grpc.insecure_channel(ADDRESS) as channel:
    stub = helloworld_pb2_grpc.GreeterStub(channel)
    # ОШИБКА: нужен MyNameRequest(name=...), а передан MyNameReply(message=...)
    wrong = stub.SayMyName(helloworld_pb2.MyNameReply(message="Heisenberg"), timeout=5)
    print("Ответ сервера:", wrong.message)
