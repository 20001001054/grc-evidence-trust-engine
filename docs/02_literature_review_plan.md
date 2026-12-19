# Literature Review Plan and Matrix

*Week 2 deliverable. This file holds the search strategy and an empty matrix. **No sources have been filled in
for you.** Every row must come from a paper you have found and read yourself through your library, so the review
stays accurate and your own work.*

## Authoritative framework references (from the roadmap)
| Reference | Why it matters here | Where it's used in the project |
|---|---|---|
| ISO/IEC 27001:2022 (accessed through the university library) | Control objectives that evidence must support | `config/controls.yaml` mappings |
| NIST Cybersecurity Framework (CSF) 2.0 | Complementary governance and risk context | `nist_csf_refs` in the catalogue |
| NIST AI Risk Management Framework (AI RMF 1.0) | Validity, transparency and accountability for the NLP component | Relevance suggestions labelled separately from rules; reviewer confirmation required |

> Check each Annex A and CSF reference in `config/controls.yaml` against the official texts. The control summaries
> are written in my own words on purpose: don't paste standard text into a public repository.

## Search themes and starter queries
| Theme | Example queries | What you are looking for |
|---|---|---|
| Audit evidence quality | "audit evidence sufficiency appropriateness", "evidence reliability auditing standards" | How auditors judge evidence; this justifies the five dimensions |
| Information quality dimensions | "information quality framework dimensions timeliness completeness consistency" | Grounding for freshness, completeness and consistency |
| Continuous auditing / monitoring | "continuous auditing automation controls testing" | Prior automation of control testing and its limits |
| Compliance automation in GRC | "compliance as code evidence collection automation", "GRC automation evaluation" | What current tools do; the storage-vs-assurance gap |
| Explainable decision support | "explainable AI decision support auditors", "human-in-the-loop decision support trust" | Why findings show reasons and sources; why humans decide |
| Contradiction detection | "document-level contradiction detection", "natural language inference contradiction" | Approaches beyond the record-level checks used here |
| Semantic relevance / retrieval | "TF-IDF vs sentence embeddings document relevance", "passage retrieval explanation" | Justify TF-IDF now and embeddings as future work |
| Data provenance and integrity | "data provenance audit trail", "cryptographic hash evidence integrity chain of custody" | What a SHA-256 hash does and doesn't prove |
| LLM risk | "prompt injection documents LLM", "LLM hallucination source grounding" | Why the prototype uses no LLM, and what to do if one is added |

## Literature matrix
Columns: citation, theme, method, key finding, relevance to this project, limitation or gap it leaves.

*In progress: completed as part of the dissertation write-up.*

Aim for 25–40 sources. Expect most of them to come from the first five themes.

## How the literature should feed the design
- Name the review dimensions (freshness, relevance, completeness, consistency, provenance) after the
  information-quality and audit-evidence literature, and cite it in the dissertation's design chapter.
- Use the explainable decision-support literature to justify: separating rules from suggestions, showing excerpts,
  and requiring a reason for every decision.
- Use the LLM-risk literature to justify keeping AI optional and source-grounded.
