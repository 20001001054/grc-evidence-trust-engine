"""SQLite schema covering the roadmap data model (section 9).

The audit_event table is append-only: triggers reject UPDATE and DELETE so
the trail cannot be silently rewritten through the application.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

from . import settings

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS control (
    control_id            TEXT PRIMARY KEY,
    framework             TEXT NOT NULL,
    control_reference     TEXT NOT NULL,      -- JSON list, e.g. ["A.8.2"]
    nist_csf_refs         TEXT,               -- JSON list
    title                 TEXT NOT NULL,
    objective             TEXT NOT NULL,
    evidence_requirements TEXT NOT NULL,      -- JSON
    keywords              TEXT NOT NULL,      -- JSON list
    review_frequency_days INTEGER NOT NULL,
    criticality           TEXT NOT NULL,
    owner                 TEXT,
    limitations           TEXT,
    catalogue_version     TEXT NOT NULL,
    spec                  TEXT                -- full catalogue entry as JSON
);

CREATE TABLE IF NOT EXISTS evidence_artifact (
    evidence_id        TEXT PRIMARY KEY,
    filename           TEXT NOT NULL,
    file_hash          TEXT NOT NULL UNIQUE,  -- SHA-256 of original bytes
    media_type         TEXT NOT NULL,
    size_bytes         INTEGER NOT NULL,
    upload_time        TEXT NOT NULL,
    uploaded_by        TEXT NOT NULL,
    source             TEXT,                  -- reviewer-declared source system
    source_metadata    TEXT,                  -- JSON: embedded author/created etc.
    document_date      TEXT,                  -- ISO date or NULL
    document_date_basis TEXT,                 -- how the date was found
    coverage_start     TEXT,
    coverage_end       TEXT,
    date_ambiguities   TEXT,                  -- JSON list of ambiguous strings
    extraction_status  TEXT NOT NULL,         -- ok | partial | failed
    extraction_note    TEXT,
    extractor_version  TEXT NOT NULL,
    stored_path        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evidence_passage (
    passage_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    evidence_id           TEXT NOT NULL REFERENCES evidence_artifact(evidence_id),
    seq                   INTEGER NOT NULL,
    location_ref          TEXT NOT NULL,      -- "page 2", "row 14", "para 7"
    text                  TEXT NOT NULL,
    extraction_confidence REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_passage_evidence ON evidence_passage(evidence_id);

CREATE TABLE IF NOT EXISTS control_evidence_link (
    link_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    control_id     TEXT NOT NULL REFERENCES control(control_id),
    evidence_id    TEXT NOT NULL REFERENCES evidence_artifact(evidence_id),
    evidence_type  TEXT,                      -- which requirement it is meant to satisfy
    mapping_reason TEXT NOT NULL,
    mapping_status TEXT NOT NULL DEFAULT 'proposed',  -- proposed | accepted | rejected
    reviewer       TEXT NOT NULL,
    created_at     TEXT NOT NULL,
    UNIQUE (control_id, evidence_id)
);

CREATE TABLE IF NOT EXISTS finding (
    finding_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    control_id        TEXT NOT NULL REFERENCES control(control_id),
    evidence_ids      TEXT NOT NULL,          -- JSON list
    dimension         TEXT,
    issue_type        TEXT NOT NULL,
    rule_id           TEXT NOT NULL,
    severity          TEXT NOT NULL,
    explanation       TEXT NOT NULL,
    source_references TEXT NOT NULL,          -- JSON list
    recommended_action TEXT,
    origin            TEXT NOT NULL DEFAULT 'rule',  -- rule | ai_suggestion
    status            TEXT NOT NULL DEFAULT 'open',  -- open|confirmed|dismissed|overridden|superseded
    original_severity TEXT,
    fingerprint       TEXT,
    assessment_id     INTEGER,
    rule_version      TEXT NOT NULL,
    model_version     TEXT,
    created_at        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS assessment (
    assessment_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    control_id       TEXT NOT NULL REFERENCES control(control_id),
    dimension_scores TEXT NOT NULL,           -- JSON
    triage_score     REAL,
    triage_band      TEXT NOT NULL,
    critical_flags   TEXT NOT NULL,           -- JSON list
    uncertainty      TEXT,
    as_of            TEXT,
    caveats          TEXT,                    -- JSON list
    rule_version     TEXT NOT NULL,
    model_version    TEXT,
    assessed_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS review_decision (
    decision_id INTEGER PRIMARY KEY AUTOINCREMENT,
    finding_id  INTEGER NOT NULL REFERENCES finding(finding_id),
    reviewer_id TEXT NOT NULL,
    decision    TEXT NOT NULL,                -- confirm | dismiss | override
    new_severity TEXT,
    reason      TEXT NOT NULL,
    timestamp   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_event (
    event_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    actor       TEXT NOT NULL,
    action      TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id   TEXT NOT NULL,
    timestamp   TEXT NOT NULL,
    details     TEXT                          -- JSON: previous/new state refs
);

CREATE TRIGGER IF NOT EXISTS audit_event_no_update
BEFORE UPDATE ON audit_event
BEGIN SELECT RAISE(ABORT, 'audit_event is append-only'); END;

CREATE TRIGGER IF NOT EXISTS audit_event_no_delete
BEFORE DELETE ON audit_event
BEGIN SELECT RAISE(ABORT, 'audit_event is append-only'); END;
"""


def connect(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = Path(db_path or settings.DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# Columns added after the first release; older databases are migrated in place.
_ADDED_COLUMNS = [
    ("control", "spec", "TEXT"),
    ("finding", "original_severity", "TEXT"),
    ("finding", "fingerprint", "TEXT"),
    ("finding", "assessment_id", "INTEGER"),
    ("assessment", "uncertainty", "TEXT"),
    ("assessment", "as_of", "TEXT"),
    ("assessment", "caveats", "TEXT"),
    ("review_decision", "new_severity", "TEXT"),
]


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    for table, column, decl in _ADDED_COLUMNS:
        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
        if column not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_finding_control ON finding(control_id, status)")
    conn.commit()
