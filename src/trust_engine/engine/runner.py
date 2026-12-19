"""Database side of the engine: load evidence, run, persist, carry reviewer
decisions across re-assessments, and record human decisions (FR-09, FR-10)."""
from __future__ import annotations

import json
import sqlite3
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional

from .. import settings
from ..audit import record_event, utc_now
from ..controls import get_control, list_controls
from ..ingestion.extract import Passage, extract_csv
from ..ingestion.service import sha256_file
from .core import rescore, run_engine
from .model import SEVERITY_RANK, AssessmentOutcome, EngineConfig, EvidenceItem


def load_items(conn: sqlite3.Connection, control_id: str) -> List[EvidenceItem]:
    rows = conn.execute(
        """SELECT e.*, l.evidence_type AS link_type FROM control_evidence_link l
           JOIN evidence_artifact e USING (evidence_id)
           WHERE l.control_id = ? AND l.mapping_status != 'rejected' ORDER BY l.link_id""",
        (control_id,),
    ).fetchall()
    items = []
    for r in rows:
        path = Path(r["stored_path"])
        if not path.exists():
            integrity = "missing"
        else:
            integrity = "match" if sha256_file(path) == r["file_hash"] else "mismatch"
        table = None
        if integrity == "match" and r["media_type"] == "text/csv" and r["extraction_status"] != "failed":
            table = extract_csv(path.read_bytes()).table
        passages = [Passage(p["location_ref"], p["text"], p["extraction_confidence"]) for p in conn.execute(
            "SELECT * FROM evidence_passage WHERE evidence_id = ? ORDER BY seq", (r["evidence_id"],))]
        items.append(EvidenceItem(
            r["evidence_id"], r["filename"], r["file_hash"], r["link_type"], r["source"],
            r["document_date"], r["document_date_basis"], r["coverage_start"], r["coverage_end"],
            json.loads(r["date_ambiguities"] or "[]"), r["extraction_status"], r["extraction_note"],
            passages, table, integrity))
    return items


def _specs(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    return [c["spec"] for c in list_controls(conn)]


def assess_control(conn: sqlite3.Connection, control_id: str, as_of: date, actor: str,
                   config: Optional[EngineConfig] = None, persist: bool = True) -> AssessmentOutcome:
    control = get_control(conn, control_id)["spec"]
    items = load_items(conn, control_id)
    outcome = run_engine(control, items, as_of, _specs(conn), config)
    hashes = {i.evidence_id: i.file_hash for i in items}

    # Carry earlier human decisions onto findings that reappear unchanged.
    previous = {r["fingerprint"]: r for r in conn.execute(
        "SELECT * FROM finding WHERE control_id = ? AND status IN ('confirmed','dismissed','overridden')"
        " ORDER BY finding_id", (control_id,))}
    for f in outcome.findings:
        prev = previous.get(f.fingerprint(hashes))
        if prev is None:
            continue
        decision = conn.execute(
            "SELECT d.* FROM review_decision d JOIN finding f USING (finding_id)"
            " WHERE f.fingerprint = ? AND f.control_id = ? ORDER BY d.decision_id DESC LIMIT 1",
            (prev["fingerprint"], control_id)).fetchone()
        f.status = prev["status"]
        if prev["status"] == "overridden":
            f.original_severity, f.severity = f.severity, prev["severity"]
        if decision:
            f.carried_note = (f"Previously {prev['status']} by {decision['reviewer_id']} on "
                              f"{decision['timestamp'][:10]}: {decision['reason']}")
    rescore(outcome, items)
    if not persist:
        return outcome

    conn.execute("UPDATE finding SET status = 'superseded' WHERE control_id = ? AND status != 'superseded'",
                 (control_id,))
    cur = conn.execute(
        """INSERT INTO assessment (control_id, dimension_scores, triage_score, triage_band, critical_flags,
               rule_version, model_version, assessed_at, uncertainty, as_of, caveats)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (control_id, json.dumps(outcome.dimension_scores), outcome.triage_score, outcome.triage_band,
         json.dumps(outcome.critical_flags), settings.RULE_VERSION, settings.MODEL_VERSION, utc_now(),
         outcome.uncertainty, as_of.isoformat(), json.dumps(outcome.caveats)))
    assessment_id = int(cur.lastrowid)
    for f in outcome.findings:
        explanation = f.explanation + (f"\n\n{f.carried_note}" if f.carried_note else "")
        conn.execute(
            """INSERT INTO finding (control_id, evidence_ids, dimension, issue_type, rule_id, severity,
                   explanation, source_references, recommended_action, origin, status, rule_version,
                   model_version, created_at, original_severity, fingerprint, assessment_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (control_id, json.dumps(f.evidence_ids), f.dimension, f.issue_type, f.rule_id, f.severity,
             explanation, json.dumps([s.to_dict() for s in f.sources]), f.recommended_action, f.origin,
             f.status, settings.RULE_VERSION, settings.MODEL_VERSION if f.origin == "suggestion" else None,
             utc_now(), f.original_severity, f.fingerprint(hashes), assessment_id))
    record_event(conn, actor, "assess_control", "assessment", str(assessment_id), {
        "control_id": control_id, "as_of": as_of.isoformat(), "band": outcome.triage_band,
        "score": outcome.triage_score, "findings": len(outcome.findings),
        "rule_version": settings.RULE_VERSION, "model_version": settings.MODEL_VERSION})
    conn.commit()
    return outcome


DECISION_STATUS = {"confirm": "confirmed", "dismiss": "dismissed", "override": "overridden"}


def record_decision(conn: sqlite3.Connection, finding_id: int, reviewer: str, decision: str, reason: str,
                    new_severity: Optional[str] = None) -> None:
    if decision not in DECISION_STATUS:
        raise ValueError(f"Unknown decision: {decision}")
    if not reason.strip():
        raise ValueError("A reason is required for every review decision")
    if decision == "override" and new_severity not in SEVERITY_RANK:
        raise ValueError("Override needs a new severity")
    f = conn.execute("SELECT * FROM finding WHERE finding_id = ?", (finding_id,)).fetchone()
    if f is None:
        raise KeyError(finding_id)
    if f["status"] == "superseded":
        raise ValueError("This finding is from an earlier assessment; review the current one")
    severity = new_severity if decision == "override" else f["severity"]
    original = f["original_severity"] or (f["severity"] if decision == "override" else None)
    conn.execute("UPDATE finding SET status = ?, severity = ?, original_severity = ? WHERE finding_id = ?",
                 (DECISION_STATUS[decision], severity, original, finding_id))
    conn.execute(
        "INSERT INTO review_decision (finding_id, reviewer_id, decision, reason, timestamp, new_severity)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (finding_id, reviewer, decision, reason.strip(), utc_now(), new_severity))
    record_event(conn, reviewer, f"review_{decision}", "finding", str(finding_id), {
        "previous_status": f["status"], "new_status": DECISION_STATUS[decision],
        "previous_severity": f["severity"], "new_severity": severity, "reason": reason.strip()})
    conn.commit()


def latest_assessment(conn: sqlite3.Connection, control_id: str) -> Optional[sqlite3.Row]:
    return conn.execute("SELECT * FROM assessment WHERE control_id = ? ORDER BY assessment_id DESC LIMIT 1",
                        (control_id,)).fetchone()


def current_findings(conn: sqlite3.Connection, control_id: str) -> List[sqlite3.Row]:
    return conn.execute(
        """SELECT * FROM finding WHERE control_id = ? AND status != 'superseded'
           ORDER BY CASE severity WHEN 'critical' THEN 0 WHEN 'high_priority' THEN 1
                    WHEN 'needs_review' THEN 2 ELSE 3 END, finding_id""", (control_id,)).fetchall()


def decisions_for(conn: sqlite3.Connection, finding_id: int) -> List[sqlite3.Row]:
    return conn.execute("SELECT * FROM review_decision WHERE finding_id = ? ORDER BY decision_id",
                        (finding_id,)).fetchall()
