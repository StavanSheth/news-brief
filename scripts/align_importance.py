"""Give the same story the same importance in every domain that carries it.

Run after analysis, before make_front/build_report. Two stories in different domains are the same
event when their headlines overlap strongly (Jaccard >= 0.5 on significant words), or they share an
evidence URL and overlap at least 0.25. Each group gets the highest importance among its members, but a value of 4+
is kept only if the group has evidence from at least 2 distinct outlets; otherwise it is capped at 3
(the single-source rule from the analysis brief).

Usage: python scripts/align_importance.py --run-id 2026-12-09-night [--dry-run]
"""
import argparse
import json
import re

import common

STOP = set("a an the and or of to in on for with by from at as is are was were be it its after over "
           "into new says said amid about than".split())


def words(t: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 2 and w not in STOP}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    work = common.REPORTS / "work" / a.run_id

    files, stories = {}, []  # stories: (domain, story dict)
    for f in sorted(work.glob("*.json")):
        if f.stem.startswith(("triage", "_", "front")):
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        if not isinstance(d, dict) or "domain" not in d:
            continue
        files[f] = d
        for m in d.get("micro_topics", []):
            for s in m.get("stories") or []:
                if isinstance(s.get("importance"), int) and isinstance(s.get("evidence"), list):
                    stories.append((d["domain"], s))

    # Direct matches only (no chaining: A~B and B~C must not pull unrelated A and C together).
    urls = [{e.get("url") for e in s["evidence"] if e.get("url")} for _, s in stories]
    heads = [words(s.get("headline", "")) for _, s in stories]
    match = {i: [] for i in range(len(stories))}
    for i in range(len(stories)):
        for j in range(i + 1, len(stories)):
            if stories[i][0] == stories[j][0]:
                continue
            # One article can cover two events, so a shared URL also needs some headline overlap.
            jac = len(heads[i] & heads[j]) / len(heads[i] | heads[j]) if heads[i] and heads[j] else 0.0
            same = jac >= 0.5 or (bool(urls[i] & urls[j]) and jac >= 0.25)
            if same:
                match[i].append(j)
                match[j].append(i)

    original = [s["importance"] for _, s in stories]
    changes, pairs = [], 0
    for i, peers in match.items():
        if not peers:
            continue
        pairs += len(peers)
        group = [i] + peers
        outlets = {e.get("source") or e.get("url") for k in group for e in stories[k][1]["evidence"]}
        target = max(original[k] for k in group)
        if target >= 4 and len(outlets) < 2:
            target = 3
        dom, s = stories[i]
        if s["importance"] != target:
            changes.append(f"{dom}: {s['importance']} -> {target}: {s.get('headline', '')[:70]}")
            s["importance"] = target
    groups = {"pairs": pairs // 2}

    if not a.dry_run:
        for f, d in files.items():
            f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"run_id": a.run_id, "cross_domain_pairs": groups["pairs"], "changed": changes}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
