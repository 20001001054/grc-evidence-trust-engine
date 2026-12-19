"""Engine data structures. The engine is a pure function over these objects;
loading from the database lives in runner.py so the same logic serves the
app, the tests and the evaluation harness."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Optional

import pandas as pd

from ..ingestion.extract import Passage

ISSUE_DIMENSION = {
    "STALE": "freshness",
    "INCOMPLETE": "completeness",
    "CONTRADICTION": "consistency",
    "WEAK_RELEVANCE": "relevance",
    "PROVENANCE_GAP": "provenance",
    "INTEGRITY_MISMATCH": "provenance",
    "MANUAL_REVIEW": None,
}
ISSUE_TYPES = list(ISSUE_DIMENSION)
SEVERITY_RANK = {"informational": 0, "needs_review": 1, "high_priority": 2, "critical": 3}


@dataclass
class EvidenceItem:
    evidence_id: str
    filename: str
    file_hash: str
    evidence_type: Optional[str]          # requirement this link claims to satisfy
    source: Optional[str]
    document_date: Optional[str]
    document_date_basis: Optional[str]
    coverage_start: Optional[str]
    coverage_end: Optional[str]
    ambiguities: List[str]
    extraction_status: str
    extraction_note: Optional[str]
    passages: List[Passage]
    table: Optional[pd.DataFrame] = None  # parsed CSV, when tabular
    integrity: str = "match"              # match | mismatch | missing

    @property
    def full_text(self) -> str:
        return "\n".join(p.text for p in self.passages)

    @property
    def effective_date(self) -> Optional[date]:
        """The date the evidence speaks for: end of its coverage period, else its document date."""
        raw = self.coverage_end or self.document_date
        return date.fromisoformat(raw[:10]) if raw else None

    @property
    def usable(self) -> bool:
        return self.extraction_status != "failed" and self.integrity == "match"


@dataclass
class SourceRef:
    evidence_id: Optional[str]
    filename: Optional[str]
    location: str
    excerpt: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class Finding:
    control_id: str
    issue_type: str
    rule_id: str
    severity: str
    explanation: str
    sources: List[SourceRef]
    recommended_action: str
    evidence_ids: List[str] = field(default_factory=list)
    origin: str = "rule"                 # rule | suggestion
    key: str = ""                        # stable detail used for the fingerprint
    status: str = "open"
    original_severity: Optional[str] = None
    carried_note: Optional[str] = None

    @property
    def dimension(self) -> Optional[str]:
        return ISSUE_DIMENSION[self.issue_type]

    def fingerprint(self, hashes: Dict[str, str]) -> str:
        ev = ",".join(sorted(hashes.get(e, e) for e in self.evidence_ids))
        raw = f"{self.control_id}|{self.rule_id}|{ev}|{self.key}"
        return hashlib.sha1(raw.encode()).hexdigest()[:16]


@dataclass
class EngineConfig:
    freshness: bool = True
    completeness: bool = True
    provenance: bool = True
    consistency: bool = True
    relevance: bool = True

    @classmethod
    def rules_only(cls) -> "EngineConfig":
        return cls(consistency=False, relevance=False)


@dataclass
class AssessmentOutcome:
    control_id: str
    as_of: date
    findings: List[Finding]
    dimension_scores: Dict[str, float]
    triage_score: float
    triage_band: str
    critical_flags: List[str]
    uncertainty: str
    caveats: List[str]
