# SLOTBOUNCER BRAIN [SlotGuard]
* **Project:** `SlotGuard` — Python 3.14.3 + SQLite/SQL conflict-safe booking & reservation backend (FastAPI later) | **Status:** S1-RESOURCE
* **Stack:** `sqlite3`, `venv`, Git, `pytest`, `ruff` (deferred: `fastapi`, `pydantic`)
* **Rules:** Solo (1 step), PEP 8, Contract-First, vertical slices, sel-TDD, OOP/fn cues, defer pkgs, Git (`main` protected->`dev`/`feat/*`; GitHub on 1st `main` merge)
* **Contracts:** LOCKED: UTC epoch `[start_ts, end_ts)`, `a.start<b.end & a.end>b.start`, `resources`+`bookings`, partial idx, `BEFORE INS/UPD` triggers (`SLOT_CONFLICT`), `BEGIN IMMEDIATE`, frozen dataclasses + pure/db fns
* **Done:** `main` (`be26cdd`), `dev` (`0740f4d`), `feat/resource` (`2f9ae67`), `service.py`, `test_resource.py` (6/6 + `ruff`)
* **Next:** commit + merge `feat/resource`->`dev` -> `feat/book` (TDD)
* **Sync:** Mirror 1-line status to `D:\Projects\AiModels\Gemini\CustomAgents\Synx\SynxBrain.md`
