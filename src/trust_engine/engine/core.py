"""The evidence assurance engine as a pure function."""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

from .consistency import check_consistency
from .model import AssessmentOutcome, EngineConfig, EvidenceItem, Finding
from .relevance import check_relevance
from .rules import check_completeness, check_freshness, check_provenance
from .scoring import score


def run_engine(control: Dict[str, Any], items: List[EvidenceItem], as_of: date,
               all_controls: List[Dict[str, Any]], config: Optional[EngineConfig] = None) -> AssessmentOutcome:
    cfg = config or EngineConfig()
    findings: List[Finding] = []
    if cfg.provenance:
        findings += check_provenance(control, items, as_of)
    if cfg.freshness:
        findings += check_freshness(control, items, as_of)
    if cfg.completeness:
        findings += check_completeness(control, items, as_of)
    if cfg.consistency:
        findings += check_consistency(control, items, as_of)
    if cfg.relevance:
        findings += check_relevance(control, items, as_of, all_controls)

    caveats = []
    if not items:
        caveats.append("No evidence is linked to this control.")
    non_tabular = [i.filename for i in items if i.usable and i.table is None and i.evidence_type and
                   any(c.get("reviewed_type") == i.evidence_type or c.get("reference_type") == i.evidence_type
                       for c in control.get("consistency_checks", []) or [])]
    if non_tabular:
        caveats.append("Record-level reconciliation needs CSV evidence; not run for: " + ", ".join(non_tabular))
    unlinked = [i.filename for i in items if not i.evidence_type]
    if unlinked:
        caveats.append("Linked without an evidence type, so completeness was not checked: " + ", ".join(unlinked))

    dims, total, band, critical, uncertainty = score(findings, items)
    return AssessmentOutcome(control["control_id"], as_of, findings, dims, total, band, critical,
                             uncertainty, caveats)


def rescore(outcome: AssessmentOutcome, items: List[EvidenceItem]) -> AssessmentOutcome:
    dims, total, band, critical, uncertainty = score(outcome.findings, items)
    outcome.dimension_scores, outcome.triage_score, outcome.triage_band = dims, total, band
    outcome.critical_flags, outcome.uncertainty = critical, uncertainty
    return outcome
