"""Часть 1. Protocol Buffers без gRPC.

Создаём сообщение Book, сериализуем его, сравниваем с JSON, разбираем
значения по умолчанию, oneof и проверку типов при присваивании.

Запуск (из корня репозитория, после scripts/generate.ps1):

    .venv\\Scripts\\python.exe 01_protobuf\\demo_serialization.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gen"))          # сгенерированные *_pb2.py лежат в gen/

from google.protobuf import json_format          # noqa: E402
from google.protobuf.timestamp_pb2 import Timestamp  # noqa: E402

from library.v1 import library_pb2              # noqa: E402


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def build_book() -> library_pb2.Book:
    """Книга со всеми видами полей: скаляры, список, map, Timestamp, oneof."""
    book = library_pb2.Book(id=1, title="Solaris", genre=library_pb2.GENRE_FICTION)
    book.authors.add(name="Stanisław Lem", birth_year=1921)
    book.attributes["language"] = "pl"
    book.attributes["publisher"] = "MON"
    book.published_at.FromDatetime(datetime(1961, 1, 1, tzinfo=timezone.utc))
    book.isbn = "978-0-15-602760-1"
    return book


def main() -> None:
    book = build_book()

    section("1.3. Текстовое представление сообщения")
    print(book)

    section("1.4. Сериализация и разбор")
    data = book.SerializeToString()
    print(type(data).__name__, len(data), "байт")
    print(data.hex(" "))

    restored = library_pb2.Book.FromString(data)
    print("Объекты равны:", restored == book)
    print("Заголовок после разбора:", restored.title)

    section("1.5. Сравнение с JSON")
    as_json = json_format.MessageToJson(book, indent=None)
    print(as_json)
    print()
    print("JSON:    ", len(as_json.encode()), "байт")
    print("protobuf:", len(data), "байт")
    print("published_at в dict:", json_format.MessageToDict(
        book, preserving_proto_field_name=True)["published_at"])

    section("1.6. Значения по умолчанию и наличие поля")
    empty = library_pb2.Book()
    print(repr(empty.title), empty.id, empty.genre, list(empty.authors), dict(empty.attributes))
    print("Пустое сообщение занимает", len(empty.SerializeToString()), "байт")
    print("published_at задано?", empty.HasField("published_at"))

    author = library_pb2.Author(name="Lem")
    print("birth_year задано?", author.HasField("birth_year"))
    author.birth_year = 0
    print("birth_year задано после присваивания 0?", author.HasField("birth_year"))

    try:
        empty.HasField("title")
    except ValueError as error:
        print("ValueError:", error)

    section("1.7. oneof и проверка типов")
    b = library_pb2.Book(title="Solaris", isbn="978-0-15-602760-1")
    print("Задано:", b.WhichOneof("source"))
    b.ebook_url = "https://example.com/solaris.epub"
    print("Задано:", b.WhichOneof("source"), "| isbn теперь:", repr(b.isbn))

    for value in ("1", 2**70, 1.5):
        try:
            b.id = value
        except (TypeError, ValueError) as error:
            print(f"{value!r:>25} -> {type(error).__name__}: {error}")

    # Поле-сообщение нельзя присвоить целиком. В protobuf >= 6 это TypeError
    # (не AttributeError, как в старых версиях): тип Timestamp разрешает
    # присваивание только datetime.
    try:
        b.published_at = Timestamp()
    except (AttributeError, TypeError) as error:
        print(f"{type(error).__name__}: {error}")
    b.published_at.CopyFrom(Timestamp(seconds=0))   # так правильно
    print("published_at после CopyFrom:", b.published_at.ToDatetime())


if __name__ == "__main__":
    main()
