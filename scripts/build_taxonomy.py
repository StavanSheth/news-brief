"""Generate config/taxonomy.yaml from the spec's 02_DOMAIN_TAXONOMY.md.

Usage: python scripts/build_taxonomy.py <path to 02_DOMAIN_TAXONOMY.md>
Re-run whenever the spec changes; IDs are stable slugs of the names.
"""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "config" / "taxonomy.yaml"

# Domain priority: P0 domains get analysed first and are never budget-skipped.
PRIORITY = {
    "artificial-intelligence": "P0", "cybersecurity": "P0", "geopolitics": "P0",
    "finance": "P0", "semiconductor-industry": "P1", "software-engineering": "P1",
    "github-open-source": "P1", "space": "P1", "defence": "P1", "energy": "P1",
    "government-policy": "P1", "technology-companies": "P1",
}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def parse(md: str) -> list[dict]:
    section = md.split("## 3. Canonical Domains and Micro-topics", 1)[1].split("\n## 4.", 1)[0]
    domains, current = [], None
    for line in section.splitlines():
        head = re.match(r"^### 3\.\d+ (.+)$", line.strip())
        if head:
            name = head.group(1).strip()
            current = {"id": slug(name), "name": name, "priority": PRIORITY.get(slug(name), "P2"),
                       "micro_topics": []}
            domains.append(current)
            continue
        item = re.match(r"^- (.+)$", line.strip())
        if item and current:
            name = item.group(1).strip()
            # Split "A / B" names into aliases so either form matches.
            parts = [p.strip() for p in re.split(r"\s*/\s*", name) if p.strip()]
            current["micro_topics"].append({
                "id": f"{current['id']}.{slug(name)}",
                "name": name,
                "keywords": sorted({p.lower() for p in parts} | {name.lower()}),
                "negative_keywords": [],
            })
    return domains


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    domains = parse(Path(sys.argv[1]).read_text(encoding="utf-8"))
    extra_domains_path = ROOT / "config" / "domains_extra.yaml"
    if extra_domains_path.exists():  # domains added after the spec (see the file's header)
        for d in yaml.safe_load(extra_domains_path.read_text(encoding="utf-8"))["domains"]:
            assert d["id"] not in {x["id"] for x in domains}, f"duplicate domain {d['id']}"
            domains.append(d)
    ids = [m["id"] for d in domains for m in d["micro_topics"]]
    assert len(ids) == len(set(ids)), "duplicate micro-topic ids"
    extra_path = ROOT / "config" / "keywords_extra.yaml"
    extra = yaml.safe_load(extra_path.read_text(encoding="utf-8")) if extra_path.exists() else {}
    unknown = sorted(set(extra) - set(ids))
    if unknown:
        sys.exit(f"keywords_extra.yaml has unknown micro-topic ids: {unknown}")
    for d in domains:
        for m in d["micro_topics"]:
            add = extra.get(m["id"]) or {}
            # remove_keywords drops over-generic spec keywords (e.g. bare "launches", "state") before extras are added.
            drop = {k.lower() for k in add.get("remove_keywords", [])}
            m["keywords"] = [k for k in m["keywords"] if k.lower() not in drop]
            m["keywords"] = sorted(set(m["keywords"]) | {k if (k.isupper() and len(k) <= 4) else k.lower()
                                                         for k in add.get("keywords", [])})
            m["negative_keywords"] = sorted(set(m["negative_keywords"]) | set(add.get("negative_keywords", [])))
    data = {"taxonomy_version": 1, "max_micro_topics_per_content": 2, "domains": domains}
    OUT.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    print(f"{len(domains)} domains, {len(ids)} micro-topics -> {OUT}")


if __name__ == "__main__":
    main()
