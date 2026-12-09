"""Collect new videos from configured channels (no API key) and their transcripts.

New videos come from each channel's public RSS feed. Transcripts come from
youtube-transcript-api, then yt-dlp captions as a fallback. When neither works the
item is saved as metadata only, labelled `transcript_state: unavailable`. A transcript
is never invented.

Usage: python scripts/fetch_youtube.py [--domains ai,space] [--hours 48]
"""
import argparse
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import common
import feedparser
from countries import detect

FEED = "https://www.youtube.com/feeds/videos.xml?channel_id={}"


def transcript_api(video_id: str) -> str | None:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        t = YouTubeTranscriptApi().fetch(video_id, languages=["en", "en-US", "en-GB", "hi"])
        return " ".join(s.text for s in t).strip() or None
    except Exception:  # noqa: BLE001
        return None


def transcript_ytdlp(video_id: str) -> str | None:
    try:
        import yt_dlp
        with yt_dlp.YoutubeDL({"quiet": True, "skip_download": True, "no_warnings": True}) as y:
            info = y.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=False)
        for pool in (info.get("subtitles") or {}, info.get("automatic_captions") or {}):
            for lang in ("en", "en-US", "en-orig", "en-GB"):
                fmt = next((f for f in pool.get(lang, []) if f.get("ext") == "json3"), None)
                if fmt:
                    req = urllib.request.Request(fmt["url"], headers={"User-Agent": common.UA})
                    data = json.loads(urllib.request.urlopen(req, timeout=30).read())
                    words = ["".join(s.get("utf8", "") for s in ev.get("segs", [])) for ev in data.get("events", [])]
                    text = " ".join(w.strip() for w in words if w.strip())
                    if text:
                        return text
    except Exception:  # noqa: BLE001
        return None
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--domains", default="")
    ap.add_argument("--hours", type=float, default=48)
    a = ap.parse_args()
    cfg = common.load_yaml("channels.yaml")
    wanted = [d for d in a.domains.split(",") if d] or list(cfg["channels"])
    per_channel = cfg.get("max_videos_per_channel_per_run", 3)
    state = common.load_json(common.STATE, {})
    seen = set(state.get("seen_videos", []))
    cutoff = common.now_utc().timestamp() - a.hours * 3600
    fetched_at = common.iso(common.now_utc())

    jobs = []
    for dom in wanted:
        for ch in cfg["channels"].get(dom, []):
            if not ch.get("channel_id"):
                continue
            f = feedparser.parse(FEED.format(ch["channel_id"]), agent=common.UA)
            n = 0
            for e in f.entries:
                vid = e.get("yt_videoid")
                t = e.get("published_parsed")
                ts = datetime(*t[:6], tzinfo=timezone.utc) if t else None
                if not vid or vid in seen or (ts and ts.timestamp() < cutoff) or n >= per_channel:
                    continue
                n += 1
                jobs.append((dom, ch, e, vid, ts))

    def work(job):
        dom, ch, e, vid, ts = job
        text, how = transcript_api(vid), "youtube-transcript-api"
        if not text:
            text, how = transcript_ytdlp(vid), "yt-dlp"
        desc = (e.get("media_description") or e.get("summary") or "").strip()
        item = {
            "id": "yt-" + vid, "kind": "video", "url": f"https://www.youtube.com/watch?v={vid}",
            "title": e.get("title", ""), "source_id": "yt-" + ch["channel_id"], "source": ch["name"],
            "tier": 3, "domain": dom, "published_at": common.iso(ts), "fetched_at": fetched_at,
            "description": desc[:3000],
            "transcript_state": "available" if text else "unavailable",
            "transcript_source": how if text else None,
            "text": (text or "")[:40000], "content_hash": common.sha(vid),
            "countries": detect(e.get("title", ""), desc),
        }
        day = (ts or common.now_utc()).strftime("%Y-%m-%d")
        common.save_json(common.RAW / day / dom / f"yt-{vid}.json", item)
        return dom, bool(text)

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(work, jobs))
    seen.update(j[3] for j in jobs)
    state["seen_videos"] = sorted(seen)[-20000:]
    state["last_youtube_fetch"] = fetched_at
    common.save_json(common.STATE, state)
    print(json.dumps({"videos": len(results), "with_transcript": sum(1 for _, ok in results if ok),
                      "metadata_only": sum(1 for _, ok in results if not ok)}))


if __name__ == "__main__":
    main()
