# Demo Script (about 8 minutes)

Follows the roadmap storyboard (section 17).

**Setup:** `rm -rf data && .venv/bin/python scripts/seed_demo.py`, then start the app and set the reviewer name to
your own.

| # | Show | Say |
|---|---|---|
| 1 | *Control catalogue* → PAM-01 | "Privileged access is reviewed quarterly. These are the evidence requirements, with mandatory fields and a 92-day window. Summaries are my own wording, mapped to Annex A 8.2 and 5.18." |
| 2 | *Evidence library* → each PAM file | "Three artefacts: an access review, a current account export and a policy. Each is hashed, stored read-only and split into passages with row and paragraph references. Here is how each date was found." |
| 3 | *Assess & review* → PAM-01 → Run | "Needs review, 76. Freshness and consistency are low. The score orders the work; it is not a verdict." |
| 4 | Expand STALE | "The newest review speaks for 28 March, 221 days ago, against a 92-day window. The cited row is shown." |
| 5 | Expand CONTRADICTION | "adm.mgarcia is active in the November export but was never reviewed. Both sources are cited." |
| 6 | Note what is *absent* | "The policy table says standard users are reviewed annually. The engine didn't call that a contradiction, because it is about a different population." |
| 7 | Confirm STALE with a reason | "Every decision needs a reason, and it is written to an append-only audit trail." |
| 8 | Upload `pam_access_review_2026Q3_unapproved.csv`, link it as access_review, re-run | "A newer review fixes freshness, but the approver column is empty. That is a **critical** completeness finding, because nobody approved it." |
| 9 | *BAK-01* | "The restore test says 03/04/2026. That could be March or April, so the engine refuses to guess and asks for manual review. The baseline would have read it as 4 March." |
| 10 | *Reports* → download | "Confirmed issues, findings awaiting judgement and suggestions are kept apart, so nobody mistakes automation for an audit opinion." |
| 11 | *Evaluation* → holdout, then stress | "Against the baseline: macro-F1 1.00 vs 0.15 on holdout. Under reworded headers it falls to 0.83, with many false 'missing field' findings. That is the main limitation and the next piece of work." |
| 12 | *Audit trail* | "Everything is timestamped, and the database rejects edits to this table." |
