# Project Charter — GRC Evidence Trust Engine

*Week 1 deliverable.*

## Working title
**GRC Evidence Trust Engine: An Explainable Approach to Assessing the Reliability of Cybersecurity Audit Evidence**

## Problem
GRC tools can show that evidence was uploaded. They don't show whether that evidence is current, relevant to the
control claim, complete for the period, consistent with other records, or traceable to a source. Auditors fill that
gap by hand, which is slow and inconsistent. This project addresses the gap between **evidence storage** and
**evidence assurance**.

## Aim
To design, implement and evaluate an explainable system that assesses whether cybersecurity audit evidence is
sufficiently current, relevant, complete, consistent and traceable to support a defined control claim.

## Central principle
The engine **never** declares an organisation compliant or non-compliant. It assesses evidence quality, highlights
uncertainty and gives a human reviewer traceable reasons to act. Every automated finding must cite its source.

## Target users
- Internal and external IT auditors reviewing control evidence
- GRC analysts preparing evidence packs before an audit
- Control owners checking their own evidence before submission

## Research questions
- **RQ1 (primary):** How effectively can a hybrid evidence-assurance engine identify stale, incomplete,
  contradictory and weakly relevant cybersecurity audit evidence, compared with a simple rule-based baseline?
- **RQ2:** Which evidence-quality dimensions contribute most to finding accuracy?
- **RQ3:** Does combining deterministic rules with NLP-assisted analysis improve precision or recall?
- **RQ4:** How does performance change when evidence is ambiguous, incomplete or written in different formats?
- **RQ5:** Can the system provide explanations that help a reviewer verify a finding efficiently?
  *(Needs a small user study. See the evaluation report, section 7.)*

## Scope
| In scope | Out of scope |
|---|---|
| Synthetic evidence; user-provided sample files | Connections to production systems |
| 8 curated ISO/IEC 27001:2022 Annex A controls | Certification or legal compliance decisions |
| 7 issue types across 5 quality dimensions | Guaranteed detection of every forgery or contradiction |
| PDF, DOCX, CSV, TXT (text-based) | OCR of scanned or image-only documents (flagged for manual review instead) |
| Local single-user deployment | Multi-tenant SaaS, SSO, role-based access |

## Success criteria
1. Every high-priority finding has a source reference a reviewer can open. *Achieved: source-grounding rate 1.0.*
2. The system finds most planted stale and missing-field cases. *Achieved on the dev and holdout sets.*
3. Precision, recall and false-positive rate are reported per issue category. *Achieved.*
4. The prototype beats the baseline on a preselected metric (macro-F1) without an unacceptable drop elsewhere.
   *Achieved on the dev and holdout sets. Under vocabulary stress, the clean-case false-positive rate is worse than
   the baseline's. See the evaluation report.*
5. A reviewer can trace a finding to its evidence and record a decision with a reason. *Achieved.*

## Ethics and data
Synthetic data only. No external AI services process evidence; relevance analysis is local TF-IDF. No personal
data is collected. If a user study is run (RQ5), it needs university ethics approval first.
