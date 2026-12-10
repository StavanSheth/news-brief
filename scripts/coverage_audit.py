"""Coverage audit: is each expected news item present in this edition's raw data and report?

Input: a text file of expected items, one per line, as "Title - description - [date] - Source".
Lines without " - " (section headers, emoji headings) are skipped.

For each expected item, checks (1) raw items collected for the date (all domains, incl. unsorted),
and (2) the built edition's story records (index.json for the run). Match = at least 50% of the
item's headline words appear in the candidate's title + summary. Approximate: confirm borderline hits by hand.

Usage: python scripts/coverage_audit.py --date 2026-12-09 --run-id 2026-12-09-night --file expected.txt
Prints one line per item: FOUND-REPORT / FOUND-RAW / MISSING, and the matching domain.
"""
import argparse
import json
import re

import common

STOP = set("""a an the and or of to in on for with by from at as is are was were be been it its this that
after over into new says say said amid about than their there will would could should more most
has have had not no yes up down out off how why what when who which""".split())


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9$%]+", text.lower()) if len(w) > 2 and w not in STOP}


def best(item_words: set[str], candidates: list[tuple[set[str], dict]]):
    best_score, best_c = 0.0, None
    for cw, meta in candidates:
        if not cw or not item_words:
            continue
        shared = len(item_words & cw)
        if shared < 2:  # one shared word (e.g. "Bihar") is not a match
            continue
        score = shared / len(item_words)
        if score > best_score:
            best_score, best_c = score, meta
    return best_score, best_c


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--file", required=True)
    a = ap.parse_args()

    raw = []
    for p in (common.ROOT / "raw" / a.date).rglob("*.json"):
        d = common.load_json(p, {})
        raw.append((words(d.get("title", "") + " " + d.get("summary", "")),
                    {"domain": p.parent.name, "title": d.get("title", ""), "url": d.get("url", "")}))

    index = common.load_json(common.INDEX, {"records": []})["records"]
    report = [(words(r["headline"] + " " + r.get("summary", "")),
               {"domain": r["domain"], "micro_topic": r["micro_topic"], "status": r["status"],
                "headline": r["headline"]})
              for r in index if r.get("run_id") == a.run_id]

    items = []
    for line in open(a.file, encoding="utf-8"):
        line = line.strip()
        if " - " not in line:
            continue
        items.append(line)  # full line: title + description, matched on all significant words

    found_report = found_raw = missing = 0
    for title in items:
        iw = words(title.split(" - ", 1)[0])  # headline words; the description is ignored (it caused false misses)
        s_rep, m_rep = best(iw, report)
        s_raw, m_raw = best(iw, raw)
        title = title.split(" - ", 1)[0]
        if s_rep >= 0.5:
            found_report += 1
            print(f"FOUND-REPORT  {title[:70]:70} | {m_rep['domain']} / {m_rep['micro_topic']} ({m_rep['status']})")
        elif s_raw >= 0.5:
            found_raw += 1
            print(f"FOUND-RAW     {title[:70]:70} | raw in {m_raw['domain']} (not in report)")
        else:
            missing += 1
            print(f"MISSING       {title[:70]:70} | best raw match {s_raw:.0%}")
    print(f"\n{len(items)} expected: {found_report} in report, {found_raw} only in raw, {missing} missing")


if __name__ == "__main__":
    main()
