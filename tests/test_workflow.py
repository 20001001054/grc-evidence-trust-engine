from datetime import date

import pytest

from trust_engine import controls
from trust_engine.engine.runner import assess_control, current_findings, record_decision
from trust_engine.ingestion.service import ingest
from trust_engine.reporting import findings_csv, markdown_report

AS_OF = date(2026, 11, 1)
STALE_REVIEW = b"account,reviewer,approver,review_date,decision\nadm.a,R,L,2026-03-28,retain\n"
EXPORT = b"account,role,status\nadm.a,Admin,active\n"


@pytest.fixture
def pam(conn, store):
    r = ingest(conn, "review.csv", STALE_REVIEW, "alice", source="IAM", store=store).evidence_id
    e = ingest(conn, "export.csv", EXPORT + b"# exported 2026-10-31\n", "alice", source="AD", store=store).evidence_id
    controls.link_evidence(conn, "PAM-01", r, "review", "alice", "access_review")
    controls.link_evidence(conn, "PAM-01", e, "export", "alice", "account_export")
    return conn


def test_assessment_persists_findings_and_audit(pam):
    out = assess_control(pam, "PAM-01", AS_OF, "alice")
    rows = current_findings(pam, "PAM-01")
    assert len(rows) == len(out.findings) and any(r["issue_type"] == "STALE" for r in rows)
    assert all(r["rule_version"] and r["fingerprint"] for r in rows)
    assert pam.execute("SELECT COUNT(*) FROM audit_event WHERE action='assess_control'").fetchone()[0] == 1


def test_decision_requires_reason(pam):
    assess_control(pam, "PAM-01", AS_OF, "alice")
    fid = current_findings(pam, "PAM-01")[0]["finding_id"]
    with pytest.raises(ValueError):
        record_decision(pam, fid, "bob", "dismiss", " ")


def test_dismissal_carries_over_and_changes_band(pam):
    assess_control(pam, "PAM-01", AS_OF, "alice")
    stale = next(r for r in current_findings(pam, "PAM-01") if r["issue_type"] == "STALE")
    record_decision(pam, stale["finding_id"], "bob", "dismiss", "Q4 review in progress; scope agreed")
    for _ in range(2):  # survives repeated re-runs
        out = assess_control(pam, "PAM-01", AS_OF, "alice")
    again = next(r for r in current_findings(pam, "PAM-01") if r["issue_type"] == "STALE")
    assert again["status"] == "dismissed" and "Q4 review in progress" in again["explanation"]
    assert next(f for f in out.findings if f.issue_type == "STALE").status == "dismissed"
    assert out.dimension_scores["freshness"] == 100


def test_override_keeps_original_severity(pam):
    assess_control(pam, "PAM-01", AS_OF, "alice")
    f = current_findings(pam, "PAM-01")[0]
    record_decision(pam, f["finding_id"], "bob", "override", "Low-risk system", "needs_review")
    row = pam.execute("SELECT * FROM finding WHERE finding_id=?", (f["finding_id"],)).fetchone()
    assert row["severity"] == "needs_review" and row["original_severity"] == f["severity"]


def test_superseded_findings_cannot_be_reviewed(pam):
    assess_control(pam, "PAM-01", AS_OF, "alice")
    old = current_findings(pam, "PAM-01")[0]["finding_id"]
    assess_control(pam, "PAM-01", AS_OF, "alice")
    with pytest.raises(ValueError, match="earlier assessment"):
        record_decision(pam, old, "bob", "confirm", "ok")


def test_reports(pam):
    assess_control(pam, "PAM-01", AS_OF, "alice")
    f = current_findings(pam, "PAM-01")[0]
    record_decision(pam, f["finding_id"], "bob", "confirm", "Verified against the export")
    md = markdown_report(pam, ["PAM-01"])
    assert "not** a compliance opinion" in md and "Confirmed issues" in md and "Verified against" in md
    assert findings_csv(pam).startswith("control_id,")
