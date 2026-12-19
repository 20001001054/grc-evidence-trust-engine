"""Control evidence report export (FR-11).

Separates confirmed issues, rule findings awaiting judgement, similarity-based
suggestions and dismissed items, so a reader never mistakes an unreviewed
automated output for an auditor conclusion.
"""
from __future__ import annotations

import csv
import io
import json
import sqlite3
from typing import Iterable, List, Optional

from . import settings
from .audit import utc_now
from .controls import list_controls
from .engine.runner import current_findings, decisions_for, latest_assessment


def _refs(f: sqlite3.Row) -> str:
    refs = json.loads(f["source_references"])
    return "; ".join(f"{r.get('filename') or 'control catalogue'} @ {r['location']}" for r in refs)


def _section(title: str, rows: List[sqlite3.Row], conn: sqlite3.Connection, show_decision: bool) -> List[str]:
    if not rows:
        return []
    out = [f"#### {title}", ""]
    for f in rows:
        sev = f["severity"] + (f" (was {f['original_severity']})" if f["original_severity"] else "")
        out.append(f"- **[{sev}] {f['issue_type']}** ({f['rule_id']}). {f['explanation'].splitlines()[0]}")
        out.append(f"  - Sources: {_refs(f)}")
        out.append(f"  - Next step: {f['recommended_action']}")
        if show_decision:
            for d in decisions_for(conn, f["finding_id"]):
                out.append(f"  - Reviewer {d['reviewer_id']} ({d['timestamp'][:10]}): {d['decision']}. {d['reason']}")
    out.append("")
    return out


def markdown_report(conn: sqlite3.Connection, control_ids: Optional[Iterable[str]] = None) -> str:
    ctrls = [c for c in list_controls(conn) if control_ids is None or c["control_id"] in set(control_ids)]
    lines = [
        "# Control Evidence Report", "",
        f"Generated {utc_now()} · rules {settings.RULE_VERSION} · relevance model {settings.MODEL_VERSION}", "",
        "> This report assesses the quality of evidence. It is **not** a compliance opinion. "
        "Automated findings marked *awaiting judgement* have not been reviewed by a person.", "",
        "| Control | Owner | Triage band | Score | Uncertainty | Open | Confirmed |",
        "|---|---|---|---|---|---|---|",
    ]
    body: List[str] = []
    for c in ctrls:
        a = latest_assessment(conn, c["control_id"])
        fs = current_findings(conn, c["control_id"])
        if a is None:
            lines.append(f"| {c['control_id']} | {c['owner']} | not assessed | | | | |")
            continue
        open_n = sum(1 for f in fs if f["status"] == "open")
        conf_n = sum(1 for f in fs if f["status"] in ("confirmed", "overridden"))
        lines.append(f"| {c['control_id']} | {c['owner']} | {a['triage_band']} | {a['triage_score']:.0f} | "
                     f"{a['uncertainty']} | {open_n} | {conf_n} |")
        dims = json.loads(a["dimension_scores"])
        body += [f"### {c['control_id']}: {c['title']}", "",
                 f"Assessed as of {a['as_of']} (run {a['assessed_at']}). Dimension scores: "
                 + ", ".join(f"{k} {v:.0f}" for k, v in dims.items()) + ".", ""]
        for cv in json.loads(a["caveats"] or "[]"):
            body.append(f"*Caveat:* {cv}")
        if a["caveats"] and json.loads(a["caveats"]):
            body.append("")
        body += _section("Confirmed issues", [f for f in fs if f["status"] in ("confirmed", "overridden")
                                               and f["severity"] != "informational"], conn, True)
        body += _section("Rule findings awaiting judgement",
                         [f for f in fs if f["status"] == "open" and f["origin"] == "rule"], conn, False)
        body += _section("Suggestions (text similarity, awaiting judgement)",
                         [f for f in fs if f["status"] == "open" and f["origin"] == "suggestion"], conn, False)
        body += _section("Dismissed by reviewer", [f for f in fs if f["status"] == "dismissed"], conn, True)
        if not fs:
            body += ["No findings. The checks that ran passed; this does not establish that the control operates "
                     "effectively.", ""]
    return "\n".join(lines + [""] + body)


def findings_csv(conn: sqlite3.Connection) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["control_id", "finding_id", "issue_type", "severity", "original_severity", "status", "origin",
                "rule_id", "explanation", "sources", "recommended_action", "owner"])
    for c in list_controls(conn):
        for f in current_findings(conn, c["control_id"]):
            w.writerow([c["control_id"], f["finding_id"], f["issue_type"], f["severity"], f["original_severity"] or "",
                        f["status"], f["origin"], f["rule_id"], f["explanation"].splitlines()[0], _refs(f),
                        f["recommended_action"], c["owner"]])
    return buf.getvalue()
