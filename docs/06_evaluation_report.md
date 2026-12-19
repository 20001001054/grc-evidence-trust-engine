# Evaluation Report

*Week 11 deliverable. All numbers come from `reports/evaluation/<run>/results.json`. Regenerate them with the
commands in section 8. Run date: 2026-11-04.*

## 1. Method
- **Unit of evaluation:** a *case* is one control plus its linked evidence set, assessed as of 2026-11-01. The
  expected output is a set of issue types (multi-label). A system "predicts" an issue type if it raises at least
  one non-informational finding of that type.
- **Pipeline under test:** the full path a user's upload takes: validation → SHA-256 → extraction → date
  detection → link → (optional tampering of the stored file) → engine. Nothing is mocked.
- **Systems compared:**
  | System | What it does |
  |---|---|
  | `baseline` | File exists + contains a control keyword + first date in text (read month-first) is newer than the review window |
  | `rules_only` | Freshness, completeness, provenance and integrity rules |
  | `rules+consistency` | + cross-evidence consistency checks |
  | `full` | + TF-IDF relevance suggestions |
- **Metrics:** per-type precision, recall and F1 (scikit-learn), micro and macro averages (macro over issue types
  present), exact-match rate per case, false-positive rate on clean cases (clean = no expected issues, including
  robustness and false-positive-challenge cases; n = 42), and source-grounding rate (findings whose every source
  reference has a location ÷ all findings).
- **Datasets:** dev (tuning), holdout (new seeds, untouched) and stress (new seeds + reworded headers and labels,
  untouched). See `docs/05_labelling_guide.md`.
- **Coverage:** the datasets exercise 4 of the 8 catalogue controls (PAM-01, VUL-01, BAK-01, TRN-01). LOG-01,
  MON-01, VUL-02 and SUP-01 are implemented but not evaluated.

## 2. Headline results
| Run | System | Micro P | Micro R | Micro F1 | Macro F1 | Exact match | Clean FP rate |
|---|---|---|---|---|---|---|---|
| dev, first run (rules 1.0.0, labels 1.0.0) | baseline | 0.26 | 0.27 | 0.27 | 0.14 | 0.18 | 26/42 |
| | full | 0.80 | 1.00 | 0.89 | 0.90 | 0.79 | 6/42 |
| **holdout** (rules 1.1.0) | baseline | 0.30 | 0.30 | 0.30 | 0.15 | 0.19 | 26/42 (62%) |
| | rules_only | 1.00 | 0.74 | 0.85 | 0.70 | 0.78 | 0/42 |
| | rules+consistency | 1.00 | 0.93 | 0.96 | 0.86 | 0.94 | 0/42 |
| | full | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0/42 |
| **stress** (rules 1.1.0) | baseline | 0.29 | 0.31 | 0.30 | 0.15 | 0.18 | 28/42 (67%) |
| | rules_only | 0.56 | 0.75 | 0.64 | 0.64 | 0.38 | 30/42 |
| | rules+consistency | 0.60 | 0.91 | 0.73 | 0.78 | 0.45 | 30/42 |
| | full | 0.54 | 0.98 | 0.70 | 0.83 | 0.46 | 30/42 (71%) |

Source-grounding rate was **1.00 for every engine configuration in every run** (132 findings on holdout,
352 on stress).

**How to read these numbers.** The perfect holdout score does **not** mean the engine is perfect. The holdout
cases come from the same templates as the dev cases, written by the same person who wrote the rules, so they mostly
show the engine is *stable* across names, sizes and dates. The **stress** results are the more realistic estimate.
Treat them as the headline in the dissertation.

## 3. Per issue type (stress set, precision / recall / F1)
| Issue type | Support | baseline | rules_only | rules+consistency | full |
|---|---|---|---|---|---|
| STALE | 22 | 0.31 / 1.00 / 0.47 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| INCOMPLETE | 36 | 0.71 / 0.14 / 0.23 | 0.30 / 0.83 / 0.44 | 0.34 / 1.00 / 0.51 | 0.34 / 1.00 / 0.51 |
| CONTRADICTION | 14 | 0 / 0 / 0 | 0 / 0 / 0 | 1.00 / 0.86 / 0.92 | 1.00 / 0.86 / 0.92 |
| WEAK_RELEVANCE | 8 | 0.19 / 1.00 / 0.32 | 0 / 0 / 0 | 0 / 0 / 0 | 0.24 / 1.00 / 0.39 |
| PROVENANCE_GAP | 14 | 0 / 0 / 0 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| INTEGRITY_MISMATCH | 8 | 0 / 0 / 0 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| MANUAL_REVIEW | 12 | 0 / 0 / 0 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |

## 4. Answers to the research questions
**RQ1: hybrid engine vs baseline.** On every dataset the engine beats the baseline on macro-F1
(holdout 1.00 vs 0.15; stress 0.83 vs 0.15) and on recall. The baseline can't represent contradiction, provenance,
integrity or ambiguity at all (F1 = 0). It flags 62% of clean cases, mainly by judging policies against the
control's quarterly window and by reading `03/09/2026` as 9 March. **Caveat:** under vocabulary stress the engine's
clean-case false-positive rate (71%) is *worse* than the baseline's (67%). The baseline's apparent advantage there
comes from checking almost nothing.

**RQ2: which dimensions matter.** The ablation on holdout (exact match 0.78 → 0.94 → 1.00) shows:
consistency checks are the only way to detect CONTRADICTION (0 → 14 of 14) and they complete multi-issue cases
(4/10 → 10/10). Relevance suggestions are the only way to detect WEAK_RELEVANCE (0/8 → 8/8). Freshness, provenance,
integrity and ambiguity are fully handled by the deterministic rules. On stress, the completeness dimension is the
weak point (INCOMPLETE precision 0.34).

**RQ3: does NLP help?** Yes for recall: WEAK_RELEVANCE recall goes from 0 to 1.0 on every set. The cost is
precision. In the first dev run the keyword+TF-IDF signal produced 24 false weak-relevance flags on backup job
exports, which never contain the word "backup". Adding a *structural-fit* rule (a CSV whose columns match its
evidence type is not flagged on keywords alone) removed them, but that rule depends on recognising column names,
so on stress precision fell back to 0.24. **Conclusion:** NLP-assisted relevance adds detections the rules can't
make, but needs reviewer confirmation. This supports labelling it a *suggestion* and keeping it separate from
deterministic findings.

**RQ4: robustness.** Performance holds under format changes the engine was built for: CSV, TXT, DOCX, PDF;
ISO, textual and unambiguous numeric dates (robustness family 22/22 on holdout). It **degrades sharply** under
unseen field vocabulary (stress robustness family 8/22). Ambiguous dates are handled safely in every set
(MANUAL_REVIEW P = R = 1.0), whereas the baseline silently misreads them.

**RQ5: explanation usefulness.** Every finding cites a file and location, plus a row or passage excerpt where one
exists. Whether this *speeds up* reviewers hasn't been measured. See section 7.

## 5. Error analysis
### 5.1 First dev run (rules 1.0.0): 28 errors
| Error | Count | Cause | Action taken |
|---|---|---|---|
| FP WEAK_RELEVANCE on `backup_job_report.csv` | 24 | System exports (`system, job_date, status`) contain no topic keyword | Added the structural-fit rule (rules 1.1.0) |
| FP STALE on `wrong_document` (VUL, BAK) | 4 | **Label error.** The substituted document really is outside the window | Labels corrected by rubric (dataset 1.1.0, see errata) |

These changes were made after looking at dev results only. Holdout and stress were generated and run once,
after the changes, and not used for tuning.

### 5.2 Stress set (rules 1.1.0): 74 cases with at least one error
"Fields reported missing" counts each false finding, so one case can contribute several.

| Fields reported missing (false INCOMPLETE) | Count | Unrecognised header that caused it |
|---|---|---|
| population | 38 | `Username` (an alias for *account* but not for *population*: an inconsistency in the alias list) |
| approver | 32 | `Authoriser`; text label `Authorised by:` |
| status | 30 | `Account State` |
| decision | 26 | `Reviewer Decision` |
| employee | 15 | `Staff ID` |
| job_date | 11 | `Job Run` |

Knock-on effects:
- 25 false WEAK_RELEVANCE flags, because an unrecognised column breaks structural fit (`backup_job_report.csv`,
  `hr_headcount.csv`).
- 2 false negatives (CONTRADICTION in `removal_not_actioned`): with the decision column named
  `Reviewer Decision`, the removal decision can't be read.
- A further 5 false INCOMPLETE findings (CS-01) on `hr_headcount.csv`: with the employee column named
  `Staff ID`, the headcount can't be matched against completions.

**Main lesson:** the deterministic checks are only as good as their field vocabulary, and an unrecognised field
currently becomes a confident "missing field" finding. That breaks the project's own "graceful uncertainty" rule.

## 6. Recommended improvements (future work, not applied, to keep stress untouched)
1. **Unknown-field → manual review:** if a required field isn't found *but* the file has unrecognised columns,
   raise MANUAL_REVIEW ("couldn't map columns X, Y") instead of INCOMPLETE.
2. **Reviewer-confirmed column mapping:** at link time, suggest a mapping from columns to required fields
   (fuzzy string match or embeddings) and let the reviewer confirm it, stored per artefact.
3. **Fix the alias inconsistency:** add `username` to the *population* aliases.
4. Re-run on a fresh stress set built with **new** seeds and **new** rewordings, so the improvement is measured on
   data that wasn't used to design the fixes.
5. Swap TF-IDF for local sentence embeddings and compare with the same ablation.

## 7. What was not evaluated
- **Reviewer usefulness and verification time (RQ5).** Suggested protocol: 3–5 participants, 10 findings each,
  with and without the engine's evidence links. Measure time to a correct confirm or dismiss. Needs ethics
  approval.
- **Real evidence.** All cases are synthetic.
- **Four of the eight controls** (LOG-01, MON-01, VUL-02, SUP-01) have no labelled cases yet.
- **Inter-rater reliability** of the labels (see the labelling guide).
- **Calibration of weights and band thresholds.** The triage score was not evaluated against human priority
  judgements. Weights remain provisional, as the roadmap requires.

## 8. Reproduce
```bash
.venv/bin/python scripts/build_dataset.py                                   # dev
.venv/bin/python scripts/build_dataset.py --seeds 3 4 --out dataset_holdout
.venv/bin/python scripts/build_dataset.py --seeds 5 6 --out dataset_stress --perturb
.venv/bin/python scripts/run_evaluation.py --dataset dataset --out reports/evaluation/dev
.venv/bin/python scripts/run_evaluation.py --dataset dataset_holdout --out reports/evaluation/holdout
.venv/bin/python scripts/run_evaluation.py --dataset dataset_stress --out reports/evaluation/stress
```
Each run takes about 5 seconds and writes `results.json`, `predictions.csv` and `summary.md`.
