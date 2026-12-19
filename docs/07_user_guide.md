# User Guide

## Install and start
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app/streamlit_app.py
```
Open http://localhost:8501. The app only listens on your own machine.

To load the demo evidence: `.venv/bin/python scripts/seed_demo.py`. To start fresh: delete the `data/` folder.

## Workflow
1. **Set your name** in the sidebar. Every action is logged under it.
2. **Upload evidence** (*Upload evidence*). Enter the **source system** (e.g. "Okta admin export"); leaving it
   blank raises a provenance gap. Rejected files show the reason. A duplicate upload points to the existing
   artefact.
3. **Inspect and link** (*Evidence library*). Check the detected document date and *how* it was found (e.g.
   "labelled 'review date' at row 2"). Ambiguous dates are listed and not interpreted. Link the artefact to a
   control, choose which **evidence requirement** it satisfies, and give a reason. Set a link to *rejected* to
   exclude it from assessments.
4. **Assess** (*Assess & review* or *Dashboard*). Pick the assessment date. You'll see:
   - **Triage band and score:** for prioritising review work only.
   - **Dimension scores:** freshness, relevance, completeness, consistency, provenance.
   - **Uncertainty:** high if anything needs manual review; medium if a date was inferred.
   - **Caveats:** checks that couldn't run (e.g. reconciliation needs CSV evidence).
5. **Review each finding.** Read the explanation and the cited rows or passages, then:
   - **Confirm:** the issue is real.
   - **Dismiss:** not an issue in context (e.g. counts differ because scopes differ).
   - **Override:** real, but at a different severity.

   A reason is always required. Decisions carry over to later assessments while the evidence and the issue stay the
   same. If either changes, the finding comes back as *open*.
6. **Export** (*Reports*). The Markdown report and findings CSV keep confirmed issues, findings awaiting judgement,
   similarity-based suggestions and dismissals in separate sections.

## Severity meanings
| Severity | Meaning |
|---|---|
| 🟥 critical | Potential material issue: mandatory evidence missing, approval missing, or integrity broken. Forces the *Critical flag* band and caps the score at 39 |
| 🟧 high_priority | Significant gap on mandatory evidence; caps the band at *Needs review* and the score at 79 |
| 🟨 needs_review | Worth checking; may have a benign explanation |
| ⬜ informational | Context only; doesn't affect the score |

## Configuring controls
Edit `config/controls.yaml` and restart the app.
- `review_frequency_days`: the default freshness window.
- `evidence_requirements[].max_age_days`: per-type window (e.g. 366 for policies).
- `required_fields` and `mandatory`: drive completeness checks.
- `consistency_checks`: `reconciliation` (reference list vs reviewed lists) or `coverage_count` ("N of M" vs
  inventory).

Field synonyms live in `config/evidence_fields.yaml`. If your exports use different column names (e.g.
"Authoriser"), add them there. Otherwise the engine will report the field as missing.

## Limitations to keep in mind
- Scanned or image-only PDFs can't be read; they're flagged for manual review.
- The engine assesses evidence quality. It never concludes that a control is effective or compliant.
