import io
import os
import sqlite3
import stat
import zipfile
from pathlib import Path

import docx
import pytest

from conftest import make_pdf
from trust_engine import controls
from trust_engine.ingestion.dates import analyse_dates
from trust_engine.ingestion.extract import Passage, extract
from trust_engine.ingestion.service import get_passages, ingest, verify_integrity
from trust_engine.ingestion.validation import ValidationError, validate_upload

REVIEW_CSV = b"account,reviewer,approver,review_date\nadm.a,R. Patel,L. Okafor,2026-03-28\n"


# ------------------------------------------------------------- validation
@pytest.mark.parametrize("name,data,msg", [
    ("evil.exe", b"MZ", "Unsupported"),
    ("notes.txt", b"", "empty"),
    ("fake.pdf", b"hello", "PDF signature"),
    ("fake.docx", b"not a zip", "Office Open XML"),
    ("bin.csv", b"a,b\x00c", "NUL"),
])
def test_rejects_bad_uploads(name, data, msg):
    with pytest.raises(ValidationError, match=msg):
        validate_upload(name, data)


def test_rejects_oversize(monkeypatch):
    from trust_engine import settings
    monkeypatch.setattr(settings, "MAX_UPLOAD_BYTES", 10)
    with pytest.raises(ValidationError, match="limit"):
        validate_upload("a.txt", b"x" * 11)


def test_rejects_macro_docx():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("word/document.xml", "<w/>")
        zf.writestr("word/vbaProject.bin", "x")
    with pytest.raises(ValidationError, match="Macro"):
        validate_upload("m.docx", buf.getvalue())


def test_strips_path_from_filename():
    assert validate_upload("../../etc/passwd.txt", b"hi").filename == "passwd.txt"


# ------------------------------------------------------------- extraction
def test_txt_keeps_line_refs():
    res = extract(".txt", b"Title\n\nPara one\ncontinues\n\nLast")
    assert [p.location_ref for p in res.passages] == ["line 1", "lines 3-4", "line 6"]


def test_csv_rows_match_spreadsheet_numbers():
    res = extract(".csv", REVIEW_CSV)
    assert res.status == "ok"
    assert res.passages[1].location_ref == "row 2"
    assert "approver=L. Okafor" in res.passages[1].text


def test_docx_paragraphs_tables_and_metadata():
    d = docx.Document()
    d.core_properties.author = "Tester"
    d.add_paragraph("Review date: 2026-09-30")
    t = d.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text, t.rows[0].cells[1].text = "Privileged", "Quarterly"
    buf = io.BytesIO()
    d.save(buf)
    res = extract(".docx", buf.getvalue())
    refs = [p.location_ref for p in res.passages]
    assert "para 1" in refs and "table 1 row 1" in refs
    assert res.embedded_metadata["author"] == "Tester"


def test_pdf_page_refs():
    res = extract(".pdf", make_pdf(["Scan date: 2026-10-31", "Assets scanned: 142"]))
    assert res.status == "ok"
    assert res.passages[0].location_ref.startswith("page 1")
    assert "2026-10-31" in res.full_text


def test_malformed_pdf_fails_gracefully():
    res = extract(".pdf", b"%PDF-1.4 garbage")
    assert res.status == "failed" and res.note


# ------------------------------------------------------------- dates
def test_labelled_date_preferred_over_other_dates():
    f = analyse_dates([Passage("line 1", "Due: 2026-12-31\nReview date: 2026-09-30")])
    assert f.document_date == "2026-09-30"
    assert "review date" in f.document_date_basis


def test_ambiguous_numeric_date_not_guessed():
    f = analyse_dates([Passage("line 1", "Test date: 03/04/2026")])
    assert f.document_date is None
    assert f.ambiguities and "2026-04-03" in f.ambiguities[0] and "2026-03-04" in f.ambiguities[0]


def test_unambiguous_numeric_date_resolved():
    assert analyse_dates([Passage("l", "Date: 28/03/2026")]).document_date == "2026-03-28"


def test_textual_dates():
    assert analyse_dates([Passage("l", "Approval date: 14 January 2026")]).document_date == "2026-01-14"
    assert analyse_dates([Passage("l", "Approved on March 5, 2026")]).document_date == "2026-03-05"


def test_period_and_quarter_coverage():
    f = analyse_dates([Passage("l", "Period: 2026-10-01 to 2026-10-31")])
    assert (f.coverage_start, f.coverage_end) == ("2026-10-01", "2026-10-31")
    q = analyse_dates([Passage("l", "Privileged access review Q3 2026")])
    assert (q.coverage_start, q.coverage_end) == ("2026-07-01", "2026-09-30")


def test_falls_back_to_file_metadata_and_says_so():
    f = analyse_dates([Passage("l", "no dates here")], embedded_created="2025-05-01T10:00:00")
    assert f.document_date == "2025-05-01" and "metadata" in f.document_date_basis


# ------------------------------------------------------------- service
def test_ingest_stores_hash_passages_and_audit(conn, store):
    res = ingest(conn, "review.csv", REVIEW_CSV, "alice", source="Okta", store=store)
    row = conn.execute("SELECT * FROM evidence_artifact").fetchone()
    assert not res.duplicate and row["document_date"] == "2026-03-28"
    assert "review date" in row["document_date_basis"]  # CSV column label recognised
    assert len(row["file_hash"]) == 64
    assert len(get_passages(conn, res.evidence_id)) == 2
    # original kept read-only (check the mode bits: os.access ignores them when run as root)
    assert not os.stat(row["stored_path"]).st_mode & 0o222
    actions = [r["action"] for r in conn.execute("SELECT action FROM audit_event")]
    assert actions == ["ingest"]


def test_duplicate_detected_by_hash(conn, store):
    a = ingest(conn, "a.csv", REVIEW_CSV, "alice", store=store)
    b = ingest(conn, "renamed.csv", REVIEW_CSV, "bob", store=store)
    assert b.duplicate and b.evidence_id == a.evidence_id
    assert conn.execute("SELECT COUNT(*) FROM evidence_artifact").fetchone()[0] == 1


def test_integrity_mismatch_after_tampering(conn, store):
    res = ingest(conn, "a.csv", REVIEW_CSV, "alice", store=store)
    assert verify_integrity(conn, res.evidence_id, "alice")["status"] == "match"
    path = Path(conn.execute("SELECT stored_path FROM evidence_artifact").fetchone()[0])
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
    path.write_bytes(REVIEW_CSV.replace(b"retain", b"remove") + b"tampered")
    assert verify_integrity(conn, res.evidence_id, "alice")["status"] == "mismatch"


def test_failed_extraction_is_recorded_not_raised(conn, store):
    res = ingest(conn, "broken.pdf", b"%PDF-1.4 garbage", "alice", store=store)
    assert res.extraction_status == "failed"


def test_audit_trail_is_append_only(conn, store):
    ingest(conn, "a.csv", REVIEW_CSV, "alice", store=store)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute("UPDATE audit_event SET actor = 'mallory'")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute("DELETE FROM audit_event")


# ------------------------------------------------------------- controls
def test_catalogue_loaded(conn):
    ids = [c["control_id"] for c in controls.list_controls(conn)]
    assert "PAM-01" in ids and len(ids) >= 6


def test_link_requires_reason_and_is_audited(conn, store):
    ev = ingest(conn, "a.csv", REVIEW_CSV, "alice", store=store).evidence_id
    with pytest.raises(ValueError):
        controls.link_evidence(conn, "PAM-01", ev, "  ", "alice")
    link = controls.link_evidence(conn, "PAM-01", ev, "Quarterly PAM review sheet", "alice", "access_review")
    controls.set_link_status(conn, link, "accepted", "bob")
    assert controls.links_for_control(conn, "PAM-01")[0]["mapping_status"] == "accepted"
    actions = [r["action"] for r in conn.execute("SELECT action FROM audit_event ORDER BY event_id")]
    assert actions == ["ingest", "link_evidence", "set_link_status"]
