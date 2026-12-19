"""Load samples/ into the local database and link them as in the demo
storyboard (roadmap section 17). Reset everything by deleting data/."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from trust_engine import controls, db  # noqa: E402
from trust_engine.ingestion.service import ingest  # noqa: E402

LINKS = [  # (file, control, evidence type, reason)
    ("pam_access_review_2026Q1.csv", "PAM-01", "access_review", "Quarterly privileged access review sheet"),
    ("privileged_accounts_export_2026-11-01.csv", "PAM-01", "account_export", "Current privileged account export"),
    ("access_control_policy_v2.1.docx", "PAM-01", "policy", "Policy defining the review frequency"),
    ("restore_test_record.txt", "BAK-01", "restore_test", "Restore test record for FS-02"),
    ("vulnerability_scan_summary_oct2026.txt", "VUL-01", "scan_report", "October scan summary"),
    ("security_awareness_policy.txt", "TRN-01", "training_completion", "Uploaded by control owner as training proof"),
]

conn = db.connect()
db.init_db(conn)
controls.sync_catalogue(conn)
ids = {}
for f in sorted(p for p in (ROOT / "samples").iterdir() if p.is_file()):
    r = ingest(conn, f.name, f.read_bytes(), uploaded_by="demo-seed", source="synthetic sample")
    ids[f.name] = r.evidence_id
    print(f"{f.name:45} {r.evidence_id} {'duplicate' if r.duplicate else r.extraction_status}")
existing = {(l["control_id"], l["evidence_id"]) for l in conn.execute("SELECT * FROM control_evidence_link")}
for fname, cid, etype, reason in LINKS:
    if (cid, ids[fname]) not in existing:
        controls.link_evidence(conn, cid, ids[fname], reason, "demo-seed", etype)
print("Linked demo evidence. Open 'Assess & review' and run an assessment.")
