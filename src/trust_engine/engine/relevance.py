"""Relevance suggestions (roadmap Module D, Week 8).

Two signals, both computed locally (no evidence leaves the machine):
  1. control keyword hits (word-boundary matches), and
  2. TF-IDF cosine similarity between the evidence and every control profile,
     used to ask "does this text look more like a different control?".

Output is labelled origin='suggestion' and always cites the passages it used.
Document text is treated purely as data; nothing in it is interpreted as an
instruction, so embedded prompt-injection text has no effect.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Any, Dict, List, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .consistency import _keyword_re
from .fields import find_column
from .model import EvidenceItem, Finding
from .rules import ref

WEAK_RANK = 2  # with a single keyword hit, the target control must rank in the top 2


def control_profile(c: Dict[str, Any]) -> str:
    reqs = " ".join(r["description"] + " " + " ".join(r.get("required_fields", []))
                    for r in c["evidence_requirements"])
    return " ".join([c["title"], c["objective"], " ".join(c.get("keywords", [])) * 2, reqs]).replace("_", " ")


def _clean(text: str) -> str:
    return re.sub(r"[_=;|]", " ", text)


def rank_controls(text: str, all_controls: List[Dict[str, Any]]) -> List[Tuple[str, float]]:
    profiles = [control_profile(c) for c in all_controls]
    vec = TfidfVectorizer(stop_words="english", sublinear_tf=True).fit(profiles + [_clean(text)])
    sims = cosine_similarity(vec.transform([_clean(text)]), vec.transform(profiles))[0]
    return sorted(((c["control_id"], float(s)) for c, s in zip(all_controls, sims)), key=lambda t: -t[1])


def best_passages(item: EvidenceItem, control: Dict[str, Any], k: int = 2):
    texts = [_clean(p.text) for p in item.passages]
    if not texts:
        return []
    profile = control_profile(control)
    vec = TfidfVectorizer(stop_words="english").fit(texts + [profile])
    sims = cosine_similarity(vec.transform([profile]), vec.transform(texts))[0]
    order = sorted(range(len(texts)), key=lambda i: -sims[i])[:k]
    return [item.passages[i] for i in order]


def structural_fit(control: Dict[str, Any], item: EvidenceItem) -> bool:
    """True when a tabular artefact has every column its evidence type requires.
    System exports rarely contain topic words (a backup job export says
    'system, job_date, status', never 'backup'), so structure is the stronger cue."""
    if item.table is None:
        return False
    req = next((r for r in control["evidence_requirements"] if r["evidence_type"] == item.evidence_type), None)
    fields = (req or {}).get("required_fields", [])
    return bool(fields) and all(find_column(item, f) is not None for f in fields)


def check_relevance(control: Dict[str, Any], items: List[EvidenceItem], as_of: date,
                    all_controls: List[Dict[str, Any]]) -> List[Finding]:
    cid = control["control_id"]
    kw = _keyword_re(control.get("keywords", []))
    out: List[Finding] = []
    for it in items:
        if not it.usable or not it.passages or structural_fit(control, it):
            continue
        hits = sorted({m.group(0).lower().rstrip("s") for m in kw.finditer(it.full_text)})
        ranking = rank_controls(it.full_text, all_controls)
        rank = next(i for i, (c, _) in enumerate(ranking, start=1) if c == cid)
        top_id, top_sim = ranking[0]
        own_sim = dict(ranking)[cid]
        if hits and not (len(hits) == 1 and rank > WEAK_RANK):
            continue
        reason = ("contains none of the control's keywords" if not hits
                  else f"mentions only '{hits[0]}' once-off and ranks #{rank} of {len(ranking)} controls by text similarity")
        better = (f" Its text is most similar to {top_id} (similarity {top_sim:.2f} vs {own_sim:.2f} for {cid})."
                  if top_id != cid else "")
        passages = best_passages(it, control)
        out.append(Finding(
            cid, "WEAK_RELEVANCE", "RL-01", "needs_review",
            f"'{it.filename}' may not support {cid} ('{control['title']}'): it {reason}.{better}",
            [ref(it, p.location_ref, p.text) for p in passages] or [ref(it, "whole document")],
            f"Check the artefact was linked to the right control; if not, link evidence that shows "
            f"{control['title'].lower()}.",
            [it.evidence_id], origin="suggestion", key="weak-relevance"))
    return out
