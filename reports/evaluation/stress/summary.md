# Evaluation summary

Dataset v1.1.0-stress · 136 cases · rules-1.1.0 · tfidf-relevance-1.1.0

## Overall

| Metric | baseline | rules_only | rules+consistency | full |
|---|---|---|---|---|
| Micro precision | 0.292 | 0.555 | 0.601 | 0.544 |
| Micro recall | 0.307 | 0.754 | 0.912 | 0.982 |
| Micro F1 | 0.299 | 0.639 | 0.725 | 0.7 |
| Macro F1 (issue types) | 0.147 | 0.635 | 0.776 | 0.832 |
| Exact-match rate (cases) | 0.184 | 0.375 | 0.449 | 0.456 |
| False-positive rate on clean cases | 0.667 (28/42) | 0.714 (30/42) | 0.714 (30/42) | 0.714 (30/42) |
| Source-grounding rate | n/a | 1.0 | 1.0 | 1.0 |

## Per issue type (precision / recall / F1, support)

| Issue type | Support | baseline | rules_only | rules+consistency | full |
|---|---|---|---|---|---|
| STALE | 22 | 0.31 / 1.00 / 0.47 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| INCOMPLETE | 36 | 0.71 / 0.14 / 0.23 | 0.30 / 0.83 / 0.44 | 0.34 / 1.00 / 0.51 | 0.34 / 1.00 / 0.51 |
| CONTRADICTION | 14 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 1.00 / 0.86 / 0.92 | 1.00 / 0.86 / 0.92 |
| WEAK_RELEVANCE | 8 | 0.19 / 1.00 / 0.32 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 0.24 / 1.00 / 0.39 |
| PROVENANCE_GAP | 14 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| INTEGRITY_MISMATCH | 8 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| MANUAL_REVIEW | 12 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |

## Exact match by scenario family

| Family | baseline | rules_only | rules+consistency | full |
|---|---|---|---|---|
| ambiguity | 0/10 | 4/10 | 4/10 | 4/10 |
| clean | 4/8 | 2/8 | 2/8 | 2/8 |
| completeness | 0/24 | 21/24 | 24/24 | 19/24 |
| consistency | 0/12 | 0/12 | 4/12 | 4/12 |
| false_positive_challenge | 3/12 | 2/12 | 2/12 | 2/12 |
| freshness | 8/12 | 2/12 | 2/12 | 2/12 |
| integrity | 0/8 | 6/8 | 6/8 | 6/8 |
| multi_issue | 0/10 | 3/10 | 6/10 | 6/10 |
| provenance | 0/10 | 3/10 | 3/10 | 3/10 |
| relevance | 3/8 | 0/8 | 0/8 | 6/8 |
| robustness | 7/22 | 8/22 | 8/22 | 8/22 |

## Full-system errors

- `PAM-01__clean__s5` (clean): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__clean__s6` (clean): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__clean_txt_review__s5` (robustness): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.txt' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
- `PAM-01__clean_txt_review__s6` (robustness): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.txt' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
- `PAM-01__clean_textual_dates__s5` (robustness): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'decision': no 'decision' field, column or labelled line was found.
- `PAM-01__clean_textual_dates__s6` (robustness): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__clean_us_dates__s5` (robustness): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__clean_us_dates__s6` (robustness): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__clean_numeric_dates__s5` (robustness): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'decision': no 'decision' field, column or labelled line was found.
- `PAM-01__clean_numeric_dates__s6` (robustness): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'decision': no 'decision' field, column or labelled line was found.
- `PAM-01__clean_policy_txt__s5` (robustness): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__clean_policy_txt__s6` (robustness): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'decision': no 'decision' field, column or labelled line was found.
- `PAM-01__stale_review__s5` (freshness): expected ['STALE'], predicted ['INCOMPLETE', 'STALE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__stale_review__s6` (freshness): expected ['STALE'], predicted ['INCOMPLETE', 'STALE']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__stale_review_txt__s5` (freshness): expected ['STALE'], predicted ['INCOMPLETE', 'STALE']
  - 'pam_access_review.txt' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
- `PAM-01__stale_review_txt__s6` (freshness): expected ['STALE'], predicted ['INCOMPLETE', 'STALE']
  - 'pam_access_review.txt' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
- `PAM-01__unreviewed_account__s5` (consistency): expected ['CONTRADICTION'], predicted ['CONTRADICTION', 'INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
  - 'privileged_accounts_export.csv' (account_export) is missing required field 'status': no 'status' field, column or labelled line was found.
- `PAM-01__unreviewed_account__s6` (consistency): expected ['CONTRADICTION'], predicted ['CONTRADICTION', 'INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'decision': no 'decision' field, column or labelled line was found.
- `PAM-01__removal_not_actioned__s5` (consistency): expected ['CONTRADICTION'], predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__removal_not_actioned__s6` (consistency): expected ['CONTRADICTION'], predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__policy_annual__s5` (consistency): expected ['CONTRADICTION'], predicted ['CONTRADICTION', 'INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__policy_annual__s6` (consistency): expected ['CONTRADICTION'], predicted ['CONTRADICTION', 'INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
  - 'privileged_accounts_export.csv' (account_export) is missing required field 'status': no 'status' field, column or labelled line was found.
- `PAM-01__wrong_policy__s5` (relevance): expected ['WEAK_RELEVANCE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__wrong_policy__s6` (relevance): expected ['WEAK_RELEVANCE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__no_source_review__s5` (provenance): expected ['PROVENANCE_GAP'], predicted ['INCOMPLETE', 'PROVENANCE_GAP']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'decision': no 'decision' field, column or labelled line was found.
- `PAM-01__no_source_review__s6` (provenance): expected ['PROVENANCE_GAP'], predicted ['INCOMPLETE', 'PROVENANCE_GAP']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__export_undated__s5` (provenance): expected ['PROVENANCE_GAP'], predicted ['INCOMPLETE', 'PROVENANCE_GAP']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'decision': no 'decision' field, column or labelled line was found.
- `PAM-01__export_undated__s6` (provenance): expected ['PROVENANCE_GAP'], predicted ['INCOMPLETE', 'PROVENANCE_GAP']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__tampered_review__s6` (integrity): expected ['INTEGRITY_MISMATCH'], predicted ['INCOMPLETE', 'INTEGRITY_MISMATCH']
  - 'privileged_accounts_export.csv' (account_export) is missing required field 'status': no 'status' field, column or labelled line was found.
- `PAM-01__ambiguous_review_date__s5` (ambiguity): expected ['MANUAL_REVIEW'], predicted ['INCOMPLETE', 'MANUAL_REVIEW']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__ambiguous_review_date__s6` (ambiguity): expected ['MANUAL_REVIEW'], predicted ['INCOMPLETE', 'MANUAL_REVIEW']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__scanned_review__s5` (ambiguity): expected ['MANUAL_REVIEW'], predicted ['INCOMPLETE', 'MANUAL_REVIEW']
  - 'privileged_accounts_export.csv' (account_export) is missing required field 'status': no 'status' field, column or labelled line was found.
- `PAM-01__disabled_account_in_export__s5` (false_positive_challenge): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__disabled_account_in_export__s6` (false_positive_challenge): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'decision': no 'decision' field, column or labelled line was found.
- `PAM-01__split_reviews__s5` (false_positive_challenge): expected none, predicted ['INCOMPLETE']
  - 'pam_review_ad.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_review_ad.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__split_reviews__s6` (false_positive_challenge): expected none, predicted ['INCOMPLETE']
  - 'pam_review_ad.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_review_ad.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__old_and_new_review__s5` (false_positive_challenge): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__old_and_new_review__s6` (false_positive_challenge): expected none, predicted ['INCOMPLETE']
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'decision': no 'decision' field, column or labelled line was found.
- `PAM-01__stale_and_unreviewed__s5` (multi_issue): expected ['CONTRADICTION', 'STALE'], predicted ['CONTRADICTION', 'INCOMPLETE', 'STALE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `PAM-01__stale_and_unreviewed__s6` (multi_issue): expected ['CONTRADICTION', 'STALE'], predicted ['CONTRADICTION', 'INCOMPLETE', 'STALE']
  - 'pam_access_review.csv' (access_review) is missing required field 'approver': no 'approver' field, column or labelled line was found.
  - 'pam_access_review.csv' (access_review) is missing required field 'population': no 'population' field, column or labelled line was found.
- `BAK-01__clean__s5` (clean): expected none, predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'status': no 'status' field, column or labelled line was found.
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords. Its text is most similar to VUL-01 (similarity 0.06 vs 0.05 for BAK-01).
- `BAK-01__clean__s6` (clean): expected none, predicted ['INCOMPLETE']
  - 'restore_test_record.txt' (restore_test) is missing required field 'approver': no 'approver' field, column or labelled line was found.
- `BAK-01__clean_docx__s5` (robustness): expected none, predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'status': no 'status' field, column or labelled line was found.
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords. Its text is most similar to VUL-01 (similarity 0.06 vs 0.05 for BAK-01).
- `BAK-01__clean_docx__s6` (robustness): expected none, predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'job_date': no 'job_date' field, column or labelled line was found.
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'status': no 'status' field, column or labelled line was found.
- `BAK-01__daily_backups_text__s5` (false_positive_challenge): expected none, predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'job_date': no 'job_date' field, column or labelled line was found.
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'status': no 'status' field, column or labelled line was found.
- `BAK-01__daily_backups_text__s6` (false_positive_challenge): expected none, predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'job_date': no 'job_date' field, column or labelled line was found.
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__stale_restore_test__s5` (freshness): expected ['STALE'], predicted ['INCOMPLETE', 'STALE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'job_date': no 'job_date' field, column or labelled line was found.
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__stale_restore_test__s6` (freshness): expected ['STALE'], predicted ['INCOMPLETE', 'STALE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'status': no 'status' field, column or labelled line was found.
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords. Its text is most similar to VUL-01 (similarity 0.06 vs 0.05 for BAK-01).
- `BAK-01__stale_jobs__s5` (freshness): expected ['STALE'], predicted ['INCOMPLETE', 'STALE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'job_date': no 'job_date' field, column or labelled line was found.
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__stale_jobs__s6` (freshness): expected ['STALE'], predicted ['INCOMPLETE', 'STALE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'job_date': no 'job_date' field, column or labelled line was found.
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__restore_unapproved__s5` (completeness): expected ['INCOMPLETE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords. Its text is most similar to VUL-01 (similarity 0.06 vs 0.05 for BAK-01).
- `BAK-01__restore_unapproved__s6` (completeness): expected ['INCOMPLETE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__blank_job_status__s5` (completeness): expected ['INCOMPLETE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__restore_missing__s5` (completeness): expected ['INCOMPLETE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__restore_missing__s6` (completeness): expected ['INCOMPLETE'], predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords. Its text is most similar to VUL-01 (similarity 0.06 vs 0.05 for BAK-01).
- `BAK-01__annual_restore__s5` (consistency): expected ['CONTRADICTION'], predicted ['CONTRADICTION', 'INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'job_date': no 'job_date' field, column or labelled line was found.
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'status': no 'status' field, column or labelled line was found.
- `BAK-01__annual_restore__s6` (consistency): expected ['CONTRADICTION'], predicted ['CONTRADICTION', 'INCOMPLETE', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'job_date': no 'job_date' field, column or labelled line was found.
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'status': no 'status' field, column or labelled line was found.
- `BAK-01__no_source__s5` (provenance): expected ['PROVENANCE_GAP'], predicted ['INCOMPLETE', 'PROVENANCE_GAP']
  - 'restore_test_record.txt' (restore_test) is missing required field 'approver': no 'approver' field, column or labelled line was found.
- `BAK-01__tampered_jobs__s5` (integrity): expected ['INTEGRITY_MISMATCH'], predicted ['INCOMPLETE', 'INTEGRITY_MISMATCH']
  - 'restore_test_record.txt' (restore_test) is missing required field 'approver': no 'approver' field, column or labelled line was found.
- `BAK-01__ambiguous_test_date__s5` (ambiguity): expected ['MANUAL_REVIEW'], predicted ['INCOMPLETE', 'MANUAL_REVIEW', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'job_date': no 'job_date' field, column or labelled line was found.
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__ambiguous_unsourced__s5` (multi_issue): expected ['MANUAL_REVIEW', 'PROVENANCE_GAP'], predicted ['INCOMPLETE', 'MANUAL_REVIEW', 'PROVENANCE_GAP', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'job_date': no 'job_date' field, column or labelled line was found.
  - 'backup_job_report.csv' may not support BAK-01 ('Backups are taken and restores are tested'): it contains none of the control's keywords.
- `BAK-01__ambiguous_unsourced__s6` (multi_issue): expected ['MANUAL_REVIEW', 'PROVENANCE_GAP'], predicted ['INCOMPLETE', 'MANUAL_REVIEW', 'PROVENANCE_GAP', 'WEAK_RELEVANCE']
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'job_date': no 'job_date' field, column or labelled line was found.
  - 'backup_job_report.csv' (backup_job_report) is missing required field 'status': no 'status' field, column or labelled line was found.
- `TRN-01__clean__s5` (clean): expected none, predicted ['INCOMPLETE']
  - 'training_completion.csv' (training_completion) is missing required field 'employee': no 'employee' field, column or labelled line was found.
  - 'training_completion.csv' (training_completion) is missing required field 'status': no 'status' field, column or labelled line was found.
- `TRN-01__clean__s6` (clean): expected none, predicted ['INCOMPLETE']
  - 'training_completion.csv' (training_completion) is missing required field 'status': no 'status' field, column or labelled line was found.
- `TRN-01__clean_textual_dates__s5` (robustness): expected none, predicted ['INCOMPLETE']
  - 'training_completion.csv' (training_completion) is missing required field 'employee': no 'employee' field, column or labelled line was found.
  - 'training_completion.csv' (training_completion) is missing required field 'status': no 'status' field, column or labelled line was found.
- `TRN-01__clean_textual_dates__s6` (robustness): expected none, predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'training_completion.csv' (training_completion) is missing required field 'status': no 'status' field, column or labelled line was found.
  - 'hr_headcount.csv' (hr_headcount) is missing required field 'employee': no 'employee' field, column or labelled line was found.
- `TRN-01__leavers_in_lms__s5` (false_positive_challenge): expected none, predicted ['INCOMPLETE']
  - 'training_completion.csv' (training_completion) is missing required field 'employee': no 'employee' field, column or labelled line was found.
  - 13 active record(s) in 'hr_headcount.csv' do not appear in any linked training completion: ben.reyes, dara.novak, dara.tanaka, gus.jones, gus.patel ....
- `TRN-01__leavers_in_lms__s6` (false_positive_challenge): expected none, predicted ['INCOMPLETE', 'WEAK_RELEVANCE']
  - 'hr_headcount.csv' (hr_headcount) is missing required field 'employee': no 'employee' field, column or labelled line was found.
  - 'hr_headcount.csv' may not support TRN-01 ('Staff complete annual security awareness training'): it contains none of the control's keywords.
- `TRN-01__stale_completions__s5` (freshness): expected ['STALE'], predicted ['INCOMPLETE', 'STALE']
  - 'training_completion.csv' (training_completion) is missing required field 'employee': no 'employee' field, column or labelled line was found.
  - 10 active record(s) in 'hr_headcount.csv' do not appear in any linked training completion: amira.costa, chen.mensah, chen.okafor, eli.evans, eli.novak ....
- `TRN-01__stale_completions__s6` (freshness): expected ['STALE'], predicted ['INCOMPLETE', 'STALE']
  - 'training_completion.csv' (training_completion) is missing required field 'employee': no 'employee' field, column or labelled line was found.
  - 'training_completion.csv' (training_completion) is missing required field 'status': no 'status' field, column or labelled line was found.
- `TRN-01__no_source__s5` (provenance): expected ['PROVENANCE_GAP'], predicted ['INCOMPLETE', 'PROVENANCE_GAP', 'WEAK_RELEVANCE']
  - 'training_completion.csv' (training_completion) is missing required field 'employee': no 'employee' field, column or labelled line was found.
  - 'hr_headcount.csv' (hr_headcount) is missing required field 'employee': no 'employee' field, column or labelled line was found.
- `TRN-01__no_source__s6` (provenance): expected ['PROVENANCE_GAP'], predicted ['INCOMPLETE', 'PROVENANCE_GAP', 'WEAK_RELEVANCE']
  - 'training_completion.csv' (training_completion) is missing required field 'employee': no 'employee' field, column or labelled line was found.
  - 'hr_headcount.csv' (hr_headcount) is missing required field 'employee': no 'employee' field, column or labelled line was found.
- `TRN-01__ambiguous_dates__s5` (ambiguity): expected ['MANUAL_REVIEW'], predicted ['INCOMPLETE', 'MANUAL_REVIEW', 'WEAK_RELEVANCE']
  - 'training_completion.csv' (training_completion) is missing required field 'employee': no 'employee' field, column or labelled line was found.
  - 'training_completion.csv' (training_completion) is missing required field 'status': no 'status' field, column or labelled line was found.
- `TRN-01__ambiguous_dates__s6` (ambiguity): expected ['MANUAL_REVIEW'], predicted ['INCOMPLETE', 'MANUAL_REVIEW', 'WEAK_RELEVANCE']
  - 'training_completion.csv' (training_completion) is missing required field 'employee': no 'employee' field, column or labelled line was found.
  - 'hr_headcount.csv' (hr_headcount) is missing required field 'employee': no 'employee' field, column or labelled line was found.
