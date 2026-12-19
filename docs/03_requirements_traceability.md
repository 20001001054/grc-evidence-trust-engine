# Requirements Specification and Traceability

*Week 3 deliverable. Maps each roadmap requirement to the code that implements it and the tests that check it.*

## Functional requirements
| ID | Requirement | Implementation | Verified by |
|---|---|---|---|
| FR-01 | Evidence upload and metadata capture | `ingestion/validation.py`, `ingestion/service.py::ingest` | `test_ingestion.py`: `test_ingest_stores_hash_passages_and_audit`, `test_rejects_*` |
| FR-02 | Control catalogue | `config/controls.yaml`, `controls.py::sync_catalogue`; UI "Control catalogue" | `test_catalogue_loaded` |
| FR-03 | Evidence-to-control mapping with reason and status | `controls.py::link_evidence`, `set_link_status`; UI "Evidence library" | `test_link_requires_reason_and_is_audited` |
| FR-04 | Freshness checks against configurable windows | `engine/rules.py::check_freshness` (`review_frequency_days`, `max_age_days`) | `test_stale_review`, `test_superseded_old_review_is_not_stale` |
| FR-05 | Completeness checks | `engine/rules.py::check_completeness`, `engine/fields.py`, `config/evidence_fields.yaml` | `test_blank_approver_is_critical`, `test_missing_mandatory_evidence` |
| FR-06 | Consistency checks showing both sources | `engine/consistency.py` (CS-01 to CS-06) | `test_unreviewed_active_account_cites_both_sides`, `test_removal_not_actioned`, `test_policy_frequency_conflict`, `test_coverage_count` |
| FR-07 | Relevance checks with supporting passages | `engine/relevance.py` (keywords, TF-IDF control ranking, structural fit) | `test_weak_relevance_suggestion` |
| FR-08 | Provenance checks and integrity hashing | `engine/rules.py::check_provenance`, `ingestion/service.py::verify_integrity` | `test_provenance_and_integrity`, `test_integrity_mismatch_after_tampering` |
| FR-09 | Dimension scores, triage band, uncertainty, rationale | `engine/scoring.py`, `engine/core.py` | `test_clean_pam_has_no_findings`, `test_dismissal_carries_over_and_changes_band` |
| FR-10 | Confirm, dismiss or override with a reason; logged | `engine/runner.py::record_decision`; UI "Assess & review" | `test_decision_requires_reason`, `test_override_keeps_original_severity` |
| FR-11 | Export a control evidence report | `reporting.py` (Markdown + CSV); UI "Reports" | `test_reports` |
| FR-12 | Timestamped audit history | `audit.py`; append-only triggers in `db.py` | `test_audit_trail_is_append_only` |

## Non-functional requirements
| NFR | How it is met | Evidence |
|---|---|---|
| Explainability | Every finding has an explanation, source references (file + page/row/line) and a next step | Source-grounding rate 1.0 in every evaluation run; `test_every_finding_is_source_grounded` |
| Security | Extension and content-signature checks, 10 MB cap, macro rejection, path stripping, content-addressed read-only storage, nothing executed, app bound to localhost | `test_rejects_*`, `test_strips_path_from_filename`, `.streamlit/config.toml` |
| Privacy | Synthetic data; no external services; usage statistics off | `config.toml`, `docs/04b_threat_model.md` |
| Reproducibility | Rule, model, extractor, catalogue, taxonomy and dataset versions are recorded on findings, assessments and results | `finding.rule_version`, `assessment.*_version`, `results.json` |
| Usability | Each finding shows its source excerpt inline; one click goes from finding to evidence | UI "Assess & review" |
| Graceful uncertainty | Ambiguous dates are never guessed (MR-02); failed extraction becomes manual review (MR-01); future dates are flagged (FR-02) | `test_ambiguous_date_needs_manual_review`, `test_malformed_pdf_fails_gracefully` |

## Issue taxonomy (rule IDs)
| Issue type | Rules | Dimension |
|---|---|---|
| STALE | FR-01 (newest evidence of a type is outside its window) | freshness |
| INCOMPLETE | CP-01 (mandatory evidence type missing), CP-02 (required field missing), CP-03 (field blank in some rows), CS-05 (partial coverage), CS-01 when configured (population not covered) | completeness |
| CONTRADICTION | CS-01 (active record not reviewed), CS-02 (stated frequency weaker than the control requires), CS-03 (sources disagree on frequency), CS-04 (removal not actioned), CS-06 (population count mismatch) | consistency |
| WEAK_RELEVANCE | RL-01 (suggestion) | relevance |
| PROVENANCE_GAP | PV-01 (no source), PV-02 (no date or period), PV-03 (date only from file metadata, informational) | provenance |
| INTEGRITY_MISMATCH | IN-01 | provenance |
| MANUAL_REVIEW | MR-01 (extraction failed), MR-02 (ambiguous date), FR-02 (future date) | — (raises uncertainty) |
