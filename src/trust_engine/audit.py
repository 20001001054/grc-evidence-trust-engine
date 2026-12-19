"""Append-only audit trail helpers (FR-12)."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def record_event(
    conn: sqlite3.Connection,
    actor: str,
    action: str,
    target_type: str,
    target_id: str,
    details: Optional[Dict[str, Any]] = None,
) -> int:
    cur = conn.execute(
        "INSERT INTO audit_event (actor, action, target_type, target_id, timestamp, details)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (actor, action, target_type, target_id, utc_now(), json.dumps(details or {})),
    )
    return int(cur.lastrowid)


def list_events(conn: sqlite3.Connection, limit: int = 200) -> List[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM audit_event ORDER BY event_id DESC LIMIT ?", (limit,)
    ).fetchall()
