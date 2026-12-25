"""Curriculum content: models, loading from content/ and seeding into Postgres.

content/
  tracks.yaml                              tracks → modules → ordered lesson slugs
  <track>/<module>/<lesson>.lesson.md      a reading lesson: prose with interactive blocks (see article.py);
                                           the files below, if there are any, become its "Go deeper"
  <track>/<module>/<lesson>.yaml           a step-through lesson (steps, diagram, code …)
  <track>/<module>/<lesson>.md             its written deep-dive (markdown)
  <track>/<module>/<lesson>.depth.md       engineering depth, appended to the deep-dive
  <track>/<module>/<lesson>.steps.md       the longer explanation beside each step, under `## <number>` headings
  problems/<slug>.yaml                     coding problems
  problem-lists.yaml                       curated lists
  paths/<id>.yaml                          learning paths per level
  plans/<id>.yaml                          study-plan templates
  interviews/<id>.yaml                     AI interview prompts + rubrics
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Annotated, Any, Literal

import yaml

from pydantic import BaseModel, Field, ValidationError, model_validator
from sqlalchemy import Engine, text

from nexus import article as reading
from nexus import labs
from nexus.judge import Signature, starters

Level = Literal["beginner", "intermediate", "advanced", "staff"]
Chapter = Literal["setup", "problem", "technique", "solution", "tradeoff", "insight", "recap"]


class Strict(BaseModel):
    model_config = {"extra": "forbid"}


# ------------------------------------------------------------- scenes ----

EntityKind = Literal[
    "client", "crowd", "dns", "lb", "server", "db", "cache", "cdn", "queue", "blob", "zone", "panel",
    "service", "gateway", "worker", "stream", "search", "lock", "clock", "region",
    "llm", "gpu", "embedder", "vectordb", "reranker", "agent", "tool", "guardrail", "featurestore",
    "model", "dataset", "doc", "user", "note",
]


class Tag(Strict):
    text: str
    tone: Literal["red", "green", "amber", "blue", "violet", "slate"] = "slate"


class Entity(Strict):
    kind: EntityKind
    x: float
    y: float
    label: str | None = None
    sub: str | None = None
    color: str | None = None
    tags: list[Tag] = []
    state: Literal["normal", "hot", "dead", "faded", "new"] = "normal"
    load: float | None = Field(None, ge=0, le=1)
    count: int | None = None           # crowd size, queue depth, shard count …
    w: float | None = None             # zone/panel size in grid units
    h: float | None = None
    lines: list[str] = []              # panel text


class Link(Strict):
    from_: str = Field(alias="from")
    to: str
    label: str | None = None
    style: Literal["solid", "dashed", "faint"] = "solid"
    via: list[tuple[float, float]] = []
    both: bool = False

    model_config = {"extra": "forbid", "populate_by_name": True}


class Flow(Strict):
    route: list[str]
    kind: Literal["req", "res", "ping", "err", "data"] = "req"
    bounce: bool = False
    rate: float = 1.0
    count: int = 1


class Scene(Strict):
    entities: dict[str, Entity] = {}
    links: dict[str, Link] = {}
    flows: list[Flow] = []

    @model_validator(mode="after")
    def _refs(self):
        for lid, l in self.links.items():
            for end in (l.from_, l.to):
                if end not in self.entities:
                    raise ValueError(f"link {lid} points at unknown entity {end!r}")
        for f in self.flows:
            for r in f.route:
                if r not in self.links:
                    raise ValueError(f"flow route uses unknown link {r!r}")
        return self



# --------------------------------------------------------------- DSA viz ----
# Algorithm visualisations: a step shows one or more panels (an array with pointers, a hash map, a
# DP table …). Indices are 0-based. Tones colour cells: active (being looked at), done, found, bad, dim.

VizTone = Literal["active", "done", "found", "bad", "dim", "blue", "amber", "violet"]
Cell = int | float | str | bool | None


class ArrayViz(Strict):
    type: Literal["array"]
    title: str | None = None
    values: list[Cell]
    pointers: dict[str, int] = {}          # name → index, drawn under the cell (i, j, lo, mid …)
    window: tuple[int, int] | None = None  # inclusive [l, r] bracket
    tones: dict[int, VizTone] = {}
    notes: dict[int, str] = {}             # small text above a cell
    index: bool = True                     # show indices


class GridViz(Strict):
    type: Literal["grid"]
    title: str | None = None
    cells: list[list[Cell]]
    tones: dict[str, VizTone] = {}         # "r,c" → tone
    pointers: dict[str, tuple[int, int]] = {}


class TreeViz(Strict):
    type: Literal["tree"]
    title: str | None = None
    values: list[Cell]                     # level order, None = no node (as in the problems)
    tones: dict[int, VizTone] = {}         # by level-order index
    notes: dict[int, str] = {}


class GraphNode(Strict):
    x: float
    y: float
    label: str | None = None


class GraphEdge(Strict):
    from_: str = Field(alias="from")
    to: str
    w: float | str | None = None
    tone: VizTone | None = None

    model_config = {"extra": "forbid", "populate_by_name": True}


class GraphViz(Strict):
    type: Literal["graph"]
    title: str | None = None
    nodes: dict[str, GraphNode]
    edges: list[GraphEdge] = []
    directed: bool = False
    tones: dict[str, VizTone] = {}
    notes: dict[str, str] = {}             # e.g. distances under a node

    @model_validator(mode="after")
    def _refs(self):
        for e in self.edges:
            for end in (e.from_, e.to):
                if end not in self.nodes:
                    raise ValueError(f"edge points at unknown node {end!r}")
        return self


class ListViz(Strict):
    type: Literal["list"]
    title: str | None = None
    values: list[Cell]
    next: list[int | None] | None = None   # explicit next index per node (default: i → i + 1)
    pointers: dict[str, int | None] = {}   # None = points at null
    tones: dict[int, VizTone] = {}


class LinesViz(Strict):
    """Lines of text, one below the other: a file, a list of suggestions, the messages in a request."""
    type: Literal["lines"]
    title: str | None = None
    values: list[Cell]
    pointers: dict[str, int] = {}
    tones: dict[int, VizTone] = {}


class SeqViz(Strict):
    type: Literal["stack", "queue"]
    title: str | None = None
    items: list[Cell]                      # bottom→top for a stack, front→back for a queue
    tones: dict[int, VizTone] = {}


class MapViz(Strict):
    type: Literal["map"]
    title: str | None = None
    entries: list[tuple[Cell, Cell | list[Cell]]]
    tones: dict[str, VizTone] = {}         # by str(key)


class TableViz(Strict):
    type: Literal["table"]
    title: str | None = None
    rows: list[str] = []
    cols: list[str] = []
    cells: list[list[Cell]]
    current: tuple[int, int] | None = None
    deps: list[tuple[int, int]] = []       # cells the current one is computed from
    tones: dict[str, VizTone] = {}         # "r,c" → tone


VizPanel = Annotated[ArrayViz | GridViz | TreeViz | GraphViz | ListViz | LinesViz | SeqViz | MapViz | TableViz,
                     Field(discriminator="type")]


class _Panel(Strict):
    """One panel on its own, to validate the ones in a reading lesson."""
    panel: VizPanel


# ------------------------------------------------------------ lessons ----


class Callout(Strict):
    kind: Literal["tip", "insight", "warning", "interview", "staff"] = "insight"
    text: str


class Step(Strict):
    short: str
    chapter: Chapter
    title: str
    body: list[str]
    callout: Callout | None = None
    changes: list[str] = []
    metrics: dict[str, float | str | None] = {}
    scene: Scene = Scene()
    viz: list[VizPanel] = []               # algorithm panels instead of an architecture scene


class Goal(Strict):
    text: str
    step: int = 0


class CodeSample(Strict):
    title: str
    note: str | None = None
    stdin: str = ""
    python: str | None = None
    go: str | None = None
    java: str | None = None


class Video(Strict):
    youtube_id: str = Field(pattern=r"^[A-Za-z0-9_-]{11}$")
    title: str
    channel: str
    start: int | None = None
    why: str | None = None


class Reading(Strict):
    title: str
    url: str
    source: str | None = None


class QA(Strict):
    q: str
    a: str
    level: Level = "intermediate"


class Metric(Strict):
    id: str
    label: str
    unit: str = ""


class Lesson(Strict):
    title: str
    level: Level
    minutes: int = 10
    summary: str
    goals: list[Goal] = []
    metrics: list[Metric] = []
    steps: list[Step] = []
    code: list[CodeSample] = []
    videos: list[Video] = []
    further_reading: list[Reading] = []
    interview: list[QA] = []
    key_points: list[str] = []
    prerequisites: list[str] = []
    #: The written deep-dive (markdown with ## sections). Lessons without steps rely on it entirely.
    explanation: str = ""
    #: One static diagram shown with the explanation of a lesson that has no steps.
    diagram: Scene | None = None
    #: Problem slugs to practise this lesson's pattern.
    practice: list[str] = []
    #: A reading lesson (`<slug>.lesson.md`): prose and interactive blocks in order. Replaces steps.
    article: list[reading.Block] = []
    references: list[reading.Reference] = []
    #: "Go deeper" under a reading lesson: the longer step-by-step lessons on the same subject.
    deeper: list["Deeper"] = []

    @model_validator(mode="after")
    def _goals(self):
        for g in self.goals:
            if self.steps and g.step >= len(self.steps):
                raise ValueError(f"goal {g.text!r} points at step {g.step}, lesson has {len(self.steps)}")
        for b in self.article:
            for s in [f.scene for f in b.frames if f.scene] if b.type == "slides" else [b.scene] if b.type == "diagram" else []:
                Scene.model_validate(s)
        return self


class Deeper(Strict):
    """An in-depth lesson shown under a reading lesson. Its id is the one its animation is published under."""
    id: str
    title: str
    metrics: list[Metric] = []
    steps: list[Step] = []
    explanation: str = ""
    diagram: Scene | None = None
    code: list[CodeSample] = []


Lesson.model_rebuild()


class ModuleDef(Strict):
    slug: str
    num: str
    title: str
    summary: str = ""
    color: str = "blue"
    level: Level
    lessons: list[str]


class Course(Strict):
    """What the course page says beyond the syllabus. Tracks that have it are the redesigned ones."""
    tagline: str
    audience: list[str]
    outcomes: list[str]
    before: list[str] = []                # what to know first
    updated: str                          # when the facts were last checked, e.g. "December 2026"


class TrackDef(Strict):
    id: str
    title: str
    summary: str = ""
    course: Course | None = None
    modules: list[ModuleDef]


# ----------------------------------------------------------- problems ----


class Test(BaseModel):
    model_config = {"extra": "forbid"}
    args: Any
    ops: list[str] | None = None
    expected: Any


class Problem(Strict):
    title: str
    difficulty: Literal["easy", "medium", "hard"]
    topics: list[str]
    statement: str
    signature: dict
    compare: Literal["exact", "float", "unordered", "unordered_nested", "any_of"] = "exact"
    examples: list[dict] = []
    constraints: list[str] = []
    hints: list[str] = []
    editorial: str = ""
    complexity: str = ""
    tests: list[Test]
    hidden: list[Test] = []
    solutions: dict[str, str] = {}      # reference solutions (python/go/java), verified by tests
    timeout_s: float | None = None
    support: dict[str, str] = {}        # per-language driver appended to the learner's code
    starter: dict[str, str] = {}        # per-language starter, when the signature describes the driver

    @model_validator(mode="after")
    def _sig(self):
        Signature.parse(self.signature)
        if not self.tests:
            raise ValueError("a problem needs at least one visible test")
        return self


class ProblemList(Strict):
    id: str
    title: str
    summary: str = ""
    slugs: list[str]


# ------------------------------------------------------- paths & plans ----


class PathItem(Strict):
    kind: Literal["lesson", "problem", "milestone"] = "lesson"
    ref: str
    week: int | None = None
    note: str | None = None


class LearningPath(Strict):
    title: str
    level: str
    summary: str
    expectations: list[str]
    items: list[PathItem]


class PlanPhase(Strict):
    title: str
    weeks: int
    focus: str
    modules: list[str] = []                 # '<track>/<module>' in order
    problem_lists: list[str] = []
    problem_topics: list[str] = []
    difficulties: list[Literal["easy", "medium", "hard"]] = ["easy", "medium"]
    problems_per_week: int = 6
    mocks_per_week: int = 0
    interviews: list[str] = []               # interview prompt ids to schedule as mocks
    review: bool = True


class PlanTemplate(Strict):
    title: str
    weeks: int
    level: str
    summary: str
    phases: list[PlanPhase]
    optional: list[str] = []          # modules the planner may skim, then drop, when time is short (first goes first)

    @model_validator(mode="after")
    def _weeks(self):
        if sum(p.weeks for p in self.phases) != self.weeks:
            raise ValueError(f"phases add up to {sum(p.weeks for p in self.phases)} weeks, not {self.weeks}")
        return self


class RubricDim(Strict):
    id: str
    title: str
    weight: float = 1.0
    must_mention: list[str] = []
    staff_signals: list[str] = []


class InterviewPrompt(Strict):
    kind: Literal["system-design", "ai-system-design"]
    title: str
    level: str
    lesson: str | None = None
    prompt: str
    scope_notes: list[str] = []             # facts the interviewer reveals when asked
    rubric: list[RubricDim]
    reference_answer: str


# -------------------------------------------------------------- loading ---


class ContentError(Exception):
    pass


def _load(path: Path) -> Any:
    try:
        return yaml.safe_load(path.read_text())
    except yaml.YAMLError as e:
        raise ContentError(f"{path}: {e}") from e


def _model(cls, data, where: Path | str):
    try:
        return cls.model_validate(data)
    except ValidationError as e:
        raise ContentError(f"{where}: {e}") from e


def _filled(data: dict, where, stepped: Lesson | None) -> dict:
    """Fill the defaults of the diagrams in a reading lesson, so the web app gets complete scenes,
    and replace `step: n` in a frame by the panels of that step of the lesson's step-by-step version."""
    for b in data["article"]:
        for holder in b["frames"] if b["type"] == "slides" else [b] if b["type"] == "diagram" else []:
            if holder.get("scene"):
                holder["scene"] = _model(Scene, holder["scene"], where).model_dump(mode="json", by_alias=True)
            if (n := holder.pop("step", None)) is not None:
                if not stepped or not 1 <= n <= len(stepped.steps) or not stepped.steps[n - 1].viz:
                    raise ContentError(f"{where}: frame {holder['title']!r}: no panels at step {n}")
                holder["viz"] = [p.model_dump(mode="json", by_alias=True) for p in stepped.steps[n - 1].viz]
            elif holder.get("viz"):
                holder["viz"] = [_model(_Panel, {"panel": p}, where).model_dump(mode="json", by_alias=True)["panel"]
                                 for p in holder["viz"]]
    return data


def _with_depth(data: dict, md: Path) -> dict:
    """Append `<lesson>.depth.md`, the hand-written engineering depth, to the lesson's write-up.
    It is a separate file so that regenerating `<lesson>.md` from scripts/ does not overwrite it."""
    depth = md.with_suffix(".depth.md")
    if depth.exists():
        data["explanation"] = f"{data.get('explanation', '')}\n\n{depth.read_text(encoding='utf-8')}".strip()
    return data


def _with_steps(data: dict, md: Path) -> dict:
    """Add each `## <step number>` section of `<lesson>.steps.md` to that step's text.
    Like the depth file it is separate, so that regenerating the lesson from scripts/ keeps it."""
    extra = md.with_suffix(".steps.md")
    if not extra.exists():
        return data
    sections = re.split(r"^## +(\d+)[^\S\n]*$", extra.read_text(encoding="utf-8"), flags=re.MULTILINE)
    steps = [dict(s) for s in data.get("steps") or []]
    for number, text_ in zip(sections[1::2], sections[2::2]):
        i = int(number) - 1
        if not 0 <= i < len(steps):
            raise ContentError(f"{extra}: section {number}, but the lesson has {len(steps)} steps")
        steps[i]["body"] = [*steps[i].get("body", []), text_.strip()]
    return {**data, "steps": steps}


def _stepped(folder: Path, slug: str, outline: dict | None = None) -> Lesson | None:
    """The step-by-step lesson `<slug>.yaml` with its .md, .steps.md and .depth.md, or None.
    It layers over the module's outline entry (summary, videos, Q&A… stay shared)."""
    entry, p, md = (outline or {}).get(slug), folder / f"{slug}.yaml", folder / f"{slug}.md"
    if not p.exists() and entry is None:
        return None
    data = {**(entry or {}), **(_load(p) if p.exists() else {})}
    if md.exists():                       # the written deep-dive, kept as plain markdown
        data["explanation"] = md.read_text(encoding="utf-8").strip()
    return _model(Lesson, _with_steps(_with_depth(data, md), md), p if p.exists() else f"{folder / '_outline.yaml'}:{slug}")


def _deeper(lid: str, l: Lesson) -> dict:
    return {"id": lid, **l.model_dump(mode="json", by_alias=True, include=set(Deeper.model_fields) - {"id"})}


class Content:
    def __init__(self, root: Path, allow_missing: bool = False):
        self.root = root
        self.missing: list[str] = []
        self.tracks: list[TrackDef] = [_model(TrackDef, t, "tracks.yaml") for t in _load(root / "tracks.yaml")]
        self.lessons: dict[str, Lesson] = {}
        for t in self.tracks:
            for m in t.modules:
                # A module's outline (_outline.yaml: slug → lesson) holds the lessons that don't have a
                # full step-through file of their own yet; <slug>.yaml always wins.
                op = root / t.id / m.slug / "_outline.yaml"
                outline = (_load(op) or {}) if op.exists() else {}
                for slug in m.lessons:
                    source = root / t.id / m.slug / f"{slug}.lesson.md"
                    stepped = _stepped(source.parent, slug, outline)
                    if source.exists():
                        try:
                            data = reading.parse(source.read_text(encoding="utf-8"), str(source))
                        except ValueError as e:
                            raise ContentError(str(e)) from e
                        # A step-by-step lesson of the same name becomes "Go deeper"; `deeper:` in the
                        # front matter names more: <module>/<slug> under <track>/_in-depth/, or a full id.
                        deeper = [_deeper(f"{t.id}/{m.slug}/{slug}", stepped)] if stepped else []
                        for ref in data.pop("deeper", []):
                            if ref.count("/") == 1:
                                ref = f"{t.id}/_in-depth/{ref}"
                            home, name = (root / ref).parent, ref.rpartition("/")[2]
                            shared = home / "_outline.yaml"
                            old = _stepped(home, name, _load(shared) if shared.exists() else None)
                            if not old:
                                raise ContentError(f"{source}: deeper: there is no lesson {ref!r}")
                            deeper.append(_deeper(ref, old))
                        if stepped:       # the problems to practise on stay with the lesson
                            data.setdefault("practice", stepped.practice)
                        self.lessons[f"{t.id}/{m.slug}/{slug}"] = _model(
                            Lesson, {**_filled(data, source, stepped), "deeper": deeper}, source)
                    elif stepped:
                        self.lessons[f"{t.id}/{m.slug}/{slug}"] = stepped
                    elif allow_missing:
                        self.missing.append(f"{t.id}/{m.slug}/{slug}")
                        self.lessons[f"{t.id}/{m.slug}/{slug}"] = Lesson(
                            title=slug.replace("-", " ").capitalize(), level=m.level, minutes=15,
                            summary="Being written — check back soon.")
                    else:
                        raise ContentError(f"lesson {t.id}/{m.slug}/{slug} has no file and no outline entry")
                extra = set(outline) - set(m.lessons)
                if extra:
                    raise ContentError(f"{op}: outline entries not listed in tracks.yaml: {sorted(extra)}")
        self.problems: dict[str, Problem] = {
            p.stem: _model(Problem, _load(p), p) for p in sorted((root / "problems").glob("*.yaml"))}
        pl = root / "problem-lists.yaml"
        self.lists = [_model(ProblemList, x, pl) for x in (_load(pl) if pl.exists() else [])]
        self.paths = {p.stem: _model(LearningPath, _load(p), p) # level paths first, then the DSA-only ones
                      for p in sorted((root / "paths").glob("*.yaml"), key=lambda p: (p.stem.startswith("dsa-"), p.stem))}
        self.plans = {p.stem: _model(PlanTemplate, _load(p), p) for p in sorted((root / "plans").glob("*.yaml"))}
        self.interviews = {
            f"{p.parent.name}/{p.stem}": _model(InterviewPrompt, _load(p), p)
            for p in sorted((root / "interviews").glob("*/*.yaml"))}
        try:
            self.labs = labs.load(root, self.tracks)
        except labs.LabError as e:
            raise ContentError(str(e)) from e
        self._check_refs()

    def thin_lessons(self, min_words: int = 500) -> list[str]:
        """Lessons that would leave a learner without a real explanation: no steps and a short write-up."""
        return [lid for lid, l in self.lessons.items()
                if not l.steps and len(l.explanation.split()) + reading.words([b.model_dump() for b in l.article]) < min_words]

    def module_ids(self) -> list[str]:
        return [f"{t.id}/{m.slug}" for t in self.tracks for m in t.modules]

    def _check_refs(self) -> None:
        errors = []
        for l in self.lists:
            errors += [f"list {l.id}: unknown problem {s}" for s in l.slugs if s not in self.problems]
        for pid, p in self.paths.items():
            for it in p.items:
                if it.kind == "lesson" and it.ref not in self.lessons:
                    errors.append(f"path {pid}: unknown lesson {it.ref}")
                if it.kind == "problem" and it.ref not in self.problems:
                    errors.append(f"path {pid}: unknown problem {it.ref}")
        mods = set(self.module_ids())
        lists = {l.id for l in self.lists}
        for tid, t in self.plans.items():
            for ph in t.phases:
                errors += [f"plan {tid}: unknown module {m}" for m in ph.modules if m not in mods]
                errors += [f"plan {tid}: unknown problem list {x}" for x in ph.problem_lists if x not in lists]
                errors += [f"plan {tid}: unknown interview {x}" for x in ph.interviews if x not in self.interviews]
            errors += [f"plan {tid}: unknown optional module {m}" for m in t.optional if m not in mods]
        for iid, i in self.interviews.items():
            if i.lesson and i.lesson not in self.lessons:
                errors.append(f"interview {iid}: unknown lesson {i.lesson}")
        for lid, l in self.lessons.items():
            errors += [f"lesson {lid}: unknown prerequisite {p}" for p in l.prerequisites if p not in self.lessons]
            errors += [f"lesson {lid}: unknown practice problem {p}" for p in l.practice if p not in self.problems]
        if errors:
            raise ContentError("\n".join(errors))

    def videos(self) -> list[tuple[str, Video]]:
        """Every video, wherever it is shown; the title and channel are checked by `verify-videos`."""
        return [(lid, v) for lid, l in self.lessons.items()
                for v in [*l.videos, *(b for b in l.article if b.type == "video")]]


# -------------------------------------------------------------- seeding ---


def seed(engine: Engine, content: Content) -> dict[str, int]:
    """Replace the seeded curriculum with what is in content/. Learner data is kept: rows that
    reference removed lessons/problems cascade away, everything else survives the re-seed."""
    j = json.dumps
    with engine.begin() as c:
        c.execute(text("select pg_advisory_xact_lock(7777)"))
        lesson_ids = list(content.lessons)
        # Upsert (not delete+insert) so progress/submissions referencing ids that still exist survive.
        for ti, t in enumerate(content.tracks):
            c.execute(text("insert into tracks (id, title, summary, sort, course) "
                           "values (:i, :t, :s, :o, cast(:c as jsonb)) "
                           "on conflict (id) do update set title = excluded.title, summary = excluded.summary, "
                           "sort = excluded.sort, course = excluded.course"),
                      {"i": t.id, "t": t.title, "s": t.summary, "o": ti,
                       "c": j(t.course.model_dump()) if t.course else None})
            for mi, m in enumerate(t.modules):
                mid = f"{t.id}/{m.slug}"
                c.execute(text(
                    "insert into modules (id, track_id, slug, num, title, summary, color, level, sort) "
                    "values (:i, :tr, :s, :n, :t, :su, :c, :l, :o) on conflict (id) do update set "
                    "num = excluded.num, title = excluded.title, summary = excluded.summary, color = excluded.color, "
                    "level = excluded.level, sort = excluded.sort"),
                    {"i": mid, "tr": t.id, "s": m.slug, "n": m.num, "t": m.title, "su": m.summary, "c": m.color,
                     "l": m.level, "o": mi})
                for li, slug in enumerate(m.lessons):
                    lid = f"{mid}/{slug}"
                    lesson = content.lessons[lid]
                    body = lesson.model_dump(mode="json", by_alias=True)
                    c.execute(text(
                        "insert into lessons (id, module_id, slug, title, summary, level, minutes, status, sort, body) "
                        "values (:i, :m, :s, :t, :su, :l, :mi, :st, :o, cast(:b as jsonb)) on conflict (id) do update set "
                        "title = excluded.title, summary = excluded.summary, level = excluded.level, "
                        "minutes = excluded.minutes, status = excluded.status, sort = excluded.sort, "
                        "body = excluded.body, updated_at = now()"),
                        {"i": lid, "m": mid, "s": slug, "t": lesson.title, "su": lesson.summary, "l": lesson.level,
                         "mi": lesson.minutes, "st": "ready" if lesson.steps or lesson.article else "stub", "o": li, "b": j(body)})
        c.execute(text("delete from lessons where not (id = any(:ids))"), {"ids": lesson_ids})
        for n, (lab_id, lab) in enumerate(content.labs.items()):
            c.execute(text(
                "insert into labs (id, module_id, lesson_id, title, minutes, sort, body) "
                "values (:i, :m, :l, :t, :mi, :o, cast(:b as jsonb)) on conflict (id) do update set "
                "module_id = excluded.module_id, lesson_id = excluded.lesson_id, title = excluded.title, "
                "minutes = excluded.minutes, sort = excluded.sort, body = excluded.body"),
                {"i": lab_id, "m": lab["module_id"], "l": lab["lesson_id"], "t": lab["title"],
                 "mi": lab["minutes"], "o": n, "b": j({"items": lab["items"], "language": lab["language"], "brief": lab.get("brief")})})
        c.execute(text("delete from labs where not (id = any(:ids))"), {"ids": list(content.labs)})
        c.execute(text("delete from modules where not (id = any(:ids))"), {"ids": content.module_ids()})
        c.execute(text("delete from tracks where not (id = any(:ids))"), {"ids": [t.id for t in content.tracks]})

        for pi, (slug, p) in enumerate(content.problems.items()):
            sig = Signature.parse(p.signature)
            body = {
                "signature": p.signature, "compare": p.compare, "examples": p.examples, "constraints": p.constraints,
                "hints": p.hints, "editorial": p.editorial, "complexity": p.complexity, "starters": p.starter or starters(sig), "support": p.support,
                "timeout_s": p.timeout_s, "has_solutions": sorted(p.solutions),
            }
            dump = lambda ts: j([t.model_dump(exclude_none=True) for t in ts])  # noqa: E731
            c.execute(text(
                "insert into problems (slug, title, difficulty, topics, statement, body, tests, hidden_tests, sort) "
                "values (:s, :t, :d, :tp, :st, cast(:b as jsonb), cast(:ts as jsonb), cast(:h as jsonb), :o) "
                "on conflict (slug) do update set title = excluded.title, difficulty = excluded.difficulty, "
                "topics = excluded.topics, statement = excluded.statement, body = excluded.body, "
                "tests = excluded.tests, hidden_tests = excluded.hidden_tests, sort = excluded.sort, updated_at = now()"),
                {"s": slug, "t": p.title, "d": p.difficulty, "tp": p.topics, "st": p.statement, "b": j(body),
                 "ts": dump(p.tests), "h": dump(p.hidden), "o": pi})
        c.execute(text("delete from problems where not (slug = any(:s))"), {"s": list(content.problems)})
        c.execute(text("delete from problem_lists"))
        for i, l in enumerate(content.lists):
            c.execute(text("insert into problem_lists (id, title, summary, slugs, sort) values (:i, :t, :s, :sl, :o)"),
                      {"i": l.id, "t": l.title, "s": l.summary, "sl": l.slugs, "o": i})

        c.execute(text("delete from paths"))
        for i, (pid, p) in enumerate(content.paths.items()):
            c.execute(text("insert into paths (id, title, level, summary, expectations, sort) "
                           "values (:i, :t, :l, :s, cast(:e as jsonb), :o)"),
                      {"i": pid, "t": p.title, "l": p.level, "s": p.summary, "e": j(p.expectations), "o": i})
            for pos, it in enumerate(p.items):
                c.execute(text("insert into path_items (path_id, position, week, kind, ref_id, note) "
                               "values (:p, :pos, :w, :k, :r, :n)"),
                          {"p": pid, "pos": pos, "w": it.week, "k": it.kind, "r": it.ref, "n": it.note})

        for i, (tid, t) in enumerate(content.plans.items()):
            c.execute(text("insert into plan_templates (id, title, weeks, level, summary, body, sort) "
                           "values (:i, :t, :w, :l, :s, cast(:b as jsonb), :o) on conflict (id) do update set "
                           "title = excluded.title, weeks = excluded.weeks, level = excluded.level, "
                           "summary = excluded.summary, body = excluded.body, sort = excluded.sort"),
                      {"i": tid, "t": t.title, "w": t.weeks, "l": t.level, "s": t.summary,
                       "b": j(t.model_dump(mode="json")), "o": i})

        for i, (iid, p) in enumerate(content.interviews.items()):
            c.execute(text("insert into interview_prompts (id, kind, title, level, lesson_id, body, sort) "
                           "values (:i, :k, :t, :l, :ls, cast(:b as jsonb), :o) on conflict (id) do update set "
                           "kind = excluded.kind, title = excluded.title, level = excluded.level, "
                           "lesson_id = excluded.lesson_id, body = excluded.body, sort = excluded.sort"),
                      {"i": iid, "k": p.kind, "t": p.title, "l": p.level, "ls": p.lesson,
                       "b": j(p.model_dump(mode="json")), "o": i})
        c.execute(text("delete from interview_prompts where not (id = any(:ids))"), {"ids": list(content.interviews)})
    return {"lessons": len(content.lessons), "problems": len(content.problems), "paths": len(content.paths),
            "plans": len(content.plans), "interviews": len(content.interviews)}
