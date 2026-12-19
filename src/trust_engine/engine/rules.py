"""Deterministic evidence checks (roadmap Module C): freshness, completeness,
provenance and integrity. Every finding carries a reason and source reference.

Rule IDs are stable and versioned via settings.RULE_VERSION.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from .fields import field_status
from .model import EvidenceItem, Finding, SourceRef

MAX_REFS = 5


def requirements(control: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {r["evidence_type"]: r for r in control["evidence_requirements"]}


def ref(item: EvidenceItem, location: str, excerpt: Optional[str] = None) -> SourceRef:
    if excerpt and len(excerpt) > 200:
        excerpt = excerpt[:197] + "..."
    return SourceRef(item.evidence_id, item.filename, location, excerpt)


def passage_text(item: EvidenceItem, location: str) -> Optional[str]:
    for p in item.passages:
        if p.location_ref == location:
            return p.text
    return None


def _date_location(item: EvidenceItem) -> str:
    basis = item.document_date_basis or ""
    if " at " in basis:
        return basis.split(" at ", 1)[1].split(";")[0].strip()
    if "(" in basis and ")" in basis:
        return basis[basis.index("(") + 1: basis.index(")")]
    return "document metadata"


# ------------------------------------------------------------------ freshness
def check_freshness(control: Dict[str, Any], items: List[EvidenceItem], as_of: date) -> List[Finding]:
    reqs = requirements(control)
    out: List[Finding] = []
    by_type: Dict[str, List[EvidenceItem]] = {}
    for it in items:
        if it.usable and it.evidence_type and it.effective_date:
            by_type.setdefault(it.evidence_type, []).append(it)

    for it in items:
        d = it.effective_date if it.usable else None
        if d and d > as_of + timedelta(days=1):
            out.append(Finding(
                control["control_id"], "MANUAL_REVIEW", "FR-02", "needs_review",
                f"'{it.filename}' is dated {d}, after the assessment date {as_of}. "
                "The date may be mistyped or the evidence may relate to a later period.",
                [ref(it, _date_location(it))],
                "Confirm the correct date with the control owner.",
                [it.evidence_id], key="future-date"))

    for etype, group in by_type.items():
        req = reqs.get(etype, {})
        window = int(req.get("max_age_days") or control["review_frequency_days"])
        newest = max(group, key=lambda i: i.effective_date)
        age = (as_of - newest.effective_date).days
        if age <= window:
            continue
        mandatory = bool(req.get("mandatory"))
        basis = newest.document_date_basis or "date found in content"
        if newest.coverage_end:
            basis = f"coverage period ends {newest.coverage_end}"
        out.append(Finding(
            control["control_id"], "STALE", "FR-01",
            "high_priority" if mandatory else "needs_review",
            f"Newest {etype} evidence ('{newest.filename}') speaks for {newest.effective_date} "
            f"({basis}). That is {age} days before {as_of}; the allowed window is {window} days.",
            [ref(newest, _date_location(newest), passage_text(newest, _date_location(newest)))],
            f"Obtain {etype.replace('_', ' ')} evidence covering the current period.",
            [newest.evidence_id], key=etype))
    return out


# ------------------------------------------------------------------ completeness
def check_completeness(control: Dict[str, Any], items: List[EvidenceItem], as_of: date) -> List[Finding]:
    cid = control["control_id"]
    reqs = requirements(control)
    out: List[Finding] = []
    linked_types = {it.evidence_type for it in items if it.evidence_type}

    for etype, req in reqs.items():
        if req.get("mandatory") and etype not in linked_types:
            out.append(Finding(
                cid, "INCOMPLETE", "CP-01", "critical",
                f"No evidence is linked for the mandatory requirement '{etype}': {req['description']}.",
                [SourceRef(None, None, f"control {cid} requirement '{etype}'")],
                f"Request {req['description'].lower()} from the control owner.",
                [], key=f"missing-type:{etype}"))

    for it in items:
        if not it.usable or it.evidence_type not in reqs:
            continue
        req = reqs[it.evidence_type]
        mandatory = bool(req.get("mandatory"))
        for fname in req.get("required_fields", []):
            st = field_status(it, fname)
            if not st.present:
                approval = "approv" in fname
                severity = "critical" if (approval and mandatory) else (
                    "high_priority" if mandatory else "needs_review")
                where = (f"column '{st.column}' is empty in all {st.total_rows} rows" if st.column
                         else f"no '{fname}' field, column or labelled line was found")
                out.append(Finding(
                    cid, "INCOMPLETE", "CP-02", severity,
                    f"'{it.filename}' ({it.evidence_type}) is missing required field '{fname}': {where}.",
                    [ref(it, st.location or "whole document")],
                    f"Obtain a version of the {it.evidence_type.replace('_', ' ')} that records {fname.replace('_', ' ')}.",
                    [it.evidence_id], key=f"missing-field:{fname}"))
            elif st.blank_rows:
                rows = ", ".join(str(r) for r in st.blank_rows[:MAX_REFS])
                more = f" (+{len(st.blank_rows) - MAX_REFS} more)" if len(st.blank_rows) > MAX_REFS else ""
                out.append(Finding(
                    cid, "INCOMPLETE", "CP-03", "high_priority" if mandatory else "needs_review",
                    f"'{it.filename}': '{fname}' is blank in {len(st.blank_rows)} of {st.total_rows} rows "
                    f"(rows {rows}{more}).",
                    [ref(it, f"row {r}", passage_text(it, f"row {r}")) for r in st.blank_rows[:MAX_REFS]],
                    f"Complete '{fname}' for the listed rows or explain why it is blank.",
                    [it.evidence_id], key=f"blank-field:{fname}"))
    return out


# ------------------------------------------------------------------ provenance & integrity
def check_provenance(control: Dict[str, Any], items: List[EvidenceItem], as_of: date) -> List[Finding]:
    cid = control["control_id"]
    out: List[Finding] = []
    for it in items:
        if it.integrity != "match":
            out.append(Finding(
                cid, "INTEGRITY_MISMATCH", "IN-01", "critical",
                f"The stored copy of '{it.filename}' is {it.integrity} compared with the SHA-256 recorded "
                f"at ingestion ({it.file_hash[:16]}...). Its content can no longer be relied on.",
                [ref(it, "stored original")],
                "Re-collect the artefact from its source system and investigate the change.",
                [it.evidence_id], key="integrity"))
            continue
        if it.extraction_status == "failed":
            out.append(Finding(
                cid, "MANUAL_REVIEW", "MR-01", "high_priority",
                f"Text could not be extracted from '{it.filename}': {it.extraction_note}. "
                "No automated checks were run on it.",
                [ref(it, "whole document")],
                "Review the artefact manually or obtain a text-based copy.",
                [it.evidence_id], key="extraction-failed"))
            continue
        if it.ambiguities:
            out.append(Finding(
                cid, "MANUAL_REVIEW", "MR-02", "needs_review",
                f"'{it.filename}' contains date(s) that can be read two ways, so freshness was not judged: "
                + "; ".join(it.ambiguities[:3]),
                [ref(it, a.split(" at ")[1].split(" could")[0]) for a in it.ambiguities[:3] if " at " in a]
                or [ref(it, "whole document")],
                "Confirm the date format with the evidence owner.",
                [it.evidence_id], key="ambiguous-date"))
        if not it.source:
            out.append(Finding(
                cid, "PROVENANCE_GAP", "PV-01", "needs_review",
                f"No source system or collection method was recorded for '{it.filename}'.",
                [ref(it, "upload metadata")],
                "Record where and how the artefact was collected (system, exporter, date).",
                [it.evidence_id], key="no-source"))
        if not it.effective_date and not it.ambiguities:
            out.append(Finding(
                cid, "PROVENANCE_GAP", "PV-02", "needs_review",
                f"No document date or coverage period could be identified in '{it.filename}', "
                "so it is unclear which period it represents.",
                [ref(it, "whole document")],
                "Obtain a dated version or a statement of the period it covers.",
                [it.evidence_id], key="no-date"))
        elif it.document_date_basis and it.document_date_basis.startswith("file metadata"):
            out.append(Finding(
                cid, "PROVENANCE_GAP", "PV-03", "informational",
                f"The only date for '{it.filename}' comes from embedded file metadata, which is easy to change.",
                [ref(it, "embedded file metadata")],
                "Prefer a date stated in the evidence itself.",
                [it.evidence_id], key="metadata-date"))
    return out
