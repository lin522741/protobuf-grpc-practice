"""Часть 3. Сервер gRPC: реализация сервиса helloworld.Greeter.

Запуск (терминал 1):

    .venv\\Scripts\\python.exe 02_grpc_basics\\greeter_server.py
    .venv\\Scripts\\python.exe 02_grpc_basics\\greeter_server.py 50061   # другой порт
"""
from __future__ import annotations

import logging
import os
import sys
from concurrent import futures
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gen"))

import grpc                       # noqa: E402

import helloworld_pb2             # noqa: E402
import helloworld_pb2_grpc        # noqa: E402


class Greeter(helloworld_pb2_grpc.GreeterServicer):
    def SayHello(self, request, context):
        return helloworld_pb2.HelloReply(message=f"Hello, {request.name}!")

    def SayHelloAgain(self, request, context):
        return helloworld_pb2.HelloReply(message=f"Hello again, {request.name}!")

    def SayMyName(self, request, context):
        return helloworld_pb2.MyNameReply(
            message=f"— You're {request.name}.\n— You're goddamn right."
        )


def serve(port: int = 50051) -> None:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    helloworld_pb2_grpc.add_GreeterServicer_to_server(Greeter(), server)
    server.add_insecure_port(f"[::]:{port}")   # [::] — все сетевые интерфейсы
    server.start()                             # не блокирует
    print(f"Server started, listening on {port}", flush=True)
    server.wait_for_termination()              # блокирует до остановки процесса


if __name__ == "__main__":
    logging.basicConfig()
    cli_port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.getenv("PORT", "50051"))
    serve(cli_port)
