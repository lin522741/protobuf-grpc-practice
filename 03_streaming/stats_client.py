"""Часть 4. Клиент: серверный поток, клиентский поток, двунаправленный поток.

По умолчанию клиент сам поднимает сервер Stats в этом же процессе (server.start()
не блокирует), как это делалось в ноутбуке. Если сервер уже запущен отдельно,
укажите --no-server.

Запуск:

    .venv\\Scripts\\python.exe 03_streaming\\stats_client.py
    .venv\\Scripts\\python.exe 03_streaming\\stats_client.py --no-server --address localhost:50053
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gen"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import grpc                       # noqa: E402

import stats_pb2                  # noqa: E402
import stats_pb2_grpc             # noqa: E402


def numbers(values):
    for value in values:
        yield stats_pb2.Number(value=value)


def slow_numbers(values, delay=0.3):
    for value in values:
        print(f"  -> отправляем {value}")
        yield stats_pb2.Number(value=value)
        time.sleep(delay)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--address", default="localhost:50053")
    parser.add_argument("--no-server", action="store_true", help="сервер уже запущен отдельно")
    args = parser.parse_args()

    server = None
    if not args.no_server:
        import stats_server
        server = stats_server.serve(port=int(args.address.rsplit(":", 1)[1]))

    channel = grpc.insecure_channel(args.address)
    stub = stats_pb2_grpc.StatsStub(channel)

    print("\n=== Серверный поток: Countdown(5) ===")
    start = time.monotonic()
    for reply in stub.Countdown(stats_pb2.CountdownRequest(start=5), timeout=10):
        print(f"{time.monotonic() - start:4.1f} с: {reply.value}")

    print("\n=== Клиентский поток: Sum([1, 2, 3.5, 10]) ===")
    summary = stub.Sum(numbers([1, 2, 3.5, 10]), timeout=5)
    print(f"Сумма {summary.total} из {summary.count} чисел")

    print("\n=== Двунаправленный поток: RunningAverage ===")
    for reply in stub.RunningAverage(slow_numbers([10, 20, 30, 40]), timeout=10):
        print(f"  <- среднее после {reply.count} чисел: {reply.average}")

    print("\n=== Отмена потока клиентом и ошибка INVALID_ARGUMENT ===")
    responses = stub.Countdown(stats_pb2.CountdownRequest(start=20), timeout=10)
    try:
        for reply in responses:
            print(reply.value, end=" ")
            if reply.value == 17:
                responses.cancel()                  # больше не нужно
    except grpc.RpcError as error:
        print("\nВызов завершён:", error.code())

    try:
        list(stub.Countdown(stats_pb2.CountdownRequest(start=-1), timeout=5))
    except grpc.RpcError as error:
        print("Ошибка:", error.code(), "—", error.details())

    channel.close()
    if server is not None:
        server.stop(grace=None)
        print("\nСервер Stats остановлен")


if __name__ == "__main__":
    main()
