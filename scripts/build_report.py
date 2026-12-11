"""Merge per-domain analysis files into one edition, validate it, update the archive,
and render the site (Today + Archive) and a standalone HTML report.

Inputs:  reports/work/<run_id>/<domain>.json   (one per analysed domain, see SKILL.md)
         reports/work/<run_id>/front.json      (optional: lead headline + summary bullets)
Outputs: reports/<run_id>.json, reports/<run_id>.html, index.json,
         site/index.html + site/today.json + site/archive.json, docs/ (copy for GitHub Pages)

Usage: python scripts/build_report.py --run-id 2026-12-09-morning
Re-running with the same run id replaces that edition: it never duplicates archive records.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

import common
from classify import taxonomy
from countries import info as country_info

STATUSES = {"NEW_UPDATE", "NO_MAJOR_UPDATE", "NO_RELEVANT_CONTENT", "INSUFFICIENT_EVIDENCE",
            "ERROR", "BUDGET_SKIPPED", "NOT_RUN"}
SITE = common.ROOT / "site"
DOCS = common.ROOT / "docs"
TEMPLATE = common.ROOT / "templates" / "page.html"
STORY_KEYS = ("headline", "summary", "what", "why", "next", "importance", "event_type", "entities",
              "evidence", "thread", "reclassified_from")
MAX_STORIES = 4
# When an agent lists a micro-topic twice, the most informative status wins.
RANK = {"NOT_RUN": 0, "NO_RELEVANT_CONTENT": 1, "BUDGET_SKIPPED": 2, "NO_MAJOR_UPDATE": 3,
        "INSUFFICIENT_EVIDENCE": 4, "ERROR": 5, "NEW_UPDATE": 6}


def known_items(run_date: str) -> dict[str, dict]:
    """item_id -> {url, countries} for raw items (provenance check + country tags)."""
    out = {}
    for f in common.RAW.glob("*/*/*.json"):
        if f.parent.parent.name >= str(int(run_date[:4]) - 1):
            try:
                it = json.loads(f.read_text(encoding="utf-8"))
                out[it["id"]] = {"url": it["url"], "countries": it.get("countries", [])}
            except Exception:  # noqa: BLE001
                pass
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True, help="YYYY-MM-DD-morning|night")
    a = ap.parse_args()
    run_id = a.run_id
    date, edition = run_id[:10], run_id[11:].upper()
    work = common.REPORTS / "work" / run_id
    if not work.exists():
        sys.exit(f"no analysis folder {work}")
    tax = taxonomy()
    names = {d["id"]: d["name"] for d in tax["domains"]}
    mt_names = {m["id"]: m["name"] for d in tax["domains"] for m in d["micro_topics"]}
    items_by_id = known_items(date)
    urls = {k: v["url"] for k, v in items_by_id.items()}
    cinfo = country_info()
    problems = []

    domains, videos, opps, watch = {}, [], [], []
    for f in sorted(work.glob("*.json")):
        if f.stem == "front" or f.stem.startswith(("triage", "_")):
            continue
        w = json.loads(f.read_text(encoding="utf-8"))
        did = w["domain"]
        rows = {}
        for m in w.get("micro_topics", []):
            mid = m.get("micro_topic")
            if mid not in mt_names or not mid.startswith(did + "."):
                problems.append(f"{did}: unknown micro-topic {mid}, entry skipped")
                continue
            st = m.get("status", "ERROR")
            if st not in STATUSES:
                problems.append(f"{mid}: bad status {st}")
                st = "ERROR"
            # New format has `stories`; the old flat format is one story.
            stories = m.get("stories")
            if stories is None:
                stories = [{k: m[k] for k in STORY_KEYS if k in m}] if (m.get("headline") or m.get("evidence")) else []
            kept = []
            for s in stories:
                # Shape guard: a malformed agent story is dropped, never allowed to crash the build.
                imp = s.get("importance")
                if isinstance(imp, str) and imp.isdigit():
                    s["importance"] = imp = int(imp)
                if (imp is not None and not isinstance(imp, int)) or not isinstance(s.get("evidence", []), list)                         or not isinstance(s.get("thread") or {}, dict) or not isinstance(s.get("entities") or [], list):
                    problems.append(f"{mid}: malformed story dropped: {str(s.get('headline', ''))[:60]}")
                    continue
                ev = [e for e in s.get("evidence", []) if e.get("item_id") in urls or str(e.get("url", "")).startswith("http")]
                for e in ev:
                    e["url"] = e.get("url") or urls.get(e["item_id"])
                if not ev:
                    if st == "NEW_UPDATE":
                        problems.append(f"{mid}: story without evidence dropped: {s.get('headline', '')[:60]}")
                    continue
                if s.get("reclassified_from"):
                    problems.append(f"{mid}: story moved from {s['reclassified_from']}: {s.get('headline', '')[:60]}")
                s["evidence"] = ev
                cs = []
                for e in ev:
                    for c in items_by_id.get(e.get("item_id"), {}).get("countries", []):
                        if c not in cs:
                            cs.append(c)
                s["countries"] = cs[:3]
                s["story_id"] = common.sha(run_id + mid + s.get("headline", ""))
                kept.append(s)
            if st == "NEW_UPDATE" and not kept:
                problems.append(f"{mid}: NEW_UPDATE without evidence -> INSUFFICIENT_EVIDENCE")
                st = "INSUFFICIENT_EVIDENCE"
            row = rows.setdefault(mid, {"micro_topic": mid, "name": mt_names[mid], "status": st, "stories": []})
            row["stories"] += kept[: MAX_STORIES - len(row["stories"])]
            if RANK[st] > RANK[row["status"]]:
                row["status"] = st
        # Every micro-topic of an analysed domain gets a status (spec 02 completeness).
        dom = next(d for d in tax["domains"] if d["id"] == did)
        domains[did] = [rows.get(mt["id"]) or {"micro_topic": mt["id"], "name": mt["name"],
                                                 "status": "NO_RELEVANT_CONTENT", "stories": []}
                        for mt in dom["micro_topics"]]
        for v in w.get("videos", []):
            v["domain"] = did
            v["countries"] = items_by_id.get(v.get("item_id"), {}).get("countries", [])
            videos.append(v)
        opps += [dict(o, domain=did) for o in w.get("opportunities", []) if o.get("evidence")]
        watch += [dict(x, domain=did) if isinstance(x, dict) else {"text": x, "domain": did} for x in w.get("watch", [])]

    new = [dict(s, domain=d, micro_topic=m["micro_topic"], name=m["name"])
           for d, ms in domains.items() for m in ms if m["status"] == "NEW_UPDATE" for s in m["stories"]]
    new.sort(key=lambda s: (-int(s.get("importance") or 2), -len(s["evidence"])))
    front = common.load_json(work / "front.json", {})
    lead = front.get("headline") or (new[0]["headline"] if new else "No major updates in this edition")
    summary = front.get("summary") or [{"text": f"{names[m['domain']]}: {m['headline']}", "evidence": m["evidence"][:2]}
                                       for m in new[:5]]
    threads = [dict(m["thread"], domain=m["domain"], micro_topic=m["micro_topic"], evidence=m["evidence"][:3], countries=m.get("countries", []))
               for m in new if m.get("thread") and m["thread"].get("before")]

    report = {
        "run_id": run_id, "date": date, "edition": edition, "generated_at": common.iso(common.now_utc()),
        "lead": lead, "summary": summary, "top_events": new[:6], "threads": threads[:8],
        "board": [{"domain": d["id"], "name": d["name"],
                   "cells": [{"micro_topic": c["micro_topic"], "name": c["name"], "status": c["status"]}
                             for c in domains[d["id"]]] if d["id"] in domains else
                   [{"micro_topic": m["id"], "name": m["name"], "status": "NOT_RUN"} for m in d["micro_topics"]]}
                  for d in tax["domains"]],
        "domains": [{"domain": d, "name": names[d], "micro_topics": ms} for d, ms in domains.items()],
        "videos": videos, "opportunities": opps, "watch": watch[:10], "problems": problems,
        "country_info": cinfo,
    }
    counts = {}
    for d, ms in domains.items():
        for m in ms:
            for st in m["stories"]:
                for c in st.get("countries", []):
                    counts.setdefault(c, {"code": c, "new": 0, "stories": 0, "domains": set()})
                    counts[c]["stories"] += 1
                    counts[c]["new"] += m["status"] == "NEW_UPDATE"
                    counts[c]["domains"].add(d)
    report["countries"] = sorted(({**v, "domains": len(v["domains"]), **cinfo.get(k, {"name": k, "region": "Other"})}
                                  for k, v in counts.items()), key=lambda x: -x["stories"])
    common.save_json(common.REPORTS / f"{run_id}.json", report)

    # Archive: replace this run's records (idempotent), then append.
    index = common.load_json(common.INDEX, {"records": []})
    index["records"] = [r for r in index["records"] if r["run_id"] != run_id]
    for d, ms in domains.items():
        for m in ms:
            if m["status"] not in ("NEW_UPDATE", "INSUFFICIENT_EVIDENCE", "NO_MAJOR_UPDATE"):
                continue
            for s in m["stories"] or [{"story_id": common.sha(run_id + m["micro_topic"]), "evidence": []}]:
                th = s.get("thread") or {}
                index["records"].append({
                    "run_id": run_id, "story_id": s["story_id"], "date": date, "edition": edition,
                    "domain": d, "domain_name": names[d],
                    "micro_topic": m["micro_topic"], "micro_topic_name": m["name"], "status": m["status"],
                    "headline": s.get("headline") or m["name"], "summary": s.get("summary", ""),
                    "event_type": s.get("event_type"),
                    "sources": [{"source": e.get("source"), "url": e.get("url")} for e in s["evidence"]],
                    "countries": s.get("countries", []),
                    "entities": s.get("entities", []), "thread_id": th.get("id"), "thread_title": th.get("title"),
                })
    index["records"].sort(key=lambda r: (r["date"], r["edition"]), reverse=True)
    common.save_json(common.INDEX, index)

    # Stats: domain x country counts for this edition.
    import csv
    with open(common.REPORTS / f"{run_id}-stats.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["domain", "country", "stories", "new_update_stories", "sources"])
        cells = {}
        for r in index["records"]:
            if r["run_id"] != run_id:
                continue
            for c in r.get("countries") or ["(none)"]:
                k = (r["domain"], c)
                x = cells.setdefault(k, [0, 0, 0])
                x[0] += 1
                x[1] += r["status"] == "NEW_UPDATE"
                x[2] += len(r["sources"])
        for (d, c), (n, nu, src) in sorted(cells.items()):
            w.writerow([d, c, n, nu, src])

    # Site: one page that loads today.json + archive.json; standalone report inlines both.
    SITE.mkdir(exist_ok=True)
    common.save_json(SITE / "today.json", report)
    common.save_json(SITE / "archive.json", index["records"])
    page = TEMPLATE.read_text(encoding="utf-8")
    (SITE / "index.html").write_text(page, encoding="utf-8")
    inline = json.dumps({"today": report, "archive": index["records"]}, ensure_ascii=False).replace("</", "<\\/")
    standalone = page.replace("<!--DATA-->", f'<script id="data" type="application/json">{inline}</script>')
    (common.REPORTS / f"{run_id}.html").write_text(standalone, encoding="utf-8")
    # Copy only the site's own files: other pages in docs/ (e.g. architecture.html) must survive a rebuild.
    DOCS.mkdir(exist_ok=True)
    for name in ("index.html", "today.json", "archive.json"):
        shutil.copy2(SITE / name, DOCS / name)

    print(json.dumps({"run_id": run_id, "domains": len(domains), "new_updates": len(new),
                      "videos": len(videos), "archive_records": len(index["records"]), "problems": problems}))


if __name__ == "__main__":
    main()
