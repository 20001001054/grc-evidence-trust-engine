"""Ingestion orchestration (FR-01, FR-08, roadmap Module A).

validate -> SHA-256 -> duplicate check -> store original read-only ->
extract passages -> detect dates -> persist -> audit event.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import stat
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from .. import settings
from ..audit import record_event, utc_now
from .dates import analyse_dates
from .extract import extract
from .validation import validate_upload


@dataclass
class IngestResult:
    evidence_id: str
    duplicate: bool
    extraction_status: str
    passage_count: int
    note: Optional[str] = None


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _store_original(data: bytes, file_hash: str, ext: str, store: Path) -> Path:
    store.mkdir(parents=True, exist_ok=True)
    # Content-addressed name: user-supplied filenames never touch the filesystem.
    path = store / f"{file_hash}{ext}.bin"
    if not path.exists():
        with open(path, "wb") as fh:
            fh.write(data)
        os.chmod(path, stat.S_IRUSR | stat.S_IRGRP)  # read-only original
    return path


def ingest(
    conn: sqlite3.Connection,
    filename: str,
    data: bytes,
    uploaded_by: str,
    source: Optional[str] = None,
    store: Optional[Path] = None,
) -> IngestResult:
    vf = validate_upload(filename, data)  # raises ValidationError
    file_hash = sha256_bytes(vf.data)

    existing = conn.execute(
        "SELECT evidence_id, extraction_status FROM evidence_artifact WHERE file_hash = ?", (file_hash,)
    ).fetchone()
    if existing:
        record_event(conn, uploaded_by, "duplicate_upload", "evidence_artifact", existing["evidence_id"],
                     {"filename": vf.filename, "file_hash": file_hash})
        conn.commit()
        return IngestResult(existing["evidence_id"], True, existing["extraction_status"], 0,
                            "Identical file already ingested")

    stored = _store_original(vf.data, file_hash, vf.extension, Path(store or settings.EVIDENCE_STORE))
    result = extract(vf.extension, vf.data)
    dates = analyse_dates(result.passages, result.embedded_metadata.get("created"))

    status, note = result.status, result.note
    if dates.ambiguities and status == "ok":
        note = "Ambiguous date format(s) found; manual review required for dates"

    evidence_id = f"EV-{uuid.uuid4().hex[:10].upper()}"
    conn.execute(
        """INSERT INTO evidence_artifact (evidence_id, filename, file_hash, media_type, size_bytes,
            upload_time, uploaded_by, source, source_metadata, document_date, document_date_basis,
            coverage_start, coverage_end, date_ambiguities, extraction_status, extraction_note,
            extractor_version, stored_path)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            evidence_id, vf.filename, file_hash, vf.media_type, len(vf.data), utc_now(), uploaded_by,
            (source or "").strip() or None,
            json.dumps({k: v for k, v in result.embedded_metadata.items() if v not in (None, "")},
                       default=str),
            dates.document_date, dates.document_date_basis,
            dates.coverage_start, dates.coverage_end,
            json.dumps(dates.ambiguities),
            status, note, settings.EXTRACTOR_VERSION, str(stored),
        ),
    )
    conn.executemany(
        "INSERT INTO evidence_passage (evidence_id, seq, location_ref, text, extraction_confidence)"
        " VALUES (?, ?, ?, ?, ?)",
        [(evidence_id, i, p.location_ref, p.text, p.confidence) for i, p in enumerate(result.passages)],
    )
    record_event(conn, uploaded_by, "ingest", "evidence_artifact", evidence_id, {
        "filename": vf.filename, "file_hash": file_hash, "extraction_status": status,
        "extractor_version": settings.EXTRACTOR_VERSION,
    })
    conn.commit()
    return IngestResult(evidence_id, False, status, len(result.passages), note)


def verify_integrity(conn: sqlite3.Connection, evidence_id: str, actor: str) -> dict:
    """Re-hash the stored original and compare with the ingestion hash.

    A match proves the file is unchanged since ingestion; it does NOT prove the
    document was authentic or truthful before it was uploaded.
    """
    row = conn.execute(
        "SELECT file_hash, stored_path FROM evidence_artifact WHERE evidence_id = ?", (evidence_id,)
    ).fetchone()
    if row is None:
        raise KeyError(evidence_id)
    path = Path(row["stored_path"])
    if not path.exists():
        outcome = {"status": "missing", "expected": row["file_hash"], "actual": None}
    else:
        actual = sha256_file(path)
        outcome = {"status": "match" if actual == row["file_hash"] else "mismatch",
                   "expected": row["file_hash"], "actual": actual}
    record_event(conn, actor, "verify_integrity", "evidence_artifact", evidence_id, outcome)
    conn.commit()
    return outcome


def list_evidence(conn: sqlite3.Connection) -> List[sqlite3.Row]:
    return conn.execute("SELECT * FROM evidence_artifact ORDER BY upload_time DESC").fetchall()


def get_passages(conn: sqlite3.Connection, evidence_id: str) -> List[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM evidence_passage WHERE evidence_id = ? ORDER BY seq", (evidence_id,)
    ).fetchall()
