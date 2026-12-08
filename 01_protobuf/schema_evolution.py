"""Часть 2.3. Эволюция схемы: совместимые и несовместимые изменения.

Запуск:

    .venv\\Scripts\\python.exe 01_protobuf\\schema_evolution.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gen"))

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory  # noqa: E402

from evolution.v1 import user_pb2 as user_v1      # noqa: E402
from evolution.v2 import user_pb2 as user_v2      # noqa: E402


def main() -> None:
    print("=== Прямая совместимость: старый код читает данные нового ===")
    new_bytes = user_v2.User(id=1, name="Ann", email="ann@example.com").SerializeToString()
    old_view = user_v1.User.FromString(new_bytes)
    print("v1 читает данные v2:", old_view)
    print("email старому коду неизвестен, но сохранён:", old_view.SerializeToString() == new_bytes)
    print("После пересылки через старый код:", user_v2.User.FromString(old_view.SerializeToString()))

    print("\n=== Обратная совместимость: новый код читает данные старого ===")
    old_bytes = user_v1.User(id=2, name="Bob", nickname="bobby").SerializeToString()
    new_view = user_v2.User.FromString(old_bytes)
    print("v2 читает данные v1:", new_view, "email =", repr(new_view.email))

    print("\n=== Несовместимое изменение: тип поля 2 string -> int32 ===")
    FieldProto = descriptor_pb2.FieldDescriptorProto
    broken_file = descriptor_pb2.FileDescriptorProto(name="broken.proto", package="broken", syntax="proto3")
    broken_message = broken_file.message_type.add(name="User")
    broken_message.field.add(name="id", number=1, type=FieldProto.TYPE_INT64, label=FieldProto.LABEL_OPTIONAL)
    broken_message.field.add(name="name", number=2, type=FieldProto.TYPE_INT32, label=FieldProto.LABEL_OPTIONAL)

    pool = descriptor_pool.DescriptorPool()
    pool.Add(broken_file)
    BrokenUser = message_factory.GetMessageClass(pool.FindMessageTypeByName("broken.User"))

    broken = BrokenUser.FromString(user_v1.User(id=3, name="Eve").SerializeToString())
    print("id =", broken.id, "| name =", broken.name)   # name == 0, ошибки нет!


if __name__ == "__main__":
    main()
