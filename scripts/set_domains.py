"""Turn domains (or countries) on/off for future runs: edits config/run.yaml.

Usage: python scripts/set_domains.py --off finance,energy
       python scripts/set_domains.py --on finance
       python scripts/set_domains.py --countries-off RU,IR     (ISO-2 codes)
       python scripts/set_domains.py --show
"""
import argparse

import yaml

import common
from classify import domain_ids
from countries import countries


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", default="")
    ap.add_argument("--off", default="")
    ap.add_argument("--countries-on", default="")
    ap.add_argument("--countries-off", default="")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    path = common.CONFIG / "run.yaml"
    cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    all_d, all_c = domain_ids(), [c["code"] for c in countries()]
    doms = set(cfg.get("enabled_domains") or all_d)
    ctry = set(cfg.get("enabled_countries") or all_c)
    for x in filter(None, a.off.split(",")):
        if x not in all_d:
            raise SystemExit(f"unknown domain {x}; valid: {', '.join(all_d)}")
        doms.discard(x)
    doms |= {x for x in a.on.split(",") if x in all_d}
    ctry -= set(filter(None, a.countries_off.upper().split(",")))
    ctry |= {x for x in a.countries_on.upper().split(",") if x in all_c}
    cfg["enabled_domains"] = [] if doms == set(all_d) else [d for d in all_d if d in doms]
    cfg["enabled_countries"] = [] if ctry == set(all_c) else [c for c in all_c if c in ctry]
    if not a.show:
        path.write_text("# Run settings (edited by scripts/set_domains.py). Empty list = all.\n"
                        + yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    off = [d for d in all_d if d not in doms]
    print(f"Domains on: {len(doms)}/{len(all_d)}. Off: {', '.join(off) or 'none'}")
    print(f"Countries on: {len(ctry)}/{len(all_c)}. Off: {', '.join(c for c in all_c if c not in ctry) or 'none'}")


if __name__ == "__main__":
    main()
