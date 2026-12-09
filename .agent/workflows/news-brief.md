---
description: Run the News Brief (collect, analyse, build report, archive). Same pipeline as the Claude /news-brief skill.
---

Follow `.claude/skills/news-brief/SKILL.md` in this repo, with these differences for Antigravity:

1. Preflight: `python scripts/check_deps.py`. There is no Google Drive connector or Claude page: skip steps 0.2, 5 and 6.
2. Collect: `python scripts/fetch_news.py --hours 24` and `python scripts/fetch_youtube.py --hours 48`.
3. Analyse: for each domain in `config/taxonomy.yaml` (P0 first), run `python scripts/digest.py --domain <id>`
   and write `reports/work/<run_id>/<domain>.json` exactly as the brief in SKILL.md step 2 describes.
   Work through domains one at a time; each claim must cite an `item_id` and `url` from the digest.
4. Front page: write `reports/work/<run_id>/front.json` (SKILL.md step 3).
5. Build: `python scripts/build_report.py --run-id <run_id>`.
6. Publish: `git add -A`, `git commit -m "News brief <run_id>"`, `git push`. GitHub Pages serves `docs/`.
