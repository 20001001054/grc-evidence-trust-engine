# Evaluation summary

Dataset v1.1.0 · 136 cases · rules-1.1.0 · tfidf-relevance-1.1.0

## Overall

| Metric | baseline | rules_only | rules+consistency | full |
|---|---|---|---|---|
| Micro precision | 0.298 | 1.0 | 1.0 | 1.0 |
| Micro recall | 0.298 | 0.737 | 0.93 | 1.0 |
| Micro F1 | 0.298 | 0.848 | 0.964 | 1.0 |
| Macro F1 (issue types) | 0.146 | 0.696 | 0.857 | 1.0 |
| Exact-match rate (cases) | 0.191 | 0.779 | 0.941 | 1.0 |
| False-positive rate on clean cases | 0.619 (26/42) | 0.0 (0/42) | 0.0 (0/42) | 0.0 (0/42) |
| Source-grounding rate | n/a | 1.0 | 1.0 | 1.0 |

## Per issue type (precision / recall / F1, support)

| Issue type | Support | baseline | rules_only | rules+consistency | full |
|---|---|---|---|---|---|
| STALE | 22 | 0.31 / 1.00 / 0.47 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| INCOMPLETE | 36 | 0.67 / 0.11 / 0.19 | 1.00 / 0.78 / 0.88 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| CONTRADICTION | 14 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| WEAK_RELEVANCE | 8 | 0.22 / 1.00 / 0.36 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 |
| PROVENANCE_GAP | 14 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| INTEGRITY_MISMATCH | 8 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| MANUAL_REVIEW | 12 | 0.00 / 0.00 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |

## Exact match by scenario family

| Family | baseline | rules_only | rules+consistency | full |
|---|---|---|---|---|
| ambiguity | 0/10 | 10/10 | 10/10 | 10/10 |
| clean | 4/8 | 8/8 | 8/8 | 8/8 |
| completeness | 0/24 | 20/24 | 24/24 | 24/24 |
| consistency | 0/12 | 0/12 | 12/12 | 12/12 |
| false_positive_challenge | 4/12 | 12/12 | 12/12 | 12/12 |
| freshness | 8/12 | 12/12 | 12/12 | 12/12 |
| integrity | 0/8 | 8/8 | 8/8 | 8/8 |
| multi_issue | 0/10 | 4/10 | 10/10 | 10/10 |
| provenance | 0/10 | 10/10 | 10/10 | 10/10 |
| relevance | 2/8 | 0/8 | 0/8 | 8/8 |
| robustness | 8/22 | 22/22 | 22/22 | 22/22 |

## Full-system errors

None.
