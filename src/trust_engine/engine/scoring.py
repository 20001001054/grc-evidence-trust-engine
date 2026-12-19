"""Transparent triage scoring (roadmap section 6).

The score is a prioritisation aid, not a compliance verdict. Each dimension
starts at 100 and loses a fixed penalty per active finding; any unresolved
high-priority finding caps the band at 'Needs review'. Unresolved critical and
high-priority findings also cap the overall score (`score_caps` in the
taxonomy), so a lower score always means "review sooner". Weights and
thresholds come from config/issue_taxonomy.yaml and are provisional.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List, Tuple

import yaml

from .. import settings
from .model import EvidenceItem, Finding

PENALTY = {"informational": 0, "needs_review": 25, "high_priority": 60, "critical": 100}
INACTIVE = {"dismissed", "superseded"}


@lru_cache(maxsize=1)
def taxonomy() -> Dict[str, Any]:
    with open(settings.TAXONOMY_FILE, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def score(findings: List[Finding], items: List[EvidenceItem]) -> Tuple[Dict[str, float], float, str, List[str], str]:
    tax = taxonomy()
    weights = {d: v["weight"] for d, v in tax["dimensions"].items()}
    active = [f for f in findings if f.status not in INACTIVE]

    dims = {d: 100.0 for d in weights}
    for f in active:
        if f.dimension:
            dims[f.dimension] = max(0.0, dims[f.dimension] - PENALTY[f.severity])
    total = round(sum(dims[d] * w for d, w in weights.items()) / sum(weights.values()), 1)
    for severity, cap in (tax.get("score_caps") or {}).items():
        if any(f.severity == severity for f in active):
            total = min(total, float(cap))

    critical = [f"{f.rule_id}: {f.explanation}" for f in active if f.severity == "critical"]
    if critical:
        band = "Critical flag"
    else:
        band = next(b["label"] for b in sorted(tax["triage_bands"], key=lambda b: -b["min"]) if total >= b["min"])
        # An unresolved high-priority finding must never sit in the strongest band.
        if band == "Stronger evidence profile" and any(f.severity == "high_priority" for f in active):
            band = "Needs review"

    if any(f.issue_type == "MANUAL_REVIEW" for f in active) or not items:
        uncertainty = "high"
    elif any((i.document_date_basis or "").startswith(("latest date", "file metadata")) for i in items):
        uncertainty = "medium"
    else:
        uncertainty = "low"
    return dims, total, band, critical, uncertainty
