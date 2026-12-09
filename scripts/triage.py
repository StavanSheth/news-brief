"""AI triage, step 1: list the items the keyword classifier could not place for an agent to sort.

Covers items with confidence LOW (domain known, micro-topic unknown) or UNSORTED (nothing known).
Writes reports/work/<run_id>/triage_input.json; the agent writes triage.json; then apply_triage.py.

Usage: python scripts/triage.py --date 2026-12-07 --run-id 2026-12-07-night
"""
import argparse
import json

import common
from classify import taxonomy


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--run-id", required=True)
    a = ap.parse_args()
    items, seen = [], set()
    for f in sorted((common.RAW / a.date).glob("*/*.json")):
        it = json.loads(f.read_text(encoding="utf-8"))
        if it["id"] in seen or it["kind"] != "news":
            continue
        cls = it.get("classification", [])
        if cls and all(c.get("micro_topic") for c in cls):
            continue
        seen.add(it["id"])
        items.append({"id": it["id"], "title": it["title"], "source": it["source"],
                      "guess": [c["domain"] for c in cls if c["domain"] != "_unsorted"],
                      "snippet": (it.get("text") or it.get("summary") or "")[:240].replace("\n", " ")})
    out = {
        "instructions": "For each item choose up to 2 micro-topic ids from `micro_topics` that the item is "
                        "materially about, or [] to drop it (sport, celebrity, crime blotter, lifestyle, "
                        "local trivia, duplicates). `guess` is only the source's hint. Output JSON: "
                        '{"<item id>": ["<micro-topic id>", ...], ...} for every item.',
        "micro_topics": {m["id"]: m["name"] for d in taxonomy()["domains"] for m in d["micro_topics"]},
        "items": items,
    }
    path = common.REPORTS / "work" / a.run_id / "triage_input.json"
    common.save_json(path, out)
    print(json.dumps({"items": len(items), "file": str(path)}))


if __name__ == "__main__":
    main()
