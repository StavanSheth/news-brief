"""Collect news from RSS sources, extract article text, classify, save raw items.

Saves raw/<YYYY-MM-DD>/<domain>/<item_id>.json, one file per item and domain.
Items already seen (same URL hash in state.json) are skipped, so re-runs are cheap.

Usage: python scripts/fetch_news.py [--domains ai,cybersecurity] [--hours 24] [--no-extract]
Prints a JSON summary on the last line.
"""
import argparse
import calendar
import html as html_lib
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import common
import feedparser
import trafilatura
from classify import classify_with_fallback, domain_ids
from countries import detect


def entry_time(e) -> datetime | None:
    t = e.get("published_parsed") or e.get("updated_parsed")
    return datetime.fromtimestamp(calendar.timegm(t), timezone.utc) if t else None


def extract(url: str) -> tuple[str, str | None]:
    """Article text plus the page's own date (YYYY-MM-DD) when trafilatura finds one."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": common.UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            html = r.read(3_000_000).decode("utf-8", "replace")
        if not html:
            return "", None
        text = trafilatura.extract(html, include_comments=False, include_tables=False) or ""
        meta = trafilatura.extract_metadata(html)
        return text, (meta.date if meta and meta.date else None)
    except Exception:  # noqa: BLE001 - extraction is best effort
        return "", None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--domains", default="", help="comma list of domain ids; default all")
    ap.add_argument("--hours", type=float, default=24)
    ap.add_argument("--no-extract", action="store_true", help="skip full-text extraction")
    a = ap.parse_args()
    run_cfg = common.load_yaml("run.yaml") if (common.CONFIG / "run.yaml").exists() else {}
    enabled = run_cfg.get("enabled_domains") or domain_ids()
    wanted = [d for d in a.domains.split(",") if d] or [d for d in domain_ids() if d in enabled]

    cfg = common.load_yaml("sources.yaml")
    state = common.load_json(common.STATE, {})
    seen = set(state.get("seen_urls", []))
    cutoff = common.now_utc().timestamp() - a.hours * 3600
    fetched_at = common.iso(common.now_utc())
    sources = [s for s in cfg["sources"] if s.get("enabled", True)
               and (not a.domains or set(s.get("domains", [])) & set(wanted))]
    cap = cfg.get("max_items_per_source_per_run", 25)

    def read(src):
        try:
            f = feedparser.parse(src["url"], agent=common.UA)
            out = []
            for e in f.entries[:cap]:
                t = entry_time(e)
                url = e.get("link")
                if not url or (t and t.timestamp() < cutoff):
                    continue
                uid = common.sha(url)
                if uid in seen:
                    continue
                out.append({"src": src, "e": e, "t": t, "url": url, "id": uid})
            return src["id"], out, None
        except Exception as ex:  # noqa: BLE001 - one bad source never stops the run
            return src["id"], [], str(ex)[:120]

    with ThreadPoolExecutor(12) as pool:
        feeds = list(pool.map(read, sources))
    candidates = [c for _, items, _ in feeds for c in items]
    errors = {sid: err for sid, _, err in feeds if err}

    if not a.no_extract:
        with ThreadPoolExecutor(8) as pool:
            texts = list(pool.map(lambda c: extract(c["url"]), candidates))
    else:
        texts = [("", None)] * len(candidates)

    saved, unclassified, by_domain = 0, 0, {}
    stale = 0
    for c, (text, page_date) in zip(candidates, texts):
        e, src = c["e"], c["src"]
        # Stale guard: undated feed entries are dated from the page itself; old pages are skipped.
        if c["t"] is None and page_date:
            try:
                pd = datetime.fromisoformat(page_date[:10]).replace(tzinfo=timezone.utc)
                if pd.timestamp() < cutoff - 86400:
                    stale += 1
                    continue
                c["t"] = pd
            except ValueError:
                pass
        title = e.get("title", "").strip()
        summary = html_lib.unescape(re.sub(r"<[^>]+>", " ", e.get("summary", "") or ""))
        summary = re.sub(r"\s+", " ", summary).strip()
        body = text or summary
        hits = classify_with_fallback(title, body, src.get("domains", []), wanted)
        seen.add(c["id"])
        if not hits:
            unclassified += 1
            continue
        item = {
            "id": c["id"], "kind": "news", "url": c["url"], "title": title,
            "source_id": src["id"], "source": src["name"], "tier": src.get("tier", 3),
            "published_at": common.iso(c["t"]), "fetched_at": fetched_at,
            "summary": summary[:1000], "text": body[:12000], "text_kind": "full" if text else "summary",
            "content_hash": common.sha(title + body),
            "classification": hits, "collector": "rss",
            "source_country": src.get("country"), "countries": detect(title, body, src.get("country")),
        }
        day = (c["t"] or common.now_utc()).astimezone(timezone.utc).strftime("%Y-%m-%d")
        for h in hits:
            path = common.RAW / day / h["domain"] / f"{c['id']}.json"
            common.save_json(path, item)
            by_domain[h["domain"]] = by_domain.get(h["domain"], 0) + 1
        saved += 1

    state["seen_urls"] = sorted(seen)[-50000:]
    state["last_news_fetch"] = fetched_at
    common.save_json(common.STATE, state)
    print(json.dumps({"sources": len(sources), "candidates": len(candidates), "saved": saved, "stale_skipped": stale,
                      "unclassified_skipped": unclassified, "by_domain": by_domain,
                      "source_errors": errors}, ensure_ascii=False))


if __name__ == "__main__":
    t0 = time.time()
    main()
