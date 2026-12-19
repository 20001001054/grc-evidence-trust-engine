# GRC Evidence Trust Engine

An explainable prototype that checks whether cybersecurity audit evidence is **current, relevant, complete,
consistent and traceable** for an ISO/IEC 27001:2022 control claim. Each problem it flags comes with a reason and the
exact file location it came from. A human reviewer always makes the final call. **It never certifies
compliance.**

![Control dashboard](docs/images/dashboard.png)

## What it does
- **Ingests** PDF, DOCX, CSV and TXT safely: checks extension and file signature, caps size at 10 MB, rejects
  macros, stores a SHA-256 hash and a read-only original, and extracts text with page, paragraph and row
  references.
- **Understands dates** cautiously: labelled document dates, coverage periods and quarters. Ambiguous dates like
  `03/04/2026` are flagged, never guessed.
- **Checks evidence** against 8 curated controls, using 7 issue types and stable rule IDs:
  stale · incomplete · contradiction · weak relevance · provenance gap · integrity mismatch · manual review.
- **Cross-checks records:** accounts active in an export but missing from every review, removals that never
  happened, stated "N of M" coverage vs the inventory, and documented frequencies weaker than the control requires.
  It also screens out common false alarms such as disabled accounts, split reviews and superseded reviews.
- **Suggests relevance problems** with local TF-IDF ("this looks more like TRN-01"). No evidence leaves the
  machine.
- **Scores transparently:** five dimension scores, a triage band, critical flags, an uncertainty level and caveats.
- **Records reviewer decisions:** confirm, dismiss or override, each with a mandatory reason. Decisions carry
  forward across re-assessments, and everything goes into an append-only audit trail.
- **Exports reports** that keep confirmed issues, findings awaiting judgement and suggestions separate.
- **Evaluates itself** against a keyword + date baseline on 3 × 136 labelled synthetic cases, covering 4 of the 8
  controls (PAM-01, VUL-01, BAK-01, TRN-01). The other 4 controls are implemented but not yet evaluated.

## Quick start
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app/streamlit_app.py   # http://localhost:8501
```
On first start with an empty database, the app loads the synthetic sample evidence and assesses it, so the
dashboard is never blank. Set `TRUST_ENGINE_AUTOSEED=0` to start empty instead.

Tests: `.venv/bin/python -m pytest -q` (52 tests). Exact versions used for the reported results: `requirements-lock.txt`.
Evaluation: see `docs/06_evaluation_report.md` §8.

## Deploying
The app is a long-running Streamlit server, so it needs a host that keeps a process running. Serverless hosts
such as Vercel won't work. On **Streamlit Community Cloud**, deploy this repo with branch `main` and main file
`app/streamlit_app.py`. Uploaded files and decisions are lost when the host restarts, which is fine for a demo:
use synthetic evidence only.

## Results at a glance
The **stress** set is the realistic estimate: new seeds, plus column headers and labels reworded in ways the
engine was not built for.

| Dataset | Baseline macro-F1 | Engine macro-F1 | Baseline clean-case FP rate | Engine clean-case FP rate |
|---|---|---|---|---|
| **stress** (reworded headers and labels) | 0.15 | **0.83** | 67% | 71% |
| holdout (new seeds, same templates) | 0.15 | 1.00 | 62% | 0% |

- The engine finds far more real problems than the baseline. The baseline cannot detect contradictions,
  provenance gaps, tampering or ambiguous dates at all.
- **Main limitation:** when the engine doesn't recognise a field name (for example `Authoriser` instead of
  `Approver`), it reports the field as missing. That is why its false-alarm rate on clean stress cases is high.
- The holdout score is optimistic: those cases come from the same templates used during development.
- All data is synthetic, and only 4 of the 8 controls are evaluated.

See the [evaluation report](docs/06_evaluation_report.md).

## Documentation
| Week | Document |
|---|---|
| 1 | [Project charter](docs/01_project_charter.md) |
| 2 | [Literature review plan and matrix](docs/02_literature_review_plan.md) |
| 3 | [Requirements and traceability](docs/03_requirements_traceability.md) |
| 4 | [Architecture](docs/04_architecture.md) · [Threat model](docs/04b_threat_model.md) |
| 3, 10 | [Dataset and labelling guide](docs/05_labelling_guide.md) |
| 11 | [Evaluation report](docs/06_evaluation_report.md) |
| 12 | [User guide](docs/07_user_guide.md) · [Demo script](docs/08_demo_script.md) · [Dissertation outline](docs/09_dissertation_outline.md) |

## Layout
```
app/streamlit_app.py            reviewer UI (dashboard, upload, library, assess & review, reports, evaluation, audit)
config/                         controls, issue taxonomy & weights, field synonyms (all versioned)
src/trust_engine/
  ingestion/                    validation, extraction with locations, date detection, ingest service
  engine/                       model, fields, rules, consistency, relevance, scoring, core, runner
  baseline.py                   comparison baseline
  evaluation.py                 evaluation harness and metrics
  reporting.py                  Markdown/CSV report export
  db.py, audit.py, controls.py  storage, append-only audit trail, catalogue and links
scripts/                        make_samples, seed_demo, build_dataset, run_evaluation
samples/                        storyboard evidence
dataset*/                       labelled evaluation sets (inputs separate from labels.csv)
reports/evaluation/             results per run
tests/                          pytest suite
docs/                           project documentation
```

## Principles and limitations
- The triage score orders review work. Lower means review sooner; any critical flag caps it at 39.
- A matching hash shows the file hasn't changed since upload. It does **not** show the document is authentic.
- Absence of evidence is reported as a gap. It is not proof that the control failed.
- Triage weights and thresholds are provisional design choices, not industry standards.
- Synthetic data only. Control summaries are the author's own; verify every mapping against a licensed copy of
  ISO/IEC 27001:2022.

## License
Released under the MIT License. See [LICENSE](LICENSE).
