# Evaluation summary

Dataset v1.0.0 · 136 cases · rules-1.0.0 · tfidf-relevance-1.0.0

## Overall

| Metric | baseline | rules_only | rules+consistency | full |
|---|---|---|---|---|
| Micro precision | 0.259 | 0.952 | 0.962 | 0.797 |
| Micro recall | 0.273 | 0.727 | 0.927 | 1.0 |
| Micro F1 | 0.265 | 0.825 | 0.944 | 0.887 |
| Macro F1 (issue types) | 0.135 | 0.682 | 0.843 | 0.9 |
| Exact-match rate (cases) | 0.176 | 0.779 | 0.941 | 0.794 |
| False-positive rate on clean cases | 0.619 (26/42) | 0.0 (0/42) | 0.0 (0/42) | 0.143 (6/42) |
| Source-grounding rate | n/a | 1.0 | 1.0 | 1.0 |

## Per issue type (precision / recall / F1, support)

| Issue type | Support | baseline | rules_only | rules+consistency | full |
|---|---|---|---|---|---|
| STALE | 18 | 0.25 / 1.00 / 0.40 | 0.82 / 1.00 / 0.90 | 0.82 / 1.00 / 0.90 | 0.82 / 1.00 / 0.90 |
| INCOMPLETE | 36 | 0.57 / 0.11 / 0.19 | 1.00 / 0.78 / 0.88 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| CONTRADICTION | 14 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| WEAK_RELEVANCE | 8 | 0.22 / 1.00 / 0.36 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.25 / 1.00 / 0.40 |
| PROVENANCE_GAP | 14 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| INTEGRITY_MISMATCH | 8 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| MANUAL_REVIEW | 12 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |

## Exact match by scenario family

| Family | baseline | rules_only | rules+consistency | full |
|---|---|---|---|---|
| ambiguity | 0/10 | 10/10 | 10/10 | 8/10 |
| clean | 4/8 | 8/8 | 8/8 | 6/8 |
| completeness | 0/24 | 20/24 | 24/24 | 18/24 |
| consistency | 0/12 | 0/12 | 12/12 | 10/12 |
| false_positive_challenge | 4/12 | 12/12 | 12/12 | 10/12 |
| freshness | 8/12 | 12/12 | 12/12 | 8/12 |
| integrity | 0/8 | 8/8 | 8/8 | 8/8 |
| multi_issue | 0/10 | 4/10 | 10/10 | 8/10 |
| provenance | 0/10 | 10/10 | 10/10 | 8/10 |
| relevance | 0/8 | 0/8 | 0/8 | 4/8 |
| robustness | 8/22 | 22/22 | 22/22 | 20/22 |

## Full-system errors

- `VUL-01__wrong_document__s1` (relevance): expected ['INCOMPLETE', 'WEAK_RELEVANCE'], predicted ['INCOMPLETE', 'STALE', 'WEAK_RELEVANCE']
  - Newest scan_report evidence ('awareness_training_summary.txt') speaks for 2026-02-02 (labelled 'approval date' at lines 1-4). That is 272 days before 2026-11-01; the allowed window is 31 days.
- `VUL-01__wrong_document__s2` (relevance): expected ['INCOMPLETE', 'WEAK_RELEVANCE'], predicted ['INCOMPLETE', 'STALE', 'WEAK_RELEVANCE']
  - Newest scan_report evidence ('awareness_training_summary.txt') speaks for 2026-02-02 (labelled 'approval date' at lines 1-4). That is 272 days before 2026-11-01; the allowed window is 31 days.
- `BAK-01__clean__s1` (clean): expected none, predicted ['WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__clean__s2` (clean): expected none, predicted ['WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__clean_docx__s1` (robustness): expected none, predicted ['WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__clean_docx__s2` (robustness): expected none, predicted ['WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__daily_backups_text__s1` (false_positive_challenge): expected none, predicted ['WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__daily_backups_text__s2` (false_positive_challenge): expected none, predicted ['WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__stale_restore_test__s1` (freshness): expected ['STALE'], predicted ['STALE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__stale_restore_test__s2` (freshness): expected ['STALE'], predicted ['STALE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__stale_jobs__s1` (freshness): expected ['STALE'], predicted ['STALE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__stale_jobs__s2` (freshness): expected ['STALE'], predicted ['STALE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__restore_unapproved__s1` (completeness): expected ['INCOMPLETE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__restore_unapproved__s2` (completeness): expected ['INCOMPLETE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__blank_job_status__s1` (completeness): expected ['INCOMPLETE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__blank_job_status__s2` (completeness): expected ['INCOMPLETE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__restore_missing__s1` (completeness): expected ['INCOMPLETE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__restore_missing__s2` (completeness): expected ['INCOMPLETE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__annual_restore__s1` (consistency): expected ['CONTRADICTION'], predicted ['CONTRADICTION', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__annual_restore__s2` (consistency): expected ['CONTRADICTION'], predicted ['CONTRADICTION', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__wrong_document__s1` (relevance): expected ['INCOMPLETE', 'WEAK_RELEVANCE'], predicted ['INCOMPLETE', 'STALE', 'WEAK_RELEVANCE']
  - Newest restore_test evidence ('awareness_policy.txt') speaks for 2026-02-02 (labelled 'approval date' at lines 1-4). That is 272 days before 2026-11-01; the allowed window is 183 days.
- `BAK-01__wrong_document__s2` (relevance): expected ['INCOMPLETE', 'WEAK_RELEVANCE'], predicted ['INCOMPLETE', 'STALE', 'WEAK_RELEVANCE']
  - Newest restore_test evidence ('awareness_policy.txt') speaks for 2026-02-02 (labelled 'approval date' at lines 1-4). That is 272 days before 2026-11-01; the allowed window is 183 days.
- `BAK-01__no_source__s1` (provenance): expected ['PROVENANCE_GAP'], predicted ['PROVENANCE_GAP', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__no_source__s2` (provenance): expected ['PROVENANCE_GAP'], predicted ['PROVENANCE_GAP', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__ambiguous_test_date__s1` (ambiguity): expected ['MANUAL_REVIEW'], predicted ['MANUAL_REVIEW', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__ambiguous_test_date__s2` (ambiguity): expected ['MANUAL_REVIEW'], predicted ['MANUAL_REVIEW', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__ambiguous_unsourced__s1` (multi_issue): expected ['MANUAL_REVIEW', 'PROVENANCE_GAP'], predicted ['MANUAL_REVIEW', 'PROVENANCE_GAP', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__ambiguous_unsourced__s2` (multi_issue): expected ['MANUAL_REVIEW', 'PROVENANCE_GAP'], predicted ['MANUAL_REVIEW', 'PROVENANCE_GAP', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
