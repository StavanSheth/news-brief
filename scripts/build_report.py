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

STATUSES = {"NEW_UPDATE", "NO_MAJOR_UPDATE", "NO_RELEVANT_CONTENT", "INSUFFICIENT_EVIDENCE",
            "ERROR", "BUDGET_SKIPPED", "NOT_RUN"}
SITE = common.ROOT / "site"
DOCS = common.ROOT / "docs"
TEMPLATE = common.ROOT / "templates" / "page.html"


def known_urls(run_date: str) -> dict[str, str]:
    """item_id -> url for raw items near the run date (provenance check)."""
    out = {}
    for f in common.RAW.glob("*/*/*.json"):
        if f.parent.parent.name >= str(int(run_date[:4]) - 1):
            try:
                it = json.loads(f.read_text(encoding="utf-8"))
                out[it["id"]] = it["url"]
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
    urls = known_urls(date)
    problems = []

    domains, videos, opps, watch = {}, [], [], []
    for f in sorted(work.glob("*.json")):
        if f.stem == "front":
            continue
        w = json.loads(f.read_text(encoding="utf-8"))
        did = w["domain"]
        rows = {}
        for m in w.get("micro_topics", []):
            st = m.get("status", "ERROR")
            if st not in STATUSES:
                problems.append(f"{m.get('micro_topic')}: bad status {st}")
                st = "ERROR"
            ev = [e for e in m.get("evidence", []) if e.get("item_id") in urls or str(e.get("url", "")).startswith("http")]
            for e in ev:
                e["url"] = e.get("url") or urls.get(e["item_id"])
            if st == "NEW_UPDATE" and not ev:
                problems.append(f"{m['micro_topic']}: NEW_UPDATE without evidence -> INSUFFICIENT_EVIDENCE")
                st = "INSUFFICIENT_EVIDENCE"
            m.update(status=st, evidence=ev, name=mt_names.get(m["micro_topic"], m["micro_topic"]))
            rows[m["micro_topic"]] = m
        # Every micro-topic of an analysed domain gets a status (spec 02 completeness).
        dom = next(d for d in tax["domains"] if d["id"] == did)
        domains[did] = [rows.get(mt["id"]) or {"micro_topic": mt["id"], "name": mt["name"],
                                                 "status": "NO_RELEVANT_CONTENT", "evidence": []}
                        for mt in dom["micro_topics"]]
        for v in w.get("videos", []):
            v["domain"] = did
            videos.append(v)
        opps += [dict(o, domain=did) for o in w.get("opportunities", []) if o.get("evidence")]
        watch += [dict(x, domain=did) if isinstance(x, dict) else {"text": x, "domain": did} for x in w.get("watch", [])]

    new = [dict(m, domain=d) for d, ms in domains.items() for m in ms if m["status"] == "NEW_UPDATE"]
    new.sort(key=lambda m: (-int(m.get("importance", 2)), -len(m["evidence"])))
    front = common.load_json(work / "front.json", {})
    lead = front.get("headline") or (new[0]["headline"] if new else "No major updates in this edition")
    summary = front.get("summary") or [{"text": f"{names[m['domain']]}: {m['headline']}", "evidence": m["evidence"][:2]}
                                       for m in new[:5]]
    threads = [dict(m["thread"], domain=m["domain"], micro_topic=m["micro_topic"], evidence=m["evidence"][:3])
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
    }
    common.save_json(common.REPORTS / f"{run_id}.json", report)

    # Archive: replace this run's records (idempotent), then append.
    index = common.load_json(common.INDEX, {"records": []})
    index["records"] = [r for r in index["records"] if r["run_id"] != run_id]
    for d, ms in domains.items():
        for m in ms:
            if m["status"] in ("NEW_UPDATE", "INSUFFICIENT_EVIDENCE", "NO_MAJOR_UPDATE"):
                th = m.get("thread") or {}
                index["records"].append({
                    "run_id": run_id, "date": date, "edition": edition, "domain": d, "domain_name": names[d],
                    "micro_topic": m["micro_topic"], "micro_topic_name": m["name"], "status": m["status"],
                    "headline": m.get("headline") or m["name"], "summary": m.get("summary", ""),
                    "sources": [{"source": e.get("source"), "url": e.get("url")} for e in m["evidence"]],
                    "entities": m.get("entities", []), "thread_id": th.get("id"), "thread_title": th.get("title"),
                })
    index["records"].sort(key=lambda r: (r["date"], r["edition"]), reverse=True)
    common.save_json(common.INDEX, index)

    # Site: one page that loads today.json + archive.json; standalone report inlines both.
    SITE.mkdir(exist_ok=True)
    common.save_json(SITE / "today.json", report)
    common.save_json(SITE / "archive.json", index["records"])
    page = TEMPLATE.read_text(encoding="utf-8")
    (SITE / "index.html").write_text(page, encoding="utf-8")
    inline = json.dumps({"today": report, "archive": index["records"]}, ensure_ascii=False).replace("</", "<\\/")
    standalone = page.replace("<!--DATA-->", f'<script id="data" type="application/json">{inline}</script>')
    (common.REPORTS / f"{run_id}.html").write_text(standalone, encoding="utf-8")
    if DOCS.exists():
        shutil.rmtree(DOCS)
    shutil.copytree(SITE, DOCS)

    print(json.dumps({"run_id": run_id, "domains": len(domains), "new_updates": len(new),
                      "videos": len(videos), "archive_records": len(index["records"]), "problems": problems}))


if __name__ == "__main__":
    main()
