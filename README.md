# Patient Portal Web App

A minimal patient/provider appointment portal, built for the take-home assignment. The baseline (appointment list, request, cancel, confirm/reschedule) is table stakes — the actual point of this repo is the four concurrency/audit/notification problems described below.

## Stack, and why

- **FastAPI** (backend) + **inbuilt Jinja2/Bootstrap/jQuery frontend** — one process, no build step, matches "keep it simple." FastAPI's dependency injection made it easy to keep the DIP-based repository/service layering clean without extra ceremony.
- **SQLite** — sufficient persistence for the assignment's scope, and its `BEGIN IMMEDIATE` transaction mode plus partial `UNIQUE` indexes turned out to be exactly the right tool for Problem 4's guarantee (see below) — no separate lock service needed.
- **Redis** — used for exactly one job: caching the read-heavy appointment-list queries, invalidated on every write that touches the affected patient/provider. Not used for locking (SQLite owns that) or queueing (the notification stub uses FastAPI `BackgroundTasks` instead — the assignment explicitly says to skip queues for this exercise). If Redis isn't running, caching is silently skipped; the app works identically, just without the read speedup.
- No auth system, per the assignment. There's also **no signup/login page at all** — users are provisioned via a CLI (`cli.py`) and picked from the in-app role switcher's dropdown.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python cli.py seed          # creates mock providers/patients/requests
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/`. Redis is optional — if you have `redis-server` running on the default port, list queries get cached; if not, everything still works.

Run the test suite (covers all four problems, including a real multi-threaded concurrency test):
```bash
pytest tests/ -v
```

### CLI (no signup page — this is how users get created)
```bash
python cli.py seed
python cli.py create-user --role patient  --name "Jane Doe" --contact jane@example.test
python cli.py create-user --role provider --name "Dr. Lee"  --contact lee@clinic.test --specialty Cardiology
python cli.py list-users [--role patient|provider]
```

## Architecture

Layered, dependency-inverted: `api/routers` (thin, FastAPI-only) → `services` (facades: `AppointmentService`, `ConfirmationService`) → `domain/commands.py` (one Command class per mutation — Confirm/Reschedule/Cancel/CreateRequest) → `repositories/*` (SQLite implementations behind abstract interfaces in `repositories/interfaces.py`) → SQLite. See `app/domain/`, `app/services/`, `app/repositories/` for the SOLID/design-pattern mapping (State for status transitions, Command for mutations, Observer for the history/notification split, Strategy+Factory for notification channels, Facade for the service layer, Singleton for the DB/Redis client managers).

### Data model
Three tables carry the core guarantee: `appointment_request` (what the patient asked for, and the row the UI lists), `appointment_request_lock` (append-only concurrency ledger — a reschedule creates a new row rather than mutating one), `appointment` (thin canonical booking, knows only its `lock_id`, soft-deletable). A partial `UNIQUE INDEX` on `appointment_request_lock(provider_id, slot_start_at) WHERE status='locked'` is the literal, schema-level lock. `appointment_history` is a separate, append-only, human-facing audit table with no update/delete methods on its repository interface at all — immutability by construction, not convention.

## The four problems

**Problem 1 — stale write (provider reschedules while patient acts on an old view).** Every mutation is an atomic `UPDATE ... WHERE id=? AND version=?` — no read-then-write gap. A version mismatch returns `409` with the *current* state, logs a `reject_stale_write` history entry, and the UI shows a conflict banner with the live data instead of silently applying or dropping the action. See `app/domain/commands.py` and `tests/test_optimistic_concurrency.py`.

**Problem 2 — audit trail.** One mechanism for every mutation: a Command emits an event, an Observer (`history_listener.py`) writes one `appointment_history` row, atomically within the same transaction as the state change it describes. See `tests/test_audit_history.py`.

**Problem 3 — notify on confirm without slowing/risking confirm.** The confirm transaction commits fully on its own; only *after* it returns does the router schedule the notification via FastAPI `BackgroundTasks`, wrapped in a failure-isolating decorator that logs `status='failed'` to `notification_log` instead of ever raising. See `app/services/notification/` and `tests/test_notification_isolation.py`.

**Problem 4 — no overlapping confirmed appointments, even under simultaneous confirms.** Each write opens its own SQLite connection and a `BEGIN IMMEDIATE` transaction, so two confirms for the same provider genuinely serialize (SQLite queues the second until the first commits or rolls back) — not "probably fine," structurally guaranteed. The partial `UNIQUE INDEX` is a second, independent backstop even if the app-level check were buggy. Confirming a request also auto-cancels any other pending request for the same provider+slot. See `app/domain/commands.py::ConfirmCommand` and `tests/test_concurrent_confirm.py` (a real `threading.Barrier`-synchronized test — run 15x during development with zero flakes).

## What would change at real scale

- **Notifications**: swap `BackgroundTasks` for a durable queue (Redis Streams/RQ or Celery) so a crash between commit and the background task running can't silently drop a notification, plus retries for real provider APIs.
- **Double-booking lock**: SQLite's `BEGIN IMMEDIATE` locks the whole database file, not just the affected rows — fine at this scale, but a real multi-tenant system would move to Postgres with a `GIST` exclusion constraint on the time range (this app uses fixed-duration slots and exact-match grouping specifically so a plain `UNIQUE` index is sufficient; variable-duration overlap would need that exclusion constraint instead).
- **Caching**: currently a flat TTL + explicit invalidation; at scale this would want cache warming and finer-grained invalidation (per-appointment, not per-patient/provider list).

## Agentic session transcript

This app was built with Claude Code. The full session — every question asked, every option presented, and every decision made — is logged in [`logs/decision-log.md`](logs/decision-log.md), turned on explicitly at the start of the session per instruction, running in "full transcript" mode from partway through.
