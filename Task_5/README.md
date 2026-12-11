# Event & Workshop Registration Management API

FastAPI + Pydantic v2 REST API with **SQLAlchemy 2.0 ORM + MySQL** (managed through MySQL Workbench).
6 sample events are seeded automatically the first time the tables are empty.

## 1. Set up MySQL with MySQL Workbench
1. Open **MySQL Workbench** and connect to your local server (usually `localhost:3306`, user `root`).
2. **File > Open SQL Script...** -> choose `database/setup_mysql.sql` -> click the lightning-bolt icon (Execute).
   This creates the `event_manager` database and a user `event_user`. Change the password in the script if you like.
3. Copy `.env.example` to `.env` and put the same host, user, password and database name in it.

## 2. Run the API
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
On startup the app connects to MySQL, **creates the `events` and `participants` tables if they do not exist**
and seeds the sample data. Swagger UI: http://127.0.0.1:8000/docs

## 3. See the data in Workbench
Refresh the **Schemas** panel -> `event_manager` -> Tables, or run `database/useful_queries.sql`.
For an ER diagram: **Database > Reverse Engineer...** (`database/schema.sql` is the generated reference DDL).

## Database design
| Table | Key points |
|---|---|
| `events` | PK `event_id`; CHECK constraints (capacity > 0, fee >= 0, end > start); indexes on name, category, status, date |
| `participants` | PK `participant_id`; FK `event_id` -> `events` (ON DELETE CASCADE); **UNIQUE (event_id, email)** blocks duplicate registrations at DB level |

* Registration locks the event row (`SELECT ... FOR UPDATE`) so two requests cannot take the last seat.
* Registration counts use one grouped query (no N+1 queries). Timestamps are stored as UTC.
* Database down -> `503 DATABASE_UNAVAILABLE`; the password is masked in logs.

## Endpoints
| Method | Path | Purpose |
|---|---|---|
| POST | `/events` | Create event (201) |
| GET | `/events` | List; filters `category, status, date, min_fee, max_fee, search` |
| GET | `/events/search?q=` | Search by name or category |
| GET | `/events/{event_id}` | Get one event |
| GET | `/events/{event_id}/participants` | Participants of an event |
| PATCH | `/events/{event_id}` | Partial update / status change |
| POST | `/events/{event_id}/cancel` | Cancel event (optional `{"reason": "..."}`) |
| POST | `/registrations` | Register participant (`event_id` in body) (201) |
| GET / DELETE | `/registrations/{participant_id}` | View / remove a registration |
| GET | `/reports/summary` | Event management report |

## Error format
```json
{"success": false, "error": {"code": "EVENT_CAPACITY_REACHED", "message": "...", "details": {}},
 "path": "/registrations", "timestamp": "2026-01-01T10:00:00Z"}
```
Codes: 400 invalid query, 401 bad API key, 404 not found, 409 duplicate / full / cancelled / invalid operation, 422 validation.

## Configuration (environment variables / `.env`)
`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` (or a full `DATABASE_URL`), `DB_ECHO`, `AUTO_CREATE_TABLES`,
`SEED_SAMPLE_DATA`, `LOG_LEVEL`, `LOG_TO_FILE`, `LOG_FILE`, `MIN_PARTICIPANT_AGE`, `MAX_PARTICIPANT_AGE`, `API_KEY`.
If `API_KEY` is set, create/update/cancel/delete endpoints need the `X-API-Key` header
(use the "Authorize" button in Swagger). Emails are masked in logs; phone numbers and keys are never logged.

## Testing
* **pytest (49 tests, use in-memory SQLite - no MySQL needed):** `pytest -v`
* **Python Requests script** (server must be running): `python client_demo.py`
* **Postman:** Import -> Link -> `http://127.0.0.1:8000/openapi.json` generates a full collection.
* **Swagger UI:** open `/docs`, use "Try it out" on each endpoint.

## Structure
```
app/main.py            app, middleware, exception handlers
app/models.py          enums, request/response/error models, validators
app/db.py              SQLAlchemy engine, session, get_db dependency
app/db_models.py       ORM tables (Event, Participant)
app/services.py        shared query helpers
app/seed.py            sample data (python -m app.seed)
database/              setup_mysql.sql, schema.sql, useful_queries.sql
app/exceptions.py      custom exceptions + structured error builder
app/dependencies.py    API-key check, unknown-query-param check
app/config.py, logger.py
app/routers/           events.py, registrations.py, reports.py
tests/test_api.py      pytest suite
client_demo.py         requests-based test script
```
