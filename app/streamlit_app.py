"""Reviewer UI for the GRC Evidence Trust Engine.

Run with:  .venv/bin/streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import html
import json
import sys
from datetime import date
from pathlib import Path
from typing import Optional

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trust_engine import audit, controls, db, demo, settings  # noqa: E402
from trust_engine.engine.model import SEVERITY_RANK  # noqa: E402
from trust_engine.engine.runner import (  # noqa: E402
    assess_control, current_findings, decisions_for, latest_assessment, record_decision,
)
from trust_engine.ingestion.service import (  # noqa: E402
    get_passages, ingest, list_evidence, verify_integrity,
)
from trust_engine.ingestion.validation import ValidationError  # noqa: E402
from trust_engine.reporting import findings_csv, markdown_report  # noqa: E402

ASSETS = Path(__file__).resolve().parent / "assets"
st.set_page_config(page_title="Evidence Trust Engine", page_icon=str(ASSETS / "logo_icon.svg"), layout="wide")
ICON_SVG = (ASSETS / "logo_icon.svg").read_text()
st.logo(str(ASSETS / "logo.svg"), icon_image=str(ASSETS / "logo_icon.svg"), size="large")

# ------------------------------------------------------------------ look and feel
st.markdown("""
<style>
.block-container {padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1240px;}
h1, h2, h3 {letter-spacing: -0.01em;}
.pg-title {font-size: 1.75rem; font-weight: 700; margin: 0 0 .15rem 0; color: #1F2433;}
.pg-sub {color: #5B6275; font-size: .97rem; margin-bottom: 1.1rem;}
.pill {display: inline-block; padding: .14rem .6rem; border-radius: 999px; font-size: .78rem;
       font-weight: 600; line-height: 1.35; white-space: nowrap; margin-right: .3rem;}
.p-critical {background:#FDECEC; color:#B42318;}
.p-high {background:#FFF0E3; color:#B54708;}
.p-review {background:#FEF6DA; color:#8A5A00;}
.p-info {background:#EEF0F4; color:#475467;}
.p-good {background:#E5F5EA; color:#1E7B3C;}
.p-open {background:#E8EFFF; color:#1D4ED8;}
.p-confirmed {background:#EEE8FD; color:#5B21B6;}
.p-muted {background:#F1F2F5; color:#667085;}
.kpi {background:#FFFFFF; border:1px solid #E2E5EE; border-radius:.75rem; padding:.9rem 1.1rem;}
.kpi .v {font-size:1.7rem; font-weight:700; color:#1F2433; line-height:1.15;}
.kpi .l {font-size:.82rem; color:#5B6275; margin-top:.1rem;}
.kpi.warn .v {color:#B42318;}
.bar {background:#ECEEF3; border-radius:999px; height:8px; overflow:hidden; margin:.35rem 0 .2rem 0;}
.bar > span {display:block; height:100%; border-radius:999px;}
.score {font-size:2rem; font-weight:700; line-height:1; color:#1F2433;}
.score small {font-size:.9rem; color:#8A91A5; font-weight:500;}
.muted {color:#667085; font-size:.86rem;}
.ctl-id {font-weight:700; color:#4338CA; font-size:.85rem; letter-spacing:.02em;}
.ctl-title {font-weight:600; color:#1F2433; font-size:1rem; margin:.15rem 0 .45rem 0; min-height:2.6em;}
.dim-name {font-size:.83rem; color:#5B6275; font-weight:600;}
.dim-val {font-size:1.25rem; font-weight:700; color:#1F2433;}
.step {background:#FFFFFF; border:1px solid #E2E5EE; border-radius:.75rem; padding:.7rem .9rem; height:100%;}
.step b {color:#4338CA;}
.src {background:#F6F7FB; border-left:3px solid #C7CBE0; padding:.45rem .7rem; margin:.25rem 0 .5rem 0;
      font-size:.86rem; color:#3B4152; border-radius:0 .4rem .4rem 0; white-space:pre-wrap;}
.src code {font-size:.8rem;}
[data-testid="stSidebarHeader"] {padding-bottom: .4rem;}
[data-testid="stSidebarLogo"] {height: 3.1rem !important; max-width: 13rem !important; width: auto !important;}
[data-testid="stHeaderLogo"] {height: 2.4rem !important; width: auto !important;}
.hero {display:flex; align-items:center; gap:1.1rem; background:linear-gradient(120deg,#4338CA 0%,#5B50E8 55%,#7C6FF0 100%);
       border-radius:.9rem; padding:1.1rem 1.4rem; margin-bottom:1.2rem; color:#FFFFFF;}
.hero svg {width:56px; height:56px; flex:none; filter:drop-shadow(0 2px 6px rgba(0,0,0,.18));}
.hero .t {font-size:1.45rem; font-weight:700; line-height:1.2;}
.hero .s {font-size:.93rem; opacity:.9; margin-top:.2rem;}
.brand {font-weight:700; font-size:1.12rem; color:#1F2433; line-height:1.2;}
.brand-sub {font-size:.8rem; color:#667085; margin-top:.2rem;}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------------ labels
SEV_CLASS = {"critical": "p-critical", "high_priority": "p-high", "needs_review": "p-review",
             "informational": "p-info"}
SEV_LABEL = {"critical": "Critical", "high_priority": "High priority", "needs_review": "Needs review",
             "informational": "Informational"}
BAND_CLASS = {"Critical flag": "p-critical", "Weak evidence profile": "p-high", "Needs review": "p-review",
              "Stronger evidence profile": "p-good"}
STATUS_CLASS = {"open": "p-open", "confirmed": "p-confirmed", "overridden": "p-high", "dismissed": "p-muted",
                "superseded": "p-muted"}
ISSUE_LABEL = {
    "STALE": "Out of date", "INCOMPLETE": "Incomplete", "CONTRADICTION": "Contradiction",
    "WEAK_RELEVANCE": "Weak relevance", "PROVENANCE_GAP": "Unknown source",
    "INTEGRITY_MISMATCH": "File changed", "MANUAL_REVIEW": "Needs a human check",
}
DIM_HELP = {
    "freshness": "Is the evidence recent enough?",
    "relevance": "Is it the right kind of document?",
    "completeness": "Are required fields filled in?",
    "consistency": "Do the files agree with each other?",
    "provenance": "Do we know where it came from, unchanged?",
}


def esc(x) -> str:
    return html.escape(str(x if x is not None else ""))


def pill(text: str, cls: str) -> str:
    return f"<span class='pill {cls}'>{esc(text)}</span>"


BAND_COLOR = {"Critical flag": "#D92D20", "Weak evidence profile": "#E8590C", "Needs review": "#E39B0B",
              "Stronger evidence profile": "#2E9E57"}


def bar(value: float, band: Optional[str] = None) -> str:
    """Progress bar. With a band, the colour follows the band (a critical flag stays red at any score)."""
    v = max(0.0, min(100.0, float(value or 0)))
    color = BAND_COLOR.get(band) or ("#D92D20" if v < 50 else ("#E39B0B" if v < 75 else "#2E9E57"))
    return f"<div class='bar'><span style='width:{v:.0f}%; background:{color}'></span></div>"


def header(title: str, subtitle: str = "") -> None:
    st.markdown(f"<div class='pg-title'>{esc(title)}</div>"
                + (f"<div class='pg-sub'>{esc(subtitle)}</div>" if subtitle else ""), unsafe_allow_html=True)


def kpi(col, value, label: str, warn: bool = False) -> None:
    col.markdown(f"<div class='kpi{' warn' if warn else ''}'><div class='v'>{esc(value)}</div>"
                 f"<div class='l'>{esc(label)}</div></div>", unsafe_allow_html=True)


def html_block(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


# ------------------------------------------------------------------ data
@st.cache_resource
def get_conn():
    conn = db.connect()
    db.init_db(conn)
    controls.sync_catalogue(conn)
    demo.autoseed_if_empty(conn)  # a fresh, empty install (e.g. a hosted demo) starts with sample evidence
    return conn


conn = get_conn()


def evidence_name(eid: str) -> str:
    r = conn.execute("SELECT filename FROM evidence_artifact WHERE evidence_id = ?", (eid,)).fetchone()
    return r["filename"] if r else eid


def reviewer() -> str:
    return (st.session_state.get("reviewer") or "reviewer").strip() or "reviewer"


def control_label(cid: str) -> str:
    c = controls.get_control(conn, cid)
    return f"{cid} · {c['title']}" if c else cid


# ================================================================== Dashboard
def page_dashboard() -> None:
    html_block(f"<div class='hero'>{ICON_SVG}<div><div class='t'>Control dashboard</div>"
               "<div class='s'>How strong the evidence is for each security control. Bands help you decide "
               "what to review first; they are not compliance decisions.</div></div></div>")

    ctrl_list = controls.list_controls(conn)
    data = []
    for c in ctrl_list:
        a = latest_assessment(conn, c["control_id"])
        fs = current_findings(conn, c["control_id"])
        data.append((c, a, fs, len(controls.links_for_control(conn, c["control_id"]))))

    assessed = sum(1 for _, a, _, _ in data if a)
    open_n = sum(1 for _, _, fs, _ in data for f in fs if f["status"] == "open")
    crit = sum(1 for _, a, _, _ in data if a and a["triage_band"] == "Critical flag")
    k = st.columns(4)
    kpi(k[0], f"{assessed}/{len(ctrl_list)}", "Controls assessed")
    kpi(k[1], len(list_evidence(conn)), "Evidence files")
    kpi(k[2], open_n, "Open findings to review", warn=open_n > 0)
    kpi(k[3], crit, "Controls with a critical flag", warn=crit > 0)

    st.write("")
    with st.container(border=True):
        c1, c2, c3 = st.columns([1.2, 2, 3], vertical_alignment="bottom")
        as_of = c1.date_input("Assessment date", value=date.today(), key="dash_asof")
        if c2.button("Assess all controls", type="primary", icon=":material/play_arrow:",
                     use_container_width=True):
            n = 0
            with st.spinner("Checking evidence..."):
                for c, _, _, links in data:
                    if links:
                        assess_control(conn, c["control_id"], as_of, reviewer())
                        n += 1
            st.toast(f"Assessed {n} control(s).", icon=":material/check_circle:")
            st.rerun()
        c3.markdown("<div class='muted'>Checks every control that has evidence linked to it, as of the "
                    "chosen date.</div>", unsafe_allow_html=True)

    if not any(links for *_, links in data):
        st.info("No evidence is linked yet. Start with **Upload evidence**, then link the file to a control "
                "in the **Evidence library**.", icon=":material/info:")
        steps = st.columns(4)
        for col, (n, t, d) in zip(steps, [
            ("1", "Upload", "Add PDF, Word, CSV or TXT files."),
            ("2", "Link", "Say which control each file supports."),
            ("3", "Assess", "Let the engine check the evidence."),
            ("4", "Review", "Confirm or dismiss each finding."),
        ]):
            col.markdown(f"<div class='step'><b>Step {n} · {t}</b><br><span class='muted'>{d}</span></div>",
                         unsafe_allow_html=True)

    st.write("")
    st.markdown("##### Controls")
    per_row = 4
    for i in range(0, len(data), per_row):
        cols = st.columns(per_row)
        for col, (c, a, fs, links) in zip(cols, data[i:i + per_row]):
            cid = c["control_id"]
            with col.container(border=True):
                open_c = sum(1 for f in fs if f["status"] == "open")
                if a:
                    band = pill(a["triage_band"], BAND_CLASS.get(a["triage_band"], "p-info"))
                    score = (f"<div class='score'>{a['triage_score']:.0f}<small> / 100</small></div>"
                             + bar(a["triage_score"], a["triage_band"]))
                    meta = f"{open_c} open finding{'s' if open_c != 1 else ''} · {links} file{'s' if links != 1 else ''}"
                else:
                    band = pill("Not assessed", "p-muted")
                    score = "<div class='score' style='color:#B0B5C3'>–</div>" + bar(0)
                    meta = f"{links} file{'s' if links != 1 else ''} linked"
                html_block(f"<div class='ctl-id'>{esc(cid)}</div><div class='ctl-title'>{esc(c['title'])}</div>"
                           f"{band}<div style='height:.55rem'></div>{score}<div class='muted'>{esc(meta)}</div>")
                if st.button("Open", key=f"open_{cid}", icon=":material/arrow_forward:",
                             use_container_width=True):
                    st.session_state["goto_control"] = cid
                    st.switch_page(PAGE_ASSESS)


# ================================================================== Upload
def page_upload() -> None:
    header("Upload evidence",
           "Add files that prove a control is working. They are stored read-only and never run.")
    left, right = st.columns([3, 2], gap="large")
    with left, st.container(border=True):
        source = st.text_input("Where did this file come from?", placeholder="e.g. Okta admin export",
                               help="Recorded as the file's source. Leaving it blank is reported as an "
                                    "'unknown source' finding.")
        files = st.file_uploader("Evidence files", type=["pdf", "docx", "csv", "txt"],
                                 accept_multiple_files=True)
        go = st.button("Upload and read files", type="primary", icon=":material/upload:", disabled=not files)
    with right, st.container(border=True):
        st.markdown("**What happens to the file**")
        st.markdown(
            f"- Allowed: **PDF, DOCX, CSV, TXT**, up to **{settings.MAX_UPLOAD_BYTES // 1_048_576} MB**\n"
            "- The file type is checked against its real content\n"
            "- Files with macros are rejected\n"
            "- A fingerprint (SHA-256) is saved to detect later changes\n"
            "- Text is extracted with page, paragraph and row numbers\n"
            "- Use made-up or redacted data only")

    if go and files:
        st.markdown("##### Results")
        for f in files:
            try:
                res = ingest(conn, f.name, f.getvalue(), uploaded_by=reviewer(), source=source)
            except ValidationError as exc:
                st.error(f"**{f.name}** was rejected: {exc}", icon=":material/block:")
                continue
            if res.duplicate:
                st.warning(f"**{f.name}** is already uploaded as **{res.evidence_id}**.", icon=":material/content_copy:")
            elif res.extraction_status == "ok" and not res.note:
                st.success(f"**{f.name}** saved as **{res.evidence_id}**. {res.passage_count} passages read.",
                           icon=":material/check_circle:")
            else:
                st.warning(f"**{f.name}** saved as **{res.evidence_id}** ({res.extraction_status}): {res.note}",
                           icon=":material/warning:")
        st.info("Next: open the **Evidence library** and link each file to a control.", icon=":material/link:")
        # A page link, not a button: a button here would vanish on the rerun its own click causes.
        st.page_link(PAGE_LIBRARY, label="Go to Evidence library", icon=":material/arrow_forward:")


# ================================================================== Library
def page_library() -> None:
    header("Evidence library", "Every uploaded file, what the engine read from it, and which controls it supports.")
    rows = list_evidence(conn)
    if not rows:
        st.info("No evidence yet. Add some on the **Upload evidence** page.", icon=":material/info:")
        return

    q = st.text_input("Search files", placeholder="Type part of a file name, ID or source",
                      label_visibility="collapsed", icon=":material/search:")
    if q:
        ql = q.lower()
        rows = [r for r in rows if ql in r["filename"].lower() or ql in r["evidence_id"].lower()
                or ql in (r["source"] or "").lower()]
        if not rows:
            st.warning("No files match that search.")
            return

    link_count = {}
    for r in conn.execute("SELECT evidence_id, COUNT(*) n FROM control_evidence_link "
                          "WHERE mapping_status != 'rejected' GROUP BY evidence_id"):
        link_count[r["evidence_id"]] = r["n"]
    st.dataframe(pd.DataFrame([{
        "ID": r["evidence_id"], "File": r["filename"], "Document date": r["document_date"] or "not found",
        "Source": r["source"] or "not given", "Controls": link_count.get(r["evidence_id"], 0),
        "Read status": r["extraction_status"], "Uploaded": (r["upload_time"] or "")[:16].replace("T", " "),
    } for r in rows]), hide_index=True, use_container_width=True,
        column_config={"Controls": st.column_config.NumberColumn(help="Controls this file is linked to")})

    ids = [r["evidence_id"] for r in rows]
    choice = st.selectbox("Open a file", ids, format_func=lambda eid: f"{eid} · {evidence_name(eid)}")
    ev = next(r for r in rows if r["evidence_id"] == choice)

    with st.container(border=True):
        html_block(f"<div class='ctl-id'>{esc(ev['evidence_id'])}</div>"
                   f"<div class='ctl-title' style='min-height:0'>{esc(ev['filename'])}</div>")
        t1, t2, t3 = st.tabs([":material/info: Details", ":material/link: Linked controls",
                              ":material/article: Extracted text"])
        with t1:
            cov = f"{ev['coverage_start']} to {ev['coverage_end']}" if ev["coverage_start"] else "not found"
            details = [
                ("File type", ev["media_type"]),
                ("Size", f"{ev['size_bytes']:,} bytes"),
                ("Fingerprint (SHA-256)", ev["file_hash"][:24] + "…"),
                ("Uploaded", f"{(ev['upload_time'] or '')[:16].replace('T', ' ')} by {ev['uploaded_by']}"),
                ("Source", ev["source"] or "not given (reported as unknown source)"),
                ("Document date", ev["document_date"] or "not found"),
                ("How the date was found", ev["document_date_basis"] or "–"),
                ("Period covered", cov),
                ("Read status", f"{ev['extraction_status']} ({ev['extractor_version']})"),
            ]
            st.dataframe(pd.DataFrame(details, columns=["Field", "Value"]), hide_index=True,
                         use_container_width=True)
            if ev["extraction_note"]:
                st.warning(ev["extraction_note"], icon=":material/warning:")
            amb = json.loads(ev["date_ambiguities"] or "[]")
            if amb:
                st.warning("**Unclear dates, not interpreted** (for example 03/04 could be March or April):\n\n"
                           + "\n".join(f"- {a}" for a in amb), icon=":material/event_busy:")
            embedded = json.loads(ev["source_metadata"] or "{}")
            if embedded:
                with st.expander("Metadata stored inside the file (not verified)"):
                    st.json(embedded)
            if st.button("Check file is unchanged", icon=":material/verified:"):
                out = verify_integrity(conn, ev["evidence_id"], reviewer())
                if out["status"] == "match":
                    st.success("The stored file matches its fingerprint, so it has not changed since upload. "
                               "This does not prove the document is genuine.", icon=":material/check_circle:")
                else:
                    st.error(f"Integrity {out['status']}: expected {out['expected'][:16]}…, got {out['actual']}",
                             icon=":material/error:")
        with t2:
            existing = controls.links_for_evidence(conn, ev["evidence_id"])
            if not existing:
                st.caption("Not linked to any control yet.")
            for link in existing:
                c1, c2 = st.columns([4, 1], vertical_alignment="center")
                c1.markdown(f"**{link['control_id']}** · {link['title']}  \n"
                            f"<span class='muted'>As: {esc((link['evidence_type'] or '–').replace('_', ' '))} · "
                            f"Reason: {esc(link['mapping_reason'])}</span>", unsafe_allow_html=True)
                opts = ["proposed", "accepted", "rejected"]
                new = c2.selectbox("Status", opts, index=opts.index(link["mapping_status"]),
                                   key=f"ls{link['link_id']}", label_visibility="collapsed",
                                   help="Rejected links are left out of assessments.")
                if new != link["mapping_status"]:
                    controls.set_link_status(conn, link["link_id"], new, reviewer())
                    st.rerun()
            linked_ids = {l["control_id"] for l in existing}
            options = [c["control_id"] for c in controls.list_controls(conn) if c["control_id"] not in linked_ids]
            if options:
                st.divider()
                st.markdown("**Link to another control**")
                # Outside the form so the requirement list refreshes when the control changes.
                cid = st.selectbox("Control", options, format_func=control_label, key=f"lnk_{ev['evidence_id']}")
                ctrl = controls.get_control(conn, cid)
                with st.form("link_form", clear_on_submit=True):
                    ev_type = st.selectbox("This file is the control's…",
                                           [r["evidence_type"] for r in ctrl["evidence_requirements"]],
                                           format_func=lambda t: t.replace("_", " "))
                    reason = st.text_input("Why does this file support the control? (required)")
                    if st.form_submit_button("Link file", type="primary", icon=":material/add_link:"):
                        try:
                            controls.link_evidence(conn, cid, ev["evidence_id"], reason, reviewer(), ev_type)
                            st.toast(f"Linked to {cid}.", icon=":material/check_circle:")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
        with t3:
            passages = get_passages(conn, ev["evidence_id"])
            st.caption(f"{len(passages)} passages. The location is what findings point to.")
            st.dataframe(pd.DataFrame([{"Location": p["location_ref"], "Text": p["text"],
                                        "Confidence": p["extraction_confidence"]} for p in passages]),
                         hide_index=True, use_container_width=True,
                         column_config={"Confidence": st.column_config.ProgressColumn(min_value=0, max_value=1,
                                                                                      format="%.2f")})


# ================================================================== Assess & review
def _render_finding(f) -> None:
    fid = f["finding_id"]
    with st.container(border=True):
        origin = pill("Suggestion", "p-info") if f["origin"] != "rule" else ""
        html_block(pill(SEV_LABEL.get(f["severity"], f["severity"]), SEV_CLASS.get(f["severity"], "p-info"))
                   + pill(f["status"].capitalize(), STATUS_CLASS.get(f["status"], "p-muted")) + origin
                   + f"<b style='font-size:1.02rem'>{esc(ISSUE_LABEL.get(f['issue_type'], f['issue_type']))}</b>"
                   f"<span class='muted'> &nbsp;·&nbsp; rule {esc(f['rule_id'])}</span>")
        st.markdown(f["explanation"])
        if f["original_severity"]:
            st.caption(f"Severity changed by a reviewer (was {SEV_LABEL.get(f['original_severity'])}).")

        refs = json.loads(f["source_references"])
        parts = []
        for s in refs:
            name = s.get("filename") or "control catalogue"
            text = s.get("excerpt")
            if not text and s.get("evidence_id"):
                hit = conn.execute("SELECT text FROM evidence_passage WHERE evidence_id=? AND location_ref=?",
                                   (s["evidence_id"], s["location"])).fetchone()
                text = hit["text"][:300] if hit else ""
            parts.append(f"<div class='src'><code>{esc(name)}</code> · {esc(s['location'])}"
                         + (f"<br>{esc(text)}" if text else "") + "</div>")
        if parts:
            html_block("<div class='muted' style='margin-top:.3rem'><b>Where it was found</b></div>" + "".join(parts))
        st.markdown(f"**Next step:** {f['recommended_action']}")

        decisions = decisions_for(conn, fid)
        for d in decisions:
            st.caption(f":material/history: {d['timestamp'][:16].replace('T', ' ')} · {d['reviewer_id']} "
                       f"**{d['decision']}**" + (f" → {SEV_LABEL.get(d['new_severity'])}" if d["new_severity"] else "")
                       + f": {d['reason']}")

        label = "Record your decision" if f["status"] == "open" else "Change decision"
        with st.expander(label, icon=":material/gavel:", expanded=False):
            with st.form(f"rev{fid}", clear_on_submit=True):
                dc1, dc2 = st.columns(2)
                decision = dc1.radio("Decision", ["confirm", "dismiss", "override"], horizontal=True,
                                     key=f"d{fid}", format_func=str.capitalize,
                                     help="Confirm: the problem is real. Dismiss: not a problem here. "
                                          "Override: real, but at a different severity.")
                sev = dc2.selectbox("New severity (override only)", list(SEVERITY_RANK),
                                    index=list(SEVERITY_RANK).index(f["severity"]), key=f"s{fid}",
                                    format_func=lambda s: SEV_LABEL.get(s, s))
                reason = st.text_input("Reason (required, saved in the audit trail)", key=f"r{fid}")
                if st.form_submit_button("Save decision", type="primary"):
                    try:
                        record_decision(conn, fid, reviewer(), decision, reason,
                                        sev if decision == "override" else None)
                        st.toast("Decision saved.", icon=":material/check_circle:")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))


def page_assess() -> None:
    header("Assess & review", "Check one control's evidence, then confirm or dismiss each finding.")
    ids = [c["control_id"] for c in controls.list_controls(conn)]
    # Widget state is dropped when the user visits another page, so the chosen control lives in a plain key.
    if "goto_control" in st.session_state:
        st.session_state["sel_control"] = st.session_state.pop("goto_control")
    if st.session_state.get("sel_control") not in ids:
        st.session_state["sel_control"] = ids[0]

    def _remember():
        st.session_state["sel_control"] = st.session_state["assess_control"]

    with st.container(border=True):
        c1, c2, c3 = st.columns([3, 1.3, 1.3], vertical_alignment="bottom")
        cid = c1.selectbox("Control", ids, index=ids.index(st.session_state["sel_control"]),
                           format_func=control_label, key="assess_control", on_change=_remember)
        as_of = c2.date_input("Assessment date", value=date.today(), key="assess_asof")
        if c3.button("Run assessment", type="primary", icon=":material/play_arrow:", use_container_width=True):
            with st.spinner("Checking evidence..."):
                assess_control(conn, cid, as_of, reviewer())
            st.toast(f"{cid} assessed.", icon=":material/check_circle:")
            st.rerun()
        ctrl = controls.get_control(conn, cid)
        st.caption(f"{ctrl['objective']}  \nMust be done every **{ctrl['review_frequency_days']} days** · "
                   f"owner: {ctrl['owner']}")

    a = latest_assessment(conn, cid)
    if a is None:
        st.info("This control has not been checked yet. Link evidence to it in the **Evidence library**, "
                "then click **Run assessment**.", icon=":material/info:")
        return

    dims = json.loads(a["dimension_scores"])
    with st.container(border=True):
        left, right = st.columns([1.1, 3], gap="large")
        with left:
            unc_cls = {"high": "p-critical", "medium": "p-review"}.get(a["uncertainty"], "p-good")
            html_block(pill(a["triage_band"], BAND_CLASS.get(a["triage_band"], "p-info"))
                       + f"<div style='height:.6rem'></div><div class='score'>{a['triage_score']:.0f}"
                       f"<small> / 100</small></div>{bar(a['triage_score'], a['triage_band'])}"
                       f"<div class='muted'>Triage score. Lower means review sooner.</div>"
                       f"<div style='height:.5rem'></div>{pill('Uncertainty: ' + a['uncertainty'], unc_cls)}"
                       f"<div class='muted' style='margin-top:.5rem'>As of {esc(a['as_of'])}</div>")
        with right:
            cols = st.columns(len(dims))
            for col, (d, v) in zip(cols, dims.items()):
                col.markdown(f"<div class='dim-name'>{esc(d.capitalize())}</div>"
                             f"<div class='dim-val'>{v:.0f}</div>{bar(v)}"
                             f"<div class='muted' style='font-size:.76rem'>{esc(DIM_HELP.get(d, ''))}</div>",
                             unsafe_allow_html=True)
        caveats = json.loads(a["caveats"] or "[]")
        if caveats:
            with st.expander(f"Notes on this assessment ({len(caveats)})", icon=":material/info:"):
                for cv in caveats:
                    st.markdown(f"- {cv}")
        st.caption(f"Engine {a['rule_version']} · {a['model_version']} · run at "
                   f"{a['assessed_at'][:16].replace('T', ' ')}. The score orders review work; it is not a "
                   "compliance decision.")

    fs = current_findings(conn, cid)
    st.write("")
    h1, h2 = st.columns([2, 3], vertical_alignment="bottom")
    h1.markdown(f"##### Findings ({len(fs)})")
    statuses = ["open", "confirmed", "overridden", "dismissed"]
    show = h2.segmented_control("Show", statuses, selection_mode="multi", default=statuses,
                                format_func=lambda s: f"{s.capitalize()} ({sum(1 for f in fs if f['status'] == s)})",
                                label_visibility="collapsed", key=f"show_{cid}") or []
    if not fs:
        st.success("No problems found. The checks that ran passed. That alone does not prove the control works.",
                   icon=":material/check_circle:")
    shown = [f for f in fs if f["status"] in show]
    shown.sort(key=lambda f: (f["status"] != "open", -SEVERITY_RANK.get(f["severity"], 0)))
    if fs and not shown:
        st.caption("No findings match the selected filters.")
    for f in shown:
        _render_finding(f)

    st.write("")
    st.markdown("##### Evidence used")
    links = controls.links_for_control(conn, cid)
    if links:
        st.dataframe(pd.DataFrame([{"ID": l["evidence_id"], "File": l["filename"],
                                    "Used as": (l["evidence_type"] or "").replace("_", " "),
                                    "Document date": l["document_date"] or "not found",
                                    "Link status": l["mapping_status"]} for l in links]),
                     hide_index=True, use_container_width=True)
    else:
        st.caption("No files linked.")


# ================================================================== Controls
def page_catalogue() -> None:
    header("Control catalogue",
           "The 8 security controls the engine checks, and the evidence each one needs. Summaries are the "
           "project's own wording, mapped to ISO/IEC 27001:2022 Annex A.")
    for c in controls.list_controls(conn):
        with st.container(border=True):
            top, side = st.columns([4, 1.4])
            top.markdown(f"<span class='ctl-id'>{esc(c['control_id'])}</span> &nbsp; "
                         f"<b style='font-size:1.05rem'>{esc(c['title'])}</b><br>"
                         f"<span class='muted'>{esc(c['objective'])}</span>", unsafe_allow_html=True)
            crit_cls = {"high": "p-critical", "medium": "p-review"}.get(str(c["criticality"]).lower(), "p-info")
            side.markdown(pill(f"Every {c['review_frequency_days']} days", "p-open")
                          + pill(f"{c['criticality']} criticality", crit_cls), unsafe_allow_html=True)
            with st.expander("Evidence needed and references"):
                st.markdown(f"**Owner:** {c['owner']} · **ISO 27001:** {', '.join(c['control_reference'])} · "
                            f"**NIST CSF 2.0:** {', '.join(c['nist_csf_refs'])}")
                st.dataframe(pd.DataFrame([{
                    "Evidence": r["evidence_type"].replace("_", " "), "Description": r["description"],
                    "Required fields": ", ".join(r["required_fields"]),
                    "Mandatory": "yes" if r["mandatory"] else "no",
                    "Max age (days)": r.get("max_age_days") or c["review_frequency_days"],
                } for r in c["evidence_requirements"]]), hide_index=True, use_container_width=True)
                checks = c["spec"].get("consistency_checks") or []
                if checks:
                    st.caption("Cross-checks: " + "; ".join(
                        f"{k['check']} ({k.get('reference_type') or k.get('statement_type')} vs "
                        f"{k.get('reviewed_type') or k.get('inventory_type')})" for k in checks))
                if c["limitations"]:
                    st.caption(f"Limitation: {c['limitations']}")


# ================================================================== Reports
def page_reports() -> None:
    header("Reports", "A summary of every control and its findings, ready to download. Confirmed problems, "
                      "open ones, suggestions and dismissals are kept in separate sections.")
    all_f = [f for c in controls.list_controls(conn) for f in current_findings(conn, c["control_id"])]
    k = st.columns(4)
    kpi(k[0], sum(1 for f in all_f if f["status"] in ("confirmed", "overridden")), "Confirmed problems")
    kpi(k[1], sum(1 for f in all_f if f["status"] == "open"), "Waiting for a decision")
    kpi(k[2], sum(1 for f in all_f if f["status"] == "dismissed"), "Dismissed")
    open_crit = sum(1 for f in all_f if f["status"] == "open" and f["severity"] == "critical")
    kpi(k[3], open_crit, "Open critical", warn=open_crit > 0)
    st.write("")
    md = markdown_report(conn)
    c1, c2, _ = st.columns([1, 1, 2])
    c1.download_button("Download report", md, file_name="control_evidence_report.md",
                       icon=":material/download:", type="primary", use_container_width=True)
    c2.download_button("Download findings (CSV)", findings_csv(conn), file_name="findings.csv",
                       icon=":material/table:", use_container_width=True)
    with st.container(border=True):
        # Shrink headings by two levels for on-screen display; the download keeps the original.
        st.markdown("\n".join("##" + line if line.startswith("#") else line for line in md.splitlines()))


# ================================================================== Evaluation
RUN_INFO = {
    "holdout": "New test cases the engine was never tuned on.",
    "stress": "Harder test: column names and labels are reworded.",
    "dev": "Cases used while building the rules.",
    "run1_dev_rules-1.0.0": "First run, before fixes (kept for comparison).",
}
SYSTEM_LABEL = {"baseline": "Simple keyword + date check", "rules_only": "Rules only",
                "rules+consistency": "Rules + cross-checks", "full": "Full engine"}


def page_evaluation() -> None:
    header("Evaluation", "How well the engine finds known problems in 136 practice cases, compared with a "
                         "simple keyword-and-date check. Used for the dissertation, not for daily review.")
    base = settings.REPORTS_DIR / "evaluation"
    runs = sorted(p.parent.name for p in base.glob("*/results.json")) if base.exists() else []
    if not runs:
        st.info("No results yet. Run `.venv/bin/python scripts/run_evaluation.py`.")
        return
    order = [r for r in ["holdout", "stress", "dev", "run1_dev_rules-1.0.0"] if r in runs] + \
            [r for r in runs if r not in RUN_INFO]
    run = st.segmented_control("Test set", order, default=order[0], key="eval_run") or order[0]
    st.caption(RUN_INFO.get(run, ""))
    res = json.loads((base / run / "results.json").read_text())
    systems = res["systems"]
    full, baseline = systems.get("full"), systems.get("baseline")

    if full and baseline:
        k = st.columns(4)
        kpi(k[0], f"{full['macro_f1']:.2f}", "Engine score (macro-F1, 1.00 = perfect)")
        kpi(k[1], f"{baseline['macro_f1']:.2f}", "Simple check score (macro-F1)")
        kpi(k[2], f"{full['exact_match_rate']:.0%}", "Cases the engine got exactly right")
        kpi(k[3], f"{full['clean_cases_flagged']}/{full['clean_cases']}", "Clean cases wrongly flagged",
            warn=full["clean_cases_flagged"] > 0)

    st.write("")
    st.markdown("##### Systems compared")
    st.dataframe(pd.DataFrame([{
        "System": SYSTEM_LABEL.get(name, name),
        "Score (macro-F1)": s["macro_f1"],
        "Precision": s["micro"]["precision"], "Recall": s["micro"]["recall"],
        "Exact match": s["exact_match_rate"],
        "Clean cases wrongly flagged": f"{s['clean_cases_flagged']}/{s['clean_cases']}",
    } for name, s in systems.items()]), hide_index=True, use_container_width=True,
        column_config={c: st.column_config.ProgressColumn(c, min_value=0, max_value=1, format="%.2f")
                       for c in ["Score (macro-F1)", "Precision", "Recall", "Exact match"]})
    st.caption("Precision: how many flagged problems were real. Recall: how many real problems were found.")

    if full:
        st.markdown("##### Full engine, by problem type")
        st.dataframe(pd.DataFrame([{
            "Problem type": ISSUE_LABEL.get(t, t), "Cases with it": m["support"],
            "Precision": m["precision"], "Recall": m["recall"], "F1": m["f1"],
        } for t, m in full["per_issue_type"].items()]), hide_index=True, use_container_width=True,
            column_config={c: st.column_config.ProgressColumn(c, min_value=0, max_value=1, format="%.2f")
                           for c in ["Precision", "Recall", "F1"]})
    summary = base / run / "summary.md"
    if summary.exists():
        with st.expander("Full written summary"):
            st.markdown(summary.read_text())


# ================================================================== Audit
def page_audit() -> None:
    header("Audit trail", "Every upload, link, assessment and decision, with who did it and when. "
                          "Entries can't be edited or deleted.")
    events = [dict(e) for e in audit.list_events(conn, limit=1000)]
    if not events:
        st.info("Nothing recorded yet.")
        return
    df = pd.DataFrame(events)
    c1, c2, c3 = st.columns([1, 1, 2])
    actors = c1.multiselect("Who", sorted(df["actor"].unique()))
    actions = c2.multiselect("Action", sorted(df["action"].unique()))
    q = c3.text_input("Search", placeholder="Target or details", icon=":material/search:")
    if actors:
        df = df[df["actor"].isin(actors)]
    if actions:
        df = df[df["action"].isin(actions)]
    if q:
        ql = q.lower()
        df = df[df.apply(lambda r: ql in str(r["target_id"]).lower() or ql in str(r["details"]).lower(), axis=1)]
    df["timestamp"] = df["timestamp"].astype(str).str[:19].str.replace("T", " ")
    st.caption(f"{len(df)} entries")
    st.dataframe(df.rename(columns={"event_id": "#", "timestamp": "When", "actor": "Who", "action": "Action",
                                    "target_type": "On", "target_id": "Target", "details": "Details"})
                 [["#", "When", "Who", "Action", "On", "Target", "Details"]],
                 hide_index=True, use_container_width=True, height=560)


# ================================================================== navigation
PAGE_DASH = st.Page(page_dashboard, title="Dashboard", icon=":material/dashboard:", default=True)
PAGE_UPLOAD = st.Page(page_upload, title="Upload evidence", icon=":material/upload_file:", url_path="upload")
PAGE_LIBRARY = st.Page(page_library, title="Evidence library", icon=":material/folder_open:", url_path="library")
PAGE_ASSESS = st.Page(page_assess, title="Assess & review", icon=":material/fact_check:", url_path="assess")
PAGE_REPORTS = st.Page(page_reports, title="Reports", icon=":material/description:", url_path="reports")
PAGE_CATALOGUE = st.Page(page_catalogue, title="Control catalogue", icon=":material/menu_book:",
                         url_path="controls")
PAGE_EVAL = st.Page(page_evaluation, title="Evaluation", icon=":material/analytics:", url_path="evaluation")
PAGE_AUDIT = st.Page(page_audit, title="Audit trail", icon=":material/history:", url_path="audit")

nav = st.navigation({
    "Overview": [PAGE_DASH],
    "Evidence": [PAGE_UPLOAD, PAGE_LIBRARY],
    "Review": [PAGE_ASSESS, PAGE_REPORTS],
    "Reference": [PAGE_CATALOGUE, PAGE_EVAL, PAGE_AUDIT],
})

with st.sidebar:
    st.markdown("<div class='brand-sub'>Checks ISO 27001 evidence quality. It never certifies compliance.</div>",
                unsafe_allow_html=True)
    st.write("")
    if "reviewer" not in st.session_state:
        st.session_state["reviewer"] = "reviewer"
    st.text_input("Your name (reviewer)", key="reviewer", icon=":material/person:",
                  help="Every action you take is saved under this name.")
    st.caption(f"{settings.EXTRACTOR_VERSION} · {settings.RULE_VERSION} · {settings.MODEL_VERSION}")

nav.run()
