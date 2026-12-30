"""One check of a private watchlist. Use with cron or a Sprite automation."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from check import connector, fetch, github_cli, inspect, publish
from showcase import ACTIONS, render


def observe(slugs, get, directory, mode):
    if not slugs:
        raise ValueError("No issues selected.")
    directory.mkdir(parents=True, exist_ok=True)
    state = directory / "seen.json"
    last = json.loads(state.read_text()) if state.exists() else {}
    current = {}
    changes = []
    rows = []
    for slug in dict.fromkeys(slugs):
        row = inspect(slug, get)
        signals = [[n, desc, link] for n, desc, link in row["findings"]]
        current[slug] = {
            "level": row["severity"],
            "findings": signals,
            "labels": sorted(row["labels"]),
            "title": row["title"],
        }
        before = last.get(slug)
        after = ACTIONS[row["severity"]]
        if not before:
            changes.append(f"{slug}  New → {after}")
        elif current[slug] != before:
            changes.append(
                f"{slug}  {ACTIONS[before['level']]} → {after}  Evidence changed"
            )
            row["findings"].insert(
                0,
                (
                    1,
                    "Evidence changed since the previous check. Review the new status before proceeding.",
                    row["url"],
                ),
            )
        rows.append(row)
    publish(directory / "brief.html", render(rows, mode))
    publish(state, json.dumps(current, ensure_ascii=False, sort_keys=True))
    return changes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("issues", nargs="+", metavar="OWNER/REPO#NUMBER")
    parser.add_argument(
        "--gh",
        action="store_true",
        help="Use an explicitly authenticated local GitHub CLI.",
    )
    parser.add_argument("--dir", type=Path, default=Path(".false-start"))
    args = parser.parse_args()
    try:
        os.umask(0o077)
        get = github_cli if args.gh else fetch(connector())
        changed = observe(
            args.issues,
            get,
            args.dir,
            "GITHUB CLI · PUBLIC DATA" if args.gh else "SPRITES · GITHUB",
        )
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as err:
        sys.exit(
            f"Check incomplete ({type(err).__name__}). Do not rely on a previous result."
        )
    if changed:
        print(*changed, sep="\n")
