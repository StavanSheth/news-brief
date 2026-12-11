# Taxonomy

The full list lives in `config/taxonomy.yaml` (generated from `references/02_DOMAIN_TAXONOMY.md` plus
`config/domains_extra.yaml`, with extra keywords from `config/keywords_extra.yaml`).

- 24 domains, each with a priority (P0 first: AI, cybersecurity, geopolitics, finance), each split into
  micro-topics with keywords. Stories are written per micro-topic, at most 4 each.
- Added after the 6-9 Dec test: sports, disasters-public-safety, national-politics.
- Countries: `config/countries.yaml` (50 countries, region, aliases) is used to tag stories.
- Filing: keywords first (`classify.py`); items they miss are sorted by Claude in the triage step.
- To change domains or keywords, edit the YAML files in the repo, run
  `python scripts/build_taxonomy.py`, then `python scripts/sync_package.py`, and re-upload the zip.
