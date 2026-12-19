# Dissertation Outline (Week 12)

A chapter plan that points to where each chapter's evidence lives in this repository. The writing, literature review
and critical discussion are in progress.

| Chapter | Content | Source material in repo |
|---|---|---|
| 1. Introduction | Problem, motivation, aim, RQs, contributions, scope | `docs/01_project_charter.md` |
| 2. Background & literature review | Audit evidence quality, information quality, continuous auditing, GRC automation, explainable decision support, NLP relevance and contradiction, provenance | `docs/02_literature_review_plan.md` (your matrix) |
| 3. Requirements | Users, FRs, NFRs, issue taxonomy | `docs/03_requirements_traceability.md`, `config/issue_taxonomy.yaml` |
| 4. Design | Architecture, check order, trust model and scoring, data model, design decisions, threat model | `docs/04_architecture.md`, `docs/04b_threat_model.md`, `engine/scoring.py` |
| 5. Implementation | Ingestion and location-preserving extraction; date handling and ambiguity; rules; consistency checks and false-positive guards; relevance; reviewer workflow and decision carry-over; audit trail | `src/trust_engine/**`, `tests/` (52 tests) |
| 6. Dataset & evaluation method | Scenario families, rubric, dev/holdout/stress split, baseline, metrics, threats to validity | `docs/05_labelling_guide.md`, `scripts/build_dataset.py`, `src/trust_engine/evaluation.py` |
| 7. Results | Headline table, per-type table, ablation, stress results | `docs/06_evaluation_report.md`, `reports/evaluation/*` |
| 8. Discussion | RQ answers; why holdout is optimistic; vocabulary brittleness; NLP precision trade-off; the score as a triage aid | `docs/06_evaluation_report.md` §4–6 |
| 9. Ethics, security & limitations | Synthetic data, no external AI, hash ≠ authenticity, absence ≠ failure, human accountability | `docs/04b_threat_model.md`, README |
| 10. Conclusion & future work | Unknown-field → manual review, confirmed column mapping, embeddings, user study, real evidence | `docs/06_evaluation_report.md` §6–7 |
| Appendices | User guide, demo script, control catalogue, sample findings, test list | `docs/07_user_guide.md`, `docs/08_demo_script.md`, `config/` |

## Figures to produce
1. Architecture layers (Mermaid in `04_architecture.md`; export as an image)
2. Data-flow sequence diagram
3. ER diagram
4. Screenshot: assessment with findings and source excerpts
5. Bar chart: macro-F1 by system × dataset (holdout vs stress)
6. Stress error breakdown by unrecognised header
