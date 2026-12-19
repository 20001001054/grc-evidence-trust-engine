"""Locate required fields in tabular and free-text evidence."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Dict, List, Optional

import yaml

from .. import settings
from .model import EvidenceItem

LABEL_LINE = re.compile(r"^\s*([A-Za-z][A-Za-z0-9 /_\-]{0,40}?)\s*[:|]\s*(.*)$")


def norm(label: str) -> str:
    return " ".join(re.sub(r"[_\-]+", " ", str(label)).lower().split())


@lru_cache(maxsize=1)
def aliases() -> Dict[str, List[str]]:
    with open(settings.FIELDS_FILE, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)["field_aliases"]
    return {k: [norm(a) for a in v] for k, v in data.items()}


def alias_list(field_name: str) -> List[str]:
    return aliases().get(field_name, [norm(field_name)])


@dataclass
class FieldStatus:
    field: str
    present: bool
    column: Optional[str] = None          # CSV column that matched
    location: Optional[str] = None        # where it was found in text
    value: Optional[str] = None
    blank_rows: List[int] = field(default_factory=list)  # spreadsheet row numbers
    total_rows: int = 0


def find_column(item: EvidenceItem, field_name: str) -> Optional[str]:
    if item.table is None:
        return None
    by_norm = {norm(c): c for c in item.table.columns}
    for a in alias_list(field_name):
        if a in by_norm:
            return by_norm[a]
    return None


def find_labelled_value(item: EvidenceItem, field_name: str):
    """Return (value, location) for the first 'Label: value' line matching the field."""
    wanted = set(alias_list(field_name))
    for p in item.passages:
        for line in p.text.splitlines():
            m = LABEL_LINE.match(line)
            if m and norm(m.group(1)) in wanted:
                return m.group(2).strip(), p.location_ref
    return None, None


def field_status(item: EvidenceItem, field_name: str) -> FieldStatus:
    col = find_column(item, field_name)
    if col is not None:
        values = item.table[col].astype(str).str.strip()
        blanks = [int(i) + 2 for i, v in values.items() if v == ""]
        present = len(blanks) < len(values)
        return FieldStatus(field_name, present, column=col, location=f"column '{col}'",
                           blank_rows=blanks, total_rows=len(values))
    value, loc = find_labelled_value(item, field_name)
    if loc is not None:
        return FieldStatus(field_name, bool(value), location=loc, value=value or None)
    return FieldStatus(field_name, False)
