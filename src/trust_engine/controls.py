"""Control catalogue loading and evidence-to-control mapping (FR-02, FR-03)."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from . import settings
from .audit import record_event, utc_now


def load_catalogue(path: Optional[Path] = None) -> Dict[str, Any]:
    with open(path or settings.CONTROLS_FILE, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    ids = [c["control_id"] for c in data["controls"]]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate control_id in catalogue")
    return data


def sync_catalogue(conn: sqlite3.Connection, path: Optional[Path] = None) -> int:
    """Upsert controls from YAML into the database. Returns number of controls."""
    data = load_catalogue(path)
    for c in data["controls"]:
        conn.execute(
            """
            INSERT INTO control (control_id, framework, control_reference, nist_csf_refs, title,
                objective, evidence_requirements, keywords, review_frequency_days, criticality,
                owner, limitations, catalogue_version, spec)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(control_id) DO UPDATE SET
                framework=excluded.framework, control_reference=excluded.control_reference,
                nist_csf_refs=excluded.nist_csf_refs, title=excluded.title,
                objective=excluded.objective, evidence_requirements=excluded.evidence_requirements,
                keywords=excluded.keywords, review_frequency_days=excluded.review_frequency_days,
                criticality=excluded.criticality, owner=excluded.owner,
                limitations=excluded.limitations, catalogue_version=excluded.catalogue_version,
                spec=excluded.spec
            """,
            (
                c["control_id"],
                data["framework"],
                json.dumps(c.get("framework_refs", [])),
                json.dumps(c.get("nist_csf_refs", [])),
                c["title"],
                " ".join(c["objective"].split()),
                json.dumps(c["evidence_requirements"]),
                json.dumps(c.get("keywords", [])),
                int(c["review_frequency_days"]),
                c["criticality"],
                c.get("owner"),
                " ".join((c.get("limitations") or "").split()) or None,
                data["catalogue_version"],
                json.dumps(c),
            ),
        )
    conn.commit()
    return len(data["controls"])


def list_controls(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = conn.execute("SELECT * FROM control ORDER BY control_id").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        for key in ("control_reference", "nist_csf_refs", "evidence_requirements", "keywords"):
            d[key] = json.loads(d[key]) if d[key] else []
        d["spec"] = json.loads(d["spec"]) if d.get("spec") else {}
        out.append(d)
    return out


def link_evidence(
    conn: sqlite3.Connection,
    control_id: str,
    evidence_id: str,
    reason: str,
    reviewer: str,
    evidence_type: Optional[str] = None,
) -> int:
    if not reason.strip():
        raise ValueError("A mapping reason is required")
    cur = conn.execute(
        "INSERT INTO control_evidence_link (control_id, evidence_id, evidence_type, mapping_reason,"
        " mapping_status, reviewer, created_at) VALUES (?, ?, ?, ?, 'proposed', ?, ?)",
        (control_id, evidence_id, evidence_type, reason.strip(), reviewer, utc_now()),
    )
    link_id = int(cur.lastrowid)
    record_event(
        conn, reviewer, "link_evidence", "control_evidence_link", str(link_id),
        {"control_id": control_id, "evidence_id": evidence_id,
         "evidence_type": evidence_type, "reason": reason.strip()},
    )
    conn.commit()
    return link_id


def set_link_status(conn: sqlite3.Connection, link_id: int, status: str, reviewer: str) -> None:
    if status not in {"proposed", "accepted", "rejected"}:
        raise ValueError(f"Unknown mapping status: {status}")
    prev = conn.execute(
        "SELECT mapping_status FROM control_evidence_link WHERE link_id = ?", (link_id,)
    ).fetchone()
    if prev is None:
        raise KeyError(link_id)
    conn.execute(
        "UPDATE control_evidence_link SET mapping_status = ? WHERE link_id = ?", (status, link_id)
    )
    record_event(
        conn, reviewer, "set_link_status", "control_evidence_link", str(link_id),
        {"previous": prev["mapping_status"], "new": status},
    )
    conn.commit()


def links_for_evidence(conn: sqlite3.Connection, evidence_id: str) -> List[sqlite3.Row]:
    return conn.execute(
        "SELECT l.*, c.title FROM control_evidence_link l JOIN control c USING (control_id)"
        " WHERE evidence_id = ? ORDER BY link_id",
        (evidence_id,),
    ).fetchall()


def links_for_control(conn: sqlite3.Connection, control_id: str) -> List[sqlite3.Row]:
    return conn.execute(
        "SELECT l.*, e.filename, e.document_date FROM control_evidence_link l"
        " JOIN evidence_artifact e USING (evidence_id) WHERE control_id = ? ORDER BY link_id",
        (control_id,),
    ).fetchall()


def get_control(conn: sqlite3.Connection, control_id: str) -> Dict[str, Any]:
    for c in list_controls(conn):
        if c["control_id"] == control_id:
            return c
    raise KeyError(control_id)
