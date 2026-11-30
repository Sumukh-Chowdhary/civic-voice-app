"""Website knowledge service.

Centralized, grounded source of truth about the actual CivicVoice app.
Retrieval-based QA: score knowledge snippets against the query; Gemini is
only used to phrase answers grounded in retrieved facts (never invent).
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List

_KNOWLEDGE_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               "knowledge", "website_knowledge.json")

_WORD = re.compile(r"[a-z0-9ఀ-౿ऀ-ॿ]+", re.IGNORECASE)


def load_knowledge() -> Dict[str, Any]:
    with open(_KNOWLEDGE_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def _tokens(text: str) -> List[str]:
    return [t.lower() for t in _WORD.findall(text or "")]


def _snippets(knowledge: Dict[str, Any]) -> List[Dict[str, str]]:
    """Flatten knowledge into searchable snippets."""
    out: List[Dict[str, str]] = []

    def add(kind: str, title: str, text: str):
        if text:
            out.append({"kind": kind, "title": title, "text": text})

    add("summary", knowledge.get("app_name", ""), knowledge.get("summary", ""))
    add("purpose", "Purpose", knowledge.get("purpose", ""))
    add("languages", "Languages", ", ".join(knowledge.get("languages", [])))
    for s in knowledge.get("services", []):
        add("service", "Service", s)
    for c in knowledge.get("complaint_categories", []):
        add("category", c.get("name", ""),
            f"{c.get('name')} -> {c.get('department')}; examples: {', '.join(c.get('examples', []))}")
    for i, step in enumerate(knowledge.get("complaint_process", []), 1):
        add("process", f"Complaint process step {i}", step)
    add("documents", "Documents required", knowledge.get("documents_required", ""))
    add("confirmation", "Confirmation", "No complaint is submitted without explicit confirmation.")
    add("reference", "Reference id", knowledge.get("reference_id", ""))
    add("status", "Status values", ", ".join(knowledge.get("status_values", [])))
    for p in knowledge.get("pages", []):
        add("page", p.get("title", ""), f"{p.get('name')}: {p.get('description')}")
    for f in knowledge.get("faq", []):
        add("faq", f.get("q", ""), f.get("q", "") + " " + f.get("a", ""))
    return out


def retrieve(query: str, k: int = 5) -> List[Dict[str, str]]:
    """Keyword-overlap retrieval; returns top-k grounded snippets."""
    knowledge = load_knowledge()
    snippets = _snippets(knowledge)
    q = set(_tokens(query))
    scored = []
    for s in snippets:
        toks = set(_tokens(s["title"] + " " + s["text"]))
        overlap = len(q & toks)
        # small boost for faq + exact phrase
        score = overlap + (1 if s["kind"] == "faq" and overlap else 0)
        scored.append((score, s))
    scored.sort(key=lambda x: -x[0])
    top = [s for score, s in scored if score > 0][:k]
    if not top:  # fall back to summary + purpose so answer stays grounded
        top = snippets[:2]
    return top


def knowledge_overview() -> Dict[str, Any]:
    return load_knowledge()
