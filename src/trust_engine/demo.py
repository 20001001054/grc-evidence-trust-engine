"""Demo data: load samples/ into the database and link them as in the demo
storyboard (roadmap section 17).

Used by scripts/seed_demo.py and by the app, which seeds an EMPTY database on
first start so a hosted demo (e.g. Streamlit Community Cloud) isn't blank.
Set TRUST_ENGINE_AUTOSEED=0 to switch the automatic seeding off.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional

from . import controls, settings
from .ingestion.service import ingest

SAMPLES_DIR = settings.PROJECT_ROOT / "samples"
DEMO_ACTOR = "demo-seed"

LINKS = [  # (file, control, evidence type, reason)
    ("pam_access_review_2026Q1.csv", "PAM-01", "access_review", "Quarterly privileged access review sheet"),
    ("privileged_accounts_export_2026-11-01.csv", "PAM-01", "account_export", "Current privileged account export"),
    ("access_control_policy_v2.1.docx", "PAM-01", "policy", "Policy defining the review frequency"),
    ("restore_test_record.txt", "BAK-01", "restore_test", "Restore test record for FS-02"),
    ("vulnerability_scan_summary_oct2026.txt", "VUL-01", "scan_report", "October scan summary"),
    ("security_awareness_policy.txt", "TRN-01", "training_completion", "Uploaded by control owner as training proof"),
]


def seed_demo(conn: sqlite3.Connection, samples_dir: Path = SAMPLES_DIR,
              store: Optional[Path] = None) -> Dict[str, str]:
    """Ingest every sample file and create the storyboard links. Safe to re-run:
    duplicates and existing links are skipped. Returns {file name: evidence id}."""
    ids: Dict[str, str] = {}
    for f in sorted(p for p in samples_dir.iterdir() if p.is_file()):
        kw = {"store": store} if store is not None else {}
        r = ingest(conn, f.name, f.read_bytes(), uploaded_by=DEMO_ACTOR, source="synthetic sample", **kw)
        ids[f.name] = r.evidence_id
    existing = {(l["control_id"], l["evidence_id"]) for l in conn.execute("SELECT * FROM control_evidence_link")}
    for fname, cid, etype, reason in LINKS:
        if fname in ids and (cid, ids[fname]) not in existing:
            controls.link_evidence(conn, cid, ids[fname], reason, DEMO_ACTOR, etype)
    return ids


def autoseed_if_empty(conn: sqlite3.Connection, as_of: Optional[date] = None,
                      store: Optional[Path] = None) -> bool:
    """Seed and assess the demo controls, but only when the database holds no
    evidence at all and auto-seeding isn't switched off. Returns True if seeded."""
    if os.environ.get("TRUST_ENGINE_AUTOSEED", "1").strip().lower() in {"0", "false", "no", "off"}:
        return False
    if conn.execute("SELECT COUNT(*) FROM evidence_artifact").fetchone()[0]:
        return False
    if not SAMPLES_DIR.is_dir():
        return False
    from .engine.runner import assess_control  # local import: keeps demo light for the script

    seed_demo(conn, store=store)
    linked: List[str] = sorted({cid for _, cid, _, _ in LINKS})
    for cid in linked:
        assess_control(conn, cid, as_of or date.today(), DEMO_ACTOR)
    return True
