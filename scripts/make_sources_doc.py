"""Write SOURCES.md: every collector, feed, channel, query list and the environment.

Usage: python scripts/make_sources_doc.py
"""
import common

ROOT_WIN = r"C:\Users\Stavan Sheth\Downloads\M_Projects\news-brief"


def main() -> None:
    src = common.load_yaml("sources.yaml")["sources"]
    ch = common.load_yaml("channels.yaml")["channels"]
    on = sum(1 for s in src if s.get("enabled", True))
    L = ["# News Brief: sources and environment", "",
         "Everything below is free and needs no API key. Regenerate with `python scripts/make_sources_doc.py`.", "",
         "## Collectors", "",
         "| Collector | Script | What it gets | Past dates? | Limits |", "|---|---|---|---|---|",
         "| RSS feeds | `scripts/fetch_news.py` | Full articles from the feeds below | Only what the feed still lists (1-4 days) | 25 items per feed per run |",
         "| GDELT archive | `scripts/fetch_gdelt.py` | Worldwide news search with original links and source country | Yes (months back) | 1 request per 5-6 s; often rate-limited |",
         "| Google News search | `scripts/fetch_extra.py` (gnews) | Headline, outlet and date per topic and per country, with `after:`/`before:` dates | Yes | Links go via news.google.com; no article text |",
         "| Wikipedia Current events | `scripts/fetch_extra.py` (wiki) | Curated daily world events with source links (geopolitics, policy, economy) | Yes | One page per day |",
         "| Hacker News | `scripts/fetch_extra.py` (hn) | Top tech stories of the day (60+ points) | Yes | Titles only |",
         "| YouTube | `scripts/fetch_youtube.py` | New videos from the channels below, with transcripts | Latest ~15 per channel | Transcripts may be blocked from cloud servers |",
         "| Web search gap fill | `/news-brief` skill (Claude) | 1-2 searches for thin P0 domains | Yes | Uses Claude usage |", "",
         f"## RSS feeds ({on} working of {len(src)})", "",
         "| Source | Tier | Domains | Status | Feed |", "|---|---|---|---|---|"]
    for s in src:
        L.append(f"| {s['name']} | {s['tier']} | {', '.join(s.get('domains', []))} | "
                 f"{'on' if s.get('enabled', True) else 'off (dead)'} | {s['url']} |")
    L += ["", "Tier: 1 = official or primary, 2 = major reporting, 3 = specialist or commentary.", "",
          f"## YouTube channels ({sum(len(v) for v in ch.values())})", "", "| Domain | Channels |", "|---|---|"]
    L += [f"| {d} | {' · '.join(c['name'] for c in v)} |" for d, v in ch.items()]
    L += ["", "## Query and settings files", "",
          "- GDELT: `config/gdelt_queries.yaml` (2-3 queries per domain + 5 grouped country sweeps)",
          "- Google News: `config/gnews_queries.yaml` (2 queries per domain + 1 per country)",
          "- Countries: `config/countries.yaml` (50 countries with regions and name/city/institution aliases)",
          "- Topics: `config/taxonomy.yaml` (generated from spec 02 + `config/keywords_extra.yaml`)",
          "- Run settings: `config/run.yaml` (domains and countries on/off; `python scripts/set_domains.py --show`)", "",
          "## Environment", "", "| Item | Value |", "|---|---|",
          f"| Repo (local) | `{ROOT_WIN}` |",
          "| Repo (GitHub, private) | https://github.com/StavanSheth/news-brief |",
          "| Python | 3.12, virtual env `.venv` (`.venv\\Scripts\\python`) |",
          "| Packages | `requirements.txt`: feedparser, trafilatura, youtube-transcript-api, yt-dlp, jinja2, pyyaml, truststore |",
          "| API keys / env vars | None needed |",
          "| Claude skill | `.claude/skills/news-brief/SKILL.md` (copy in `~/.claude/skills/news-brief/`) |",
          "| Antigravity | `.agent/workflows/news-brief.md` |",
          "| Gemini CLI | `.gemini/commands/news-brief.toml` and `GEMINI.md` |",
          "| GitHub Actions | `.github/workflows/brief.yml` (collects raw news 06:00 and 18:00 IST) |",
          "| Live page | https://claude.ai/artifact/HkhPBm3QERGdnGvDUT14c8 (id saved in `state.json`) |",
          "| Drive folder | https://drive.google.com/drive/folders/1j26C43HpDn6D4jGBLci2ldVV2TANicBX |",
          "| Local preview | run `python -m http.server 8765` inside `site/`, open http://127.0.0.1:8765 |", "",
          "## Setup on a new machine", "", "```",
          "git clone https://github.com/StavanSheth/news-brief", "cd news-brief",
          "py -3.12 -m venv .venv", ".venv\\Scripts\\python -m pip install -r requirements.txt",
          ".venv\\Scripts\\python scripts\\check_deps.py", "```"]
    (common.ROOT / "SOURCES.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"SOURCES.md: {len(src)} feeds, {sum(len(v) for v in ch.values())} channels")


if __name__ == "__main__":
    main()
