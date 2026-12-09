"""Deterministic keyword classifier: text -> up to N micro-topics (spec 02 §8).

Scoring: title hits count 3, body hits count 1; a negative keyword vetoes.
Only micro-topics in the item's candidate domains are considered when given.
"""
import re
from functools import lru_cache

from common import load_yaml

MIN_SCORE = 3  # one title hit, or three body hits


@lru_cache(maxsize=1)
def taxonomy() -> dict:
    return load_yaml("taxonomy.yaml")


def _stem(word: str) -> str:
    w = word.lower()
    for end, rep in (("ies", "y"), ("es", ""), ("s", "")):
        if len(w) > 3 and w.endswith(end) and not w.endswith("ss"):
            return w[: -len(end)] + rep
    return w


@lru_cache(maxsize=4096)
def _rx(word: str) -> re.Pattern:
    """Whole-word match that also accepts the singular/plural form of the last word."""
    head, _, last = word.rpartition(" ")
    base = _stem(last)
    if base.endswith("y") and len(base) > 3:
        tail = re.escape(base[:-1]) + r"(?:y|ies)"
    else:
        tail = re.escape(base) + r"(?:s|es)?"
    pat = (re.escape(head) + r"\s+" if head else "") + tail
    # Short all-caps acronyms (RAG, MCP, GPU) must match case-sensitively.
    flags = 0 if (word.isupper() and len(word) <= 4) else re.I
    return re.compile(r"(?<![\w-])" + pat + r"(?![\w-])", flags)


def classify(title: str, body: str, domains: list[str] | None = None) -> list[dict]:
    tax = taxonomy()
    cap = tax.get("max_micro_topics_per_content", 2)
    title, body = title or "", (body or "")[:6000]
    hits = []
    for d in tax["domains"]:
        if domains and d["id"] not in domains:
            continue
        for m in d["micro_topics"]:
            if any(_rx(n).search(title) or _rx(n).search(body) for n in m.get("negative_keywords", [])):
                continue
            score = sum(3 for k in m["keywords"] if _rx(k).search(title))
            score += sum(min(3, len(_rx(k).findall(body))) for k in m["keywords"])
            if score >= MIN_SCORE:
                hits.append({"domain": d["id"], "micro_topic": m["id"], "score": score})
    hits.sort(key=lambda h: -h["score"])
    for h in hits:
        h["confidence"] = "HIGH" if h["score"] >= 2 * MIN_SCORE else "MEDIUM"
    return hits[:cap]


def classify_with_fallback(title: str, body: str, hint_domains: list[str], wanted: list[str]) -> list[dict]:
    """Micro-topic hits, else LOW confidence at the source's hinted domain level (spec 02)."""
    hits = classify(title, body, wanted)
    if hits:
        return hits
    doms = [d for d in hint_domains if d in wanted][:taxonomy().get("max_micro_topics_per_content", 2)]
    return [{"domain": d, "micro_topic": None, "score": 0, "confidence": "LOW"} for d in doms]


def domain_ids() -> list[str]:
    return [d["id"] for d in taxonomy()["domains"]]
