#!/usr/bin/env python3
"""Check that the version is consistent everywhere and print the GitHub release notes for it.

    python3 scripts/release/notes.py
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def section(text: str, heading: str, level: int) -> str:
    """The body under the heading that starts with `heading`, up to the next one of the same level or higher."""
    found = re.search(rf"^{'#' * level} {re.escape(heading)}(?![\d.]).*\n", text, re.M)
    if not found:
        return ""
    rest = text[found.end():]
    end = re.search(rf"^#{{1,{level}}} ", rest, re.M)
    return rest[: end.start() if end else len(rest)].strip()


def main() -> None:
    read = lambda path: (ROOT / path).read_text()
    version = read("VERSION").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        sys.exit(f"VERSION must look like 1.2.3, not {version!r}")
    web = json.loads(read("apps/web/package.json"))["version"]
    api = re.search(r'^version = "(.+)"', read("services/api/pyproject.toml"), re.M).group(1)
    for where, other in (("apps/web/package.json", web), ("services/api/pyproject.toml", api)):
        if other != version:
            sys.exit(f"{where} says {other} but VERSION says {version}")
    changes = section(read("CHANGELOG.md"), f"[{version}]", 2)
    if not changes:
        sys.exit(f"CHANGELOG.md has no entry for [{version}]")
    upgrading = read("UPGRADING.md")
    steps = section(upgrading, "Every upgrade", 2)
    if not steps:
        sys.exit("UPGRADING.md has no 'Every upgrade' section")
    print(f"{changes}\n\n## Upgrading\n")
    note = section(upgrading, version, 3)
    if note:
        print(f"### Notes for {version}\n\n{note}\n\n### Steps\n")
    print(steps.replace("vX.Y.Z", f"v{version}").replace("[changelog](CHANGELOG.md)", "changelog"))


if __name__ == "__main__":
    main()
