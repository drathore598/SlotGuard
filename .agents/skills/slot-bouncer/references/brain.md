# SLOTBOUNCER BRAIN [SlotGuard]
* **Project:** `SlotGuard` — Python 3.14.3 + SQLite/SQL conflict-safe booking & reservation backend (FastAPI) | **Status:** DONE
* **Stack:** `sqlite3`, `venv`, Git, `pytest`, `ruff`, `fastapi`, `pydantic`, `uvicorn`, `httpx`
* **Rules:** Solo (1 step), PEP 8, Contract-First, vertical slices, sel-TDD, OOP/fn cues, defer pkgs, Git (`main` protected->`dev`/`feat/*`; diff first; `merge --no-ff`; push `main` per verified slice)
* **Contracts:** LOCKED: UTC epoch `[start_ts, end_ts)`, `a.start<b.end & a.end>b.start`, `resources`+`bookings`, partial idx, `BEFORE INS/UPD` triggers (`SLOT_CONFLICT`), `BEGIN IMMEDIATE`, frozen dataclasses + pure/db fns
* **Done:** `main` (`b460c07` + packaging), `dev`, all 5 slices, `pyproject.toml`, `README.md`, `47/47` + `ruff`
* **Next:** Complete (push verified `main` + `dev`)
* **Sync:** Mirror 1-line status to `D:\Projects\AiModels\Gemini\CustomAgents\Synx\SynxBrain.md`
