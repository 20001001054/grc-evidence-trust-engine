"""Evaluation harness (roadmap section 12, Weeks 10-11).

Every case goes through the real pipeline: validation, hashing, extraction,
date detection, linking, optional post-ingestion tampering, then the engine.
Systems compared:
  baseline            file exists + keyword + date threshold
  rules_only          freshness, completeness, provenance/integrity
  rules+consistency   adds cross-evidence checks
  full                adds TF-IDF relevance suggestions
"""
from __future__ import annotations

import csv
import json
import os
import stat
import tempfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Dict, List, Set

from sklearn.metrics import precision_recall_fscore_support
from sklearn.preprocessing import MultiLabelBinarizer

from . import controls, db, settings
from .baseline import baseline_predict
from .engine.core import run_engine
from .engine.model import ISSUE_TYPES, EngineConfig
from .engine.runner import load_items
from .ingestion.service import ingest

SYSTEMS = {
    "baseline": None,
    "rules_only": EngineConfig.rules_only(),
    "rules+consistency": EngineConfig(relevance=False),
    "full": EngineConfig(),
}


def load_labels(dataset_dir: Path) -> List[Dict[str, str]]:
    with open(dataset_dir / "labels.csv", newline="") as fh:
        return list(csv.DictReader(fh))


def run_case(case_dir: Path, workdir: Path) -> Dict[str, object]:
    spec = json.loads((case_dir / "case.json").read_text())
    conn = db.connect(workdir / "eval.db")
    db.init_db(conn)
    controls.sync_catalogue(conn)
    store = workdir / "store"
    for ev in spec["evidence"]:
        res = ingest(conn, ev["file"], (case_dir / ev["file"]).read_bytes(), "evaluator",
                     source=ev["source"], store=store)
        link = controls.link_evidence(conn, spec["control_id"], res.evidence_id, "dataset link", "evaluator",
                                      ev["evidence_type"])
        controls.set_link_status(conn, link, "accepted", "evaluator")
        if ev.get("tamper"):
            path = Path(conn.execute("SELECT stored_path FROM evidence_artifact WHERE evidence_id = ?",
                                     (res.evidence_id,)).fetchone()[0])
            os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
            with open(path, "ab") as fh:
                fh.write(b"\n")  # a one-byte change is enough to break the hash
    as_of = date.fromisoformat(spec["as_of"])
    control = controls.get_control(conn, spec["control_id"])["spec"]
    all_specs = [c["spec"] for c in controls.list_controls(conn)]
    items = load_items(conn, spec["control_id"])
    conn.close()

    out: Dict[str, object] = {}
    for name, cfg in SYSTEMS.items():
        if cfg is None:
            out[name] = {"issues": sorted(baseline_predict(control, items, as_of)), "findings": []}
            continue
        outcome = run_engine(control, items, as_of, all_specs, cfg)
        active = [f for f in outcome.findings if f.severity != "informational"]
        out[name] = {
            "issues": sorted({f.issue_type for f in active}),
            "findings": [{"issue_type": f.issue_type, "rule_id": f.rule_id, "severity": f.severity,
                          "origin": f.origin, "explanation": f.explanation,
                          "grounded": bool(f.sources) and all(s.location for s in f.sources)}
                         for f in outcome.findings],
            "band": outcome.triage_band, "score": outcome.triage_score,
        }
    return out


def metrics(expected: List[Set[str]], predicted: List[Set[str]]) -> Dict[str, object]:
    mlb = MultiLabelBinarizer(classes=ISSUE_TYPES)
    y_true, y_pred = mlb.fit_transform(expected), mlb.transform(predicted)
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, zero_division=0)
    per_type = {t: {"precision": round(float(p[i]), 3), "recall": round(float(r[i]), 3),
                    "f1": round(float(f[i]), 3), "support": int(s[i]),
                    "predicted": int(y_pred[:, i].sum())} for i, t in enumerate(ISSUE_TYPES)}
    mp, mr, mf, _ = precision_recall_fscore_support(y_true, y_pred, average="micro", zero_division=0)
    # Macro over issue types that occur in the labels, so absent types do not distort the mean.
    present = [t for t in ISSUE_TYPES if per_type[t]["support"] > 0]
    macro_f1 = sum(per_type[t]["f1"] for t in present) / len(present)
    clean = [i for i, e in enumerate(expected) if not e]
    fp_clean = sum(1 for i in clean if predicted[i])
    exact = sum(1 for e, pr in zip(expected, predicted) if e == pr)
    return {"per_issue_type": per_type,
            "micro": {"precision": round(float(mp), 3), "recall": round(float(mr), 3), "f1": round(float(mf), 3)},
            "macro_f1": round(macro_f1, 3),
            "clean_cases": len(clean), "clean_cases_flagged": fp_clean,
            "false_positive_rate_clean": round(fp_clean / len(clean), 3) if clean else None,
            "exact_match_rate": round(exact / len(expected), 3)}


def evaluate(dataset_dir: Path = settings.DATASET_DIR, out_dir: Path = settings.REPORTS_DIR / "evaluation") -> Dict:
    labels = load_labels(dataset_dir)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for k, lab in enumerate(labels):
            work = Path(tmp) / f"c{k}"
            work.mkdir()
            rows.append((lab, run_case(dataset_dir / "cases" / lab["case_id"], work)))

    expected = [set(filter(None, lab["expected_issues"].split(";"))) for lab, _ in rows]
    results = {"dataset_version": labels[0]["dataset_version"], "cases": len(rows),
               "rule_version": settings.RULE_VERSION, "model_version": settings.MODEL_VERSION, "systems": {}}
    for name in SYSTEMS:
        predicted = [set(r[name]["issues"]) for _, r in rows]
        m = metrics(expected, predicted)
        fam = defaultdict(lambda: [0, 0])
        for (lab, _), e, pr in zip(rows, expected, predicted):
            fam[lab["family"]][0] += int(e == pr)
            fam[lab["family"]][1] += 1
        m["exact_match_by_family"] = {f: f"{a}/{b}" for f, (a, b) in sorted(fam.items())}
        if name != "baseline":
            all_f = [f for _, r in rows for f in r[name]["findings"]]
            m["findings_total"] = len(all_f)
            m["source_grounding_rate"] = round(sum(f["grounded"] for f in all_f) / len(all_f), 3) if all_f else None
        results["systems"][name] = m

    # Error analysis for the full system
    errors = []
    for (lab, r), e in zip(rows, expected):
        pr = set(r["full"]["issues"])
        if pr != e:
            errors.append({"case_id": lab["case_id"], "family": lab["family"], "expected": sorted(e),
                           "predicted": sorted(pr), "false_positives": sorted(pr - e),
                           "false_negatives": sorted(e - pr),
                           "explanations": [f["explanation"][:240] for f in r["full"]["findings"]
                                            if f["issue_type"] in (pr - e)]})
    results["full_system_errors"] = errors
    results["error_counts"] = dict(Counter(t for err in errors for t in
                                           [f"FP:{x}" for x in err["false_positives"]] +
                                           [f"FN:{x}" for x in err["false_negatives"]]))

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps(results, indent=2))
    with open(out_dir / "predictions.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["case_id", "family", "expected"] + list(SYSTEMS))
        for (lab, r), e in zip(rows, expected):
            w.writerow([lab["case_id"], lab["family"], ";".join(sorted(e))] +
                       [";".join(r[s]["issues"]) for s in SYSTEMS])
    (out_dir / "summary.md").write_text(summary_markdown(results))
    return results


def summary_markdown(res: Dict) -> str:
    sys_names = list(res["systems"])
    L = [f"# Evaluation summary", "",
         f"Dataset v{res['dataset_version']} · {res['cases']} cases · {res['rule_version']} · {res['model_version']}",
         "", "## Overall", "",
         "| Metric | " + " | ".join(sys_names) + " |", "|---|" + "---|" * len(sys_names)]
    def row(label, fn):
        L.append(f"| {label} | " + " | ".join(str(fn(res["systems"][s])) for s in sys_names) + " |")
    row("Micro precision", lambda m: m["micro"]["precision"])
    row("Micro recall", lambda m: m["micro"]["recall"])
    row("Micro F1", lambda m: m["micro"]["f1"])
    row("Macro F1 (issue types)", lambda m: m["macro_f1"])
    row("Exact-match rate (cases)", lambda m: m["exact_match_rate"])
    row("False-positive rate on clean cases", lambda m: f"{m['false_positive_rate_clean']} "
        f"({m['clean_cases_flagged']}/{m['clean_cases']})")
    row("Source-grounding rate", lambda m: m.get("source_grounding_rate", "n/a"))
    L += ["", "## Per issue type (precision / recall / F1, support)", "",
          "| Issue type | Support | " + " | ".join(sys_names) + " |", "|---|---|" + "---|" * len(sys_names)]
    for t in ISSUE_TYPES:
        sup = res["systems"]["full"]["per_issue_type"][t]["support"]
        cells = []
        for s in sys_names:
            m = res["systems"][s]["per_issue_type"][t]
            cells.append(f"{m['precision']:.2f} / {m['recall']:.2f} / {m['f1']:.2f}")
        L.append(f"| {t} | {sup} | " + " | ".join(cells) + " |")
    L += ["", "## Exact match by scenario family", "",
          "| Family | " + " | ".join(sys_names) + " |", "|---|" + "---|" * len(sys_names)]
    for fam in res["systems"]["full"]["exact_match_by_family"]:
        L.append(f"| {fam} | " + " | ".join(res["systems"][s]["exact_match_by_family"][fam] for s in sys_names) + " |")
    L += ["", "## Full-system errors", ""]
    if not res["full_system_errors"]:
        L.append("None.")
    for e in res["full_system_errors"]:
        L.append(f"- `{e['case_id']}` ({e['family']}): expected {e['expected'] or 'none'}, "
                 f"predicted {e['predicted'] or 'none'}")
        for x in e["explanations"][:2]:
            L.append(f"  - {x}")
    return "\n".join(L) + "\n"
