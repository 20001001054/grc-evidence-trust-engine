import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from trust_engine import controls, db  # noqa: E402


@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "test.db")
    db.init_db(c)
    controls.sync_catalogue(c)
    yield c
    c.close()


@pytest.fixture
def store(tmp_path):
    return tmp_path / "store"


def make_pdf(lines):
    """Build a minimal one-page text PDF without extra dependencies."""
    content = "BT /F1 12 Tf 72 720 Td 14 TL " + " ".join(
        "(" + ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") Tj T*" for ln in lines
    ) + " ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for i, o in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


def make_item(filename, data, evidence_type, source="test system", integrity="match"):
    """Build an EvidenceItem straight from bytes, through the real extractors."""
    from trust_engine.engine.model import EvidenceItem
    from trust_engine.ingestion.dates import analyse_dates
    from trust_engine.ingestion.extract import extract
    from trust_engine.ingestion.service import sha256_bytes

    ext = "." + filename.rsplit(".", 1)[1]
    if isinstance(data, str):
        data = data.strip().encode()
    res = extract(ext, data)
    d = analyse_dates(res.passages, res.embedded_metadata.get("created"))
    return EvidenceItem(filename.split(".")[0], filename, sha256_bytes(data), evidence_type, source,
                        d.document_date, d.document_date_basis, d.coverage_start, d.coverage_end,
                        d.ambiguities, res.status, res.note, res.passages, res.table, integrity)


@pytest.fixture
def catalogue():
    from trust_engine.controls import load_catalogue
    return {c["control_id"]: c for c in load_catalogue()["controls"]}
