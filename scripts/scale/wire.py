"""Wire the at-scale modules into learning paths and plan templates. Safe to re-run: it first removes
the entries it owns, then adds them again.

    cd services/api && uv run python ../../scripts/scale/wire.py
"""

from __future__ import annotations

from pathlib import Path

import yaml

CONTENT = Path(__file__).resolve().parents[2] / "content"
NEW = ["system-design/infrastructure-scale", "system-design/product-scale",
       "ai-system-design/llm-platform", "ai-system-design/ranking-scale"]

tracks = {t["id"]: t for t in yaml.safe_load((CONTENT / "tracks.yaml").read_text())}


def lessons(module: str) -> list[str]:
    track, slug = module.split("/")
    mod = next(m for m in tracks[track]["modules"] if m["slug"] == slug)
    return [f"{module}/{s}" for s in mod["lessons"]]


ALL = [lid for m in NEW for lid in lessons(m)]
L5 = lessons(NEW[1])[:6] + [
    "ai-system-design/llm-platform/inference-platform", "ai-system-design/llm-platform/eval-platform",
    "ai-system-design/ranking-scale/two-tower-retrieval", "ai-system-design/ranking-scale/search-ranking"]
PATHS = {"l5-senior": L5, "l6-staff": ALL, "l7-principal": ALL, "returning-senior-staff": ALL}
PLANS = {
    "senior-staff-26w": {
        "Advanced and staff topics": [NEW[0], NEW[2]],
        "Case studies": [NEW[1], NEW[3]],
    },
    # Three months is already full without these (it overflowed before they existed), so none are added.
    "focused-12w": {},
}


def save(path: Path, data) -> None:
    header = "".join(l for l in path.read_text().splitlines(keepends=True) if l.startswith("#"))
    path.write_text(header + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=120))


for name, refs in PATHS.items():
    path = CONTENT / "paths" / f"{name}.yaml"
    data = yaml.safe_load(path.read_text())
    items = [it for it in data["items"] if not (it["kind"] == "lesson" and it["ref"] in ALL)]
    last = max(it.get("week") or 1 for it in items)
    first = last // 2 + 1
    span = last - first + 1
    for n, ref in enumerate(refs):
        week = first + n * span // len(refs)
        at = max((i for i, it in enumerate(items) if (it.get("week") or 1) <= week), default=len(items) - 1)
        items.insert(at + 1, {"kind": "lesson", "ref": ref, "week": week})
    data["items"] = items
    save(path, data)
    print(name, "+", len(refs))

for name, by_phase in PLANS.items():
    path = CONTENT / "plans" / f"{name}.yaml"
    data = yaml.safe_load(path.read_text())
    titles = {p["title"] for p in data["phases"]}
    assert set(by_phase) <= titles, name
    for phase in data["phases"]:
        modules = [m for m in phase.get("modules", []) if m not in NEW] + by_phase.get(phase["title"], [])
        if modules:
            phase["modules"] = modules
        phase.pop("interviews", None)  # no list: the planner rotates through every prompt
    save(path, data)
    print(name, "wired")
