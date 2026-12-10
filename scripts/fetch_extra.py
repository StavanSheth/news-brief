"""Extra free sources that support past dates (no keys):

1. Google News RSS search with after:/before: date limits, per domain query and per country.
2. Wikipedia "Portal:Current events/<date>": curated daily events with source links
   (strong for geopolitics, government, conflicts, economy).
3. Hacker News (Algolia API): top tech stories of the day.

Items are saved like other collectors (raw/<date>/<domain>/<id>.json). Google News links are
news.google.com redirects to the original article; title, outlet and date come from the feed.

Usage: python scripts/fetch_extra.py --date 2026-12-07 [--domains a,b] [--only gnews,wiki,hn]
"""
import argparse
import html as html_lib
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import date as Date, datetime, timedelta, timezone

import common
import feedparser
from classify import classify, domain_ids
from countries import countries, detect

WIKI_UA = "news-brief/1.0 (personal daily news digest; https://github.com/StavanSheth/news-brief)"
# Wikipedia current-events headings -> domain hints.
WIKI_HEADINGS = {
    "armed conflicts": "geopolitics", "attacks": "geopolitics", "international relations": "geopolitics",
    "politics and elections": "national-politics", "law and crime": "disasters-public-safety",
    "business and economy": "finance", "science and technology": "research", "health and environment": "disasters-public-safety",
    "disasters and accidents": "disasters-public-safety", "arts and culture": None, "sports": "sports",
}


def get(url: str, ua: str = common.UA) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def save(item: dict, day: str, wanted: list[str], hint: str | None, seen: set) -> list[str]:
    if item["id"] in seen:
        return []
    hits = classify(item["title"], item.get("text", ""), wanted)
    cls = hits or ([{"domain": hint, "micro_topic": None, "score": 0, "confidence": "LOW"}] if hint in wanted
                   else [{"domain": "_unsorted", "micro_topic": None, "score": 0, "confidence": "UNSORTED"}])
    item["classification"] = cls
    for c in cls:
        common.save_json(common.RAW / day / c["domain"] / f"{item['id']}.json", item)
    seen.add(item["id"])
    return [c["domain"] for c in cls]


def gnews(day: str, wanted: list[str], seen: set, fetched_at: str) -> dict:
    cfg = common.load_yaml("gnews_queries.yaml")
    nxt = (Date.fromisoformat(day) + timedelta(days=1)).isoformat()
    jobs = [(d, q, None) for d in wanted for q in cfg["domains"].get(d, [])]
    jobs += [(None, f'"{c["name"]}" {cfg["country_theme"]}', c["code"]) for c in countries()]
    counts = {}
    for n, (dom, q, ccode) in enumerate(jobs, 1):
        url = ("https://news.google.com/rss/search?" +
               urllib.parse.urlencode({"q": f"{q} after:{day} before:{nxt}", "hl": "en-US", "gl": "US", "ceid": "US:en"}))
        try:
            f = feedparser.parse(url, agent=common.UA)
        except Exception as e:  # noqa: BLE001
            print(f"gnews {q[:40]}: {e}", file=sys.stderr)
            continue
        for e in f.entries[: cfg.get("max_per_query", 25)]:
            t = e.get("published_parsed")
            pub = datetime(*t[:6], tzinfo=timezone.utc) if t else None
            if pub and pub.date().isoformat() != day:
                continue
            src = (e.get("source") or {}).get("title") or ""
            title = re.sub(r"\s+-\s+" + re.escape(src) + r"$", "", e.get("title", "")).strip() if src else e.get("title", "")
            desc = html_lib.unescape(re.sub(r"<[^>]+>", " ", e.get("summary", ""))).strip()
            item = {"id": common.sha(e.link), "kind": "news", "url": e.link, "title": title,
                    "source_id": "gnews:" + common.slug(src), "source": src or "Google News", "tier": 3,
                    "published_at": common.iso(pub), "fetched_at": fetched_at, "collector": "google-news",
                    "source_country": None, "countries": detect(title, desc, ccode),
                    "summary": desc[:500], "text": desc[:2000], "text_kind": "title_only",
                    "content_hash": common.sha(title)}
            for d in save(item, day, wanted, dom, seen):
                counts[d] = counts.get(d, 0) + 1
        if n % 20 == 0:
            print(f"gnews {n}/{len(jobs)}", file=sys.stderr, flush=True)
        time.sleep(1.2)
    return counts


def wiki(day: str, wanted: list[str], seen: set, fetched_at: str) -> dict:
    d = Date.fromisoformat(day)
    page = f"Portal:Current_events/{d.year}_{d.strftime('%B')}_{d.day}"
    api = ("https://en.wikipedia.org/w/api.php?action=parse&prop=wikitext&format=json&formatversion=2&page="
           + urllib.parse.quote(page))
    try:
        text = json.loads(get(api, WIKI_UA)).get("parse", {}).get("wikitext", "")
    except Exception as e:  # noqa: BLE001
        print(f"wiki {page}: {e}", file=sys.stderr)
        return {"error": str(e)[:80]}
    counts, hint, parent = {}, None, ""
    for line in text.splitlines():
        h = re.match(r"^'''(.+?)'''", line.strip()) or re.match(r"^;\s*(.+)$", line.strip())
        if h:
            name = h.group(1).lower()
            hint = next((v for k, v in WIKI_HEADINGS.items() if k in name), hint)
            continue
        m = re.match(r"^(\*+)\s*(.+)$", line)
        if not m:
            continue
        body = m.group(2)
        links = re.findall(r"\[(https?://\S+)\s+([^\]]+)\]", body)
        clean = re.sub(r"\[https?://\S+\s+[^\]]+\]", "", body)
        clean = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", clean)
        clean = re.sub(r"'{2,}|<[^>]+>|\{\{[^}]*\}\}", "", clean).strip()
        if not links:
            parent = clean  # a topic bullet; its child bullets carry the sources
            continue
        if len(m.group(1)) > 1 and parent:
            clean = f"{parent}: {clean}"
        url, src = links[0]
        item = {"id": common.sha(url), "kind": "news", "url": url, "title": clean[:300],
                "source_id": "wiki-current-events", "source": f"{src.strip('() ')} (via Wikipedia Current events)",
                "tier": 2, "published_at": f"{day}T12:00:00+00:00", "fetched_at": fetched_at,
                "collector": "wikipedia-current-events", "source_country": None,
                "countries": detect(clean, ""), "summary": clean[:500], "text": clean,
                "text_kind": "summary", "content_hash": common.sha(clean),
                "other_sources": [{"url": u, "source": s} for u, s in links[1:4]]}
        if hint is None and any(k in (parent or "").lower() for k in ("sport", "football", "cricket")):
            continue
        for dd in save(item, day, wanted, hint, seen):
            counts[dd] = counts.get(dd, 0) + 1
    return counts


def hn(day: str, wanted: list[str], seen: set, fetched_at: str) -> dict:
    start = int(datetime.fromisoformat(day + "T00:00:00+00:00").timestamp())
    url = ("https://hn.algolia.com/api/v1/search?tags=story&hitsPerPage=60&numericFilters="
           + urllib.parse.quote(f"created_at_i>{start},created_at_i<{start + 86400},points>60"))
    counts = {}
    for h in json.loads(get(url)).get("hits", []):
        link = h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}"
        item = {"id": common.sha(link), "kind": "news", "url": link, "title": h.get("title", ""),
                "source_id": "hn", "source": "Hacker News", "tier": 3,
                "published_at": common.iso(datetime.fromtimestamp(h["created_at_i"], timezone.utc)),
                "fetched_at": fetched_at, "collector": "hacker-news", "source_country": None,
                "countries": detect(h.get("title", ""), ""), "summary": f"{h.get('points')} points, "
                f"{h.get('num_comments')} comments", "text": "", "text_kind": "title_only",
                "content_hash": common.sha(h.get("title", ""))}
        for d in save(item, day, wanted, "software-engineering", seen):
            counts[d] = counts.get(d, 0) + 1
    return counts


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--domains", default="")
    ap.add_argument("--only", default="gnews,wiki,hn")
    a = ap.parse_args()
    run_cfg = common.load_yaml("run.yaml") if (common.CONFIG / "run.yaml").exists() else {}
    enabled = run_cfg.get("enabled_domains") or domain_ids()
    wanted = [d for d in a.domains.split(",") if d] or [d for d in domain_ids() if d in enabled]
    seen = {f.stem for f in common.RAW.glob(f"{a.date}/*/*.json")}
    fetched_at = common.iso(common.now_utc())
    out = {"date": a.date}
    for name, fn in (("wiki", wiki), ("hn", hn), ("gnews", gnews)):
        if name in a.only:
            try:
                out[name] = fn(a.date, wanted, seen, fetched_at)
            except Exception as e:  # noqa: BLE001 - one source failing never stops the others
                out[name] = {"error": str(e)[:120]}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
