"""Часть 1.5 (продолжение). Размер и скорость: protobuf против JSON на 1000 книг.

Запуск:

    .venv\\Scripts\\python.exe 01_protobuf\\benchmark.py
"""
from __future__ import annotations

import json
import sys
import timeit
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gen"))

from google.protobuf import json_format          # noqa: E402

from library.v1 import library_pb2              # noqa: E402


def main() -> None:
    catalog = library_pb2.Catalog()
    for i in range(1, 1001):
        item = catalog.books.add(id=i, title=f"Book #{i}", genre=library_pb2.GENRE_SCIENCE)
        item.authors.add(name=f"Author {i % 50}", birth_year=1900 + i % 100)
        item.attributes["language"] = "en"

    proto_bytes = catalog.SerializeToString()
    catalog_dict = json_format.MessageToDict(catalog, preserving_proto_field_name=True)
    json_bytes = json.dumps(catalog_dict).encode()

    print(f"protobuf: {len(proto_bytes):>7} байт")
    print(f"JSON:     {len(json_bytes):>7} байт  "
          f"(в {len(json_bytes) / len(proto_bytes):.1f} раза больше)")

    n = 200
    t_proto_dump = timeit.timeit(catalog.SerializeToString, number=n) / n * 1000
    t_json_dump = timeit.timeit(lambda: json.dumps(catalog_dict), number=n) / n * 1000
    t_proto_load = timeit.timeit(lambda: library_pb2.Catalog.FromString(proto_bytes), number=n) / n * 1000
    t_json_load = timeit.timeit(lambda: json.loads(json_bytes), number=n) / n * 1000
    print(f"\nСериализация: protobuf {t_proto_dump:.3f} мс, json {t_json_dump:.3f} мс")
    print(f"Разбор:       protobuf {t_proto_load:.3f} мс, json {t_json_load:.3f} мс")


if __name__ == "__main__":
    main()
