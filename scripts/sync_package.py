"""Copy the files the claude.ai skill needs from this repo into the self-contained skill folder
and zip it for upload.  Run after changing scripts, config or templates:
    python scripts/sync_package.py
Output: ../News Brief/news-brief/ (folder) and ../News Brief/news-brief.zip
"""
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT.parent / "News Brief"
OUT = SPEC / "news-brief"

SCRIPTS = ["common.py", "classify.py", "countries.py", "digest.py", "triage.py", "apply_triage.py",
           "align_importance.py", "make_front.py", "build_report.py", "coverage_audit.py",
           "fetch_extra.py", "fetch_news.py", "add_items.py", "restore_archive.py", "build_taxonomy.py"]
CONFIG = ["taxonomy.yaml", "sources.yaml", "gnews_queries.yaml", "countries.yaml",
          "domains_extra.yaml", "keywords_extra.yaml", "run.yaml"]
TEMPLATES = ["page.html", "analysis_brief.md"]
SPECS = ["02_DOMAIN_TAXONOMY.md", "05_INTELLIGENCE_ENGINE_SPEC.md", "06_NEWSLETTER_SPEC.md"]


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    for sub, names, src in (("scripts", SCRIPTS, ROOT / "scripts"), ("config", CONFIG, ROOT / "config"),
                            ("templates", TEMPLATES, ROOT / "templates")):
        (OUT / sub).mkdir(parents=True)
        for n in names:
            shutil.copy2(src / n, OUT / sub / n)
    ref = OUT / "references"
    ref.mkdir()
    for n in SPECS:
        shutil.copy2(SPEC / n, ref / n)
    for f in (ROOT / "package").iterdir():          # SKILL.md + references written for the package
        if f.name == "SKILL.md":
            shutil.copy2(f, OUT / "SKILL.md")
        elif f.suffix == ".md" and f.name != "README.md":
            shutil.copy2(f, ref / f.name)
    shutil.copy2(ROOT / "package" / "README.md", SPEC / "README.md")
    z = SPEC / "news-brief.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(OUT.rglob("*")):
            if f.is_file():
                zf.write(f, f.relative_to(SPEC).as_posix())
    n = sum(1 for f in OUT.rglob("*") if f.is_file())
    print(f"{n} files -> {OUT}\nzip -> {z} ({z.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
