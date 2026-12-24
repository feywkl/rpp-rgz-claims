# РГЗ Вариант 5 Волков Квашнина

![pipeline](https://github.com/feywkl/rpp-rgz-claims/actions/workflows/pipeline.yml/badge.svg)

## О работе

Вариант 5, рекламации поставщикам. Рекламация это претензия к поставщику, когда в партии нашли брак или товара не хватает.

Как идёт процесс: склад находит брак при приёмке, отдел качества оформляет рекламацию. Потом склад осматривает партию, а юрист в это же время проверяет договор. Если всё подтвердилось, рекламация уходит поставщику, на ответ у него 10 дней. Он её признаёт или отказывает, а если не ответил, рекламация закрывается по сроку.

Что хранится в базе:

- `claims` - сами рекламации: номер, статус, поставщик, номер партии, дата поставки, тип и количество брака, сумма, результаты осмотра и проверки договора, срок ответа
- `claim_history` - история: кто, когда и какое действие сделал, из какого статуса в какой перешла рекламация

Статусы:

| Код | Что значит |
|---|---|
| draft | черновик |
| on_inspection | на проверке у склада и юриста |
| inspected | проверена |
| sent_to_supplier | отправлена поставщику |
| satisfied | поставщик признал |
| rejected | отклонена |
| expired | закрыта по сроку |
| cancelled | отменена |

Стек: Python 3.12, FastAPI, SQLAlchemy, PostgreSQL 16, Docker, GitHub Actions.

## Запуск

Нужен Docker. В `.env` указать свой пароль для базы.

```
cp .env.example .env
docker compose up -d --build
curl http://localhost:8000/health
```

Должно вернуться `{"status":"ok","db":"ok"}`. Swagger: http://localhost:8000/docs

Остановить: `docker compose down`, вместе с данными: `docker compose down -v`.

## Как пользоваться

Роль передаётся в заголовке `X-Role`, имя в `X-Actor` (латиницей).

| Роль | Кто | Действия |
|---|---|---|
| quality | отдел качества | create, submit, send, reject, return_for_rework, cancel |
| warehouse | склад | inspect |
| lawyer | юрист | legal_review |
| supplier | поставщик | accept, decline |
| system | система | expire |

Создать рекламацию:

```
curl -X POST http://localhost:8000/api/v1/claims \
  -H "Content-Type: application/json" -H "X-Role: quality" -H "X-Actor: volkov" \
  -d '{"supplier_name":"ООО Подшипник","batch_number":"P-115","delivery_date":"2026-12-01","defect_type":"quality","defect_qty":50,"claim_amount":75000}'
```

Отправить на проверку (id взять из ответа):

```
curl -X POST http://localhost:8000/api/v1/claims/<id>/actions/submit \
  -H "X-Role: quality" -H "X-Actor: volkov"
```

История: `GET /api/v1/claims/<id>/history`

Все переходы между статусами в [docs/transitions.md](docs/transitions.md), схемы там же в `docs`.

## Тесты

Для тестов нужна отдельная база, в compose порт базы наружу не открыт.

```
docker run -d --name claims-test -e POSTGRES_DB=claims -e POSTGRES_PASSWORD=test -p 5432:5432 postgres:16
pip install -r requirements.txt -r requirements-dev.txt
export POSTGRES_PASSWORD=test
python -m scripts.create_schema
ruff check .
pytest
```

## CI/CD

На pull request в main запускаются lint, test и build. После слияния ещё deploy: поднимает compose и проверяет, что рекламация создаётся и отправляется на проверку. Пароль базы лежит в секрете `POSTGRES_PASSWORD`.
