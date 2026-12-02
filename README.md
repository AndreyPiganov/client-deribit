# История индексных цен Deribit

Сервис раз в минуту получает индексные цены `btc_usd` и `eth_usd` с Deribit и сохраняет их в PostgreSQL. FastAPI отдаёт историю, последний замер и выборку за день UTC. Веб-интерфейс на React и TypeScript отображает эти данные.

## Структура проекта

| Путь | Содержимое |
| --- | --- |
| `backend/` | FastAPI, Celery, клиент `aiohttp`, репозиторий PostgreSQL, миграции Alembic и тесты |
| `frontend/` | React, TypeScript и Vite |
| `infra/` | Dockerfile, запуск процессов и конфигурация `infra/nginx/nginx.conf` |
| `docker-compose.yml` | Два контейнера `app` и `db` |

```text
backend/deribit_tracker/
├── domain/        # Модель замера и допустимые тикеры
├── application/   # Сценарии сбора и чтения, интерфейсы источника и хранилища
├── adapters/      # HTTP-маршруты FastAPI, клиент Deribit и PostgreSQL-репозиторий
└── entrypoints/   # Конфигурация и сборка зависимостей для Uvicorn, worker и Beat
```

## Запуск

Понадобятся Docker с Linux-контейнерами и Docker Compose v2. Для первого запуска требуется доступ к реестрам образов и пакетов, а для сбора цен — к публичному API Deribit.

Скопируйте `.env.example` в `.env` из корня проекта.

```powershell
Copy-Item .env.example .env
```

В Bash используйте `cp .env.example .env`. Пароль в примере предназначен для локального запуска. Установите свой `POSTGRES_PASSWORD` до первого запуска, если нужен другой пароль. PostgreSQL создаёт пользователя и базу при инициализации тома.

```bash
docker compose up --build -d --wait
docker compose ps
```

- Веб-интерфейс доступен по адресу [http://127.0.0.1:8080](http://127.0.0.1:8080).
- При открытии экрана история ограничена текущими сутками UTC. Кнопка «Вся история» загружает все замеры выбранного тикера.
- Swagger UI доступен по адресу [http://127.0.0.1:8080/docs](http://127.0.0.1:8080/docs).
- Первые цены появляются после ближайшего минутного запуска Beat. История до первого замера пуста.

`APP_PORT` меняет порт на хосте. `APP_BIND` по умолчанию равен `127.0.0.1`. PostgreSQL доступен контейнеру `app` по имени `db`. `DERIBIT_BASE_URL` задаёт адрес API Deribit, по умолчанию используется основной API биржи.

Эти команды показывают журналы, проверяют записи в БД и останавливают приложение.

```bash
docker compose logs -f app
docker compose logs --tail=80 db
docker compose exec db psql -U deribit -d deribit -c "SELECT ticker, COUNT(*) AS samples FROM price_quotes GROUP BY ticker ORDER BY ticker"
docker compose down
```

В команде `psql` используются значения из `.env.example`. `Ctrl+C` завершает просмотр логов. `docker compose down` сохраняет цены в томе `pgdata`. При запуске контейнер `app` дожидается готовности PostgreSQL, применяет миграции и подготавливает очередь. Затем стартуют Nginx, Uvicorn, Celery worker и Beat.

Если цены остаются пустыми дольше двух минут, проверьте `docker compose logs --tail=100 app`. В логах Beat есть отправка задач по каждому тикеру, а в логах worker — результат выполнения или причина ошибки запроса.

## API

Параметр `ticker` обязателен во всех запросах. Допустимые значения `btc_usd` и `eth_usd`.

| Метод | Query-параметры | Ответ |
| --- | --- | --- |
| `GET /prices` | `ticker` | Все замеры от новых к старым |
| `GET /prices/latest` | `ticker` | Последний замер или `404`, если история пуста |
| `GET /prices/by-date` | `ticker`, `date=YYYY-MM-DD` | Замеры за календарные сутки UTC от новых к старым |

Списки без записей возвращают `[]`. При отсутствии обязательного параметра или некорректном значении API отвечает `422`.

```bash
curl "http://127.0.0.1:8080/prices?ticker=btc_usd"
curl "http://127.0.0.1:8080/prices/latest?ticker=eth_usd"
curl "http://127.0.0.1:8080/prices/by-date?ticker=btc_usd&date=2026-12-02"
```

В Windows PowerShell используйте `curl.exe`. Для последнего примера подставьте дату, за которую сервис успел собрать данные.

Пример одной записи с ценой в долларах и временем замера.

```json
{
  "ticker": "btc_usd",
  "price": "92435.125",
  "timestamp": 1796211000
}
```

## Тесты и разработка

Тесты бэкенда выполняются с Python 3.12. По умолчанию запускаются модульные тесты с подменами Deribit и репозитория.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

В Bash после создания окружения используйте `.venv/bin/python` в обеих командах.

Чтобы дополнительно проверить SQL на PostgreSQL, сначала запустите Compose, затем выполните из корня проекта следующую команду. Одноразовый контейнер получает настройки БД от сервиса `app`. Тесты работают во временных таблицах отдельного соединения.

```bash
docker compose run --rm --no-deps -v ./backend:/tests:ro -w /tests -e RUN_POSTGRES_TESTS=1 app sh -ec "python -m pip install --user -r requirements-dev.txt && python -m pytest -p no:cacheprovider -q"
docker compose exec app alembic check
```

Для разработки фронтенда нужны Node.js 22.12+ и npm. Сначала запустите Compose, затем выполните команды из корня проекта.

```bash
cd frontend
npm ci
npm run build
npm run dev
```

`npm run build` проверяет типы и собирает статические файлы. Dev-сервер Vite проксирует API на `http://127.0.0.1:8080`. Если изменили `APP_PORT`, задайте `BACKEND_URL` для Vite или добавьте его в локальный `frontend/.env.local`.

## Design decisions

- **Границы слоёв.** `domain/prices.py` описывает тикер и замер. `application/use_cases.py` содержит сценарии сбора и чтения. Контракты с внешними системами определены в `application/ports.py`. Клиент Deribit и PostgreSQL-репозиторий реализуют эти интерфейсы. Фабрики связывают зависимости при запуске процесса, благодаря чему сценарии можно тестировать с подменами.
- **Индексная цена и точность.** Клиент использует публичный метод `public/get_index_price` и поле `result.index_price`. Цена разбирается как `Decimal`, хранится в `NUMERIC` и сериализуется в десятичную строку, чтобы сохранить точность в JSON. [Метод Deribit](https://docs.deribit.com/api-reference/market-data/public-get_index_price)
- **Время и запросы.** `timestamp` содержит момент успешного получения цены в секундах Unix. Составной ключ `(ticker, timestamp)` поддерживает сортировку по времени и пропускает повторную вставку того же замера. Фильтр дня использует интервал от 00:00 UTC включительно до 00:00 следующих суток исключительно.
- **Расписание.** Один Celery Beat отправляет две независимые задачи в начале каждой минуты UTC. Worker обрабатывает их последовательно. Сбой одного запроса не мешает задаче второго тикера. Следующая попытка выполняется по расписанию. При длительном простое worker пропускает задачи с истёкшим сроком выполнения.
- **Два контейнера.** PostgreSQL хранит замеры и обслуживает очередь Celery через SQLAlchemy-транспорт Kombu. Таблицами очереди управляет Kombu. Ежедневно в 03:15 UTC worker удаляет из своей очереди доставленные сообщения старше семи суток. История цен хранится отдельно. Nginx раздаёт собранный React и перенаправляет API-запросы в FastAPI на том же origin. В контейнере `app` скрипт запуска завершает остальные дочерние процессы, если один из них вышел. [Транспорт Kombu](https://docs.celeryq.dev/projects/kombu/en/stable/reference/kombu.transport.sqlalchemy.html)

## Публикация в GitLab

После отправки итоговых коммитов в GitHub откройте GitLab и выберите **New project/repository → Import project → GitHub**. Подключите аккаунт GitHub, выберите `client-deribit` и дождитесь завершения импорта. Сверьте SHA последнего коммита с GitHub и проверьте, что у проверяющего есть доступ к проекту. [Инструкция GitLab](https://docs.gitlab.com/user/project/import/github/)
