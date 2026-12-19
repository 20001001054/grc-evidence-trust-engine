"""Deliberately simple comparison baseline (roadmap section 12).

A file counts as evidence if it exists, contains a control keyword and is
newer than the control's review window. The baseline reads the first
date-like string in the text with a month-first parser, which is how many
naive scripts behave. It cannot see contradictions, provenance, integrity or
ambiguity; that limitation is the point of the comparison.
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Set

from dateutil import parser as dparser

from .engine.model import EvidenceItem

DATE_LIKE = re.compile(
    r"\b\d{4}-\d{1,2}-\d{1,2}\b|\b\d{1,2}[/.]\d{1,2}[/.]\d{4}\b|"
    r"\b\d{1,2}\s+[A-Za-z]{3,9}\.?,?\s+\d{4}\b|\b[A-Za-z]{3,9}\.?\s+\d{1,2},?\s+\d{4}\b")


def first_date(text: str) -> Optional[date]:
    for m in DATE_LIKE.finditer(text):
        try:
            return dparser.parse(m.group(0), dayfirst=False).date()
        except (ValueError, OverflowError):
            continue
    return None


def baseline_predict(control: Dict[str, Any], items: List[EvidenceItem], as_of: date) -> Set[str]:
    issues: Set[str] = set()
    threshold = as_of - timedelta(days=int(control["review_frequency_days"]))
    keywords = [k.lower() for k in control.get("keywords", [])]
    qualifying = 0
    for it in items:
        text = it.full_text.lower()
        has_kw = any(k in text for k in keywords)
        d = first_date(it.full_text)
        fresh = d is not None and d >= threshold
        if not has_kw:
            issues.add("WEAK_RELEVANCE")
        if not fresh:
            issues.add("STALE")
        if has_kw and fresh:
            qualifying += 1
    if qualifying == 0:
        issues.add("INCOMPLETE")
    return issues
