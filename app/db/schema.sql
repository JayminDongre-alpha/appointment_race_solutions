-- Patient Portal schema. SQLite. All timestamps are ISO-8601 UTC strings.

CREATE TABLE IF NOT EXISTS provider (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    specialty   TEXT,
    contact     TEXT,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS patient (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    contact     TEXT,
    created_at  TEXT NOT NULL
);

-- What the patient asked for. Also the row the UI lists / shows status for.
CREATE TABLE IF NOT EXISTS appointment_request (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id          INTEGER NOT NULL REFERENCES patient(id),
    provider_id         INTEGER NOT NULL REFERENCES provider(id),
    appointment_type    TEXT NOT NULL,
    requested_start_at  TEXT NOT NULL,
    duration_minutes    INTEGER NOT NULL DEFAULT 30,
    reason              TEXT,
    status              TEXT NOT NULL CHECK (status IN ('pending', 'confirmed', 'cancelled')),
    version             INTEGER NOT NULL DEFAULT 1,
    created_at          TEXT NOT NULL,
    updated_at          TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_request_patient ON appointment_request(patient_id);
CREATE INDEX IF NOT EXISTS ix_request_provider_slot ON appointment_request(provider_id, requested_start_at);
CREATE UNIQUE INDEX IF NOT EXISTS ux_appointment_request
    ON appointment_request(patient_id, provider_id, requested_start_at)
    WHERE status = 'confirmed';
-- Append-only concurrency ledger. A reschedule creates a NEW row rather than mutating one.
-- The partial UNIQUE index is the schema-level lock: SQLite refuses a second 'locked' row
-- for the same provider+slot, unconditionally, regardless of application logic.
CREATE TABLE IF NOT EXISTS appointment_request_lock (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_request_id  INTEGER NOT NULL REFERENCES appointment_request(id),
    provider_id             INTEGER NOT NULL,
    slot_start_at           TEXT NOT NULL,
    status                  TEXT NOT NULL CHECK (status IN ('open', 'locked')),
    created_at              TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_provider_slot_locked
    ON appointment_request_lock(provider_id, slot_start_at)
    WHERE status = 'locked';

-- Thin canonical booking. Knows only its lock; everything else is reached via the join.
CREATE TABLE IF NOT EXISTS appointment (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    lock_id     INTEGER NOT NULL REFERENCES appointment_request_lock(id),
    is_deleted  INTEGER NOT NULL DEFAULT 0,
    version     INTEGER NOT NULL DEFAULT 1,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_appointment_lock ON appointment(lock_id);

-- Append-only, human-facing audit trail. Anchored on appointment_request_id so it survives
-- lock churn across reschedules. Never updated or deleted anywhere in the codebase.
CREATE TABLE IF NOT EXISTS appointment_history (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_request_id  INTEGER NOT NULL REFERENCES appointment_request(id),
    action                  TEXT NOT NULL,
    actor_role              TEXT NOT NULL,
    actor_id                INTEGER,
    old_value               TEXT,
    new_value               TEXT,
    metadata                TEXT,
    created_at              TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_history_request ON appointment_history(appointment_request_id);

-- Problem 3 stub artifact: a real persisted "would send X to Y" record.
CREATE TABLE IF NOT EXISTS notification_log (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_request_id  INTEGER NOT NULL REFERENCES appointment_request(id),
    channel                 TEXT NOT NULL,
    recipient               TEXT NOT NULL,
    message                 TEXT NOT NULL,
    status                  TEXT NOT NULL CHECK (status IN ('logged', 'failed')),
    created_at              TEXT NOT NULL
);
