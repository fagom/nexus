"""Hands-on labs: one `.lab.py` file each, parsed into notes, code cells and checked tasks.

    # %% [lab] 25 | Cosine similarity            minutes | title
    # One or more lines of introduction (markdown, as comments).
    # %% [md]                                    more notes
    # %%                                         a runnable code cell
    # %% [task] Write the function               a task: its statement, then in order
    # %% [starter]                               code the learner starts from
    # %% [hint]                                  optional, repeatable
    # %% [solution]
    # %% [check]                                 asserts run after the learner's code

A project is the same file with several tasks. Files live next to their lesson:
content/<track>/<module>/<slug>.lab.py, or _project.lab.py for a module project.
"""

from __future__ import annotations

import ast
import base64
import json
import re
from dataclasses import dataclass
from pathlib import Path

from nexus.runner import MARK_PREFIX

_HEADER = re.compile(r"^# %%(?:\s*\[(\w+)\])?\s*(.*)$")
_PARTS = ("starter", "hint", "solution", "check")


class LabError(ValueError):
    pass


def _uncomment(lines: list[str]) -> str:
    return "\n".join(ln[2:] if ln.startswith("# ") else ln.lstrip("#") for ln in lines).strip()


def _code(lines: list[str]) -> str:
    return "\n".join(lines).strip("\n")


def parse(text: str, where: str = "lab") -> dict:
    """{"title", "minutes", "items": [md | code | task]} — tasks carry starter, hints, solution, check."""
    sections: list[tuple[str, str, list[str]]] = []
    for line in text.splitlines():
        m = _HEADER.match(line)
        if m:
            sections.append((m.group(1) or "code", m.group(2).strip(), []))
        elif sections:
            sections[-1][2].append(line)
        elif line.strip() and not line.startswith("#"):
            raise LabError(f"{where}: code before the first '# %%' marker")
    if not sections or sections[0][0] != "lab":
        raise LabError(f"{where}: the first section must be '# %% [lab] minutes | title'")

    minutes, _, title = sections[0][1].partition("|")
    if not title.strip() or not minutes.strip().isdigit():
        raise LabError(f"{where}: header must be '# %% [lab] minutes | title'")
    items: list[dict] = []
    if intro := _uncomment(sections[0][2]):
        items.append({"type": "md", "text": intro})
    task: dict | None = None
    for kind, arg, lines in sections[1:]:
        if kind in _PARTS:
            if task is None:
                raise LabError(f"{where}: [{kind}] outside a task")
            if kind == "hint":
                task["hints"].append(_uncomment(lines))
            else:
                task[kind] = _code(lines)
            continue
        task = None
        if kind == "md":
            items.append({"type": "md", "text": _uncomment(lines)})
        elif kind == "code":
            items.append({"type": "code", "code": _code(lines)})
        elif kind == "task":
            task = {"type": "task", "title": arg, "text": _uncomment(lines), "hints": []}
            items.append(task)
        else:
            raise LabError(f"{where}: unknown section [{kind}]")

    tasks = [i for i in items if i["type"] == "task"]
    if not tasks:
        raise LabError(f"{where}: a lab needs at least one [task]")
    for t in tasks:
        missing = [p for p in ("starter", "solution", "check") if not t.get(p)]
        if missing or not t["title"] or not t["text"]:
            raise LabError(f"{where}: task {t['title']!r} is missing {missing or 'a title or statement'}")
    for i in items:
        for key in ("code", "starter", "solution", "check"):
            if i.get(key):
                try:
                    compile(i[key], f"{where}:{key}", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
                except SyntaxError as e:
                    raise LabError(f"{where}: {key} does not compile: {e}") from e
    return {"title": title.strip(), "minutes": int(minutes), "items": items}


def load(root: Path, tracks) -> dict[str, dict]:
    """Every lab under content/, keyed by lesson id (or '<module id>/_project'), in teaching order."""
    out: dict[str, dict] = {}
    found = {p for p in root.glob("*/*/*.lab.py")}
    for t in tracks:
        for m in t.modules:
            mid = f"{t.id}/{m.slug}"
            for slug in [*m.lessons, "_project"]:
                p = root / t.id / m.slug / f"{slug}.lab.py"
                if p in found:
                    found.discard(p)
                    lab = parse(p.read_text(encoding="utf-8"), f"{mid}/{slug}.lab.py")
                    lab["module_id"] = mid
                    lab["lesson_id"] = None if slug == "_project" else f"{mid}/{slug}"
                    out[f"{mid}/{slug}"] = lab
    if found:
        raise LabError(f"lab files with no lesson in tracks.yaml: {sorted(str(p.relative_to(root)) for p in found)}")
    return out


# ------------------------------------------------------------ programs ----


def blocks_until(lab: dict, index: int, code: dict[int, str]) -> list[dict]:
    """The sources a run of item `index` needs: every earlier cell, then the item itself.

    `code` holds the learner's edits by item index. An earlier task uses the learner's code when
    given (they passed it), otherwise the reference solution, so later work never builds on a gap."""
    items = lab["items"]
    if not 0 <= index < len(items) or items[index]["type"] == "md":
        raise LabError("that item cannot be run")
    blocks, n = [], 0
    for i, item in enumerate(items[: index + 1]):
        if item["type"] == "code":
            n += 1
            blocks.append({"name": f"cell {n}", "src": code.get(i, item["code"])})
        elif item["type"] == "task":
            if i == index:
                blocks.append({"name": "your code", "src": code.get(i, item["starter"])})
            else:
                blocks.append({"name": f"earlier task '{item['title']}'", "src": code.get(i, item["solution"])})
    return blocks


def program(blocks: list[dict], *, mode: str = "sim", trace: bool = False, check: str | None = None) -> str:
    payload = json.dumps({"blocks": blocks, "mode": mode, "trace": trace, "check": check})
    return f"import nexus_lab\nnexus_lab._run({payload!r})\n"


@dataclass
class Output:
    stdout: str
    images: list[str]
    result: dict | None
    spans: list[bytes]


def split_output(stdout: str) -> Output:
    """Separate what the program printed from the lines meant for the API."""
    text, images, spans, result = [], [], [], None
    for line in stdout.split("\n"):
        at = line.find(MARK_PREFIX)
        if at < 0:
            text.append(line)
            continue
        if at:
            text.append(line[:at])
        try:
            msg = json.loads(line[at + len(MARK_PREFIX):])
        except json.JSONDecodeError:  # cut off by the output limit
            continue
        if "image" in msg:
            images.append(msg["image"])
        elif "result" in msg:
            result = msg["result"]
        elif "spans" in msg:
            spans.append(base64.b64decode(msg["spans"]))
    return Output("\n".join(text), images, result, spans)
