# SLOTBOUNCER BRAIN [SlotGuard]
* **Project:** `SlotGuard` — Python 3.14.3 + SQLite/SQL conflict-safe booking & reservation backend (FastAPI later) | **Status:** S3-CONFLICT
* **Stack:** `sqlite3`, `venv`, Git, `pytest`, `ruff` (deferred: `fastapi`, `pydantic`)
* **Rules:** Solo (1 step), PEP 8, Contract-First, vertical slices, sel-TDD, OOP/fn cues, defer pkgs, Git (`main` protected->`dev`/`feat/*`; diff first; `merge --no-ff`; push `main` per verified slice)
* **Contracts:** LOCKED: UTC epoch `[start_ts, end_ts)`, `a.start<b.end & a.end>b.start`, `resources`+`bookings`, partial idx, `BEFORE INS/UPD` triggers (`SLOT_CONFLICT`), `BEGIN IMMEDIATE`, frozen dataclasses + pure/db fns
* **Done:** `main` (`be26cdd`), `dev` (`ccc2d11`), `feat/conflict` (`list_bookings`, 35/35 + `ruff`)
* **Next:** commit + diff -> merge `feat/conflict`->`dev`->`main` -> GitHub push -> `feat/cancel`
* **Sync:** Mirror 1-line status to `D:\Projects\AiModels\Gemini\CustomAgents\Synx\SynxBrain.md`
