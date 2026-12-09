"""Print a compact digest of one domain's raw items + recent history, for analysis.

The analysing agent reads this instead of every raw file, so context stays small.

Usage: python scripts/digest.py --domain cybersecurity [--days 1] [--history-days 21]
"""
import argparse
import json
from datetime import timedelta

import common
from classify import taxonomy


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", required=True)
    ap.add_argument("--days", type=int, default=1, help="raw folders to include, counting back from today")
    ap.add_argument("--history-days", type=int, default=21)
    ap.add_argument("--date", default="", help="YYYY-MM-DD run date (default today UTC)")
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
                "transcript_state": it.get("transcript_state"),
                "excerpt": (it.get("text") or it.get("description") or it.get("summary") or "")
                [: 2500 if it["kind"] == "video" else 700],
            })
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
