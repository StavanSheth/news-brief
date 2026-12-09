"""Country tagging: which of the 50 tracked countries an item is about."""
import re
from functools import lru_cache

from common import load_yaml

MAX_COUNTRIES = 3


@lru_cache(maxsize=1)
def countries() -> list[dict]:
    return load_yaml("countries.yaml")["countries"]


@lru_cache(maxsize=1)
def by_gdelt_name() -> dict[str, str]:
    return {c["gdelt"].lower(): c["code"] for c in countries()}


@lru_cache(maxsize=1)
def _patterns() -> list[tuple[str, re.Pattern]]:
    out = []
    for c in countries():
        alts = "|".join(re.escape(a) for a in sorted(c["aliases"], key=len, reverse=True))
        # Case-sensitive: "US" must not match "us"; aliases are written in their proper case.
        out.append((c["code"], re.compile(r"(?<![\w.])(?:" + alts + r")(?![\w])")))
    return out


def detect(title: str, text: str, source_country: str | None = None) -> list[str]:
    """Up to 3 country codes: title mentions weigh 3, body mentions 1, source country 1."""
    title, text = title or "", (text or "")[:6000]
    scores = {}
    for code, rx in _patterns():
        s = 3 * len(rx.findall(title)) + min(5, len(rx.findall(text)))
        if s:
            scores[code] = s
    if source_country:
        scores[source_country] = scores.get(source_country, 0) + 1
    ranked = sorted(scores, key=lambda c: -scores[c])
    return [c for c in ranked if scores[c] >= 2 or c == source_country][:MAX_COUNTRIES]


def info() -> dict[str, dict]:
    return {c["code"]: {"name": c["name"], "region": c["region"]} for c in countries()}
