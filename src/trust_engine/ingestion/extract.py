"""Text extraction that preserves source locations (page / paragraph / row).

Each passage carries a human-readable location_ref so every later finding can
point the reviewer at the exact place in the original artefact.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd


@dataclass
class Passage:
    location_ref: str
    text: str
    confidence: float = 1.0


@dataclass
class ExtractionResult:
    status: str  # ok | partial | failed
    passages: List[Passage] = field(default_factory=list)
    embedded_metadata: Dict[str, Any] = field(default_factory=dict)
    note: Optional[str] = None
    table: Optional[pd.DataFrame] = None  # kept for CSV/structured checks later

    @property
    def full_text(self) -> str:
        return "\n".join(p.text for p in self.passages)


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252")


def _iso(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _split_paragraphs(text: str) -> List[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def extract_txt(data: bytes) -> ExtractionResult:
    text = _decode(data)
    lines = text.splitlines()
    passages: List[Passage] = []
    start = None
    buf: List[str] = []
    for i, line in enumerate(lines + [""], start=1):
        if line.strip():
            if start is None:
                start = i
            buf.append(line.rstrip())
        elif buf:
            end = i - 1
            ref = f"line {start}" if start == end else f"lines {start}-{end}"
            passages.append(Passage(ref, "\n".join(buf)))
            buf, start = [], None
    status = "ok" if passages else "failed"
    return ExtractionResult(status, passages, note=None if passages else "No text found")


def extract_csv(data: bytes) -> ExtractionResult:
    text = _decode(data)
    try:
        df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
    except Exception as exc:  # pandas raises several parser error types
        return ExtractionResult("failed", note=f"CSV could not be parsed: {exc}")
    df.columns = [str(c).strip() for c in df.columns]
    passages = [Passage("header", ", ".join(df.columns))]
    for idx, row in df.iterrows():
        # Row numbers match what a reviewer sees in a spreadsheet (header = row 1).
        cells = "; ".join(f"{col}={val}" for col, val in row.items() if str(val).strip())
        passages.append(Passage(f"row {idx + 2}", cells))
    status = "ok" if len(df) else "partial"
    note = None if len(df) else "CSV has a header but no data rows"
    return ExtractionResult(status, passages, {"columns": list(df.columns), "row_count": len(df)}, note, df)


def extract_docx(data: bytes) -> ExtractionResult:
    import docx  # python-docx

    doc = docx.Document(io.BytesIO(data))
    passages: List[Passage] = []
    for i, para in enumerate(doc.paragraphs, start=1):
        if para.text.strip():
            passages.append(Passage(f"para {i}", para.text.strip()))
    for t, table in enumerate(doc.tables, start=1):
        for r, row in enumerate(table.rows, start=1):
            cells = [c.text.strip() for c in row.cells]
            if any(cells):
                passages.append(Passage(f"table {t} row {r}", " | ".join(cells)))
    cp = doc.core_properties
    meta = {
        "author": cp.author or None,
        "last_modified_by": cp.last_modified_by or None,
        "created": _iso(cp.created),
        "modified": _iso(cp.modified),
        "title": cp.title or None,
        "revision": cp.revision,
    }
    status = "ok" if passages else "failed"
    return ExtractionResult(status, passages, meta, None if passages else "No text found in document")


def _pdf_date(raw: Any) -> Optional[str]:
    # PDF dates look like "D:20260315120000+00'00'"
    if not raw:
        return None
    m = re.match(r"D?:?(\d{4})(\d{2})?(\d{2})?", str(raw))
    if not m:
        return str(raw)
    y, mo, d = m.group(1), m.group(2) or "01", m.group(3) or "01"
    return f"{y}-{mo}-{d}"


def extract_pdf(data: bytes) -> ExtractionResult:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        return ExtractionResult("failed", note="PDF is encrypted; manual review required")
    passages: List[Passage] = []
    empty_pages = 0
    for pno, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        paras = _split_paragraphs(text)
        if not paras:
            empty_pages += 1
            continue
        for k, para in enumerate(paras, start=1):
            passages.append(Passage(f"page {pno}, block {k}", para, confidence=0.9))
    info = reader.metadata or {}
    meta = {
        "author": info.get("/Author"),
        "creator": info.get("/Creator"),
        "producer": info.get("/Producer"),
        "created": _pdf_date(info.get("/CreationDate")),
        "modified": _pdf_date(info.get("/ModDate")),
        "page_count": len(reader.pages),
    }
    if not passages:
        return ExtractionResult(
            "failed", [], meta, "No extractable text (possibly scanned/image-only); manual review required"
        )
    if empty_pages:
        return ExtractionResult(
            "partial", passages, meta, f"{empty_pages} page(s) had no extractable text"
        )
    return ExtractionResult("ok", passages, meta)


EXTRACTORS = {".txt": extract_txt, ".csv": extract_csv, ".docx": extract_docx, ".pdf": extract_pdf}


def extract(extension: str, data: bytes) -> ExtractionResult:
    try:
        return EXTRACTORS[extension](data)
    except Exception as exc:  # never let a malformed file crash ingestion
        return ExtractionResult("failed", note=f"Extraction error ({type(exc).__name__}): {exc}")
