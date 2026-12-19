"""Run the evaluation.
Usage:  .venv/bin/python scripts/run_evaluation.py [--dataset dataset] [--out reports/evaluation/dev]"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from trust_engine.evaluation import evaluate  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--dataset", default=str(ROOT / "dataset"))
ap.add_argument("--out", default=str(ROOT / "reports" / "evaluation" / "dev"))
a = ap.parse_args()
res = evaluate(Path(a.dataset), Path(a.out))
for name, m in res["systems"].items():
    print(f"{name:18} microF1={m['micro']['f1']:.3f} macroF1={m['macro_f1']:.3f} "
          f"exact={m['exact_match_rate']:.3f} cleanFP={m['false_positive_rate_clean']}")
print(f"full-system errors: {len(res['full_system_errors'])}  {res['error_counts']}")
