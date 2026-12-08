"""Часть 4. Сервер gRPC с тремя видами потоковых вызовов.

Серверный поток — Countdown, клиентский — Sum, двунаправленный — RunningAverage.

Запуск (отдельным процессом, если клиент не поднимает сервер сам):

    .venv\\Scripts\\python.exe 03_streaming\\stats_server.py
"""
from __future__ import annotations

import sys
import time
from concurrent import futures
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gen"))

import grpc                       # noqa: E402

import stats_pb2                  # noqa: E402
import stats_pb2_grpc             # noqa: E402


class StatsServicer(stats_pb2_grpc.StatsServicer):
    def Countdown(self, request, context):
        if request.start < 0:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "start must be >= 0")
        for value in range(request.start, -1, -1):
            if not context.is_active():          # клиент отменил вызов
                print("Countdown: клиент отключился", flush=True)
                return
            yield stats_pb2.CountdownReply(value=value)
            time.sleep(0.2)

    def Sum(self, request_iterator, context):
        total, count = 0.0, 0
        for number in request_iterator:          # читаем поток до конца
            total += number.value
            count += 1
        return stats_pb2.SumReply(total=total, count=count)

    def RunningAverage(self, request_iterator, context):
        total = 0.0
        for count, number in enumerate(request_iterator, start=1):
            total += number.value
            yield stats_pb2.AverageReply(average=total / count, count=count)


def serve(port: int = 50053) -> grpc.Server:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    stats_pb2_grpc.add_StatsServicer_to_server(StatsServicer(), server)
    server.add_insecure_port(f"[::]:{port}")
    server.start()          # не блокирует: вызовы обслуживаются в фоновых потоках
    print(f"Stats server listening on {port}", flush=True)
    return server


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 50053
    serve(port).wait_for_termination()
