# SLOTBOUNCER BRAIN [SlotGuard]
* **Project:** `SlotGuard` — Python 3.14.3 + SQLite/SQL conflict-safe booking & reservation backend (FastAPI later) | **Status:** S2-BOOK
* **Stack:** `sqlite3`, `venv`, Git, `pytest`, `ruff` (deferred: `fastapi`, `pydantic`)
* **Rules:** Solo (1 step), PEP 8, Contract-First, vertical slices, sel-TDD, OOP/fn cues, defer pkgs, Git (`main` protected->`dev`/`feat/*`; diff before merge; no squash; push `main` per verified slice)
* **Contracts:** LOCKED: UTC epoch `[start_ts, end_ts)`, `a.start<b.end & a.end>b.start`, `resources`+`bookings`, partial idx, `BEFORE INS/UPD` triggers (`SLOT_CONFLICT`), `BEGIN IMMEDIATE`, frozen dataclasses + pure/db fns
* **Done:** `main` (`be26cdd`), `dev` (`0486166`), `feat/book` (`rules.py`, `Booking`, `book_slot`, 31/31 + `ruff`)
* **Next:** commit + `git diff dev..feat/book` -> merge `feat/book`->`dev` -> `feat/conflict`
* **Sync:** Mirror 1-line status to `D:\Projects\AiModels\Gemini\CustomAgents\Synx\SynxBrain.md`
