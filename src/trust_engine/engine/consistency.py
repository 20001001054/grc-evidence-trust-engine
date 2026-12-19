"""Cross-evidence consistency checks (roadmap Module C, Week 7).

Conflicts always cite both sides. Before asserting a contradiction the checks
remove known non-conflicts: inactive accounts, records covered by another
linked review, and frequencies stated for a different population.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Any, Dict, List, Optional, Set, Tuple

from .fields import find_column, find_labelled_value
from .model import EvidenceItem, Finding, SourceRef
from .rules import MAX_REFS, passage_text, ref

# ------------------------------------------------------------------ frequency
FREQ_PATTERNS: List[Tuple[re.Pattern, int, str]] = [
    (re.compile(r"\bdaily\b", re.I), 1, "daily"),
    (re.compile(r"\bweekly\b", re.I), 7, "weekly"),
    (re.compile(r"\bmonthly\b", re.I), 31, "monthly"),
    (re.compile(r"\bquarterly\b|\bevery (?:three|3) months\b", re.I), 92, "quarterly"),
    (re.compile(r"\bsemi-?annual(?:ly)?\b|\bbi-?annual(?:ly)?\b|\btwice a year\b|\bevery (?:six|6) months\b",
                re.I), 183, "every six months"),
    (re.compile(r"\bannual(?:ly)?\b|\byearly\b|\bonce a year\b|\bevery (?:twelve|12) months\b", re.I),
     366, "annually"),
    (re.compile(r"\bevery (?:two|2) years\b|\bbiennial(?:ly)?\b", re.I), 731, "every two years"),
]


def _keyword_re(keywords: List[str]) -> re.Pattern:
    return re.compile(r"\b(?:" + "|".join(re.escape(k) for k in keywords) + r")s?\b", re.I)


def stated_frequencies(item: EvidenceItem, keywords: List[str]) -> List[Tuple[int, str, str, str]]:
    """(days, label, location, line) for each sentence that states how often the
    control's subject happens. Lines without a control keyword are ignored so a
    frequency for another population (e.g. standard users) is not attributed."""
    kw = _keyword_re(keywords)
    found = []
    for p in item.passages:
        for sentence in re.split(r"(?<=[.;])\s+|\n", p.text):
            if not (kw.search(sentence) or re.search(r"\bfrequency\b", sentence, re.I)):
                continue
            hits = [(d, lbl) for rx, d, lbl in FREQ_PATTERNS if rx.search(sentence)]
            if len(hits) == 1:  # two frequencies in one sentence is too ambiguous to use
                found.append((hits[0][0], hits[0][1], p.location_ref, sentence.strip()))
    return found


def check_frequency(control: Dict[str, Any], items: List[EvidenceItem], as_of: date) -> List[Finding]:
    cid, expected = control["control_id"], int(control["review_frequency_days"])
    statements = []
    for it in items:
        if it.usable:
            statements += [(it,) + s for s in stated_frequencies(it, control.get("keywords", []))]
    out: List[Finding] = []
    for it, days, label, loc, line in statements:
        if days > expected * 1.1:
            out.append(Finding(
                cid, "CONTRADICTION", "CS-02", "high_priority",
                f"'{it.filename}' states the activity happens {label}, but control {cid} expects it at "
                f"least every {expected} days.",
                [ref(it, loc, line), SourceRef(None, None, f"control {cid} review_frequency_days={expected}")],
                "Reconcile the documented frequency with the control requirement, or update the control.",
                [it.evidence_id], key=f"freq:{label}"))
    labels = {(lbl, it.evidence_id) for it, _, lbl, _, _ in statements}
    distinct = {lbl for lbl, _ in labels}
    if len(distinct) > 1 and len({e for _, e in labels}) > 1 and not out:
        sources = [ref(it, loc, line) for it, _, _, loc, line in statements][:MAX_REFS]
        out.append(Finding(
            cid, "CONTRADICTION", "CS-03", "needs_review",
            "Linked evidence states different frequencies for this activity: " + ", ".join(sorted(distinct)) + ".",
            sources, "Confirm which frequency is in force.",
            sorted({it.evidence_id for it, *_ in statements}), key="freq-disagree"))
    return out


# ------------------------------------------------------------------ record reconciliation
def _norm_key(v: Any) -> str:
    return str(v).strip().lower()


def check_reconciliation(control: Dict[str, Any], items: List[EvidenceItem], cfg: Dict[str, Any]) -> List[Finding]:
    """Every active record in the newest reference list (e.g. account export)
    should appear in at least one reviewed list (e.g. access review)."""
    cid = control["control_id"]
    refs_ = [i for i in items if i.usable and i.evidence_type == cfg["reference_type"] and i.table is not None]
    reviewed = [i for i in items if i.usable and i.evidence_type == cfg["reviewed_type"] and i.table is not None]
    if not refs_ or not reviewed:
        return []
    reference = max(refs_, key=lambda i: i.effective_date or date.min)
    key_col = find_column(reference, cfg["key_field"])
    if key_col is None:
        return []

    active_col = find_column(reference, cfg["active_field"]) if cfg.get("active_field") else None
    active_values = {v.lower() for v in cfg.get("active_values", [])}
    ref_rows: Dict[str, int] = {}
    for idx, row in reference.table.iterrows():
        k = _norm_key(row[key_col])
        if not k:
            continue
        if active_col and active_values and _norm_key(row[active_col]) not in active_values:
            continue  # inactive records are not expected to be reviewed
        ref_rows[k] = int(idx) + 2

    reviewed_keys: Dict[str, Tuple[EvidenceItem, int, str]] = {}
    for rv in reviewed:
        rcol = find_column(rv, cfg["key_field"])
        if rcol is None:
            continue
        dcol = find_column(rv, cfg["decision_field"]) if cfg.get("decision_field") else None
        for idx, row in rv.table.iterrows():
            k = _norm_key(row[rcol])
            if k:
                decision = _norm_key(row[dcol]) if dcol else ""
                prev = reviewed_keys.get(k)
                if prev is None or (rv.effective_date or date.min) >= (prev[0].effective_date or date.min):
                    reviewed_keys[k] = (rv, int(idx) + 2, decision)

    out: List[Finding] = []
    issue = cfg.get("issue_type", "CONTRADICTION")
    missing = [k for k in ref_rows if k not in reviewed_keys]
    if missing:
        shown = missing[:MAX_REFS]
        out.append(Finding(
            cid, issue, "CS-01", "high_priority",
            f"{len(missing)} active record(s) in '{reference.filename}' do not appear in any linked "
            f"{cfg['reviewed_type'].replace('_', ' ')}: {', '.join(shown)}"
            + (" ..." if len(missing) > len(shown) else "") + ".",
            [ref(reference, f"row {ref_rows[k]}", passage_text(reference, f'row {ref_rows[k]}')) for k in shown]
            + [ref(rv, "whole document") for rv in reviewed][:2],
            f"Confirm whether these records were in scope and obtain a review that covers them.",
            [reference.evidence_id] + [rv.evidence_id for rv in reviewed],
            key="unreviewed:" + ",".join(sorted(missing))))

    removal = {v.lower() for v in cfg.get("removal_values", [])}
    not_actioned = []
    for k, (rv, row_no, decision) in reviewed_keys.items():
        if decision in removal and k in ref_rows and (
                (rv.effective_date or date.min) < (reference.effective_date or date.min)):
            not_actioned.append((k, rv, row_no))
    if not_actioned:
        srcs = []
        for k, rv, row_no in not_actioned[:MAX_REFS]:
            srcs += [ref(rv, f"row {row_no}", passage_text(rv, f"row {row_no}")),
                     ref(reference, f"row {ref_rows[k]}", passage_text(reference, f"row {ref_rows[k]}"))]
        out.append(Finding(
            cid, "CONTRADICTION", "CS-04", "high_priority",
            f"{len(not_actioned)} record(s) marked for removal in a review are still active in the later "
            f"'{reference.filename}': {', '.join(k for k, *_ in not_actioned[:MAX_REFS])}.",
            srcs, "Confirm the removal was actioned, or record why access was retained.",
            sorted({reference.evidence_id} | {rv.evidence_id for _, rv, _ in not_actioned}),
            key="not-actioned:" + ",".join(sorted(k for k, *_ in not_actioned))))
    return out


# ------------------------------------------------------------------ coverage counts
COUNT_RE = re.compile(r"(\d[\d,]*)\s*(?:of|/|out of)\s*(\d[\d,]*)", re.I)


def check_coverage_count(control: Dict[str, Any], items: List[EvidenceItem], cfg: Dict[str, Any]) -> List[Finding]:
    """Compare a stated 'N of M' coverage figure with the inventory size."""
    cid = control["control_id"]
    out: List[Finding] = []
    inventories = [i for i in items if i.usable and i.evidence_type == cfg["inventory_type"] and i.table is not None]
    inventory = max(inventories, key=lambda i: i.effective_date or date.min) if inventories else None
    for st in [i for i in items if i.usable and i.evidence_type == cfg["statement_type"]]:
        value, loc = find_labelled_value(st, cfg["statement_field"])
        if not value:
            continue
        m = COUNT_RE.search(value)
        if not m:
            continue
        scanned, total = int(m.group(1).replace(",", "")), int(m.group(2).replace(",", ""))
        line = f"{cfg['statement_field'].replace('_', ' ')}: {value}"
        if scanned < total:
            out.append(Finding(
                cid, "INCOMPLETE", "CS-05", "high_priority",
                f"'{st.filename}' reports coverage of {scanned} of {total} ({scanned / total:.0%}).",
                [ref(st, loc, line)], "Explain or remediate the assets that were not covered.",
                [st.evidence_id], key=f"partial:{scanned}/{total}"))
        if inventory is not None:
            n = len(inventory.table)
            if n != total:
                out.append(Finding(
                    cid, "CONTRADICTION", "CS-06", "high_priority",
                    f"'{st.filename}' states a population of {total}, but '{inventory.filename}' lists {n} "
                    "records.",
                    [ref(st, loc, line), ref(inventory, f"rows 2-{n + 1}", f"{n} data rows")],
                    "Reconcile the stated scope with the inventory; check for unscanned or retired assets.",
                    [st.evidence_id, inventory.evidence_id], key=f"count:{total}vs{n}"))
    return out


CHECKS = {"reconciliation": check_reconciliation, "coverage_count": check_coverage_count}


def check_consistency(control: Dict[str, Any], items: List[EvidenceItem], as_of: date) -> List[Finding]:
    out = check_frequency(control, items, as_of)
    for cfg in control.get("consistency_checks", []) or []:
        out += CHECKS[cfg["check"]](control, items, cfg)
    return out
