# Dataset and Labelling Guide

*Weeks 3 and 10 deliverable.*

## Dataset
- Generator: `scripts/build_dataset.py`. It is deterministic: a seed gives the same files every time.
- **dev**: `dataset/`, seeds 1–2, 136 cases. Used during development.
- **holdout**: `dataset_holdout/`, seeds 3–4, 136 cases. Not used for tuning.
- **stress**: `dataset_stress/`, seeds 5–6 with header and label rewordings, 136 cases. Not used for tuning.
- 4 controls (PAM-01, VUL-01, BAK-01, TRN-01) × 68 scenario variants × 2 seeds.
- Formats: CSV, TXT, DOCX, PDF (including an image-only PDF).
- Inputs (`cases/<id>/case.json` + files) are stored apart from labels (`labels.csv`).

| Family | Cases per set | Purpose |
|---|---|---|
| clean | 8 | Valid evidence; nothing should be flagged |
| robustness | 22 | Valid evidence in other formats and date styles |
| false_positive_challenge | 12 | Looks wrong to a naive check but is valid (disabled accounts, split reviews, superseded review, more-frequent schedules, frequencies for other populations, leavers) |
| freshness / completeness / consistency / relevance / provenance / integrity / ambiguity | 12 / 24 / 12 / 8 / 10 / 8 / 10 | A single planted issue type |
| multi_issue | 10 | Two planted issue types |

## Labelling rubric
A case is labelled with the **set of issue types a competent auditor should raise** for the control, given the
linked evidence and the as-of date (2026-11-01). Informational notes are not labels.

| Label | Apply when |
|---|---|
| STALE | The *newest* artefact of a required evidence type speaks for a date outside that type's window (the control's review frequency, or `max_age_days` for policies and reference lists). |
| INCOMPLETE | A mandatory evidence type is missing; a required field is absent or blank; coverage is partial; or a reference population (e.g. HR headcount) isn't covered where the control defines that as completeness. |
| CONTRADICTION | Two sources disagree (an active record not in any review; a removal not actioned; a stated count different from the inventory), or the documented frequency is weaker than the control requires. |
| WEAK_RELEVANCE | The linked artefact doesn't address the control's subject. |
| PROVENANCE_GAP | The artefact's source system is unrecorded, or it has no identifiable date or period. |
| INTEGRITY_MISMATCH | The stored bytes changed after ingestion. |
| MANUAL_REVIEW | The engine can't safely decide: an ambiguous date (both dd/mm and mm/dd are valid), unreadable or image-only content, or a future date. |

**Not labelled:** a difference fully explained by context. Examples: export rows that are `disabled`; accounts
covered by a second linked review; an older review superseded by a current one; "Standard user | Annually" in a
privileged-access policy; LMS records for leavers who aren't in the headcount.

## Errata (dataset v1.1.0)
Rubric errors found while analysing the first evaluation run, corrected *by the rubric above*, not to match
system output:

| Variant | v1.0.0 label | v1.1.0 label | Why |
|---|---|---|---|
| VUL-01 `wrong_document` | WEAK_RELEVANCE, INCOMPLETE | + STALE | The substitute document (approved 2026-02-02) is also outside the 31-day scan window; by the STALE rule it is stale. |
| BAK-01 `wrong_document` | WEAK_RELEVANCE, INCOMPLETE | + STALE | Same, against the 183-day restore-test window. |

## Threats to validity (state these in the dissertation)
- **Same author:** one person designed both the scenarios and the engine, so the clean and planted cases reflect
  that person's idea of the problem. This is the main reason dev and holdout scores are perfect.
- **Template sameness:** holdout uses the same templates with new random content, so it tests stability, not
  generalisation. The **stress set** is the better estimate of real-world behaviour.
- **No second labeller yet.** Recommended: have a second person label a random 20% subset blind (only the
  evidence files and the rubric), then report Cohen's kappa.
- **Synthetic only.** Real evidence is messier: scanned PDFs, screenshots, free-form emails.
