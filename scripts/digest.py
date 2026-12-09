"""Print a compact digest of one domain's raw items + recent history, for analysis.

The analysing agent reads this instead of every raw file, so context stays small.

Usage: python scripts/digest.py --domain cybersecurity [--days 1] [--history-days 21]
"""
import argparse
import json
import re
from datetime import timedelta

import common
from classify import taxonomy


def _words(t: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{4,}", (t or "").lower())}


def rank(items: list[dict], cap: int) -> list[dict]:
    """Keep the `cap` most relevant news items: same-story clusters (several outlets) first, then
    source tier, classification confidence and full text. Videos are always kept.
    Each kept item gets `also_reported_by`: other outlets carrying the same story."""
    news = [i for i in items if i["kind"] == "news"]
    words = [_words(i["title"]) for i in news]
    cluster = list(range(len(news)))
    for x in range(len(news)):
        for y in range(x):
            if words[x] and words[y] and len(words[x] & words[y]) / len(words[x] | words[y]) >= 0.45:
                cluster[x] = cluster[y]
                break
    members = {}
    for idx, c in enumerate(cluster):
        members.setdefault(c, []).append(idx)
    for c, idxs in members.items():
        outlets = sorted({news[i]["source"] for i in idxs})
        for i in idxs:
            news[i]["also_reported_by"] = [o for o in outlets if o != news[i]["source"]][:6]
            news[i]["_score"] = (3 * min(len(outlets) - 1, 4) + {1: 3, 2: 2}.get(news[i]["tier"], 1)
                                 + news[i]["_conf"] + news[i]["_full"])
    # One representative per cluster first (best score), then the rest.
    reps = sorted((max(idxs, key=lambda i: news[i]["_score"]) for idxs in members.values()),
                  key=lambda i: -news[i]["_score"])
    rest = sorted((i for i in range(len(news)) if i not in set(reps)), key=lambda i: -news[i]["_score"])
    kept = [news[i] for i in (reps + rest)[:cap]]
    for i in kept + items:
        for k in ("_conf", "_full", "_score"):
            i.pop(k, None)
    return kept + [i for i in items if i["kind"] != "news"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", required=True)
    ap.add_argument("--days", type=int, default=1, help="raw folders to include, counting back from today")
    ap.add_argument("--history-days", type=int, default=21)
    ap.add_argument("--date", default="", help="YYYY-MM-DD run date (default today UTC)")
    ap.add_argument("--max", type=int, default=40, help="keep the N most relevant news items (videos always kept)")
    a = ap.parse_args()

    dom = next(d for d in taxonomy()["domains"] if d["id"] == a.domain)
    from datetime import date as _d
    today = _d.fromisoformat(a.date) if a.date else common.now_utc().date()
    items = []
    for k in range(a.days):
        folder = common.RAW / (today - timedelta(days=k)).isoformat() / a.domain
        for f in sorted(folder.glob("*.json")) if folder.exists() else []:
            it = json.loads(f.read_text(encoding="utf-8"))
            mts = [c["micro_topic"] for c in it.get("classification", []) if c["domain"] == a.domain]
            items.append({
                "item_id": it["id"], "kind": it["kind"], "title": it["title"], "source": it["source"],
                "tier": it.get("tier"), "url": it["url"], "published_at": it.get("published_at"), "countries": it.get("countries", []),
                "micro_topics": mts or ([None] if it["kind"] == "news" else []),
                "_conf": max((c.get("confidence") == "HIGH") * 2 + (c.get("confidence") in ("MEDIUM", "AI"))
                             for c in it.get("classification", [{}])), "_full": it.get("text_kind") == "full",
                "transcript_state": it.get("transcript_state"),
                "excerpt": (it.get("text") or it.get("description") or it.get("summary") or "")
                [: 2500 if it["kind"] == "video" else 700],
            })
    items = rank(items, a.max)
    cutoff = (today - timedelta(days=a.history_days)).isoformat()
    history = [h for h in common.load_json(common.INDEX, {"records": []})["records"]
               if h["domain"] == a.domain and cutoff <= h["date"] < today.isoformat() and h["status"] == "NEW_UPDATE"]
    print(json.dumps({
        "domain": a.domain, "domain_name": dom["name"],
        "micro_topics": [{"id": m["id"], "name": m["name"]} for m in dom["micro_topics"]],
        "items": items,
        "history": [{k: h.get(k) for k in ("date", "edition", "micro_topic", "headline", "summary", "event_type", "thread_id", "thread_title", "entities")}
                    for h in history[:60]],
    }, ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main()
