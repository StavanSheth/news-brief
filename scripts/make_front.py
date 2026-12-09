"""Draft front.json (lead + summary bullets) from the highest-importance stories of a run.
Usage: python scripts/make_front.py --run-id 2026-12-06-night [--n 6]"""
import argparse, common

ap = argparse.ArgumentParser(); ap.add_argument("--run-id", required=True); ap.add_argument("--n", type=int, default=6)
a = ap.parse_args()
work = common.REPORTS / "work" / a.run_id
cands = []
for f in work.glob("*.json"):
    if f.stem.startswith(("triage", "_", "front")):
        continue
    d = common.load_json(f, {})
    for e in d.get("statuses", d.get("micro_topics", [])) if isinstance(d, dict) else []:
        for s in (e.get("stories") or ([e] if e.get("headline") else [])):
            if s.get("headline") and s.get("evidence"):
                cands.append((int(s.get("importance") or 0) if str(s.get("importance") or 0).isdigit() else 0, len(s["evidence"]), f.stem, s))
cands.sort(key=lambda x: (-x[0], -x[1]))
seen, out = set(), []
for imp, _, dom, s in cands:
    if dom in seen and len(seen) < a.n:   # one per domain first
        continue
    seen.add(dom); out.append({"text": s["headline"], "evidence": s["evidence"][:2]})
    if len(out) >= a.n: break
front = {"headline": out[0]["text"] if out else "", "summary": out}
common.save_json(work / "front.json", front)
print(len(cands), "stories;", "lead:", front["headline"])
