"""Save web-search (or hand-collected) results as raw items, filed like the other collectors.

Used when the Python collectors cannot reach the internet (e.g. a claude.ai sandbox), and for the
gap-fill / corroboration searches. Input: a JSON file with a list of results:
  [{"title": "...", "url": "https://...", "source": "Reuters", "published": "2026-12-09",
    "snippet": "one or two sentences from the result", "domain": "geopolitics"}]
`domain` is an optional hint used only when the keywords match nothing. `published` may be a date or
an ISO timestamp; results dated more than 2 days before --date are skipped as stale.

Usage: python scripts/add_items.py --date 2026-12-09 --file results.json
Prints counts per domain. Items already present (same URL) are skipped.
"""
import argparse
import json
from datetime import date as Date, timedelta

import common
from classify import classify, domain_ids
from countries import detect


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--file", required=True)
    a = ap.parse_args()

    wanted = domain_ids()
    floor = (Date.fromisoformat(a.date) - timedelta(days=2)).isoformat()
    results = json.loads(open(a.file, encoding="utf-8").read())
    fetched_at = common.iso(common.now_utc())
    counts, skipped = {}, {"no_url": 0, "stale": 0, "duplicate": 0}

    for r in results:
        url, title = (r.get("url") or "").strip(), (r.get("title") or "").strip()
        if not url.startswith("http") or not title:
            skipped["no_url"] += 1
            continue
        pub = (r.get("published") or a.date)[:10]
        if pub < floor:
            skipped["stale"] += 1
            continue
        item_id = "web-" + common.sha(url)[:12]
        if list((common.RAW / a.date).glob(f"*/{item_id}.json")):
            skipped["duplicate"] += 1
            continue
        snippet = (r.get("snippet") or "").strip()
        item = {"id": item_id, "kind": "news", "url": url, "title": title,
                "source_id": "web:" + common.slug(r.get("source") or "web"), "source": r.get("source") or "web",
                "tier": 3, "published_at": pub + "T12:00:00+00:00", "fetched_at": fetched_at,
                "collector": "web-search", "source_country": None, "countries": detect(title, snippet),
                "summary": snippet[:500], "text": snippet[:2000], "text_kind": "snippet",
                "content_hash": common.sha(title)}
        hint = r.get("domain")
        hits = classify(title, snippet, wanted)
        item["classification"] = hits or (
            [{"domain": hint, "micro_topic": None, "score": 0, "confidence": "LOW"}] if hint in wanted
            else [{"domain": "_unsorted", "micro_topic": None, "score": 0, "confidence": "UNSORTED"}])
        for c in item["classification"]:
            common.save_json(common.RAW / a.date / c["domain"] / f"{item_id}.json", item)
            counts[c["domain"]] = counts.get(c["domain"], 0) + 1

    print(json.dumps({"date": a.date, "saved_by_domain": counts, "skipped": skipped}, ensure_ascii=False))


if __name__ == "__main__":
    main()
