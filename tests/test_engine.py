from datetime import date

from conftest import make_item
from trust_engine.baseline import baseline_predict
from trust_engine.engine.core import run_engine
from trust_engine.engine.model import EngineConfig

AS_OF = date(2026, 11, 1)
REVIEW = """account,role,system,reviewer,approver,review_date,decision
adm.a,Domain Admin,AD,R. Patel,L. Okafor,{d},retain
adm.b,Domain Admin,AD,R. Patel,L. Okafor,{d},{dec}
"""
EXPORT = """account,role,system,status,last_login
adm.a,Domain Admin,AD,active,2026-10-30
adm.b,Domain Admin,AD,{b_status},2026-10-29
{extra}"""
POLICY = """Access Control Policy
Version: 2.1
Owner: IT Security Manager
Approval date: 2026-01-14

Privileged accounts must be reviewed {freq} by the system owner.

Standard user | Annually
"""


def pam(review_date="2026-09-26", dec="retain", b_status="active", extra="", freq="quarterly", **kw):
    return [make_item("review.csv", REVIEW.format(d=review_date, dec=dec), "access_review", **kw),
            make_item("export.csv", EXPORT.format(b_status=b_status, extra=extra), "account_export"),
            make_item("policy.txt", POLICY.format(freq=freq), "policy")]


def issues(control, items, cats, config=None):
    out = run_engine(control, items, AS_OF, list(cats.values()), config)
    return {f.issue_type for f in out.findings if f.severity != "informational"}, out


def test_clean_pam_has_no_findings(catalogue):
    found, out = issues(catalogue["PAM-01"], pam(), catalogue)
    assert found == set(), [f.explanation for f in out.findings]
    assert out.triage_band == "Stronger evidence profile"


def test_policy_frequency_for_other_population_is_ignored(catalogue):
    # "Standard user | Annually" must not be read as a PAM frequency conflict.
    found, _ = issues(catalogue["PAM-01"], pam(), catalogue)
    assert "CONTRADICTION" not in found


def test_stale_review(catalogue):
    found, out = issues(catalogue["PAM-01"], pam(review_date="2026-03-28"), catalogue)
    assert found == {"STALE"}
    f = out.findings[0]
    assert f.sources[0].location == "row 2" and "2026-03-28" in f.explanation
    assert out.triage_band == "Needs review"


def test_superseded_old_review_is_not_stale(catalogue):
    items = pam() + [make_item("old.csv", REVIEW.format(d="2026-03-28", dec="retain"), "access_review")]
    assert "STALE" not in issues(catalogue["PAM-01"], items, catalogue)[0]


def test_blank_approver_is_critical(catalogue):
    items = pam()
    items[0] = make_item("review.csv", REVIEW.format(d="2026-09-26", dec="retain").replace("L. Okafor", ""),
                         "access_review")
    found, out = issues(catalogue["PAM-01"], items, catalogue)
    assert found == {"INCOMPLETE"} and out.triage_band == "Critical flag"


def test_critical_flag_scores_below_needs_review(catalogue):
    # "Lower score = review sooner": a critical control must never outscore one that only needs review.
    _, critical = issues(catalogue["PAM-01"], pam()[::2], catalogue)        # mandatory export missing
    _, review = issues(catalogue["PAM-01"], pam(review_date="2026-03-28"), catalogue)  # stale only
    assert critical.triage_band == "Critical flag" and review.triage_band == "Needs review"
    assert critical.triage_score <= 39 < review.triage_score


def test_missing_mandatory_evidence(catalogue):
    found, out = issues(catalogue["PAM-01"], pam()[::2], catalogue)  # drop the export
    assert "INCOMPLETE" in found and any(f.rule_id == "CP-01" for f in out.findings)


def test_unreviewed_active_account_cites_both_sides(catalogue):
    found, out = issues(catalogue["PAM-01"], pam(extra="adm.x,Global Admin,Entra,active,2026-10-31"), catalogue)
    assert found == {"CONTRADICTION"}
    f = next(f for f in out.findings if f.rule_id == "CS-01")
    assert "adm.x" in f.explanation and {s.filename for s in f.sources} == {"export.csv", "review.csv"}


def test_disabled_account_not_a_contradiction(catalogue):
    found, _ = issues(catalogue["PAM-01"], pam(extra="adm.x,Global Admin,Entra,disabled,2026-01-02"), catalogue)
    assert found == set()


def test_removal_not_actioned(catalogue):
    found, out = issues(catalogue["PAM-01"], pam(dec="remove"), catalogue)
    assert any(f.rule_id == "CS-04" for f in out.findings)


def test_policy_frequency_conflict(catalogue):
    found, _ = issues(catalogue["PAM-01"], pam(freq="annually"), catalogue)
    assert found == {"CONTRADICTION"}


def test_weak_relevance_suggestion(catalogue):
    items = pam()
    items[2] = make_item("awareness.txt", "Security Awareness Policy\nVersion: 1\nOwner: HR\n"
                         "Approval date: 2026-02-02\n\nAll staff complete annual phishing training.", "policy")
    found, out = issues(catalogue["PAM-01"], items, catalogue)
    assert found == {"WEAK_RELEVANCE"}
    f = out.findings[0]
    assert f.origin == "suggestion" and "TRN-01" in f.explanation


def test_provenance_and_integrity(catalogue):
    items = pam(source=None)
    items[1].integrity = "mismatch"
    found, out = issues(catalogue["PAM-01"], items, catalogue)
    assert {"PROVENANCE_GAP", "INTEGRITY_MISMATCH"} <= found and out.triage_band == "Critical flag"


def test_ambiguous_date_needs_manual_review(catalogue):
    found, _ = issues(catalogue["PAM-01"], pam(review_date="03/09/2026"), catalogue)
    assert found == {"MANUAL_REVIEW"}


def test_rules_only_config_skips_consistency(catalogue):
    items = pam(extra="adm.x,Global Admin,Entra,active,2026-10-31")
    assert "CONTRADICTION" not in issues(catalogue["PAM-01"], items, catalogue, EngineConfig.rules_only())[0]


def test_coverage_count(catalogue):
    scan = make_item("scan.txt", "Monthly Vulnerability Scan Summary\nScan date: 2026-10-28\n"
                     "Scope: production\nAssets scanned: 36 of 40", "scan_report")
    inv = make_item("inv.csv", "asset,owner,last_seen\n" + "\n".join(f"srv{i},ops,2026-10-30" for i in range(42)), "asset_inventory")
    found, _ = issues(catalogue["VUL-01"], [scan, inv], catalogue)
    assert found == {"INCOMPLETE", "CONTRADICTION"}


def test_every_finding_is_source_grounded(catalogue):
    items = pam(review_date="2026-03-28", extra="adm.x,Global Admin,Entra,active,2026-10-31", source=None)
    _, out = issues(catalogue["PAM-01"], items, catalogue)
    assert out.findings and all(f.sources and f.explanation and f.recommended_action for f in out.findings)


def test_baseline_misses_contradictions_and_reads_month_first(catalogue):
    items = pam(extra="adm.x,Global Admin,Entra,active,2026-10-31")
    assert "CONTRADICTION" not in baseline_predict(catalogue["PAM-01"], items, AS_OF)
    # 03/09/2026 read month-first = 9 March -> baseline calls it stale
    assert "STALE" in baseline_predict(catalogue["PAM-01"], pam(review_date="03/09/2026"), AS_OF)
