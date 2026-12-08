"""Часть 2. Как устроены байты: разбор сообщения без схемы и кодирование varint/zigzag.

Запуск:

    .venv\\Scripts\\python.exe 01_protobuf\\raw_bytes.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gen"))
sys.path.insert(0, str(Path(__file__).resolve().parent))   # чтобы импортировать build_book

import encoding_demo_pb2 as ed                   # noqa: E402
from demo_serialization import build_book        # noqa: E402

WIRE_TYPES = {0: "VARINT", 1: "I64", 2: "LEN", 5: "I32"}


def read_varint(data: bytes, pos: int) -> tuple[int, int]:
    """Читает varint начиная с позиции pos. Возвращает (значение, новая позиция)."""
    result = shift = 0
    while True:
        byte = data[pos]
        pos += 1
        result |= (byte & 0x7F) << shift     # младшие 7 бит — полезные данные
        if not byte & 0x80:                   # старший бит 0 — последний байт числа
            return result, pos
        shift += 7


def dump_fields(data: bytes, indent: str = "") -> None:
    """Печатает поля сообщения без знания схемы."""
    pos = 0
    while pos < len(data):
        key, pos = read_varint(data, pos)
        field_number, wire_type = key >> 3, key & 0b111
        if wire_type == 0:
            value, pos = read_varint(data, pos)
        elif wire_type == 1:
            value, pos = data[pos:pos + 8], pos + 8
        elif wire_type == 2:
            length, pos = read_varint(data, pos)
            value, pos = data[pos:pos + length], pos + length
        elif wire_type == 5:
            value, pos = data[pos:pos + 4], pos + 4
        else:
            raise ValueError(f"Неподдерживаемый wire type {wire_type}")
        print(f"{indent}поле {field_number:>2}  {WIRE_TYPES[wire_type]:<6}  {value!r}")


def main() -> None:
    book = build_book()

    print("=== 2.1. Поля сообщения Book без знания схемы ===")
    dump_fields(book.SerializeToString())

    print("\n=== 2.1. Вложенное сообщение автора ===")
    dump_fields(book.authors[0].SerializeToString(), indent="  ")

    print("\n=== 2.2. Varint, zigzag и упакованные списки ===")
    examples = {
        "a = 150": ed.Demo(a=150),
        "b = 'testing'": ed.Demo(b="testing"),
        "negative = -1 (int32)": ed.Demo(negative=-1),
        "zigzag = -1 (sint32)": ed.Demo(zigzag=-1),
        "zigzag = 1 (sint32)": ed.Demo(zigzag=1),
        "nums = [1, 2, 300]": ed.Demo(nums=[1, 2, 300]),
    }
    for title, message in examples.items():
        raw = message.SerializeToString()
        print(f"{title:<24} {len(raw):>2} байт: {raw.hex(' ')}")


if __name__ == "__main__":
    main()
