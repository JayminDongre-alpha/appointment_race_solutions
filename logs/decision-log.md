# Decision Log — appointment_race_solutions

Human-readable log of conversation topics, options presented, and decisions made. For sharing with others — not part of Claude's internal memory.

---

## 2026-08-09

### Topic: Logging setup ("agent" toggle)
- **Options presented**:
  1. Decision log maintained live by Claude, updated in real time as the conversation happens (recommended)
  2. Automatic full-transcript hook (captures raw session data, including tool calls)
  3. Dedicated logger subagent invoked manually at each decision point
- **Clarification from user**: the log is only for human reference/sharing, unrelated to Claude's internal memory. "Turn on agent for the project" means start logging in the background (i.e., silently, without narrating each write) for this project.
- **Decision**: Turn on live decision logging for this project now.
  - Trigger phrases: "turn on agent" / "turn off agent"
  - Log location: `logs/decision-log.md`
  - Documented in `CLAUDE.md` so the convention persists across future sessions.
- **Status**: Logging turned **ON**.

### Topic: Race condition scenario (healthcare appointment booking)
- **Question**: What's the core scenario for the race condition?
- **Options presented**:
  1. Double-booking a slot — two patients both book the same slot concurrently
  2. Duplicate submission — a single patient's request is processed twice (double-click/retry)
  3. Overbooking a resource pool — concurrent bookings exceed shared capacity (rooms/staff/chairs)
  4. Other
- **Status**: Not yet answered — user will provide exact details/instructions before this is decided.

### Mode change: full transcript logging
- **User request**: "turn on the conversation logging agent start and start logging the tract after this messages"
- **Decision**: Switched logging mode from decision-only to **full transcript** — every message from this point forward (user and Claude) is logged verbatim, in order.
- **Status**: Full-transcript logging turned **ON**, effective from this message onward.

---

## Full Transcript (from this point onward)

**[User]**
> turn on the conversation loging agent start and start logging the tract after this messages

**[Claude]**
> (this response) — confirmed full-transcript mode is on, updated CLAUDE.md and this log file accordingly. Every subsequent message in this conversation will be appended below verbatim.

---

**[User]**
> We have to Build demo solution for Home Assigment Patient Portal Web app. Detail Problem has been Provided in the /home/jaymin-dongre/Downloads/Assignment.pdf. Go through each Detail and need to create solution. Take understading of document problem and Lets Plan the solution for each problem.
>
> Tech Stack: Backend FastAPI with inbuilt frontend (Basic Bootstrap HTML + jQuery). SQLite for the database. Redis for fast cache.
>
> Steps to complete: Always plan first, prompt choices, follow instruction, then execute the plan.
> - Create Database schema plan
> - Create Base FastAPI folder structure plan
> - Define Basic static HTML pages
> - Define Base logic
> - Plan for solution Problem 1
> - Plan for solution Problem 2
> - Plan for solution Problem 3
> - Plan for solution Problem 4
>
> Goal: showcase the solution for the given problems, following architecture design patterns and SOLID principles (S/O/L/I/D table + design pattern applicability table provided: Singleton, Factory, Builder, Adapter, Decorator, Facade, Strategy, Observer, Command, State).

**[Claude — read /home/jaymin-dongre/Downloads/Assignment.pdf]**
> Assignment summary: "Take-Home Assignment: Patient Portal Web App" (4-hour time estimate, AI assistance encouraged, transcript required if used).
>
> **Baseline (patient view)**: appointment list (date/time/provider/type/status, seeded mock data); request an appointment (form → `pending` status, no scheduling logic); cancel an appointment (only if `confirmed`; `pending` cannot be cancelled).
>
> **Baseline (provider view)**: appointment list (all appointments assigned to them); confirm a pending appointment, or reschedule it (update date/time) — confirming moves it to `confirmed`.
>
> **Status flow**: `pending` → `confirmed` → `cancelled`.
>
> **Problem 1 (stale-read conflict)**: Provider moves an appointment 2:00→4:00; at the same instant the patient, still seeing 2:00, clicks Cancel/Confirm. Decide what should happen — what the patient sees, what the provider sees, what actually gets persisted. Review will probe: why this behavior over alternatives, and where in the stack it's enforced.
>
> **Problem 2 (audit trail)**: Must be able to answer "when did it change, who changed it, what was it before" for any appointment. Reschedule/cancel/confirm must not silently erase prior state. Review will probe: how it fits the rest of the model, and whether it's one mechanism or several bolted together.
>
> **Problem 3 (notification on confirm)**: Confirming a pending appointment should notify the patient (stub/log only, no real send). Confirm must stay fast and must succeed even if the notification step is slow or broken. Review will probe: why the approach is good enough here, and what changes for real traffic.
>
> **Problem 4 (double-booking prevention)**: Two overlapping `confirmed` appointments for the same provider must never exist — including two near-simultaneous confirms of overlapping pending requests. Must be actually impossible, not just UI-hidden. Review will probe: exactly where it's enforced and why that layer, and what happens under two simultaneous confirms.
>
> **Technical requirements**: any stack (justify it); persistence survives refresh (SQLite/in-memory fine); runnable locally with a short README (1-2 start commands); keep it simple — no microservices/queues/auth systems; smallest solution that solves the problem, with a sentence on what would change at real scale.
>
> **Submission**: public git repo or zip + README; agentic session transcript if AI-assisted.
>
> **Review format**: live demo → walk through decisions and why → code structure walkthrough → deep dive on the 4 problems, extensibility, and scaling.
>
> Next: before finalizing the DB schema, confirming the core mechanism for each of Problems 1, 2, 3, and 4 (these directly shape the schema), via a choices prompt to the user.

---

### Topic: Core mechanism decisions for Problems 1-4

**Round 1 — options presented, choices made:**
- **Problem 1 (stale-write conflict)**: Options were optimistic concurrency (version/updated_at + 409 on mismatch), last-write-wins, pessimistic lock-on-open. → **Chosen: Optimistic concurrency (recommended).**
- **Problem 2 (audit trail)**: Options were append-only history table, full snapshot per change, ad-hoc fields on the appointment. → **User proposed custom approach**: "Create Request and Locking Mechanisms Approach. Appointment never exists until confirmation from both ends. First RequestAppointment + RequestAppointmentHistory for each request. After Provider and Patient confirm from their end, Appointment Request gets locked and an entry is created in Appointment." (Flagged for clarification — deviates from the baseline's provider-only confirm flow.)
- **Problem 3 (notification decoupling)**: Options were FastAPI BackgroundTasks, Redis-backed queue now, manual asyncio task. → **Chosen: FastAPI BackgroundTasks (recommended).**
- **Problem 4 (double-booking lock)**: Options were SQLite BEGIN IMMEDIATE transaction, Redis distributed lock, application in-memory lock. → **Chosen: SQLite BEGIN IMMEDIATE transaction (recommended).**

**Follow-up clarification on Problem 2:**
- **Q1**: Does the patient need to explicitly confirm too (real added step beyond baseline spec), or was the two-phase language just describing the data model?
  - **User answer**: "Check for the Recent Action logs for both. 1. If any action needs to be done by the patient, check last modification made by provider on rescheduling or cancel. 2. Similarly reverse for the provider. Do not lock user actions. Check for the recent action and prompt user and display notification on UI and update the request."
  - **Interpretation confirmed**: No second confirmation gate. No blocking/locking of user actions. Instead, conflict detection is driven by checking the most recent action/history entry — this is the same mechanism as Problem 1's optimistic concurrency check, surfaced to the user as a UI notification rather than a silent reject.
- **Q2**: Does a provider reschedule of an already-confirmed appointment re-open/re-lock the record, or edit the locked Appointment directly with a history entry?
  - **User answer / chosen**: Edit locked Appointment directly + append a history entry (recommended option).

**Resulting unified design (Problems 1 + 2 converge into one mechanism):**
- Single `Appointment` table holds current canonical state (no separate Request/locked-Appointment split) — a request created by a patient IS an Appointment row starting in `pending` status.
- Single append-only `AppointmentHistory` table logs every mutation (create, reschedule, confirm, cancel): actor, action, field, old value, new value, timestamp.
- `Appointment` carries a version/`updated_at` used for optimistic concurrency: mutating requests must pass the version they last saw; mismatch → reject with 409 + latest state, UI surfaces "this appointment changed" using the history table to show what changed/who/when.
- Reschedule of a confirmed appointment edits the same row in place and appends a history entry — no re-opening/re-locking step.

**Status**: Problems 1 and 2 mechanisms finalized. Proceeding to draft the DB schema plan incorporating all four decisions.

---

## Section: Database Schema Plan (proposed)

Tables: `Provider`, `Patient`, `Appointment` (canonical, versioned), `AppointmentHistory` (append-only audit), `NotificationLog` (Problem 3 stub artifact). See full column list and rationale in Claude's message below. Presented to user for approval before moving to folder structure.

**[User feedback]**
> Where is AppointmentRequest Table and where is lock mechanisms in schema.
>
> Problem 4 Has simple Solution at Provider and there should be Grouping of AppointmentRequest based on the appointment time. If Provider confirms the appointment then automatically all other get cancelled.
>
> For this it is mandatory to create AppointmentRequest Table.

**[Claude — revised Problem 4 approach]**
> Reframing Problem 4 around the user's grouping/auto-cancel idea: group pending requests for a provider by time slot; confirming one auto-cancels the other pending requests in that same slot group (instead of a generic overlap-range check at confirm time). Also need the "lock" to be a visible, declarative schema construct (not just transactional code) — proposing a partial UNIQUE index as the DB-enforced lock. Presenting two open decisions before finalizing: (1) one `appointment_request` table with status transitions in place vs. two tables (`appointment_request` + a separate `appointment` for confirmed-only bookings); (2) exact-slot grouping (fixed-duration slots, enforceable via UNIQUE index) vs. true overlap-range detection (variable duration, needs a transactional range check instead).

**[User answer]**
> Table structure: "Create appointment_request, appointment, appointment_request_lock with status re-open and locked. If confirm from both end and entry stored in appointment table, booking gets cancelled or rescheduled once again then just change the status in lock table and we can do the soft delete in appointment table. appointment table only knows lock id from appointment_request_lock, and appointment_request_lock knows appointment_request. Every rescheduled lock appointment creates new entry."
> Overlap definition: Exact slot match, fixed duration (recommended option chosen).

**[Claude — schema v2]** Synthesized a three-table chain: `appointment_request` (the ask + UI-facing status rollup) → `appointment_request_lock` (append-only ledger of slot-claim attempts; carries `status IN ('open','locked')` and a partial `UNIQUE INDEX(provider_id, slot_start_at) WHERE status='locked'` — this index is the literal schema-level lock mechanism) → `appointment` (thin canonical booking, knows only `lock_id`, soft-deletable via `is_deleted`, carries `version` for Problem 1's optimistic concurrency). `appointment_history` anchored on `appointment_request_id` for stability across lock churn. Documented full lifecycle: create → confirm (lock insert gated by UNIQUE index + auto-cancel siblings in same txn) → reschedule (new lock row, old released, appointment.lock_id repointed) → cancel (soft delete + lock released).

**Status**: **APPROVED by user ("yes")**. DB schema plan finalized. Moving to FastAPI folder structure plan.

---

## Section: FastAPI Folder Structure Plan

Proposed raw `sqlite3` (stdlib) behind a repository layer instead of an ORM — needed to control `BEGIN IMMEDIATE` precisely for Problem 4, which SQLAlchemy's SQLite dialect doesn't expose cleanly. Full directory tree with `db/`, `models/`, `schemas/`, `repositories/` (DIP interfaces + sqlite impls), `domain/` (State pattern for status transitions, Command pattern for mutations, Observer event bus), `services/` (Facade + notification Strategy/Factory), `api/` (routers + DI), `web/` (Jinja2 + Bootstrap/jQuery), `tests/`. Mapped all 10 requested design patterns to concrete, justified uses (Builder deliberately skipped — no real construction problem to solve) and all 5 SOLID principles to concrete structural choices.

**Status**: **APPROVED by user ("yes")**, with added instruction: no user-creation or authentication page in the UI — instead, build CLI commands to create users. Moving to static HTML pages plan (folded CLI command design in alongside it).

---

## Section: Static HTML Pages Plan + CLI user commands

CLI (`cli.py`): `seed`, `create-user --role patient|provider --name --contact [--specialty]`, `list-users`. One-page app (`base.html` role/identity switcher persisted in localStorage + `dashboard.html` with toggled `#patient-view`/`#provider-view` sections) rather than separate per-role URLs. Patient view: appointment table, Cancel (confirmed-only), Request modal, conflict banner (Problem 1). Provider view: appointment table, Confirm/Reschedule, per-row History modal (Problem 2). Shared Notifications panel showing `notification_log` rows (Problem 3). `api.js` centralizes 409-conflict handling across all actions. Bootstrap + jQuery via CDN.

**Status**: **APPROVED by user ("yes good to go")**. Moving to base logic plan.

---

## Section: Base Logic Plan

Startup wiring (schema init, singleton DB/Redis, static/template mounting). Baseline endpoint shapes (`GET /api/users`, `GET /api/appointments`, `POST /api/requests`, `.../cancel`, `.../confirm`, `.../reschedule`) with problem-specific mechanics deferred to their own plans. Unified list DTO assembled by joining the three tables. Central exception-to-HTTP-status mapping. Redis caching keyed per patient/provider, invalidated on every write touching that identity. DI wiring in `api/deps.py`.

**Status**: **APPROVED by user ("yes, move to Problem 1 plan")**. Moving to Problem 1 detailed plan.

---

## Section: Problem 1 Plan (stale-write conflict)

Mechanism: atomic conditional `UPDATE ... WHERE id=? AND version=?` (not select-then-compare-then-update — no TOCTOU gap). `rowcount==0` distinguishes not-found vs stale via follow-up SELECT. Every Command (Confirm/Reschedule/Cancel) uses this same idiom. On stale write: reject 409 with fresh DTO + `version`, log `reject_stale_write` history row, UI shows conflict banner and re-renders the row so the actor decides again on current truth — no silent apply, no auto-retry. Enforced at the persistence layer (the UPDATE's WHERE clause), symmetric across both roles. Test: reschedule bumps version, stale cancel attempt at old version asserted to 409 with appointment still confirmed at new time.

**Status**: **APPROVED by user ("yes, move to Problem 2 plan")**. Moving to Problem 2 detailed plan.

---

## Section: Problem 2 Plan (audit trail)

One mechanism: Command -> emits event -> `history_listener` (Observer) writes one `appointment_history` row, for every mutation across all four problems. Added nullable `metadata TEXT` (JSON) column to `appointment_history` for reasons (e.g. `superseded_by_request_id`). Table of action types documented. Two append-only ledgers (lock table = machine-consumed concurrency control, history table = human-consumed audit) kept structurally separate (SRP) but triggered by the same Commands. Immutability enforced structurally: `HistoryRepository` interface exposes no update/delete methods. Test: create->confirm->reschedule->cancel asserts 4 ordered history rows.

**Status**: **APPROVED by user ("yes, move to Problem 3 plan")**. Moving to Problem 3 detailed plan.

---

## Section: Problem 3 Plan (notification)

Two dispatch modes on the event bus: `emit_sync` inside the confirm transaction (history_listener, atomic durability) vs. `BackgroundTasks.add_task` scheduled by the router only after the transaction has committed (notifier_listener, strictly decoupled, runs after the HTTP response is sent). Decorator (`safe_execute`) isolates any notifier exception into a `notification_log` row with `status='failed'`, never propagates. Factory+Strategy for channel selection (email/sms), stub writes a `notification_log` row instead of sending anything real. Noted upgrade path to a durable queue (Redis Streams/RQ/Celery) at real scale. Test: monkeypatch channel to raise, assert confirm still returns 200/confirmed, assert a `status='failed'` notification_log row exists.

**Status**: **APPROVED by user ("yes, move to Problem 4 plan")**. Moving to Problem 4 detailed plan.

---

## Section: Problem 4 Plan (double-booking lock)

Correction to earlier folder-structure note: DB "Singleton" is a connection manager, not one shared connection reused across concurrent writes — every write transaction opens its own connection so `BEGIN IMMEDIATE` provides real cross-request/process serialization. `PRAGMA busy_timeout=5000`. Full confirm sequence documented: BEGIN IMMEDIATE -> version/state check -> INSERT lock row (gated by the partial UNIQUE INDEX) -> update request -> create appointment -> history (atomic, same tx) -> auto-cancel siblings -> COMMIT. Walked through the two-simultaneous-confirms scenario in detail: SQLite's write lock serializes the two transactions so the loser's re-read inside its own transaction sees the already-changed state and fails its version/state check before ever reaching the lock-insert step; the partial UNIQUE INDEX is an independent second backstop even if the sibling-cancel logic had a bug. Enforcement located at the database layer (lock for ordering, index for the unconditional guarantee), explicitly not the UI or plain application logic (TOCTOU gap). Test: two threads + `threading.Barrier`, confirm two overlapping pending requests near-simultaneously, assert exactly one wins.

**Status**: **APPROVED by user ("yes, start executing the plan")**. All 8 planning sections approved. Beginning implementation.

---

## Section: Implementation complete

Built the full project per the approved plan: `app/db` (schema.sql, sqlite connection manager with per-write-transaction connections + BEGIN IMMEDIATE, Redis client with graceful degradation), `app/models`, `app/repositories` (interfaces + sqlite implementations for request/lock/appointment/history/notification/user), `app/domain` (status_states.py State pattern, events.py Observer bus, commands.py Command pattern, exceptions.py), `app/services` (appointment_service, confirmation_service, user_service, history_listener, notification/ Strategy+Factory+failure-isolating decorator), `app/api` (deps.py DI wiring, exceptions.py central HTTP mapping, routers for users/appointments/requests), `app/web` (Bootstrap+jQuery dashboard: role switcher persisted in localStorage, patient/provider views, conflict banner, history modal, notifications panel), `cli.py` (seed / create-user / list-users - no signup page in the UI), `tests/` (one file per problem + conftest.py with per-test isolated SQLite db).

One design refinement caught during implementation: `reject_stale_write` history entries must be logged in a *separate* transaction from the failed command's (which gets rolled back) - added `services/_conflict_logging.py` for this, used by both `appointment_service.cancel` and `confirmation_service.confirm/reschedule`.

**Verification**:
- Full test suite: 8/8 passing (`pytest tests/ -v`), covering all four problems.
- Problem 4's concurrency test (`threading.Barrier` + real separate SQLite connections per thread) run 15x consecutively with zero flakes.
- End-to-end verification over live HTTP (uvicorn + curl), not just unit tests: created two overlapping pending requests, confirmed both via concurrent background curl processes -> exactly one won, the other was cleanly auto-cancelled and rejected with `reject_stale_write`; verified the winner's and loser's `appointment_history` (Problem 2); verified a `notification_log` row was written with the correctly formatted stub message (Problem 3); rescheduled the confirmed appointment and verified a stale-version cancel attempt got `409` with the live state while a current-version cancel succeeded (Problem 1).
- Dashboard HTML confirmed serving at `/` with role switcher, patient/provider view containers present.

**Status**: **Implementation and verification complete.** README.md written with setup instructions, architecture summary, per-problem explanation, and scale notes. Database reset to a clean seeded state for handoff.

---

## Section: Browser click-through verification

**User request**: "open it in the browser and click through it." Claude in Chrome extension was declined by the user; used Playwright MCP browser tools instead.

**Bug found and fixed**: the Notifications panel only refreshed on initial page load / role switch, not after Confirm/Cancel/Reschedule actions — `provider.js` and `patient.js` called the module-local `refresh()` (appointments table only) instead of `App.refreshCurrentView()` (table + notifications). Confirmed via direct API check that the backend had correctly written the notification row while the UI panel stayed empty until manually re-expanded. Fixed all four call sites (confirm, reschedule, cancel, create-request) to call `App.refreshCurrentView()`. Re-verified in-browser: notification now appears immediately after confirming, no manual refresh needed.

**Clicked through and verified live in a real browser (not just curl/tests)**:
- Baseline: role switcher toggles patient/provider views and persists across reload (localStorage); patient can submit a new request via the modal and it appears in the list; Cancel correctly disabled on pending appointments.
- **Problem 1**: reproduced the exact assignment scenario with two browser tabs — Tab A (patient, John Doe) loaded the confirmed 2:00pm appointment and was deliberately never refreshed; Tab B (provider) rescheduled it to 4:00pm; clicking Cancel in the still-stale Tab A produced the conflict banner ("This appointment changed since you last viewed it") and the row auto-corrected to 4:00pm with the cancel not applied. A second Cancel click using the now-fresh data succeeded normally.
- **Problem 2**: opened the History modal and confirmed the full ordered trail rendered correctly: created -> locked -> rescheduled -> reject_stale_write -> cancelled, each with actor and old/new values.
- **Problem 3**: Notifications panel (after the fix) shows the stub "would send" entries immediately after each confirm.
- **Problem 4**: created two overlapping pending requests (John Doe and Priya Nair, same provider+slot) via the UI, then used `browser_run_code_unsafe` to fire both confirm requests as genuinely concurrent `fetch()` calls from within the live page (not the test suite, not curl) — exactly one succeeded (200, confirmed), the other was auto-cancelled and rejected (409 stale_write), reflected correctly in the UI after refresh.

**Status**: Bug fixed, re-verified, full test suite re-run (8/8 passing). Dev server stopped, database reset to clean seeded state, Playwright artifacts cleaned up.
