"""Часть 3. Клиент gRPC для сервиса helloworld.Greeter.

Запуск (терминал 2, при работающем сервере):

    .venv\\Scripts\\python.exe 02_grpc_basics\\greeter_client.py
    .venv\\Scripts\\python.exe 02_grpc_basics\\greeter_client.py localhost:50061
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gen"))

import grpc                       # noqa: E402

import helloworld_pb2             # noqa: E402
import helloworld_pb2_grpc        # noqa: E402


def run(address: str = "localhost:50051") -> None:
    print("Will try to greet world ...")
    # Канал — соединение с сервером; with закрывает его по завершении
    with grpc.insecure_channel(address) as channel:
        stub = helloworld_pb2_grpc.GreeterStub(channel)
        response = stub.SayHello(helloworld_pb2.HelloRequest(name="you"), timeout=5)
        print("Greeter client received:", response.message)
        response = stub.SayHelloAgain(helloworld_pb2.HelloRequest(name="you"), timeout=5)
        print("Greeter client received:", response.message)
        # Аргумент — сообщение ЗАПРОСА MyNameRequest с полем name
        response = stub.SayMyName(helloworld_pb2.MyNameRequest(name="Heisenberg"), timeout=5)
        print(response.message)


if __name__ == "__main__":
    logging.basicConfig()
    run(sys.argv[1] if len(sys.argv) > 1 else "localhost:50051")
