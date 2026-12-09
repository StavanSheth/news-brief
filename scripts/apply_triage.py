"""AI triage, step 2: apply the agent's sorting (reports/work/<run_id>/triage.json) to raw items.

Each sorted item gets `classification` with confidence AI and is filed under its new domains;
items mapped to [] are removed from that day's folders (kept out of analysis).

Usage: python scripts/apply_triage.py --date 2026-12-07 --run-id 2026-12-07-night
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
    valid = {m["id"]: d["id"] for d in taxonomy()["domains"] for m in d["micro_topics"]}
    decisions = common.load_json(common.REPORTS / "work" / a.run_id / "triage.json", {})
    files = {}
    for f in (common.RAW / a.date).glob("*/*.json"):
        files.setdefault(f.stem, []).append(f)
    moved = dropped = invalid = 0
    for item_id, mts in decisions.items():
        paths = files.get(item_id)
        if not paths:
            continue
        item = json.loads(paths[0].read_text(encoding="utf-8"))
        mts = [m for m in (mts or []) if m in valid][:2]
        invalid += len(decisions[item_id] or []) - len(mts)
        for p in paths:
            p.unlink()
        if not mts:
            dropped += 1
            continue
        item["classification"] = [{"domain": valid[m], "micro_topic": m, "score": 0, "confidence": "AI"} for m in mts]
        for dom in {valid[m] for m in mts}:
            common.save_json(common.RAW / a.date / dom / f"{item_id}.json", item)
        moved += 1
    for empty in (common.RAW / a.date).glob("*"):
        if empty.is_dir() and not any(empty.iterdir()):
            empty.rmdir()
    print(json.dumps({"sorted": moved, "dropped": dropped, "invalid_ids_ignored": invalid}))


if __name__ == "__main__":
    main()
