"""Put the low-level design modules and the newer problems into lists, paths and the 6-month plan.
Safe to re-run.

    cd services/api && uv run python ../../scripts/lld/wire.py
"""

import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[1] / "dsa"))

import design  # noqa: E402
import problems_c  # noqa: E402,F401
import problems_d  # noqa: E402,F401
import threads  # noqa: E402,F401
from problems_lib import PROBLEMS  # noqa: E402

assert design
CONTENT = Path(__file__).resolve().parents[2] / "content"
MODULES = ["low-level-design/object-design", "low-level-design/concurrency"]

tracks = {t["id"]: t for t in yaml.safe_load((CONTENT / "tracks.yaml").read_text())}


def lessons(module: str) -> list[str]:
    track, slug = module.split("/")
    mod = next(m for m in tracks[track]["modules"] if m["slug"] == slug)
    return [f"{module}/{s}" for s in mod["lessons"]]


def save(path: Path, data) -> None:
    header = "".join(l for l in path.read_text().splitlines(keepends=True) if l.startswith("#"))
    path.write_text(header + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=120))


rank = {"easy": 0, "medium": 1, "hard": 2}


def slugs(keep) -> list[str]:
    return [p["slug"] for p in sorted(PROBLEMS, key=lambda p: rank[p["difficulty"]]) if keep(p)]


LISTS = [
    {"id": "lld-exercises", "title": "Low-level design exercises",
     "summary": "Build one class from a spec and pass its tests: the machine-coding round in miniature.",
     "slugs": slugs(lambda p: "design" in p["topics"] and "low-level-design" in p["topics"])},
    {"id": "concurrency-exercises", "title": "Concurrency exercises",
     "summary": "Thread-safe types, run against real threads in Python, Go and Java.",
     "slugs": slugs(lambda p: "concurrency" in p["topics"])},
    {"id": "beyond-core", "title": "Beyond the core 75",
     "summary": "More medium and hard problems for when the core patterns are comfortable.",
     "slugs": slugs(lambda p: "low-level-design" not in p["topics"])},
]
path = CONTENT / "problem-lists.yaml"
data = [l for l in yaml.safe_load(path.read_text()) if l["id"] not in {x["id"] for x in LISTS}]
save(path, data + LISTS)

ALL = [lid for m in MODULES for lid in lessons(m)]
PATHS = {"l4-mid": lessons(MODULES[0])[:8] + lessons(MODULES[1])[:4], "l5-senior": ALL, "l6-staff": ALL,
         "l7-principal": ALL, "returning-senior-staff": ALL}
for name, refs in PATHS.items():
    path = CONTENT / "paths" / f"{name}.yaml"
    data = yaml.safe_load(path.read_text())
    items = [it for it in data["items"] if not (it["kind"] == "lesson" and it["ref"] in ALL)]
    last = max(it.get("week") or 1 for it in items)
    first = max(1, last // 4)
    for n, ref in enumerate(refs):
        week = first + n * (last - first + 1) // len(refs)
        at = max((i for i, it in enumerate(items) if (it.get("week") or 1) <= week), default=len(items) - 1)
        items.insert(at + 1, {"kind": "lesson", "ref": ref, "week": week})
    data["items"] = items
    save(path, data)

path = CONTENT / "plans" / "senior-staff-26w.yaml"
plan = yaml.safe_load(path.read_text())
ADD = {"Core depth": (MODULES[0], "lld-exercises"), "Advanced and staff topics": (MODULES[1], "concurrency-exercises"),
       "Case studies": (None, "beyond-core")}
for phase in plan["phases"]:
    module, problem_list = ADD.get(phase["title"], (None, None))
    if module and module not in phase["modules"]:
        phase["modules"].append(module)
    if problem_list and problem_list not in phase.setdefault("problem_lists", []):
        phase["problem_lists"].append(problem_list)
for m in reversed(MODULES):
    if m not in plan["optional"]:
        plan["optional"].append(m)
save(path, plan)
print({l["id"]: len(l["slugs"]) for l in LISTS})
