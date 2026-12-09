"""Collect real news for one past (or current) day from the GDELT archive (free, no key).

Per domain: the queries in config/gdelt_queries.yaml. Country sweep: one query per tracked
country. Every article keeps its original URL, GDELT `seendate`, and source country; text is
extracted with trafilatura. Items are keyword-classified; unmatched ones are kept as
`micro_topic: null, confidence: UNSORTED` for the AI triage step to sort or drop.

Usage: python scripts/fetch_gdelt.py --date 2026-12-07 [--domains a,b] [--no-countries]
"""
import argparse
import sys
import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import common
import trafilatura
from classify import classify, domain_ids
from countries import by_gdelt_name, countries, detect

API = "https://api.gdeltproject.org/api/v2/doc/doc?"
PAUSE = 6.5  # GDELT allows one request every 5 seconds
_last = [0.0]


def gdelt(query: str, day: str, maxrec: int) -> tuple[list[dict], str | None]:
    d = day.replace("-", "")
    params = {"query": query + " sourcelang:english", "mode": "artlist", "format": "json",
              "maxrecords": maxrec, "sort": "hybridrel",
              "startdatetime": d + "000000", "enddatetime": d + "235959"}
    url = API + urllib.parse.urlencode(params)
    for attempt in range(6):
        wait = PAUSE - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            body = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": common.UA}),
                                          timeout=60).read().decode("utf-8", "replace")
            if not body.strip().startswith("{"):
                return [], body.strip()[:120]  # GDELT reports query errors as plain text
            return json.loads(body).get("articles", []), None
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(15 * (attempt + 1))
                continue
            return [], f"HTTP {e.code}"
        except Exception as e:  # noqa: BLE001
            err = str(e)[:120]
    return [], f"gave up: {err if 'err' in dir() else 'rate limited'}"


def extract(url: str) -> str:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": common.UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            html = r.read(3_000_000).decode("utf-8", "replace")
        return (trafilatura.extract(html, include_comments=False, include_tables=False) or "") if html else ""
    except Exception:  # noqa: BLE001
        return ""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True, help="YYYY-MM-DD (UTC day)")
    ap.add_argument("--domains", default="")
    ap.add_argument("--no-countries", action="store_true")
    a = ap.parse_args()
    cfg = common.load_yaml("gdelt_queries.yaml")
    run_cfg = common.load_yaml("run.yaml") if (common.CONFIG / "run.yaml").exists() else {}
    enabled = run_cfg.get("enabled_domains") or domain_ids()
    wanted = [d for d in a.domains.split(",") if d] or [d for d in domain_ids() if d in enabled]
    state = common.load_json(common.STATE, {})
    seen = set(state.get("seen_urls", []))
    gname = by_gdelt_name()
    fetched_at = common.iso(common.now_utc())

    # 1. Query GDELT (sequential, rate limited).
    found, errors = {}, {}
    jobs = [(dom, q) for dom in wanted for q in cfg["domains"].get(dom, [])]
    if not a.no_countries:
        enabled_c = set(run_cfg.get("enabled_countries") or [c["code"] for c in countries()])
        cl = [c for c in countries() if c["code"] in enabled_c]
        for i in range(0, len(cl), 10):  # 10 countries per query keeps GDELT calls low
            group = " OR ".join("sourcecountry:" + c["gdelt"].replace(" ", "").lower() for c in cl[i:i + 10])
            jobs.append((None, f'{cfg["country_theme"]} ({group})'))
    for n, (dom, q) in enumerate(jobs, 1):
        arts, err = gdelt(q, a.date, cfg.get("max_records", 60) if dom else 150)
        print(f"[{n}/{len(jobs)}] {dom or 'countries'}: {len(arts)} articles {err or ''}", file=sys.stderr, flush=True)
        if err:
            errors[q[:60]] = err
        for art in arts:
            uid = common.sha(art["url"])
            if uid in seen or uid in found:
                continue
            found[uid] = {"art": art, "hint": dom}

    # 2. Classify on title first, extract text for the kept ones (capped per domain).
    per_dom_cap = cfg.get("max_extract_per_domain_per_day", 40)
    plan, per_dom = [], {}
    for uid, f in found.items():
        title = (f["art"].get("title") or "").strip()
        hits = classify(title, "", wanted)
        doms = [h["domain"] for h in hits] or ([f["hint"]] if f["hint"] else [])
        key = doms[0] if doms else "_unsorted"
        if per_dom.get(key, 0) >= (per_dom_cap if key != "_unsorted" else per_dom_cap * 3):
            continue
        per_dom[key] = per_dom.get(key, 0) + 1
        plan.append((uid, f, title))
    print(f"extracting text for {len(plan)} articles", file=sys.stderr, flush=True)
    with ThreadPoolExecutor(16) as pool:
        texts = list(pool.map(lambda p: extract(p[1]["art"]["url"]), plan))

    saved, by_domain = 0, {}
    for (uid, f, title), text in zip(plan, texts):
        art = f["art"]
        sc = gname.get((art.get("sourcecountry") or "").lower())
        seen_dt = datetime.strptime(art["seendate"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        hits = classify(title, text, wanted)
        if hits:
            cls = hits
        elif f["hint"]:
            cls = [{"domain": f["hint"], "micro_topic": None, "score": 0, "confidence": "LOW"}]
        else:
            cls = [{"domain": "_unsorted", "micro_topic": None, "score": 0, "confidence": "UNSORTED"}]
        item = {
            "id": uid, "kind": "news", "url": art["url"], "title": title,
            "source_id": "gdelt:" + art.get("domain", ""), "source": art.get("domain", ""), "tier": 3,
            "published_at": common.iso(seen_dt), "fetched_at": fetched_at, "collector": "gdelt",
            "source_country": sc, "countries": detect(title, text, sc),
            "summary": "", "text": text[:12000], "text_kind": "full" if text else "title_only",
            "content_hash": common.sha(title + text), "classification": cls,
        }
        for c in cls:
            common.save_json(common.RAW / a.date / c["domain"] / f"{uid}.json", item)
            by_domain[c["domain"]] = by_domain.get(c["domain"], 0) + 1
        seen.add(uid)
        saved += 1
    state["seen_urls"] = sorted(seen)[-80000:]
    common.save_json(common.STATE, state)
    print(json.dumps({"date": a.date, "queries": len(jobs), "found": len(found), "saved": saved,
                      "by_domain": by_domain, "query_errors": errors}, ensure_ascii=False))


if __name__ == "__main__":
    main()
