# SLOTBOUNCER BRAIN [SlotGuard]
* **Project:** `SlotGuard` — Python 3.14.3 + SQLite/SQL conflict-safe booking & reservation backend (FastAPI later) | **Status:** S5-API
* **Stack:** `sqlite3`, `venv`, Git, `pytest`, `ruff`, `fastapi`, `pydantic`, `uvicorn`, `httpx`
* **Rules:** Solo (1 step), PEP 8, Contract-First, vertical slices, sel-TDD, OOP/fn cues, defer pkgs, Git (`main` protected->`dev`/`feat/*`; diff first; `merge --no-ff`; push `main` per verified slice)
* **Contracts:** LOCKED: UTC epoch `[start_ts, end_ts)`, `a.start<b.end & a.end>b.start`, `resources`+`bookings`, partial idx, `BEFORE INS/UPD` triggers (`SLOT_CONFLICT`), `BEGIN IMMEDIATE`, frozen dataclasses + pure/db fns
* **Done:** `main` (`46f287f`), `dev` (`aabc3c3`), `feat/api` (`db.py`, `schemas.py`, `api.py`, 47/47 + `ruff`)
* **Next:** commit + diff -> merge `feat/api`->`dev`->`main` + push
* **Sync:** Mirror 1-line status to `D:\Projects\AiModels\Gemini\CustomAgents\Synx\SynxBrain.md`
