"""Часть 5. Клиент LibraryService: метаданные, коды статуса, дедлайн, grpc.aio.

По умолчанию поднимает сервер в этом же процессе; с --no-server подключается
к уже запущенному library_server.py.

Запуск:

    .venv\\Scripts\\python.exe 04_advanced\\library_client.py
    .venv\\Scripts\\python.exe 04_advanced\\library_client.py --no-server
"""
from __future__ import annotations

import argparse
import asyncio
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gen"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import grpc                       # noqa: E402

import library_server             # noqa: E402
from library.v1 import library_pb2, library_service_pb2, library_service_pb2_grpc  # noqa: E402


async def fetch_many(ids: list[int], address: str) -> None:
    async with grpc.aio.insecure_channel(address) as channel:
        stub = library_service_pb2_grpc.LibraryServiceStub(channel)
        calls = [stub.GetBook(library_service_pb2.GetBookRequest(id=i), timeout=2) for i in ids]
        results = await asyncio.gather(*calls, return_exceptions=True)
    for book_id, result in zip(ids, results):
        if isinstance(result, grpc.aio.AioRpcError):
            print(f"id={book_id}: {result.code().name}")
        else:
            print(f"id={book_id}: {result.title}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--address", default="localhost:50052")
    parser.add_argument("--no-server", action="store_true", help="сервер уже запущен отдельно")
    args = parser.parse_args()

    server = None
    if not args.no_server:
        server = library_server.serve(port=int(args.address.rsplit(":", 1)[1]))

    channel = grpc.insecure_channel(args.address)
    stub = library_service_pb2_grpc.LibraryServiceStub(channel)

    print("\n=== 5.1. Метаданные ===")
    book, call = stub.GetBook.with_call(
        library_service_pb2.GetBookRequest(id=1),
        metadata=[("x-request-id", "req-42")],
        timeout=2,
    )
    print(book.title, "—", book.authors[0].name)
    print("Метаданные ответа:", dict(call.trailing_metadata()))

    print("\n=== 5.2. Коды статуса ===")
    for book_id in (2, 999, 0):
        try:
            found = stub.GetBook(library_service_pb2.GetBookRequest(id=book_id), timeout=2)
            print(f"id={book_id}: {found.title}")
        except grpc.RpcError as error:
            print(f"id={book_id}: {error.code().name} — {error.details()}")

    print("\n=== 5.2. Серверный поток с фильтром: только фантастика ===")
    for found in stub.ListBooks(
        library_service_pb2.ListBooksRequest(genre=library_pb2.GENRE_FICTION), timeout=5
    ):
        print(found.id, found.title)

    print("\n=== 5.3. Токен в метаданных и дедлайны ===")
    auth = [("authorization", f"Bearer {library_server.API_TOKEN}")]
    scenarios = [
        ("без токена", [], 1.0, 5),
        ("короткий дедлайн", auth, 2.0, 0.5),
        ("успех", auth, 1.0, 5),
    ]
    for title, metadata, work_seconds, timeout in scenarios:
        started = time.monotonic()
        try:
            report = stub.BuildReport(
                library_service_pb2.BuildReportRequest(work_seconds=work_seconds),
                metadata=metadata,
                timeout=timeout,
            )
            result = f"OK: {report.total_books} книги, {dict(report.books_by_genre)}"
        except grpc.RpcError as error:
            result = f"{error.code().name} — {error.details()}"
        print(f"{title:<18} {time.monotonic() - started:4.1f} с  {result}")

    print("\n=== 5.4. Асинхронный клиент grpc.aio ===")
    asyncio.run(fetch_many([1, 2, 3, 4, 42], args.address))

    channel.close()
    if server is not None:
        server.stop(grace=None)
        print("\nСервер LibraryService остановлен")


if __name__ == "__main__":
    main()
