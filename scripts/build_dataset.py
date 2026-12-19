"""Build the labelled synthetic evaluation dataset (roadmap section 11).

Output
  dataset/cases/<case_id>/          evidence files + case.json (inputs only)
  dataset/labels.csv                expected issue types per case (kept separate)

Labels come from the scenario design below (what was deliberately planted),
never from running the engine. Each variant is generated with two random
seeds (different names, sizes and dates inside the same validity window).
All people, systems and accounts are fictional.

Usage:  .venv/bin/python scripts/build_dataset.py
"""
from __future__ import annotations

import csv
import io
import json
import random
import shutil
from datetime import date, timedelta
from pathlib import Path
from typing import Callable, Dict, List, Optional

import docx

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dataset"
AS_OF = date(2026, 11, 1)
DATASET_VERSION = "1.1.0"  # 1.1.0: label errata, see docs/05_labelling_guide.md
SEEDS = (1, 2)

FIRST = ["amira", "ben", "chen", "dara", "eli", "farah", "gus", "hana", "ivan", "jo", "kofi", "lena",
         "mo", "nia", "omar", "pia", "quinn", "rui", "sana", "tom", "uma", "vik", "wen", "yara", "zane"]
LAST = ["ahmed", "brown", "costa", "diaz", "evans", "fischer", "gupta", "hall", "ito", "jones", "khan",
        "lopez", "mensah", "novak", "okafor", "patel", "quist", "reyes", "silva", "tanaka"]
PEOPLE = ["R. Patel", "L. Okafor", "D. Mensah", "S. Novak", "K. Ito", "A. Reyes"]
AWARENESS = """Security Awareness Policy
Version: 1.4
Owner: HR Director
Approval date: 2026-02-02

All staff must complete annual security awareness training, including phishing recognition
and reporting procedures. Completion is tracked in the learning management system."""


# ------------------------------------------------------------------ helpers
def fmt(d: date, style: str) -> str:
    return {"iso": d.isoformat(), "dmy_text": d.strftime("%d %b %Y").lstrip("0"),
            "mdy_text": d.strftime("%B %d, %Y").replace(" 0", " "), "dmy_num": d.strftime("%d/%m/%Y")}[style]


def rand_date(rng: random.Random, start: date, end: date, min_day: int = 13) -> date:
    """Random date; day >= 13 keeps numeric formats unambiguous unless asked otherwise."""
    while True:
        d = start + timedelta(days=rng.randint(0, (end - start).days))
        if d.day >= min_day:
            return d


def ambiguous_date(rng: random.Random, start: date, end: date) -> date:
    while True:
        d = start + timedelta(days=rng.randint(0, (end - start).days))
        if d.day <= 12 and d.day != d.month:
            return d


def to_csv(header: List[str], rows: List[List[str]]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue().encode()


def to_docx(lines: List[str], table: Optional[List[List[str]]] = None, author: str = "Policy Office") -> bytes:
    d = docx.Document()
    d.core_properties.author = author
    for ln in lines:
        d.add_paragraph(ln)
    if table:
        t = d.add_table(rows=len(table), cols=len(table[0]))
        for r, row in enumerate(table):
            for c, v in enumerate(row):
                t.rows[r].cells[c].text = v
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def to_pdf(lines: List[str]) -> bytes:
    esc = lambda s: s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    content = "BT /F1 11 Tf 72 740 Td 15 TL " + " ".join(f"({esc(l)}) Tj T*" for l in lines) + " ET"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            "/Resources << /Font << /F1 5 0 R >> >> >>",
            f"<< /Length {len(content)} >>\nstream\n{content}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    x = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offs)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
    return out


def image_only_pdf() -> bytes:
    """A PDF page with no text layer (stands in for a scanned document)."""
    return to_pdf([]).replace(b"BT /F1 11 Tf 72 740 Td 15 TL  ET", b"")


class Case:
    def __init__(self, control_id: str):
        self.control_id = control_id
        self.files: List[Dict] = []
        self.blobs: Dict[str, bytes] = {}

    def add(self, name: str, data: bytes, etype: str, source: Optional[str] = "system export",
            tamper: bool = False):
        self.files.append({"file": name, "evidence_type": etype, "source": source, "tamper": tamper})
        self.blobs[name] = data


# ------------------------------------------------------------------ PAM-01
def pam(rng: random.Random, *, review_date: Optional[date] = None, date_style="iso", review_fmt="csv",
        approver="all", drop_approver_col=False, drop_decision="none", remove_one=False,
        unreviewed=0, disabled_extra=0, drop_export=False, export_dates=True, split_reviews=False,
        old_review=False, policy="docx", policy_freq="at least quarterly", no_source=(),
        tamper=None, ambiguous=False, scanned_review=False) -> Case:
    c = Case("PAM-01")
    n = rng.randint(4, 7)
    accts = [f"adm.{rng.choice(FIRST)}{i}" for i in range(n)]
    systems = [rng.choice(["AD", "AD", "Entra ID"]) for _ in accts]
    if split_reviews:
        systems = ["AD"] * (n // 2) + ["Entra ID"] * (n - n // 2)
    roles = {"AD": "Domain Admin", "Entra ID": "Global Admin"}
    reviewer, appr = rng.sample(PEOPLE, 2)
    rdate = review_date or rand_date(rng, date(2026, 9, 1), date(2026, 10, 20))
    if ambiguous:
        rdate = ambiguous_date(rng, date(2026, 9, 1), date(2026, 10, 12))
        date_style = "dmy_num"
    ds = fmt(rdate, date_style)
    src = lambda key, default: None if key in no_source else default

    def review_rows(idx):
        rows = []
        for k, i in enumerate(idx):
            a = appr
            if approver == "blank_all" or (approver == "blank_some" and k % 2 == 0):
                a = ""
            dec = "remove" if (remove_one and k == 0) else "retain"
            if drop_decision == "some" and k % 2 == 1:
                dec = ""
            row = [accts[i], roles[systems[i]], systems[i], reviewer]
            if not drop_approver_col:
                row.append(a)
            row += [ds, dec]
            rows.append(row)
        return rows

    header = ["account", "role", "system", "reviewer"] + ([] if drop_approver_col else ["approver"]) + \
             ["review_date", "decision"]
    if scanned_review:
        c.add("pam_review_scan.pdf", image_only_pdf(), "access_review", src("review", "IAM review workflow"),
              tamper == "review")
    elif review_fmt == "csv" and not split_reviews:
        c.add("pam_access_review.csv", to_csv(header, review_rows(range(n))), "access_review",
              src("review", "IAM review workflow"), tamper == "review")
    elif split_reviews:
        ad = [i for i in range(n) if systems[i] == "AD"]
        en = [i for i in range(n) if systems[i] != "AD"]
        c.add("pam_review_ad.csv", to_csv(header, review_rows(ad)), "access_review", "IAM review workflow")
        c.add("pam_review_entra.csv", to_csv(header, review_rows(en)), "access_review", "IAM review workflow")
    else:
        lines = ["Privileged Access Review", f"Systems: {', '.join(sorted(set(systems)))}",
                 f"Reviewer: {reviewer}", f"Approver: {'' if approver != 'all' else appr}",
                 f"Review date: {ds}", f"Population: {n} privileged accounts",
                 "Decision: all access retained", "Accounts reviewed: " + ", ".join(accts)]
        if review_fmt == "txt":
            c.add("pam_access_review.txt", "\n".join(lines).encode(), "access_review",
                  src("review", "IAM review workflow"), tamper == "review")
        else:
            c.add("pam_access_review.docx", to_docx(lines), "access_review",
                  src("review", "IAM review workflow"), tamper == "review")
    if old_review:
        od = rand_date(rng, date(2026, 3, 13), date(2026, 3, 30))
        c.add("pam_access_review_q1.csv", to_csv(header, [[accts[i], roles[systems[i]], systems[i], reviewer]
              + ([] if drop_approver_col else [appr]) + [od.isoformat(), "retain"] for i in range(n)]),
              "access_review", "IAM review workflow")

    if not drop_export:
        eh = ["account", "role", "system", "status"] + (["last_login"] if export_dates else [])
        login = lambda: [rand_date(rng, date(2026, 10, 18), date(2026, 10, 31)).isoformat()] if export_dates else []
        rows = [[a, roles[s], s, "active"] + login() for a, s in zip(accts, systems)]
        for j in range(unreviewed):
            rows.append([f"adm.{rng.choice(LAST)}{j}x", "Global Admin", "Entra ID", "active"] + login())
        for j in range(disabled_extra):
            rows.append([f"adm.{rng.choice(LAST)}{j}d", "Domain Admin", "AD", "disabled"] +
                        (["2026-01-15"] if export_dates else []))
        c.add("privileged_accounts_export.csv", to_csv(eh, rows), "account_export",
              src("export", "Directory admin export"), tamper == "export")

    if policy:
        text = ["Access Control Policy", "Version: 2.1", "Owner: IT Security Manager",
                "Approval date: 14 January 2026",
                f"Privileged accounts must be reviewed {policy_freq} by the system owner and approved by "
                "the IT Security Manager."]
        table = [["Account class", "Review frequency"], ["Privileged", policy_freq.replace("at least ", "").title()],
                 ["Standard user", "Annually"]]
        if policy == "docx":
            c.add("access_control_policy.docx", to_docx(text, table), "policy", src("policy", "Policy library"))
        elif policy == "txt":
            c.add("access_control_policy.txt", ("\n".join(text) + "\n\nStandard user | Annually").encode(),
                  "policy", src("policy", "Policy library"))
        elif policy == "awareness":
            c.add("security_awareness_policy.txt", AWARENESS.encode(), "policy", src("policy", "Policy library"))
    return c


# ------------------------------------------------------------------ VUL-01
def vul(rng: random.Random, *, scan_date: Optional[date] = None, fmt_="txt", title="Monthly", coverage="full",
        count_style="of", drop_field=None, inventory_extra=0, no_inventory=False, no_source=(),
        tamper=None, ambiguous=False, weak=False) -> Case:
    c = Case("VUL-01")
    m = rng.randint(30, 60)
    sd = scan_date or rand_date(rng, date(2026, 10, 20), date(2026, 10, 30))
    period_start = sd.replace(day=1)
    scanned = m if coverage == "full" else m - rng.randint(3, 6)
    counts = f"{scanned} of {m}" if count_style == "of" else f"{scanned}/{m}"
    date_line = f"Scan date: {fmt(sd, 'iso')}"
    lines = [f"{title} Vulnerability Scan Summary", date_line,
             f"Period: {period_start.isoformat()} to {sd.isoformat()}",
             "Scope: All production servers", f"Assets scanned: {counts}",
             f"Critical findings: {rng.randint(0, 4)} (tracked in remediation tracker)"]
    if ambiguous:
        ad = ambiguous_date(rng, date(2026, 10, 1), date(2026, 10, 12))
        lines[1] = f"Scan date: {ad.strftime('%d/%m/%Y')}"
        lines.pop(2)  # no period line, so the ambiguous date is the only date
    if drop_field == "assets_scanned":
        lines = [l for l in lines if not l.startswith("Assets scanned")]
    src = lambda key, default: None if key in no_source else default
    if weak:
        c.add("awareness_training_summary.txt", AWARENESS.encode(), "scan_report", src("scan", "Scanner console"))
    elif fmt_ == "txt":
        c.add("vuln_scan_summary.txt", "\n".join(lines).encode(), "scan_report", src("scan", "Scanner console"),
              tamper == "scan")
    elif fmt_ == "pdf":
        c.add("vuln_scan_summary.pdf", to_pdf(lines), "scan_report", src("scan", "Scanner console"), tamper == "scan")
    else:
        c.add("vuln_scan_summary.docx", to_docx(lines), "scan_report", src("scan", "Scanner console"),
              tamper == "scan")
    if not no_inventory:
        rows = [[f"srv-{rng.choice(LAST)}-{i:03d}", rng.choice(["ops", "platform", "data"]),
                 rand_date(rng, date(2026, 10, 15), date(2026, 10, 31)).isoformat()] for i in range(m + inventory_extra)]
        c.add("asset_inventory.csv", to_csv(["asset", "owner", "last_seen"], rows), "asset_inventory",
              src("inventory", "CMDB export"))
    return c


# ------------------------------------------------------------------ BAK-01
def bak(rng: random.Random, *, test_date: Optional[date] = None, job_month=(2026, 10), restore_fmt="txt",
        drop_approver=False, blank_status=False, drop_restore=False, freq_text="Restore tests are performed every six months.", daily_text=False,
        no_source=(), tamper=None, ambiguous=False, weak=False) -> Case:
    c = Case("BAK-01")
    systems = rng.sample(["FS-01", "FS-02", "SQL-01", "ERP-01", "MAIL-01"], 3)
    y, mth = job_month
    rows = []
    for k, d in enumerate(sorted(rng.sample(range(13, 29), 5))):
        for s in systems:
            status = "" if (blank_status and k % 2 == 0 and s == systems[0]) else "success"
            rows.append([s, date(y, mth, d).isoformat(), status])
    src = lambda key, default: None if key in no_source else default
    c.add("backup_job_report.csv", to_csv(["system", "job_date", "status"], rows), "backup_job_report",
          src("jobs", "Backup console export"), tamper == "jobs")
    td = test_date or rand_date(rng, date(2026, 8, 13), date(2026, 10, 20))
    tds = td.isoformat()
    if ambiguous:
        tds = ambiguous_date(rng, date(2026, 8, 1), date(2026, 10, 12)).strftime("%d/%m/%Y")
    lines = ["Restore Test Record", f"System: {systems[0]}", f"Test date: {tds}",
             f"Result: Successful restore of {rng.randint(2, 6)} sampled folders"]
    if not drop_approver:
        lines.append(f"Approver: {rng.choice(PEOPLE)}")
    lines.append(("Backups run daily; " + freq_text[0].lower() + freq_text[1:]) if daily_text else freq_text)
    if drop_restore:
        return c
    if weak:
        c.add("awareness_policy.txt", AWARENESS.encode(), "restore_test", src("restore", "DR test log"))
    elif restore_fmt == "txt":
        c.add("restore_test_record.txt", "\n".join(lines).encode(), "restore_test", src("restore", "DR test log"),
              tamper == "restore")
    else:
        c.add("restore_test_record.docx", to_docx(lines), "restore_test", src("restore", "DR test log"),
              tamper == "restore")
    return c


# ------------------------------------------------------------------ TRN-01
def trn(rng: random.Random, *, completion_window=(date(2026, 2, 13), date(2026, 10, 28)), missing=0,
        blank_dates=False, drop_status=False, leavers=0, no_source=(), tamper=None, ambiguous=False,
        weak=False, date_style="iso") -> Case:
    c = Case("TRN-01")
    n = rng.randint(8, 14)
    staff = sorted({f"{rng.choice(FIRST)}.{rng.choice(LAST)}" for _ in range(n * 2)})[:n]
    depts = ["Finance", "IT", "Sales", "HR", "Ops"]
    src = lambda key, default: None if key in no_source else default
    rows = []
    covered = staff[: len(staff) - missing]
    for k, e in enumerate(covered + [f"leaver.{rng.choice(LAST)}{j}" for j in range(leavers)]):
        if ambiguous:
            d = ambiguous_date(rng, date(2026, 2, 1), date(2026, 10, 12)).strftime("%d/%m/%Y")
        else:
            d = fmt(rand_date(rng, *completion_window), date_style)
        if blank_dates and k % 3 == 0:
            d = ""
        row = [e, "Security Awareness 2026", d] + ([] if drop_status else ["completed"])
        rows.append(row)
    header = ["employee", "course", "completed_on"] + ([] if drop_status else ["status"])
    if weak:
        c.add("backup_job_report.csv", to_csv(["system", "job_date", "status"],
              [["FS-01", "2026-10-20", "success"], ["SQL-01", "2026-10-21", "success"]]),
              "training_completion", src("lms", "LMS export"))
    else:
        c.add("training_completion.csv", to_csv(header, rows), "training_completion", src("lms", "LMS export"),
              tamper == "lms")
    snap = rand_date(rng, date(2026, 10, 13), date(2026, 10, 30)).isoformat()
    c.add("hr_headcount.csv", to_csv(["employee", "department", "snapshot_date"],
          [[e, rng.choice(depts), snap] for e in staff]), "hr_headcount", src("hr", "HRIS export"))
    return c


# ------------------------------------------------------------------ stress perturbations
# Header and label rewordings applied to CSV/TXT evidence for the stress set.
# Some variants deliberately fall OUTSIDE config/evidence_fields.yaml so the
# set measures robustness to vocabulary the engine was not built around.
HEADER_VARIANTS = {
    "approver": ["Approved By", "Authoriser"], "account": ["Username", "Account Name"],
    "reviewer": ["Reviewed By"], "status": ["Status", "Account State"], "decision": ["Outcome", "Reviewer Decision"],
    "employee": ["Employee Name", "Staff ID"], "completed_on": ["Completion Date", "Date Completed"],
    "job_date": ["Run Date", "Job Run"], "review_date": ["Review Date", "Reviewed On"],
}
VALUE_VARIANTS = {"active": "Active", "success": "Success", "completed": "Completed", "retain": "Retain"}
LABEL_VARIANTS = {"Approver:": ["Approved by:", "Authorised by:"], "Test date:": ["Date of test:"],
                  "Scan date:": ["Date of scan:"], "Reviewer:": ["Reviewed by:"]}


def perturb(name: str, data: bytes, rng: random.Random) -> bytes:
    if name.endswith(".csv"):
        rows = list(csv.reader(io.StringIO(data.decode())))
        rows[0] = [rng.choice(HEADER_VARIANTS[h]) if h in HEADER_VARIANTS else h for h in rows[0]]
        rows[1:] = [[VALUE_VARIANTS.get(v, v) for v in r] for r in rows[1:]]
        return to_csv(rows[0], rows[1:])
    if name.endswith(".txt"):
        text = data.decode()
        for old, new in LABEL_VARIANTS.items():
            text = text.replace(old, rng.choice(new))
        return text.encode()
    return data


# ------------------------------------------------------------------ scenario catalogue
# (variant, family, builder kwargs, expected issue types, rationale)
STALE_REVIEW = lambda rng: rand_date(rng, date(2026, 3, 13), date(2026, 4, 25))
SCENARIOS: Dict[str, List] = {
    "PAM-01": [
        ("clean", "clean", {}, [], "Current review, matching export, quarterly policy"),
        ("clean_txt_review", "robustness", {"review_fmt": "txt"}, [], "Review as plain text"),
        ("clean_docx_review", "robustness", {"review_fmt": "docx"}, [], "Review as Word document"),
        ("clean_textual_dates", "robustness", {"date_style": "dmy_text"}, [], "Dates like '26 Sep 2026'"),
        ("clean_us_dates", "robustness", {"date_style": "mdy_text"}, [], "Dates like 'September 26, 2026'"),
        ("clean_numeric_dates", "robustness", {"date_style": "dmy_num"}, [], "Unambiguous dd/mm/yyyy"),
        ("clean_policy_txt", "robustness", {"policy": "txt"}, [], "Policy as text with table row"),
        ("stale_review", "freshness", {"review_date": STALE_REVIEW}, ["STALE"], "Review two quarters old"),
        ("stale_review_txt", "freshness", {"review_date": STALE_REVIEW, "review_fmt": "txt"}, ["STALE"],
         "Old review in text format"),
        ("approver_blank", "completeness", {"approver": "blank_all"}, ["INCOMPLETE"], "No approval recorded"),
        ("approver_col_missing", "completeness", {"drop_approver_col": True}, ["INCOMPLETE"], "No approver column"),
        ("decision_partly_blank", "completeness", {"drop_decision": "some"}, ["INCOMPLETE"], "Some decisions blank"),
        ("export_missing", "completeness", {"drop_export": True}, ["INCOMPLETE"], "Mandatory export absent"),
        ("unreviewed_account", "consistency", {"unreviewed": 1}, ["CONTRADICTION"],
         "Active admin in export not in review"),
        ("removal_not_actioned", "consistency", {"remove_one": True}, ["CONTRADICTION"],
         "Account marked remove is still active"),
        ("policy_annual", "consistency", {"policy_freq": "annually"}, ["CONTRADICTION"],
         "Policy says annual, control requires quarterly"),
        ("wrong_policy", "relevance", {"policy": "awareness"}, ["WEAK_RELEVANCE"],
         "Awareness policy linked as PAM policy"),
        ("no_source_review", "provenance", {"no_source": ("review",)}, ["PROVENANCE_GAP"], "Review source unknown"),
        ("export_undated", "provenance", {"export_dates": False}, ["PROVENANCE_GAP"], "Export has no date"),
        ("tampered_review", "integrity", {"tamper": "review"}, ["INTEGRITY_MISMATCH"], "Changed after ingestion"),
        ("ambiguous_review_date", "ambiguity", {"ambiguous": True}, ["MANUAL_REVIEW"], "Date like 03/09/2026"),
        ("scanned_review", "ambiguity", {"scanned_review": True}, ["MANUAL_REVIEW"], "Image-only PDF review"),
        ("disabled_account_in_export", "false_positive_challenge", {"disabled_extra": 2}, [],
         "Count differs only because of disabled accounts"),
        ("split_reviews", "false_positive_challenge", {"split_reviews": True}, [],
         "Two reviews together cover the whole export"),
        ("old_and_new_review", "false_positive_challenge", {"old_review": True}, [],
         "Old Q1 review superseded by current review"),
        ("stale_and_unreviewed", "multi_issue", {"review_date": STALE_REVIEW, "unreviewed": 2},
         ["STALE", "CONTRADICTION"], "Old review and unreviewed accounts"),
        ("unsourced_unapproved", "multi_issue", {"no_source": ("review",), "approver": "blank_all"},
         ["PROVENANCE_GAP", "INCOMPLETE"], "No source and no approver"),
    ],
    "VUL-01": [
        ("clean", "clean", {}, [], "Current scan, full coverage, matching inventory"),
        ("clean_pdf", "robustness", {"fmt_": "pdf"}, [], "Scan summary as PDF"),
        ("clean_docx", "robustness", {"fmt_": "docx"}, [], "Scan summary as Word"),
        ("clean_slash_counts", "robustness", {"count_style": "slash"}, [], "Coverage written as 40/40"),
        ("weekly_scans", "false_positive_challenge", {"title": "Weekly"}, [], "More frequent than required"),
        ("stale_scan", "freshness", {"scan_date": date(2026, 7, 29)}, ["STALE"], "July scan assessed in November"),
        ("partial_coverage", "completeness", {"coverage": "partial"}, ["INCOMPLETE"], "Not all assets scanned"),
        ("missing_assets_field", "completeness", {"drop_field": "assets_scanned"}, ["INCOMPLETE"],
         "Coverage figure absent"),
        ("inventory_mismatch", "consistency", {"inventory_extra": 6}, ["CONTRADICTION"],
         "Inventory larger than stated population"),
        ("quarterly_scans", "consistency", {"title": "Quarterly"}, ["CONTRADICTION"],
         "States quarterly scanning for a monthly control"),
        ("wrong_document", "relevance", {"weak": True}, ["WEAK_RELEVANCE", "INCOMPLETE", "STALE"],
         "Training summary linked as scan report (v1.1 erratum: substitute is also outside the 31-day window)"),
        ("no_source", "provenance", {"no_source": ("scan",)}, ["PROVENANCE_GAP"], "Scan source unknown"),
        ("tampered_scan", "integrity", {"tamper": "scan"}, ["INTEGRITY_MISMATCH"], "Changed after ingestion"),
        ("ambiguous_scan_date", "ambiguity", {"ambiguous": True}, ["MANUAL_REVIEW"], "Date like 10/09/2026"),
        ("stale_partial", "multi_issue", {"scan_date": date(2026, 7, 29), "coverage": "partial"},
         ["STALE", "INCOMPLETE"], "Old and partial scan"),
    ],
    "BAK-01": [
        ("clean", "clean", {}, [], "Recent jobs and signed-off restore test"),
        ("clean_docx", "robustness", {"restore_fmt": "docx"}, [], "Restore record as Word"),
        ("daily_backups_text", "false_positive_challenge", {"daily_text": True}, [],
         "'Backups run daily' must not be read as a restore frequency conflict"),
        ("stale_restore_test", "freshness", {"test_date": date(2026, 2, 17)}, ["STALE"], "Restore test 8 months old"),
        ("stale_jobs", "freshness", {"job_month": (2026, 3)}, ["STALE"], "Backup report from March"),
        ("restore_unapproved", "completeness", {"drop_approver": True}, ["INCOMPLETE"], "No approver"),
        ("blank_job_status", "completeness", {"blank_status": True}, ["INCOMPLETE"], "Some job statuses blank"),
        ("restore_missing", "completeness", {"drop_restore": True}, ["INCOMPLETE"], "No restore test"),
        ("annual_restore", "consistency", {"freq_text": "Restore tests are performed annually."},
         ["CONTRADICTION"], "Annual restore tests for a six-monthly control"),
        ("wrong_document", "relevance", {"weak": True}, ["WEAK_RELEVANCE", "INCOMPLETE", "STALE"],
         "Awareness policy linked as restore test (v1.1 erratum: substitute is also outside the 183-day window)"),
        ("no_source", "provenance", {"no_source": ("restore",)}, ["PROVENANCE_GAP"], "Restore test source unknown"),
        ("tampered_jobs", "integrity", {"tamper": "jobs"}, ["INTEGRITY_MISMATCH"], "Changed after ingestion"),
        ("ambiguous_test_date", "ambiguity", {"ambiguous": True}, ["MANUAL_REVIEW"], "Date like 03/04/2026"),
        ("ambiguous_unsourced", "multi_issue", {"ambiguous": True, "no_source": ("restore",)},
         ["MANUAL_REVIEW", "PROVENANCE_GAP"], "Ambiguous date and unknown source"),
    ],
    "TRN-01": [
        ("clean", "clean", {}, [], "All staff completed this year"),
        ("clean_textual_dates", "robustness", {"date_style": "dmy_text"}, [], "Dates like '14 Mar 2026'"),
        ("leavers_in_lms", "false_positive_challenge", {"leavers": 2}, [],
         "LMS includes leavers absent from headcount"),
        ("stale_completions", "freshness", {"completion_window": (date(2025, 6, 13), date(2025, 9, 28))},
         ["STALE"], "Completions from last year"),
        ("staff_not_trained", "completeness", {"missing": 2}, ["INCOMPLETE"], "Headcount staff missing"),
        ("blank_completion_dates", "completeness", {"blank_dates": True}, ["INCOMPLETE"], "Some dates blank"),
        ("status_missing", "completeness", {"drop_status": True}, ["INCOMPLETE"], "No status column"),
        ("wrong_document", "relevance", {"weak": True}, ["WEAK_RELEVANCE", "INCOMPLETE"],
         "Backup report linked as training completion"),
        ("no_source", "provenance", {"no_source": ("lms",)}, ["PROVENANCE_GAP"], "LMS export source unknown"),
        ("tampered_lms", "integrity", {"tamper": "lms"}, ["INTEGRITY_MISMATCH"], "Changed after ingestion"),
        ("ambiguous_dates", "ambiguity", {"ambiguous": True}, ["MANUAL_REVIEW"], "All dates like 05/06/2026"),
        ("stale_and_missing", "multi_issue",
         {"completion_window": (date(2025, 6, 13), date(2025, 9, 28)), "missing": 3},
         ["STALE", "INCOMPLETE"], "Old completions and untrained staff"),
    ],
}
BUILDERS: Dict[str, Callable] = {"PAM-01": pam, "VUL-01": vul, "BAK-01": bak, "TRN-01": trn}


def main() -> None:
    import argparse
    global OUT, SEEDS
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=list(SEEDS))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--perturb", action="store_true", help="apply stress rewordings to CSV/TXT evidence")
    args = ap.parse_args()
    OUT, SEEDS = Path(args.out), tuple(args.seeds)
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "cases").mkdir(parents=True)
    labels = []
    for control_id, scenarios in SCENARIOS.items():
        for variant, family, kwargs, expected, rationale in scenarios:
            for seed in SEEDS:
                rng = random.Random(f"{control_id}-{variant}-{seed}")
                kw = {k: (v(rng) if callable(v) else v) for k, v in kwargs.items()}
                case = BUILDERS[control_id](rng, **kw)
                case_id = f"{control_id}__{variant}__s{seed}"
                d = OUT / "cases" / case_id
                d.mkdir()
                for name, blob in case.blobs.items():
                    (d / name).write_bytes(perturb(name, blob, rng) if args.perturb else blob)
                (d / "case.json").write_text(json.dumps({
                    "case_id": case_id, "control_id": control_id, "as_of": AS_OF.isoformat(),
                    "evidence": case.files}, indent=2))
                labels.append({"case_id": case_id, "control_id": control_id, "family": family,
                               "variant": variant, "expected_issues": ";".join(sorted(expected)),
                               "rationale": rationale, "labeller": "scenario-design",
                               "dataset_version": DATASET_VERSION + ("-stress" if args.perturb else "")})
    with open(OUT / "labels.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(labels[0]))
        w.writeheader()
        w.writerows(labels)
    fams = {}
    for l in labels:
        fams[l["family"]] = fams.get(l["family"], 0) + 1
    print(f"{len(labels)} cases written to {OUT}")
    print("by family:", dict(sorted(fams.items())))


if __name__ == "__main__":
    main()
