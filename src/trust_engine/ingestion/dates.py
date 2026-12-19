"""Date and coverage-period detection.

Design rule (graceful uncertainty): a date string that could be read two ways
(e.g. 03/04/2026) is NOT guessed. It is recorded as an ambiguity so the
reviewer, not the engine, decides.
"""
from __future__ import annotations

import calendar
import re
from dataclasses import dataclass, field
from datetime import date
from typing import List, Optional, Sequence, Tuple

from .extract import Passage

MONTHS = {name.lower(): i for i, name in enumerate(calendar.month_name) if name}
MONTHS.update({name.lower(): i for i, name in enumerate(calendar.month_abbr) if name})
MONTHS["sept"] = 9
_MON = "|".join(sorted(MONTHS, key=len, reverse=True))

RE_ISO = re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b")
RE_NUMERIC = re.compile(r"\b(\d{1,2})[/.](\d{1,2})[/.](\d{4})\b")
RE_DMY_TEXT = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({_MON})\.?,?\s+(\d{{4}})\b", re.I)
RE_MDY_TEXT = re.compile(rf"\b({_MON})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b", re.I)
RE_QUARTER = re.compile(r"\b(?:Q([1-4])[\s\-/]*(\d{4})|(\d{4})[\s\-/]*Q([1-4]))\b", re.I)

DOC_DATE_LABELS = (
    "review date", "date of review", "reviewed on", "report date", "date prepared",
    "prepared on", "approved on", "approval date", "as of", "as at", "generated",
    "export date", "exported", "test date", "scan date", "date",
)
PERIOD_LABELS = ("period", "coverage", "covering", "review window", "reporting window")


@dataclass
class DateMention:
    value: date
    raw: str
    location_ref: str
    line: str


@dataclass
class DateFindings:
    document_date: Optional[str] = None
    document_date_basis: Optional[str] = None
    coverage_start: Optional[str] = None
    coverage_end: Optional[str] = None
    coverage_basis: Optional[str] = None
    ambiguities: List[str] = field(default_factory=list)


def _safe_date(y: int, m: int, d: int) -> Optional[date]:
    try:
        return date(y, m, d)
    except ValueError:
        return None


def _quarter_bounds(q: int, y: int) -> Tuple[date, date]:
    start_month = 3 * (q - 1) + 1
    end_month = start_month + 2
    return date(y, start_month, 1), date(y, end_month, calendar.monthrange(y, end_month)[1])


def find_dates(line: str, location_ref: str, ambiguities: List[str]) -> List[DateMention]:
    """Return unambiguous dates in a line, in reading order; log ambiguous ones."""
    found: List[Tuple[int, DateMention]] = []
    for m in RE_ISO.finditer(line):
        d = _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if d:
            found.append((m.start(), DateMention(d, m.group(0), location_ref, line)))
    for m in RE_NUMERIC.finditer(line):
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        dmy, mdy = _safe_date(y, b, a), _safe_date(y, a, b)
        if dmy and mdy and dmy != mdy:
            ambiguities.append(f"'{m.group(0)}' at {location_ref} could be {dmy} or {mdy}")
            continue
        d = dmy or mdy
        if d:
            found.append((m.start(), DateMention(d, m.group(0), location_ref, line)))
    for m in RE_DMY_TEXT.finditer(line):
        d = _safe_date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))
        if d:
            found.append((m.start(), DateMention(d, m.group(0), location_ref, line)))
    for m in RE_MDY_TEXT.finditer(line):
        d = _safe_date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))
        if d:
            found.append((m.start(), DateMention(d, m.group(0), location_ref, line)))
    found.sort(key=lambda t: t[0])
    return [dm for _, dm in found]


def _lines(passages: Sequence[Passage]):
    for p in passages:
        for line in p.text.splitlines() or [p.text]:
            # CSV rows are "col=val; col=val" — treat each cell as its own line
            for part in (line.split("; ") if "=" in line else [line]):
                yield p.location_ref, part


def analyse_dates(passages: Sequence[Passage], embedded_created: Optional[str] = None) -> DateFindings:
    out = DateFindings()
    labelled: List[Tuple[int, DateMention, str]] = []
    all_mentions: List[DateMention] = []

    for ref, line in _lines(passages):
        low = line.lower().replace("_", " ")  # CSV headers like review_date
        mentions = find_dates(line, ref, out.ambiguities)
        all_mentions.extend(mentions)

        # Coverage period: a labelled line with two dates, or a quarter reference.
        if out.coverage_start is None and any(lbl in low for lbl in PERIOD_LABELS):
            if len(mentions) >= 2:
                s, e = sorted([mentions[0].value, mentions[1].value])
                out.coverage_start, out.coverage_end = s.isoformat(), e.isoformat()
                out.coverage_basis = f"period stated at {ref}"
            else:
                q = RE_QUARTER.search(line)
                if q:
                    qn, yr = (q.group(1), q.group(2)) if q.group(1) else (q.group(4), q.group(3))
                    s, e = _quarter_bounds(int(qn), int(yr))
                    out.coverage_start, out.coverage_end = s.isoformat(), e.isoformat()
                    out.coverage_basis = f"quarter '{q.group(0)}' at {ref}"

        # Document date: first date on a line carrying a date label.
        # Lower index in DOC_DATE_LABELS = more specific label = preferred.
        if mentions:
            for rank, lbl in enumerate(DOC_DATE_LABELS):
                if re.search(rf"\b{re.escape(lbl)}\b", low):
                    labelled.append((rank, mentions[0], lbl))
                    break

    if out.coverage_start is None:
        for ref, line in _lines(passages):
            q = RE_QUARTER.search(line)
            if q:
                qn, yr = (q.group(1), q.group(2)) if q.group(1) else (q.group(4), q.group(3))
                s, e = _quarter_bounds(int(qn), int(yr))
                out.coverage_start, out.coverage_end = s.isoformat(), e.isoformat()
                out.coverage_basis = f"quarter '{q.group(0)}' at {ref} (unlabelled)"
                break

    if labelled:
        # Most specific label wins; ties broken by the latest date.
        best_rank = min(r for r, _, _ in labelled)
        candidates = [(dm, lbl) for r, dm, lbl in labelled if r == best_rank]
        dm, lbl = max(candidates, key=lambda t: t[0].value)
        out.document_date = dm.value.isoformat()
        out.document_date_basis = f"labelled '{lbl}' at {dm.location_ref}"
    elif all_mentions:
        dm = max(all_mentions, key=lambda m: m.value)
        out.document_date = dm.value.isoformat()
        out.document_date_basis = f"latest date in content ({dm.location_ref}); unlabelled, lower confidence"
    elif embedded_created:
        out.document_date = embedded_created[:10]
        out.document_date_basis = "file metadata 'created' (not a statement in the evidence)"

    # De-duplicate ambiguities (the same string can be scanned twice).
    out.ambiguities = list(dict.fromkeys(out.ambiguities))
    return out
