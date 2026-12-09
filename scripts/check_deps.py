"""Preflight: check packages, config, git remote and folders; create what is missing.

Connector checks (Google Drive, Claude page) are done by the agent itself, see SKILL.md.
Prints one JSON line: {"ok": bool, "checks": {...}, "created": [...]}.
Exit code 1 only when the run cannot proceed (missing packages or config).

Usage: python scripts/check_deps.py
"""
import importlib
import json
import subprocess
import sys

import common

PACKAGES = ["feedparser", "trafilatura", "youtube_transcript_api", "yt_dlp", "yaml", "truststore"]


def main() -> None:
    checks, created = {}, []
    missing = [p for p in PACKAGES if importlib.util.find_spec(p) is None]
    checks["packages"] = "ok" if not missing else f"missing: {', '.join(missing)}"
    for name in ("taxonomy.yaml", "sources.yaml", "channels.yaml"):
        checks[name] = "ok" if (common.CONFIG / name).exists() else "missing"
    checks["template"] = "ok" if (common.ROOT / "templates" / "page.html").exists() else "missing"
    try:
        url = subprocess.run(["git", "-C", str(common.ROOT), "remote", "get-url", "origin"],
                             capture_output=True, text=True, timeout=20).stdout.strip()
        reach = subprocess.run(["git", "-C", str(common.ROOT), "ls-remote", "--heads", "origin"],
                               capture_output=True, text=True, timeout=60).returncode == 0
        checks["git_remote"] = "ok" if url and reach else ("unreachable" if url else "no remote")
    except Exception as e:  # noqa: BLE001
        checks["git_remote"] = f"git unavailable: {e}"
    for d in (common.RAW, common.REPORTS, common.REPORTS / "work"):
        if not d.exists():
            d.mkdir(parents=True)
            created.append(str(d.relative_to(common.ROOT)))
    for path, default in ((common.INDEX, {"records": []}), (common.STATE, {})):
        if not path.exists():
            common.save_json(path, default)
            created.append(path.name)
    state = common.load_json(common.STATE, {})
    checks["artifact_slug"] = state.get("artifact_slug") or "none (first run will create the page)"
    checks["drive_folder_id"] = state.get("drive_folder_id") or "none (first run will create the folder)"
    fatal = bool(missing) or any(checks[n] != "ok" for n in ("taxonomy.yaml", "sources.yaml", "channels.yaml", "template"))
    print(json.dumps({"ok": not fatal, "checks": checks, "created": created}))
    sys.exit(1 if fatal else 0)


if __name__ == "__main__":
    main()
