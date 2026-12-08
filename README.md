# Protocol Buffers и gRPC на практике — локальная версия

Практикум по дисциплине «Программирование на Python» (лекция 2 «Микросервисы.
Проектирование веб-сервисов»), перенесённый из Google Colab в локальное окружение
(Windows / Linux / macOS) и доведённый до развёртывания двух микросервисов.

Исходный материал — борд `Protobuf_gRPC_практика.ipynb`. Здесь он разложен на
обычные Python-файлы, дополнен `proto`-контрактами, тестами, Docker-образами и
`compose.yaml`; адаптированная копия борда лежит в `notebook/`.

**Отчёт о развёртывании и работе сервиса:** [REPORT.md](REPORT.md).

## Что внутри

| Часть практикума | Каталог | Содержание |
|---|---|---|
| 1. Protobuf без gRPC | `01_protobuf/` | сообщение `Book`, сериализация, сравнение с JSON, значения по умолчанию, `oneof` |
| 2. Как устроены байты | `01_protobuf/` | ручной разбор wire-формата, varint/zigzag, эволюция схемы v1 → v2 |
| 3. Первый gRPC-сервис | `02_grpc_basics/` | `Greeter`: `SayHello`, `SayHelloAgain`, `SayMyName` |
| 4. Потоковые вызовы | `03_streaming/` | серверный поток, клиентский поток, двунаправленный поток |
| 5. Ошибки и дедлайны | `04_advanced/` | `LibraryService`: коды статуса, метаданные, дедлайн, `grpc.aio`, reflection |
| 6. Микросервисы | `microservices/` | Recommendations (gRPC) + Marketplace (FastAPI/REST), тесты, Docker, Compose |

## Быстрый старт

### Windows (PowerShell)

```powershell
git clone https://github.com/lin522741/protobuf-grpc-practice.git
cd protobuf-grpc-practice

powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

Скрипт создаёт `.venv`, ставит зависимости и генерирует код из `.proto`.

### Linux / macOS

```bash
git clone https://github.com/lin522741/protobuf-grpc-practice.git
cd protobuf-grpc-practice

chmod +x scripts/*.sh
./scripts/setup.sh
```

Дальше все команды выполняются интерпретатором из `.venv`
(`.venv\Scripts\python.exe` в Windows, `.venv/bin/python` в Linux/macOS).

### Запуск частей

```powershell
# Часть 1-2: protobuf без сети
.\.venv\Scripts\python.exe 01_protobuf\demo_serialization.py
.\.venv\Scripts\python.exe 01_protobuf\benchmark.py
.\.venv\Scripts\python.exe 01_protobuf\raw_bytes.py
.\.venv\Scripts\python.exe 01_protobuf\schema_evolution.py

# Часть 3: сервер в одном терминале, клиент в другом
.\.venv\Scripts\python.exe 02_grpc_basics\greeter_server.py
.\.venv\Scripts\python.exe 02_grpc_basics\greeter_client.py

# Часть 4: потоковые вызовы (клиент поднимает сервер сам)
.\.venv\Scripts\python.exe 03_streaming\stats_client.py

# Часть 5: метаданные, коды статуса, дедлайны, асинхронный клиент
.\.venv\Scripts\python.exe 04_advanced\library_client.py
```

### Микросервисы

Локально, без Docker:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_microservices.ps1
# REST:  http://127.0.0.1:8000/api/v1/recommendations?user_id=1&category=mystery&max_results=3
# Swagger: http://127.0.0.1:8000/docs
# Главная: http://127.0.0.1:8000/
```

Проверка работающего сервиса (запросы + тесты):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\smoke_test.ps1
```

Docker Compose:

```bash
cd microservices
docker compose up --build -d
docker compose ps
curl "http://127.0.0.1:8000/api/v1/recommendations?user_id=1"
docker compose exec recommendations pytest -q
docker compose exec marketplace pytest -q test_marketplace_integration.py
docker compose down
```

## Структура репозитория

```
protobuf-grpc-practice/
├── protos/                         # контракты частей 1-5
│   ├── library/v1/library.proto
│   ├── library/v1/library_service.proto
│   ├── encoding_demo.proto
│   ├── evolution/v1/user.proto
│   ├── evolution/v2/user.proto
│   ├── helloworld.proto
│   └── stats.proto
├── 01_protobuf/                    # части 1-2
├── 02_grpc_basics/                 # часть 3
├── 03_streaming/                   # часть 4
├── 04_advanced/                    # часть 5
├── microservices/                  # часть 6
│   ├── protos/recommendations.proto
│   ├── recommendations/            # gRPC-сервис + тесты + Dockerfile
│   ├── marketplace/                # FastAPI-приложение + тесты + Dockerfile
│   ├── compose.yaml
│   └── .dockerignore
├── notebook/                       # борд, адаптированный под локальный запуск
├── scripts/                        # setup / generate / run / smoke_test
├── evidence/                       # логи прогонов (используются в отчёте)
├── requirements.txt
└── REPORT.md
```

Сгенерированный из `.proto` код (`gen/`, `*_pb2*.py`) в репозиторий не попадает —
он создаётся `scripts/generate.ps1` / `generate.sh` и указан в `.gitignore`.

## Отличия от версии для Colab

Команды настройки окружения изменены минимально — только там, где Colab
подменял окружение:

| Было в борде (Colab / Linux) | Стало локально |
|---|---|
| `python3 -m venv .venv` | `python -m venv .venv` |
| `source .venv/bin/activate` | `.\.venv\Scripts\Activate.ps1` (PowerShell) |
| `!{sys.executable} -m grpc_tools.protoc ...` | `subprocess.run([sys.executable, "-m", "grpc_tools.protoc", ...])` |
| `!ls library/v1` | `sorted(p.name for p in Path("library/v1").glob("*.py"))` |
| `!{sys.executable} greeter_client.py` | `subprocess.run([sys.executable, "greeter_client.py"], check=True)` |
| `!cd microservices/recommendations && pytest -q` | `subprocess.run([...], cwd="microservices/recommendations")` |

Содержательные правки понадобились в одном месте: в protobuf ≥ 6 присваивание
поля-сообщения целиком (`b.published_at = Timestamp()`) бросает `TypeError`, а не
`AttributeError`, как в версиях, с которыми писался борд. В `01_protobuf/demo_serialization.py`
перехватываются оба исключения.

## Проверенные версии

| Компонент | Версия |
|---|---|
| Python | 3.13.16 |
| grpcio / grpcio-tools | 1.86.0 / 1.86.0 |
| protobuf | 7.36.2 |
| FastAPI / uvicorn | 0.165.2 / 0.56.0 |
| pytest | 9.2.0 |
| ОС | Windows 11 25H2, сборка 26200.9457 |

Минимальные требования: Python 3.10+, `protoc` не нужен отдельно — он приходит
с пакетом `grpcio-tools`.
