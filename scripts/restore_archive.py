"""Rebuild index.json (the story archive) from the live page's archive.json.

The published page carries the whole archive (`archive.json` = the list of story records), so a fresh
workspace with no repo history can continue the archive: read archive.json from the artifact, save it
to a file, then run this. Existing index.json records are kept; records are merged by story_id.

Usage: python scripts/restore_archive.py --archive path/to/archive.json
"""
import argparse
import json

import common


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    a = ap.parse_args()
    data = json.loads(open(a.archive, encoding="utf-8").read())
    records = data["records"] if isinstance(data, dict) else data
    index = common.load_json(common.INDEX, {"records": []})
    have = {r.get("story_id") for r in index["records"]}
    added = [r for r in records if r.get("story_id") not in have]
    index["records"].extend(added)
    common.save_json(common.INDEX, index)
    runs = sorted({r.get("run_id") for r in index["records"]})
    print(json.dumps({"records": len(index["records"]), "added": len(added),
                      "editions": len(runs), "first": runs[0] if runs else None, "last": runs[-1] if runs else None}))


if __name__ == "__main__":
    main()
