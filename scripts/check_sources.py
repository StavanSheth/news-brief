"""Check every RSS source in config/sources.yaml: reachable, parses, has recent items.

Usage: python scripts/check_sources.py [--disable-dead]
--disable-dead sets `enabled: false` on sources that fail, so runs skip them.
"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import common  # noqa: F401  (SSL setup)
import feedparser
import yaml

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "config" / "sources.yaml"
UA = common.UA
FRESH_DAYS = 14


def check(src: dict) -> tuple[dict, str, int, str]:
    try:
        f = feedparser.parse(src["url"], agent=UA, request_headers={"Accept-Language": "en"})
        status = getattr(f, "status", 0)
        n = len(f.entries)
        if n == 0:
            return src, "FAIL", n, f"HTTP {status}, no items {f.get('bozo_exception', '')!s:.60}"
        newest = max((e.get("published_parsed") or e.get("updated_parsed") for e in f.entries
                      if e.get("published_parsed") or e.get("updated_parsed")), default=None)
        if newest and (time.time() - time.mktime(newest)) / 86400 > FRESH_DAYS:
            return src, "STALE", n, f"newest item older than {FRESH_DAYS} days"
        return src, "OK", n, ""
    except Exception as e:  # noqa: BLE001
        return src, "FAIL", 0, str(e)[:80]


def main() -> None:
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    with ThreadPoolExecutor(12) as pool:
        results = list(pool.map(check, cfg["sources"]))
    for src, state, n, why in results:
        print(f"{state:5} {src['id']:20} {n:4} items  {why}")
    bad = [s for s, state, _, _ in results if state == "FAIL"]
    print(f"\n{len(results) - len(bad)}/{len(results)} usable")
    if "--disable-dead" in sys.argv:
        for s in cfg["sources"]:
            s["enabled"] = s not in bad
        CFG.write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")
        print("Updated enabled flags in config/sources.yaml")


if __name__ == "__main__":
    main()
