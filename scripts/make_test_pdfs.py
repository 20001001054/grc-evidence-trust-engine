"""Build the sample PDFs in test_files/ without extra dependencies.

    .venv/bin/python scripts/make_test_pdfs.py

Writes a signed restore test report (good evidence for BAK-01) and an unsigned copy (missing approver).
All content is synthetic.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "test_files"


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


class Page:
    """A tiny PDF content-stream builder: text, filled boxes and rules on one A4 page."""

    def __init__(self) -> None:
        self.ops: List[str] = []

    def text(self, x: float, y: float, s: str, size: float = 10.5, bold: bool = False,
             rgb: Tuple[float, float, float] = (0.12, 0.14, 0.2)) -> None:
        font = "F2" if bold else "F1"
        self.ops.append(f"{rgb[0]} {rgb[1]} {rgb[2]} rg BT /{font} {size} Tf {x} {y} Td ({_esc(s)}) Tj ET")

    def box(self, x: float, y: float, w: float, h: float, rgb: Tuple[float, float, float]) -> None:
        self.ops.append(f"{rgb[0]} {rgb[1]} {rgb[2]} rg {x} {y} {w} {h} re f")

    def rule(self, x1: float, y1: float, x2: float, y2: float, width: float = 0.6,
             rgb: Tuple[float, float, float] = (0.82, 0.84, 0.89)) -> None:
        self.ops.append(f"{rgb[0]} {rgb[1]} {rgb[2]} RG {width} w {x1} {y1} m {x2} {y2} l S")

    def pdf(self, title: str) -> bytes:
        content = "\n".join(self.ops)
        objs = [
            "<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
            "/Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >>",
            f"<< /Length {len(content.encode('latin-1'))} >>\nstream\n{content}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
            f"<< /Title ({_esc(title)}) /Author (Infrastructure Team - synthetic sample) "
            f"/Creator (GRC Evidence Trust Engine test generator) >>",
        ]
        out = bytearray(b"%PDF-1.4\n")
        offsets = []
        for i, o in enumerate(objs, start=1):
            offsets.append(len(out))
            out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
        xref = len(out)
        out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
        for off in offsets:
            out += f"{off:010d} 00000 n \n".encode()
        out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info {len(objs)} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
        return bytes(out)


INK = (0.12, 0.14, 0.2)
QUIET = (0.38, 0.41, 0.49)
ACCENT = (0.26, 0.22, 0.79)
TINT = (0.95, 0.95, 0.98)


def restore_report(approver: Optional[str]) -> bytes:
    p = Page()
    left, right = 56, 539
    # Header band
    p.box(0, 782, 595, 60, ACCENT)
    p.text(left, 812, "Restore Test Report", 20, True, (1, 1, 1))
    p.text(left, 794, "Northwind Ltd (fictional)  |  Infrastructure Team  |  Synthetic sample", 9.5, False, (0.88, 0.88, 1))

    # Key facts, as "Label: value" lines the engine can read
    y = 748
    p.text(left, y, "Test summary", 12.5, True)
    y -= 8
    p.rule(left, y, right, y)
    facts = [
        ("Report ID", "RT-2026-10-FS02"),
        ("Control", "BAK-01  Backups are taken and restores are tested"),
        ("System", "Finance file server (FS-02)"),
        ("Test date", "2026-10-20"),
        ("Backup restored", "Weekly full backup of 2026-10-15 (Veeam job FS02-WEEKLY)"),
        ("Result", "Successful - all sampled data restored and verified"),
        ("Tested by", "J. Okoro, Systems Engineer"),
        ("Approver", approver or ""),
    ]
    y -= 20
    for label, value in facts:
        p.text(left, y, f"{label}:", 10.5, True, QUIET)
        p.text(left + 120, y, value, 10.5, False, INK)
        y -= 19

    # Steps table
    y -= 14
    p.text(left, y, "Restore steps performed", 12.5, True)
    y -= 8
    p.rule(left, y, right, y)
    y -= 4
    p.box(left, y - 20, right - left, 20, TINT)
    cols = [left + 8, left + 40, left + 300, left + 400]
    for x, h in zip(cols, ["#", "Step", "Time taken", "Outcome"]):
        p.text(x, y - 14, h, 9.5, True, QUIET)
    y -= 20
    steps = [
        ("1", "Select restore point (2026-10-15 full)", "2 min", "Done"),
        ("2", "Restore 3 sample folders to isolated host", "26 min", "Done"),
        ("3", "Compare file hashes with production copy", "9 min", "Match"),
        ("4", "Open sample files with finance team", "10 min", "Readable"),
        ("5", "Remove restored data from isolated host", "3 min", "Done"),
    ]
    for row in steps:
        y -= 18
        for x, cell in zip(cols, row):
            p.text(x, y + 5, cell, 10, False, INK)
        p.rule(left, y - 1, right, y - 1, 0.4)

    # Measures
    y -= 30
    p.text(left, y, "Recovery measures", 12.5, True)
    y -= 8
    p.rule(left, y, right, y)
    y -= 20
    for label, value in [("Recovery time objective (RTO)", "4 hours"), ("Actual restore time", "50 minutes"),
                         ("Recovery point objective (RPO)", "24 hours"), ("Data age at restore", "5 days (weekly full)")]:
        p.text(left, y, label, 10.5, False, QUIET)
        p.text(left + 220, y, value, 10.5, True, INK)
        y -= 18
    y -= 6
    p.text(left, y, "Note: the restore used a weekly full backup, so data was 5 days old. This is within policy", 9.5, False, QUIET)
    y -= 13
    p.text(left, y, "for this file server, which holds archived finance records.", 9.5, False, QUIET)

    # Sign-off
    y -= 34
    p.text(left, y, "Sign-off", 12.5, True)
    y -= 8
    p.rule(left, y, right, y)
    y -= 22
    if approver:
        p.text(left, y, f"Approved by {approver}, Infrastructure Lead, on 2026-10-21.", 10.5, False, INK)
    else:
        p.text(left, y, "Awaiting approval. Not yet signed off.", 10.5, True, (0.71, 0.14, 0.09))
    y -= 40
    p.rule(left, y, left + 200, y, 0.8, QUIET)
    p.text(left, y - 13, "Signature", 9, False, QUIET)

    p.text(left, 40, "Synthetic test document for the GRC Evidence Trust Engine. Not a real company record.", 8.5,
           False, QUIET)
    return p.pdf("Restore Test Report RT-2026-10-FS02")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (OUT / "restore_test_report_oct2026.pdf").write_bytes(restore_report("D. Mensah"))
    (OUT / "restore_test_report_oct2026_unsigned.pdf").write_bytes(restore_report(None))
    print("wrote", OUT / "restore_test_report_oct2026.pdf")
    print("wrote", OUT / "restore_test_report_oct2026_unsigned.pdf")
