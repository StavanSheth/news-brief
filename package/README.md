# News Brief skill

## What it does
One command updates the existing **News Brief** page
(https://claude.ai/artifact/HkhPBm3QERGdnGvDUT14c8):

1. Reads the page's current archive, so earlier editions and threads are kept.
2. Collects the day's news for 24 domains (Google News, Wikipedia Current events, Hacker News; or web
   search when the sandbox has no internet access).
3. Files each item by the fixed taxonomy (keywords, then Claude sorts what the keywords missed).
4. Writes sourced stories per micro-topic and links them to earlier days.
5. Aligns importance across domains, builds the page with the same styling, and republishes it to the
   same artifact (Today and Archive tabs). It also saves an HTML and CSV copy to the Google Drive
   folder "News Brief".

Every story cites the articles it came from. Nothing is invented; failures show as ERROR.

## Files
- `news-brief/`: the skill (SKILL.md, scripts, config, templates, references)
- `news-brief.zip`: the same folder, ready to upload
- Specs 01-08: the original requirements (02, 05 and 06 are bundled in the skill as references)

## Use in Claude (claude.ai web or desktop)
1. Settings → Capabilities: turn on **Code execution and file creation** (skills need it).
2. Settings → Capabilities → Skills → **Upload skill** → choose `news-brief.zip`.
3. Connect **Google Drive** (Settings → Connectors) if you want the Drive copy.
4. In a new chat type: `/news-brief` (or "run the news brief"). Options:
   `/news-brief night`, `/news-brief ai,finance`, `/news-brief skip sports`, `/news-brief 2026-12-10`.
5. When it finishes, open the page link. It reports which domains ran and anything skipped.

Notes:
- The page is updated in place only if this chat can edit artifacts. If not, it gives you the three
  files (`index.html`, `today.json`, `archive.json`) and says the page was not updated.
- If the sandbox blocks internet access, it collects with web search instead (fewer items per domain).
- claude.ai cannot run parallel agents, so a full 24-domain run is long. Running a few domains at a
  time (for example `/news-brief ai,cybersecurity,geopolitics,finance`) is quicker.
- After you change scripts, config or the template in the repo, run
  `python scripts/sync_package.py`, then upload the new zip (replace the old skill).

## Use in Claude Code (this repo)
- Open `M_Projects/news-brief` and type `/news-brief` (skill in `.claude/skills/news-brief/`, also
  copied to `~/.claude/skills/news-brief/`). This version uses the local Python collectors, parallel
  agents, GitHub push and Drive.
- Scheduled: Windows Task Scheduler runs `scripts/run_brief.cmd` at 06:30 (morning) and 19:00 (night);
  logs are in `logs/`. The PC must be on (missed runs start when it wakes).

## Use in Gemini (Gemini CLI or Antigravity)
- Open the `news-brief` repo folder. `GEMINI.md` tells Gemini to follow the same steps in
  `.claude/skills/news-brief/SKILL.md`.
- Gemini CLI: type `/news-brief` (command in `.gemini/commands/news-brief.toml`).
- Antigravity: run the workflow `/news-brief` (`.agent/workflows/news-brief.md`).
- Gemini cannot publish the claude.ai artifact. It builds `site/` and `reports/<run>.html` and pushes to
  GitHub; open the HTML report locally. (GitHub Pages is not on: the repo is private on a free plan.)
