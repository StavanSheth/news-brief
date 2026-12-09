"""Fill channel_id for every channel in config/channels.yaml from its @handle.

Reads the public channel page (no API key) and checks the channel's RSS feed works.
Prints a list of channels it could not resolve, to fix by hand.

Usage: python scripts/resolve_channels.py [--force]
"""
import re
import sys
import time
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "config" / "channels.yaml"
UA = {"User-Agent": "Mozilla/5.0 (news-brief channel resolver)", "Accept-Language": "en"}
FEED = "https://www.youtube.com/feeds/videos.xml?channel_id={}"


def get(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode("utf-8", "replace")


def resolve(handle: str) -> str | None:
    html = get(f"https://www.youtube.com/@{handle}")
    for pat in (r'"externalId":"(UC[\w-]{22})"', r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"',
                r'"channelId":"(UC[\w-]{22})"'):
        m = re.search(pat, html)
        if m:
            return m.group(1)
    return None


def main() -> None:
    force = "--force" in sys.argv
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    failed = []
    for domain, chans in cfg["channels"].items():
        for ch in chans:
            if ch.get("channel_id") and not force:
                continue
            try:
                cid = resolve(ch["handle"])
                if cid:
                    get(FEED.format(cid))  # raises if the feed is not reachable
                    ch["channel_id"] = cid
                    print(f"ok   {domain:34} {ch['name']:32} {cid}")
                else:
                    failed.append((domain, ch["name"], ch["handle"], "no id on page"))
            except Exception as e:  # noqa: BLE001 - report every failure, keep going
                failed.append((domain, ch["name"], ch["handle"], str(e)[:80]))
            time.sleep(0.5)
    CFG.write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")
    if failed:
        print("\nNot resolved (fix the handle in config/channels.yaml):")
        for f in failed:
            print("  " + " | ".join(f))
    print(f"\nDone. {len(failed)} unresolved.")


if __name__ == "__main__":
    main()
