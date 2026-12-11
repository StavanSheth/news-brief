# Styling (do not change)

The published page is `templates/page.html`; `build_report.py` fills it with data. To keep the page
identical, never edit or regenerate the HTML/CSS by hand - only rebuild with the script.

- Look: newspaper front page. Serif headlines in "Source Serif 4" (fallback Georgia), body and
  controls in "Inter". Accent red `#c8102e`; ink `#181b1f`/`#23272d`; greys `#5d6168`, `#a3a7ad`;
  rules `#d9d9d6`; paper `#f6f6f4`/`#ffffff`. Dark mode uses `#ff5a6e` as the accent.
- Width: content up to 1240px; layout steps down at 900px and 600px (works at 400px on mobile).
- Today tab: masthead with edition date, top events with sources, the 24-domain board (status per
  domain: updates / no updates / not run / error), then each domain's micro-topic stories with
  importance, evidence links, countries and thread links to earlier days.
- Archive tab: every earlier story, with filters for date range, keyword, domain (Domains dropdown),
  country, region and status; choices are remembered in the browser.
- Data: `today.json` (this edition) and `archive.json` (all records) sit beside `index.html`.
