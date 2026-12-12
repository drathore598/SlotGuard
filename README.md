# SlotGuard

Conflict-safe booking and reservation backend built with Python 3.13+, SQLite (`BEGIN IMMEDIATE` locks + SQL triggers), and FastAPI.

## Architecture & Guarantees

- **Functional Core, Imperative Shell:**
  - `slotguard/models.py`: Immutable `@dataclass(frozen=True)` records (`Resource`, `Booking`).
  - `slotguard/rules.py`: Pure interval and state-transition invariants (half-open `[start_ts, end_ts)` UTC epoch seconds; `CONFIRMED -> CANCELLED`).
  - `slotguard/db.py`: SQLite schema, `PRAGMA foreign_keys = ON`, `PRAGMA busy_timeout = 5000`, and `BEGIN IMMEDIATE` `transaction()` context manager.
  - `slotguard/service.py`: Stateless functions operating on explicit `sqlite3.Connection` instances with parameterized queries.
  - `slotguard/api.py` & `slotguard/schemas.py`: Thin FastAPI adapter, Pydantic boundary validation, per-request SQLite connections, and domain-to-HTTP error mapping.
- **Defense-in-Depth Double-Booking Protection:**
  - Partial index `idx_bookings_confirmed_window` on active `CONFIRMED` rows.
  - `BEFORE INSERT` and `BEFORE UPDATE` SQLite triggers raising `SLOT_CONFLICT` on overlapping half-open windows (`start_ts < NEW.end_ts AND end_ts > NEW.start_ts`).
  - `BEGIN IMMEDIATE` write locks preventing TOCTOU race conditions under concurrent requests.

## Quickstart

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn slotguard.api:app --reload
```

Open interactive API docs at `http://127.0.0.1:8000/docs`.
*(Set `SLOTGUARD_DB_PATH` to override the default `slotguard.db` file path.)*

## API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Health check (`{"status": "ok"}`) |
| `POST` | `/resources` | Create a bookable resource (`201`, `409` duplicate, `422` blank) |
| `GET` | `/resources` | List resources (`?active_only=false`) |
| `GET` | `/resources/{resource_id}` | Fetch resource (`404` if missing) |
| `POST` | `/bookings` | Book a slot (`201`, `404` missing resource, `409` conflict/inactive, `422` invalid) |
| `GET` | `/bookings` | Filter bookings (`resource_id`, `confirmed_only`, `start_ts`, `end_ts`) |
| `GET` | `/bookings/{booking_id}` | Fetch booking (`404` if missing) |
| `POST` | `/bookings/{booking_id}/cancel` | Cancel booking and free slot (`404` missing, `409` already cancelled) |

## Tests & Linting

```powershell
pytest -v
ruff check slotguard/ tests/
```

## Security Boundary

`SlotGuard` enforces SQL injection resistance (parameterized `?` queries), input validation, and atomic double-booking locks at the database layer. For internet-facing production deployment, layer TLS termination, edge rate-limiting/WAF, and authentication/ownership checks (JWT/OAuth2) at the API gateway or upstream middleware.
