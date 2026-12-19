# System Architecture

*Week 4 deliverable. The diagrams are Mermaid and render on GitHub and in most Markdown viewers.*

## Layers
```mermaid
flowchart TB
  UI["1 · Streamlit reviewer UI<br/>app/streamlit_app.py"]
  APP["2 · Application layer<br/>controls.py · engine/runner.py · reporting.py"]
  ING["3 · Ingestion & extraction<br/>validation · extract · dates · service"]
  ENG["4 · Assurance engine (pure functions)<br/>rules · consistency · relevance · scoring · core"]
  DB[("5 · SQLite store<br/>controls, artefacts, passages, links,<br/>findings, assessments, decisions")]
  AUD["6 · Integrity & audit<br/>SHA-256 · read-only originals ·<br/>append-only audit_event"]
  EVAL["7 · Evaluation harness<br/>evaluation.py · baseline.py · dataset"]
  UI --> APP
  APP --> ING --> DB
  APP --> ENG
  ENG -.reads items via runner.-> DB
  APP --> AUD --> DB
  EVAL --> ING
  EVAL --> ENG
```

The engine (`engine/core.py::run_engine`) is a **pure function** of
`(control, evidence items, as-of date, catalogue, config)`. The app, the tests and the evaluation harness all
call the same code. The only extra in the app is the database runner (`engine/runner.py`), which loads items,
persists results and carries reviewer decisions forward.

## Data flow
```mermaid
sequenceDiagram
  actor R as Reviewer
  participant U as UI
  participant I as Ingestion
  participant S as Store
  participant E as Engine
  R->>U: upload file (+ source system)
  U->>I: validate type/signature/size, reject macros
  I->>I: SHA-256, duplicate check, store original read-only
  I->>I: extract passages with page/para/row refs, detect dates
  I->>S: artefact + passages + audit event
  R->>U: link artefact to control (evidence type + reason)
  R->>U: run assessment (as-of date)
  U->>E: load items, re-hash originals, re-parse CSV
  E->>E: provenance → freshness → completeness → consistency → relevance
  E->>E: score dimensions, band, uncertainty, caveats
  E->>S: findings (+fingerprint, versions), assessment, audit event
  R->>U: confirm / dismiss / override with reason
  U->>S: decision + audit event; carried into later runs by fingerprint
  R->>U: export report (confirmed vs awaiting judgement vs suggestions)
```

## Check order and why
1. **Provenance and integrity first.** If a file's hash no longer matches, or text extraction failed, no other
   check on it can be trusted, so those files are excluded from later checks (`EvidenceItem.usable`).
2. **Freshness** uses the *newest* artefact of each evidence type. An old review sitting next to a current one
   is not reported as stale.
3. **Completeness** checks mandatory evidence types and required fields, using a configurable list of field
   names and synonyms.
4. **Consistency** compares records across artefacts, after filtering out known non-conflicts (inactive accounts,
   coverage spread over several reviews, frequencies stated for other populations).
5. **Relevance** runs last and is labelled a *suggestion*: it is statistical, not deterministic.

## Data model
```mermaid
erDiagram
  CONTROL ||--o{ CONTROL_EVIDENCE_LINK : has
  EVIDENCE_ARTIFACT ||--o{ CONTROL_EVIDENCE_LINK : "linked by"
  EVIDENCE_ARTIFACT ||--o{ EVIDENCE_PASSAGE : contains
  CONTROL ||--o{ ASSESSMENT : "assessed in"
  ASSESSMENT ||--o{ FINDING : produces
  FINDING ||--o{ REVIEW_DECISION : "reviewed by"
  AUDIT_EVENT }o--|| CONTROL : "references any entity"
  CONTROL { text control_id PK
            text spec "full catalogue entry (JSON)"
            int review_frequency_days }
  EVIDENCE_ARTIFACT { text evidence_id PK
            text file_hash "SHA-256, unique"
            text document_date
            text document_date_basis
            text coverage_start
            text coverage_end
            text date_ambiguities
            text extraction_status }
  EVIDENCE_PASSAGE { int passage_id PK
            text location_ref "page/para/row/lines" }
  CONTROL_EVIDENCE_LINK { int link_id PK
            text evidence_type
            text mapping_reason
            text mapping_status }
  ASSESSMENT { int assessment_id PK
            text dimension_scores
            text triage_band
            text uncertainty
            text rule_version
            text model_version }
  FINDING { int finding_id PK
            text issue_type
            text rule_id
            text severity
            text original_severity
            text status
            text origin "rule|suggestion"
            text fingerprint
            text source_references }
  REVIEW_DECISION { int decision_id PK
            text decision
            text reason
            text new_severity }
  AUDIT_EVENT { int event_id PK
            text actor
            text action
            text details }
```

## Key design decisions
| Decision | Alternative considered | Reason |
|---|---|---|
| Streamlit UI | React + FastAPI | Keeps time for the engine and the evaluation (roadmap risk: "too much time on UI") |
| SQLite | PostgreSQL | Single-user prototype; no server to run |
| Local TF-IDF for relevance | LLM API / sentence embeddings | No evidence leaves the machine; deterministic; can't be prompt-injected; runs offline. Embeddings are future work |
| Ambiguous dates never guessed | Locale default (dd/mm) | Silent misreads would cause false freshness verdicts; the baseline shows this failure |
| Findings fingerprinted (rule + evidence hashes + detail) | Re-review everything on each run | Reviewer decisions survive re-assessment unless the evidence or the issue changes |
| Score shown with dimensions and band; critical and high-priority findings cap the band and the score (taxonomy 1.1.0) | One overall number | Roadmap: "do not present a single score as objective truth" |
| Old findings marked `superseded`, not deleted | Overwrite | Keeps the full history for audit |
