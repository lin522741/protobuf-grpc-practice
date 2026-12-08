# Отчёт: развёртывание и работа сервиса

Практикум **«Protocol Buffers и gRPC на практике»** (дисциплина «Программирование на
Python», практика к лекции 2 «Микросервисы. Проектирование веб-сервисов»).

Исходный материал — борд `Protobuf_gRPC_практика.ipynb`, рассчитанный на Google Colab.
Работа выполнена **локально**: команды настройки окружения адаптированы под локальную
машину, все шаги пройдены, два микросервиса развёрнуты и проверены. Ниже — протокол
выполнения с фактическими выводами команд (они же сохранены в каталоге `evidence/`).

| | |
|---|---|
| ОС | Windows 11 25H2, сборка 26200.9457 |
| Процессор / ОЗУ | Intel Core Ultra 5 125H / 23,5 ГБ |
| Python | 3.13.16 (venv `.venv`) |
| grpcio / grpcio-tools | 1.86.0 / 1.86.0 |
| protobuf | 7.36.2 |
| FastAPI / uvicorn | 0.165.2 / 0.56.0 |
| pytest | 9.2.0 |
| Оболочка | PowerShell 7 |

---

## 1. Что требовалось и что сделано

Борд состоит из шести частей:

1. Protocol Buffers без gRPC — описание данных в `.proto`, генерация классов,
   сериализация, сравнение с JSON.
2. Разбор двоичного формата вручную, varint/zigzag, правила совместимости схем.
3. Первый gRPC-сервис Hello World и расширение контракта новым методом.
4. Три вида потоковых вызовов.
5. Ошибки, дедлайны, метаданные, асинхронный клиент.
6. Два микросервиса: Recommendations (gRPC) и Marketplace (FastAPI + REST), запуск
   локально и в Docker Compose.

Сделано:

* контракты и код всех шести частей перенесены в обычные файлы репозитория;
* каждая часть выполнена на локальной машине, выводы сохранены;
* борд адаптирован под локальный запуск и прогнан целиком (107 ячеек, 0 ошибок) —
  версия с выводами лежит в `notebook/Protobuf_gRPC_practice_local.ipynb`;
* два микросервиса подняты, протестированы, снят отказ одного из них;
* подготовлены Docker-образы и `compose.yaml`, конфигурация проверена `docker compose config`
  (ограничение по запуску контейнеров на этой машине — в разделе 9).

---

## 2. Адаптация команд из Colab под локальное окружение

Colab подменяет окружение: там Linux, готовый Python и запуск ячеек через `!`-команды.
Локально меняются только эти места — содержательная часть практикума не менялась.

| В борде (Colab / Linux) | Локально (Windows / PowerShell) | Почему |
|---|---|---|
| `python3 -m venv .venv` | `python -m venv .venv` | в Windows интерпретатор называется `python`, `python3` нет |
| `source .venv/bin/activate` | `.\.venv\Scripts\Activate.ps1` | другой путь и другой синтаксис активации |
| `pip install ...` в терминале | `%pip install ...` в ячейке (как в борде) | `%pip` ставит пакеты именно в окружение ядра — работает и локально |
| `!{sys.executable} -m grpc_tools.protoc ...` | `subprocess.run([sys.executable, "-m", "grpc_tools.protoc", ...], check=True)` | `!` — синтаксис IPython для shell; `subprocess` переносим между ОС и не зависит от того, какой shell настроен |
| `!ls library/v1` | `sorted(p.name for p in Path("library/v1").glob("*.py"))` | `ls` в PowerShell — это алиас `Get-ChildItem` с другими ключами, надёжнее средствами Python |
| `!cd microservices/recommendations && pytest -q` | `subprocess.run([...], cwd="microservices/recommendations", check=True)` | `&&` в PowerShell 5.1 не работает, а `cd` внутри `!` не влияет на следующий вызов |
| — | путь к сгенерированному коду добавлен в `sys.path` (`gen/`) | в ноутбуке это делал рабочий каталог ядра, в скриптах путь задаётся явно |

Одна правка понадобилась из-за версии библиотеки, а не из-за ОС:

```python
# было в борде (protobuf 4.x/5.x):
try:
    b.published_at = Timestamp()
except AttributeError as error:
    print("AttributeError:", error)

# стало (protobuf 7.36.2 бросает TypeError):
try:
    b.published_at = Timestamp()
except (AttributeError, TypeError) as error:
    print(f"{type(error).__name__}: {error}")
```

Проверка на локальной машине это подтверждает — сообщение об ошибке теперь такое:

```
TypeError: Fail to convert to Timestamp. Expected a datetime object got Timestamp
```

Ещё одно отличие: сообщение `ValueError` для поля без presence в protobuf 7 стало
информативнее — `Field library.v1.Book.title does not have presence.`

---

## 3. Подготовка окружения

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File scripts\generate.ps1
```

Установленные версии:

```
python 3.13.16
grpcio 1.86.0
protobuf 7.36.2
fastapi 0.165.2
uvicorn 0.56.0
pytest 9.2.0
```

Генерация кода из контрактов (`protoc` вызывается как модуль `grpc_tools.protoc`,
отдельная установка компилятора не нужна):

```powershell
.\.venv\Scripts\python.exe -m grpc_tools.protoc -I protos --python_out=gen --pyi_out=gen `
    --grpc_python_out=gen protos\library\v1\library.proto ...
```

Результат в `gen/`:

```
gen\encoding_demo_pb2.py
gen\helloworld_pb2.py
gen\helloworld_pb2_grpc.py
gen\stats_pb2.py
gen\stats_pb2_grpc.py
gen\evolution\v1\user_pb2.py
gen\evolution\v2\user_pb2.py
gen\library\v1\library_pb2.py
gen\library\v1\library_service_pb2.py
gen\library\v1\library_service_pb2_grpc.py
```

Для микросервисов код генерируется отдельно, в каталог каждого сервиса (как в борде):

```
microservices\recommendations\recommendations_pb2.py, recommendations_pb2_grpc.py
microservices\marketplace\recommendations_pb2.py,     recommendations_pb2_grpc.py
```

---

## 4. Часть 1. Protobuf без gRPC

```powershell
.\.venv\Scripts\python.exe 01_protobuf\demo_serialization.py
```

Сообщение `Book` со всеми видами полей (скаляры, `repeated`, `map`, `Timestamp`, `oneof`):

```
id: 1
title: "Solaris"
authors {
  name: "Stanisław Lem"
  birth_year: 1921
}
genre: GENRE_FICTION
attributes { key: "publisher" value: "MON" }
attributes { key: "language"  value: "pl" }
published_at { seconds: -283996800 }
isbn: "978-0-15-602760-1"
```

Сериализация и разбор:

```
bytes 100 байт
08 01 12 07 53 6f 6c 61 72 69 73 1a 13 0a 0e 53 74 61 6e 69 73 c5 82 61 77 20 4c 65 6d
10 81 0f 20 01 2a 10 0a 09 70 75 62 6c 69 73 68 65 72 12 03 4d 4f 4e 2a 0e 0a 08 6c 61
6e 67 75 61 67 65 12 02 70 6c 32 0b 08 80 9b ca f8 fe ff ff ff ff 01 3a 11 39 37 38 ...
Объекты равны: True
Заголовок после разбора: Solaris
```

То же сообщение в JSON по правилам protobuf:

```json
{"id": "1", "title": "Solaris", "authors": [{"name": "Stanis\u0142aw Lem", "birthYear": 1921}],
 "genre": "GENRE_FICTION", "attributes": {"language": "pl", "publisher": "MON"},
 "publishedAt": "1961-01-01T00:00:00Z", "isbn": "978-0-15-602760-1"}
```

```
JSON:     243 байт
protobuf: 100 байт
```

Видно обе особенности формата: `int64 id` записан строкой (JavaScript не хранит такие
числа точно), `publishedAt` — строка RFC 3339, имя поля — lowerCamelCase.

Каталог из 1000 книг (`benchmark.py`):

```
protobuf:   49566 байт
JSON:      152597 байт  (в 3.1 раза больше)

Сериализация: protobuf 0.103 мс, json 1.035 мс
Разбор:       protobuf 0.367 мс, json 0.965 мс
```

Значения по умолчанию и наличие поля:

```
'' 0 0 [] {}
Пустое сообщение занимает 0 байт
published_at задано? False
birth_year задано? False
birth_year задано после присваивания 0? True
ValueError: Field library.v1.Book.title does not have presence.
```

`oneof` и проверка типов:

```
Задано: isbn
Задано: ebook_url | isbn теперь: ''
                      '1' -> TypeError: 'str' object cannot be interpreted as an integer
   1180591620717411303424 -> ValueError: Value out of range: 1180591620717411303424
                      1.5 -> TypeError: 'float' object cannot be interpreted as an integer
TypeError: Fail to convert to Timestamp. Expected a datetime object got Timestamp
published_at после CopyFrom: 1970-01-01 00:00:00
```

---

## 5. Часть 2. Как устроены байты

Ручной разбор сообщения без схемы (`raw_bytes.py`) — только номера полей и wire type:

```
поле  1  VARINT  1
поле  2  LEN     b'Solaris'
поле  3  LEN     b'\n\x0eStanis\xc5\x82aw Lem\x10\x81\x0f'
поле  4  VARINT  1
поле  5  LEN     b'\n\tpublisher\x12\x03MON'
поле  5  LEN     b'\n\x08language\x12\x02pl'
поле  6  LEN     b'\x08\x80\x9b\xca\xf8\xfe\xff\xff\xff\xff\x01'
поле  7  LEN     b'978-0-15-602760-1'

  поле  1  LEN     b'Stanis\xc5\x82aw Lem'
  поле  2  VARINT  1921
```

Кодирование значений:

| Сообщение | Байты | Размер |
|---|---|---|
| `a = 150` | `08 96 01` | 3 |
| `b = 'testing'` | `12 07 74 65 73 74 69 6e 67` | 9 |
| `negative = -1` (`int32`) | `18 ff ff ff ff ff ff ff ff ff 01` | 11 |
| `zigzag = -1` (`sint32`) | `20 01` | 2 |
| `zigzag = 1` (`sint32`) | `20 02` | 2 |
| `nums = [1, 2, 300]` | `2a 04 01 02 ac 02` | 6 |

Отрицательное число в `int32` занимает 10 байт значения, а `sint32` с zigzag — один.
Список упакован: один ключ `2a` (поле 5, LEN), длина `04`, затем значения подряд.

Эволюция схемы (`schema_evolution.py`):

```
v1 читает данные v2: id: 1
name: "Ann"

email старому коду неизвестен, но сохранён: True
После пересылки через старый код: id: 1
name: "Ann"
email: "ann@example.com"

v2 читает данные v1: id: 2
name: "Bob"
 email = ''

--- несовместимое изменение: тип поля 2 string -> int32 ---
id = 3 | name = 0
```

Последняя строка — главный вывод части: несовместимое изменение типа **не даёт ошибки**,
строка просто уходит в неизвестные поля, а `name` получает значение по умолчанию.

---

## 6. Часть 3. Первый gRPC-сервис

Сервер в первом терминале:

```powershell
.\.venv\Scripts\python.exe 02_grpc_basics\greeter_server.py
Server started, listening on 50051
```

Клиент во втором:

```powershell
.\.venv\Scripts\python.exe 02_grpc_basics\greeter_client.py
Will try to greet world ...
Greeter client received: Hello, you!
Greeter client received: Hello again, you!
— You're Heisenberg.
— You're goddamn right.
```

Третья пара строк — уже расширенный контракт: в `helloworld.proto` добавлен метод
`SayMyName` со своими сообщениями `MyNameRequest`/`MyNameReply`, код перегенерирован,
метод реализован на сервере.

Демонстрация типичной ошибки — в метод передано сообщение **ответа** вместо запроса:

```powershell
.\.venv\Scripts\python.exe 02_grpc_basics\wrong_type_client.py
Ответ сервера: — You're Heisenberg.
— You're goddamn right.
```

Вызов прошёл успешно, хотя тип аргумента неверен: в двоичном сообщении нет имени типа,
а у `MyNameReply` и `MyNameRequest` поле 1 — строка, поэтому байты совпадают. Ошибка
обнаружилась бы только при расхождении номеров или типов полей — и тогда данные тихо
потерялись бы.

---

## 7. Часть 4. Потоковые вызовы

```powershell
.\.venv\Scripts\python.exe 03_streaming\stats_client.py
```

Серверный поток — ответы приходят по мере готовности:

```
Stats server listening on 50053

=== Серверный поток: Countdown(5) ===
 0.0 с: 5
 0.2 с: 4
 0.4 с: 3
 0.6 с: 2
 0.8 с: 1
 1.0 с: 0
```

Клиентский поток — отправляем генератор, получаем один ответ:

```
=== Клиентский поток: Sum([1, 2, 3.5, 10]) ===
Сумма 16.5 из 4 чисел
```

Двунаправленный поток — отправка и получение чередуются:

```
=== Двунаправленный поток: RunningAverage ===
  -> отправляем 10
  <- среднее после 1 чисел: 10.0
  -> отправляем 20
  <- среднее после 2 чисел: 15.0
  -> отправляем 30
  <- среднее после 3 чисел: 20.0
  -> отправляем 40
  <- среднее после 4 чисел: 25.0
```

Отмена потока клиентом и ошибка `INVALID_ARGUMENT`:

```
20 19 18 17
Вызов завершён: StatusCode.CANCELLED
Ошибка: StatusCode.INVALID_ARGUMENT — start must be >= 0
```

На сервере при этом сработала проверка `context.is_active()`:

```
Countdown: клиент отключился
```

---

## 8. Часть 5. Ошибки, дедлайны, метаданные, асинхронный клиент

```powershell
.\.venv\Scripts\python.exe 04_advanced\library_client.py
LibraryService listening on 50052
```

Метаданные (передаются в заголовках HTTP/2, а не в теле сообщения):

```
=== 5.1. Метаданные ===
Solaris — Stanisław Lem
Метаданные ответа: {'x-request-id': 'req-42', 'x-served-by': 'library-1'}
```

Коды статуса и серверный поток с фильтром:

```
=== 5.2. Коды статуса ===
id=2: A Brief History of Time
id=999: NOT_FOUND — Book 999 not found
id=0: INVALID_ARGUMENT — id must be positive

=== 5.2. Серверный поток с фильтром: только фантастика ===
1 Solaris
4 Roadside Picnic
```

Три сценария с токеном и дедлайном:

```
=== 5.3. Токен в метаданных и дедлайны ===
без токена          0.0 с  UNAUTHENTICATED — Missing or invalid token
короткий дедлайн    0.5 с  DEADLINE_EXCEEDED — Deadline Exceeded
BuildReport: клиент больше не ждёт, прекращаем работу
успех               1.0 с  OK: 4 книги, {'GENRE_SCIENCE': 1, 'GENRE_HISTORY': 1, 'GENRE_FICTION': 2}
```

Строка `BuildReport: клиент больше не ждёт...` — серверная сторона дедлайна: сервер
заметил, что клиент ушёл, и прекратил работу, не досчитывая отчёт.

Асинхронный клиент `grpc.aio` — независимые вызовы выполняются параллельно:

```
=== 5.4. Асинхронный клиент grpc.aio ===
id=1: Solaris
id=2: A Brief History of Time
id=3: The Guns of August
id=4: Roadside Picnic
id=42: NOT_FOUND
```

Сервер включает **server reflection**, поэтому его схему можно смотреть `grpcurl`
без локальных `.proto`:

```bash
grpcurl -plaintext localhost:50052 list
grpcurl -plaintext -d '{"id": 1}' localhost:50052 library.v1.LibraryService/GetBook
```

---

## 9. Часть 6. Микросервисы Recommendations и Marketplace

### 9.1. Архитектура

```mermaid
flowchart LR
    B["Браузер / curl"] -- "HTTP, REST, JSON" --> M["Marketplace<br/>FastAPI + uvicorn<br/>:8000"]
    M -- "gRPC, Protobuf<br/>grpc.aio, deadline 2 s" --> R["Recommendations<br/>gRPC-сервер<br/>:50051"]
    subgraph compose["Docker Compose, сеть grpc-marketplace_default"]
        M
        R
    end
```

Снаружи — REST с документацией OpenAPI на `/docs`, внутри — gRPC. Канал до
Recommendations создаётся один раз в `lifespan` приложения и закрывается при остановке;
адрес берётся из переменной окружения `RECOMMENDATIONS_HOST` (локально `localhost`,
в Compose — имя сервиса `recommendations`).

### 9.2. Локальный запуск (без Docker)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_microservices.ps1
Recommendations запущен, PID 11420
Marketplace запущен, PID 44536

Оба сервиса работают:
  REST API :  http://127.0.0.1:8000/api/v1/recommendations?user_id=1&category=mystery&max_results=3
  Swagger  :  http://127.0.0.1:8000/docs
  Главная  :  http://127.0.0.1:8000/
```

Запросы к API:

```powershell
Invoke-WebRequest "http://127.0.0.1:8000/api/v1/recommendations?user_id=1&category=science_fiction&max_results=2"
HTTP 200
[{"id":8,"title":"Solaris"},{"id":6,"title":"Ender's Game"}]
```

```powershell
Invoke-WebRequest "http://127.0.0.1:8000/api/v1/recommendations?user_id=7&category=self_help&max_results=3"
[{"id":9,"title":"The 7 Habits of Highly Effective People"},
 {"id":11,"title":"Man's Search for Meaning"},
 {"id":10,"title":"How to Win Friends and Influence People"}]
```

Валидация FastAPI срабатывает до вызова gRPC-сервиса:

```
GET /api/v1/recommendations?user_id=1&max_results=50  ->  HTTP 422
Input should be less than or equal to 10
```

Главная страница (HTML собирается на сервере из ответа gRPC):

```html
<!doctype html>
<html lang="en">
  <head><meta charset="utf-8"><title>Online Books For You</title></head>
  <body>
    <h1>Mystery books you may like</h1>
    <ul>
      <li>The Name of the Rose</li>
      <li>Murder on the Orient Express</li>
      <li>The Maltese Falcon</li>
    </ul>
  </body>
</html>
```

Скриншоты работающего сервиса (сняты headless-Chrome с живого процесса):

![Главная страница Marketplace](evidence/screenshots/01_homepage.png)

![Swagger UI: документация REST API](evidence/screenshots/02_swagger.png)

### 9.3. Тесты

```powershell
cd microservices\recommendations; .\..\..\.venv\Scripts\python.exe -m pytest -q
.....                                                                    [100%]
5 passed in 0.21s

cd ..\marketplace; ..\..\.venv\Scripts\python.exe -m pytest -q test_marketplace_integration.py
..                                                                       [100%]
2 passed in 0.18s
```

Пять тестов Recommendations — это два модульных вызова метода без сети (`context=None`),
фикстура с настоящим сервером на свободном порту (`port=0`) и три параметризованных
проверки кодов ошибок: `INVALID_ARGUMENT` при `max_results=0` и при незаданной
категории, `NOT_FOUND` при неизвестном значении enum.

Те же проверки автоматизированы в `scripts/smoke_test.ps1` (запросы к API + оба набора
тестов); на локальном стенде скрипт завершился успешно:

```
=== Валидация FastAPI: max_results=50 -> 422 ===
422 Unprocessable Entity
=== Схема OpenAPI: список путей ===
/api/v1/recommendations
=== Тесты ===
5 passed in 0.42s
2 passed in 0.19s
```

### 9.4. Отказ зависимого сервиса

Останавливаем Recommendations и повторяем запрос — Marketplace не падает:

```
Останавливаю Recommendations (PID 11420)
GET /api/v1/recommendations?user_id=1  ->  HTTP 503
{"detail": "Recommendations service is unavailable"}
```

Так работает обработка `grpc.aio.AioRpcError`: `INVALID_ARGUMENT` превращается в `400`,
любая другая ошибка (в том числе недоступность) — в `503`.

---

## 10. Контейнеризация и Docker Compose

### 10.1. Образы

Каждый сервис собирается из общего контекста `microservices/`, чтобы в образ попал
каталог `protos/`; код из контракта генерируется **во время сборки**, поэтому
сгенерированные файлы не попадают в репозиторий и в образ из контекста
(`.dockerignore`).

```dockerfile
# microservices/recommendations/Dockerfile
FROM python:3.12-slim
WORKDIR /service/recommendations
COPY recommendations/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY protos/ /service/protos/
COPY recommendations/ .
RUN python -m grpc_tools.protoc -I ../protos --python_out=. --pyi_out=. \
    --grpc_python_out=. ../protos/recommendations.proto
EXPOSE 50051
CMD ["python", "recommendations.py"]
```

Порядок инструкций выбран под кэш слоёв: сначала `requirements.txt`, потом код.

### 10.2. Compose

```yaml
name: grpc-marketplace

services:
  recommendations:
    build: { context: ., dockerfile: recommendations/Dockerfile }
    image: recommendations
    healthcheck:
      test: ["CMD", "python", "-c", "import socket; socket.create_connection(('127.0.0.1', 50051), 2)"]
      interval: 3s
      timeout: 3s
      retries: 10
      start_period: 5s

  marketplace:
    build: { context: ., dockerfile: marketplace/Dockerfile }
    image: marketplace
    environment:
      RECOMMENDATIONS_HOST: recommendations
    ports:
      - "127.0.0.1:8000:8000"
    depends_on:
      recommendations:
        condition: service_healthy
```

Отличия от варианта в борде — два улучшения развёртывания: healthcheck для gRPC-сервиса
(у него нет HTTP-эндпоинта, поэтому проверяется открытый порт) и `depends_on` с условием
`service_healthy`, чтобы Marketplace стартовал после готовности Recommendations, а не
просто после её запуска. Порт Recommendations наружу не публикуется — сервис внутренний.

Команды развёртывания:

```bash
cd microservices
docker compose up --build -d
docker compose ps
docker compose logs -f marketplace
docker compose exec recommendations pytest -q
docker compose exec marketplace pytest -q test_marketplace_integration.py
curl "http://127.0.0.1:8000/api/v1/recommendations?user_id=1"
docker compose down
```

### 10.3. Проверка конфигурации

Конфигурация проверена клиентом Compose (разбор, подстановка переменных, валидация схемы):

```powershell
cd microservices
docker compose config
```

```
name: grpc-marketplace
services:
  marketplace:
    build:
      context: ...\protobuf-grpc-practice\microservices
      dockerfile: marketplace/Dockerfile
    depends_on:
      recommendations:
        condition: service_healthy
        required: true
    environment:
      RECOMMENDATIONS_HOST: recommendations
    image: marketplace
    ports:
      - mode: ingress
        host_ip: 127.0.0.1
        target: 8000
        published: "8000"
  recommendations:
    build: ...
    healthcheck:
      test: [CMD, python, -c, "import socket; socket.create_connection(('127.0.0.1', 50051), 2)"]
      timeout: 3s
      interval: 3s
      retries: 10
      start_period: 5s
networks:
  default: null
```

Файл валиден, ошибок и предупреждений нет.

### 10.4. Ограничение стенда: сборка образов не выполнена

Полноценный `docker compose up` на этой машине выполнить **не удалось**: Docker Desktop
не поднимает движок. Демон не отвечает, CLI возвращает:

```
failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine;
check if the path is correct and if the daemon is running
```

Причина в логе Docker Desktop (`%LOCALAPPDATA%\Docker\log\host\com.docker.backend.exe.log`):

```
[com.docker.backend.exe.wslexec][E] wsl.exe -l -v --all failed: exit status 0xffffffff
[com.docker.backend.exe.distro] wsl has no installed distributions
[com.docker.backend.exe.wslmigrate] provisioning the WSL2 engine using a data disk
[com.docker.backend.exe] backend process exited
```

То есть backend стартует, не находит готового WSL-дистрибутива с движком, пытается
развернуть его заново и завершается. Восстановление требует действий над системой
(переустановка WSL-дистрибутива `docker-desktop` / `wsl --update`, часто с правами
администратора и перезагрузкой), поэтому в рамках этой работы оно не выполнялось:
изменять системные компоненты без необходимости не стал.

Что это означает для результата: **все шаги практикума, включая оба микросервиса,
выполнены и проверены локально** (раздел 9), а конфигурация контейнеров проверена
синтаксически. На машине с работающим Docker достаточно выполнить:

```bash
cd microservices
docker compose up --build -d && docker compose ps
curl "http://127.0.0.1:8000/api/v1/recommendations?user_id=1"
```

---

## 11. Прогон борда целиком

Помимо скриптов, адаптированный борд выполнен end-to-end (ядро — то же venv):

```powershell
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --inplace `
    --ExecutePreprocessor.timeout=600 notebook\Protobuf_gRPC_practice_local.ipynb
[NbConvertApp] Writing 122889 bytes to Protobuf_gRPC_practice_local.ipynb
```

Итог: **107 ячеек, ни одной ошибки**, все выводы вшиты в файл. Ключевые ячейки
подтверждают результаты из разделов 4–9, в том числе:

```
cell 96: 200 [{'id': 8, 'title': 'Solaris'}, {'id': 7, 'title': 'Dune'}]
         422 Input should be less than or equal to 10
cell 99: 503 {'detail': 'Recommendations service is unavailable'}
```

Сам борд лежит в `notebook/Protobuf_gRPC_practice_local.ipynb`, полный дамп текстовых
выводов — в `evidence/07_notebook_outputs.txt`.

---

## 12. Итоги

| Шаг практикума | Статус | Где смотреть |
|---|---|---|
| 1.1–1.7 protobuf: `.proto`, генерация, сериализация, JSON, presence, `oneof` | выполнено | `01_protobuf/demo_serialization.py`, `benchmark.py` |
| 2.1–2.3 wire-формат, varint/zigzag, эволюция схемы | выполнено | `01_protobuf/raw_bytes.py`, `schema_evolution.py` |
| 3.1–3.4 Hello World, расширение контракта, ошибка типа аргумента | выполнено | `02_grpc_basics/` |
| 4 потоковые вызовы: серверный, клиентский, двунаправленный, отмена | выполнено | `03_streaming/` |
| 5.1–5.5 метаданные, коды статуса, дедлайны, `grpc.aio`, reflection | выполнено | `04_advanced/` |
| 6.1–6.3 Recommendations + Marketplace, локальный запуск, тесты | выполнено | `microservices/` |
| 6.4–6.5 Docker-образы и Compose | конфигурация готова и проверена, сборка на этой машине невозможна | `microservices/*/Dockerfile`, `compose.yaml`, раздел 10.4 |

Выводы по существу:

* protobuf компактнее JSON в 2,4 раза на одном сообщении и в 3,1 раза на каталоге из
  1000 книг; на Python выигрыш по скорости умеренный, потому что обе библиотеки на C;
* номера и типы полей — неизменяемая часть контракта: несовместимое изменение не даёт
  ошибки, а тихо портит данные (раздел 5);
* gRPC добавляет к protobuf сервисы, заглушки, HTTP/2, потоки, коды статуса, дедлайны и
  метаданные; дедлайн работает с обеих сторон — клиент получает `DEADLINE_EXCEEDED`,
  сервер видит, что работа больше не нужна, и останавливается;
* типовая схема «снаружи REST, внутри gRPC» собрана и проверена: FastAPI отдаёт JSON и
  OpenAPI, за рекомендациями ходит по gRPC, недоступность внутреннего сервиса
  превращается в `503`, а не в падение приложения.

---

## 13. Как воспроизвести

```powershell
git clone https://github.com/lin522741/protobuf-grpc-practice.git
cd protobuf-grpc-practice
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1      # venv + зависимости + генерация

.\.venv\Scripts\python.exe 01_protobuf\demo_serialization.py     # часть 1
.\.venv\Scripts\python.exe 01_protobuf\raw_bytes.py              # часть 2
.\.venv\Scripts\python.exe 02_grpc_basics\greeter_server.py      # часть 3, терминал 1
.\.venv\Scripts\python.exe 02_grpc_basics\greeter_client.py      # часть 3, терминал 2
.\.venv\Scripts\python.exe 03_streaming\stats_client.py          # часть 4
.\.venv\Scripts\python.exe 04_advanced\library_client.py         # часть 5

powershell -ExecutionPolicy Bypass -File scripts\run_microservices.ps1   # часть 6, локально
powershell -ExecutionPolicy Bypass -File scripts\smoke_test.ps1          # запросы + тесты
cd microservices; docker compose up --build -d                           # часть 6, Docker
```

Сырые логи прогонов, использованные в отчёте, лежат в `evidence/`.
