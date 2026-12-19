"""Generate the demo storyboard's synthetic evidence (roadmap section 17).

All people, accounts and systems are fictional.
Usage:  .venv/bin/python scripts/make_samples.py
"""
from __future__ import annotations

from pathlib import Path

import docx

OUT = Path(__file__).resolve().parents[1] / "samples"


def write(name: str, text: str) -> None:
    (OUT / name).write_text(text.strip() + "\n", encoding="utf-8")


def main() -> None:
    OUT.mkdir(exist_ok=True)

    # PAM-01: stale quarterly review (Q1 2026) -- expected issue: STALE
    write("pam_access_review_2026Q1.csv", """
account,role,system,reviewer,approver,review_date,decision
adm.jsmith,Domain Admin,AD,R. Patel,L. Okafor,2026-03-28,retain
adm.kwong,Domain Admin,AD,R. Patel,L. Okafor,2026-03-28,retain
svc.backup,Backup Operator,AD,R. Patel,L. Okafor,2026-03-28,retain
adm.tlee,Global Admin,Entra ID,R. Patel,L. Okafor,2026-03-28,remove
""")

    # PAM-01: current export; adm.mgarcia never appears in the review -- CONTRADICTION
    write("privileged_accounts_export_2026-11-01.csv", """
account,role,system,status,last_login
adm.jsmith,Domain Admin,AD,active,2026-10-30
adm.kwong,Domain Admin,AD,active,2026-10-29
svc.backup,Backup Operator,AD,active,2026-11-01
adm.mgarcia,Global Admin,Entra ID,active,2026-10-31
""")

    # PAM-01: incomplete review -- approver column empty -- INCOMPLETE
    write("pam_access_review_2026Q3_unapproved.csv", """
account,role,system,reviewer,approver,review_date,decision
adm.jsmith,Domain Admin,AD,R. Patel,,2026-09-26,retain
adm.kwong,Domain Admin,AD,R. Patel,,2026-09-26,retain
adm.mgarcia,Global Admin,Entra ID,R. Patel,,2026-09-26,retain
""")

    # Policy (DOCX) stating quarterly reviews
    d = docx.Document()
    d.core_properties.author = "L. Okafor"
    d.core_properties.title = "Access Control Policy"
    d.add_heading("Access Control Policy", 0)
    d.add_paragraph("Version: 2.1")
    d.add_paragraph("Owner: IT Security Manager")
    d.add_paragraph("Approval date: 14 January 2026")
    d.add_paragraph(
        "Privileged accounts must be reviewed at least quarterly by the system owner. "
        "The review must be approved by the IT Security Manager and inappropriate access "
        "removed within five working days."
    )
    t = d.add_table(rows=3, cols=2)
    for r, (k, v) in enumerate([("Account class", "Review frequency"),
                                ("Privileged", "Quarterly"), ("Standard user", "Annually")]):
        t.rows[r].cells[0].text, t.rows[r].cells[1].text = k, v
    d.save(OUT / "access_control_policy_v2.1.docx")

    # Weak relevance for PAM-01
    write("security_awareness_policy.txt", """
Security Awareness Policy
Version: 1.4
Approval date: 2026-02-02

All staff must complete annual security awareness training, including phishing
recognition and reporting procedures.

Completion is tracked in the learning management system.
""")

    # BAK-01: ambiguous date format -- MANUAL_REVIEW
    write("restore_test_record.txt", """
Restore Test Record
System: Finance file server (FS-02)
Test date: 03/04/2026
Result: Successful restore of 3 sampled folders
Approver: D. Mensah
""")

    # VUL-01: clean, current scan summary with a stated period
    write("vulnerability_scan_summary_oct2026.txt", """
Monthly Vulnerability Scan Summary
Report date: 2026-10-31
Period: 2026-10-01 to 2026-10-31
Scope: All production servers (asset inventory v2026.10)
Assets scanned: 142 of 142
Critical findings: 2 (tracked in remediation tracker)
""")
    print(f"Wrote samples to {OUT}")


if __name__ == "__main__":
    main()
