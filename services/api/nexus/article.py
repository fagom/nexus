"""Reading lessons: one `<slug>.lesson.md` file per lesson, prose with interactive blocks in between.

    ---
    title: …                     front matter: the lesson's fields, `outcomes`, `key_points`,
    ---                          `references` and `interview`
    ## A section                 ordinary markdown

    :::quiz                      a block: `:::<type>`, a YAML body, `:::`
    q: …
    options: […]
    :::

Block types: quiz, video, read, note, slides, diagram, compare, cards, think, order, sort, bars.

Diagrams use a shorthand. A node is `id: <kind> <x>,<y> <label> | <small text>` on a grid; a link is
`a -> b: label` (`~>` with moving dots, `..>` dashed, `<->` both ways). Slides share one set of nodes;
each frame lists its own links, and nodes a frame does not use are faded. For algorithms, a frame has
`viz` instead: the panels of a step-by-step lesson (array, grid, tree, graph, list, lines, stack, queue, map, table),
or `step: <n>` to show the panels of step n of the step-by-step lesson with the same name.
"""

from __future__ import annotations

import re
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, Field, TypeAdapter, model_validator


class Strict(BaseModel):
    model_config = {"extra": "forbid"}


# --------------------------------------------------------------- diagrams ---

_NODE = re.compile(r"^(?P<kind>[a-z]+)\s+(?P<x>-?[\d.]+),(?P<y>-?[\d.]+)(?:\s+(?P<label>[^|]+?))?(?:\s*\|\s*(?P<sub>.+))?$")
_LINK = re.compile(r"^(?P<a>\w+)\s*(?P<arrow><->|~>|\.\.>|->)\s*(?P<b>\w+)(?:\s*:\s*(?P<label>.+))?$")


def scene(nodes: dict[str, str], links: list[str], hot: list[str] = (), fade: bool = False) -> dict:
    """The shorthand as the scene the diagram component draws (validated by content.Scene)."""
    entities, out, flows, used = {}, {}, [], set(hot)
    for nid, spec in nodes.items():
        m = _NODE.match(str(spec).strip())
        if not m:
            raise ValueError(f"node {nid}: expected '<kind> <x>,<y> <label> | <small text>', got {spec!r}")
        entities[nid] = {"kind": m["kind"], "x": float(m["x"]), "y": float(m["y"]), "label": m["label"], "sub": m["sub"]}
    for i, spec in enumerate(links):
        m = _LINK.match(str(spec).strip())
        if not m:
            raise ValueError(f"link {spec!r}: expected 'a -> b: label'")
        for end in (m["a"], m["b"]):
            if end not in entities:
                raise ValueError(f"link {spec!r}: no node {end!r}")
        used |= {m["a"], m["b"]}
        out[f"l{i}"] = {"from": m["a"], "to": m["b"], "label": m["label"], "both": m["arrow"] == "<->",
                        "style": "dashed" if m["arrow"] == "..>" else "solid"}
        if m["arrow"] == "~>":
            flows.append({"route": [f"l{i}"], "kind": "req"})
    for nid in hot:
        if nid not in entities:
            raise ValueError(f"hot: no node {nid!r}")
        entities[nid]["state"] = "new"
    if fade:
        for nid, e in entities.items():
            if nid not in used:
                e["state"] = "faded"
    return {"entities": entities, "links": out, "flows": flows}


# ----------------------------------------------------------------- blocks ---


class Prose(Strict):
    type: Literal["prose"] = "prose"
    text: str


class Question(Strict):
    q: str
    options: list[str] = Field(min_length=2)
    answer: int | list[int]              # 1-based; a list means "select all that apply"
    why: str

    @model_validator(mode="after")
    def _in_range(self):
        picks = self.answer if isinstance(self.answer, list) else [self.answer]
        if not picks or any(not 1 <= p <= len(self.options) for p in picks):
            raise ValueError(f"{self.q!r}: answer {self.answer} is not one of {len(self.options)} options")
        return self


class Quiz(Strict):
    type: Literal["quiz"]
    title: str = "Check your understanding"
    questions: list[Question] = Field(min_length=1)

    @model_validator(mode="before")
    @classmethod
    def _single(cls, data):
        """A quiz with one question may write it at the top level."""
        if isinstance(data, dict) and "q" in data:
            data = dict(data)
            data["questions"] = [{k: data.pop(k) for k in ("q", "options", "answer", "why") if k in data}]
        return data


class VideoBlock(Strict):
    type: Literal["video"]
    youtube_id: str = Field(pattern=r"^[A-Za-z0-9_-]{11}$")
    title: str
    channel: str
    minutes: int
    start: int | None = None
    why: str                              # what to watch for


class Read(Strict):
    type: Literal["read"]
    title: str
    url: str = Field(pattern=r"^https://")
    source: str
    minutes: int | None = None
    why: str


class Note(Strict):
    type: Literal["note"]
    kind: Literal["tip", "insight", "warning", "example", "definition"] = "insight"
    title: str | None = None
    text: str


class Frame(Strict):
    title: str
    text: str
    scene: dict | None = None
    viz: list[dict] = []                  # algorithm panels (array, tree, table …) instead of a scene
    step: int | None = None               # or: the panels of that step (1-based) of the "Go deeper" lesson

    @model_validator(mode="after")
    def _drawn(self):
        if bool(self.scene) + bool(self.viz) + (self.step is not None) != 1:
            raise ValueError(f"frame {self.title!r}: needs exactly one of nodes, viz and step")
        return self


class Slides(Strict):
    type: Literal["slides"]
    title: str
    frames: list[Frame] = Field(min_length=2)

    @model_validator(mode="before")
    @classmethod
    def _shorthand(cls, data):
        if isinstance(data, dict) and "nodes" in data:
            data = dict(data)
            nodes = data.pop("nodes")
            for f in data["frames"]:
                if extra := set(f) - {"title", "text", "links", "hot", "all"}:
                    raise ValueError(f"frame {f.get('title')!r}: {', '.join(sorted(extra))} can't be used together with nodes")
            data["frames"] = [{"title": f["title"], "text": f["text"],
                               "scene": scene(nodes, f.get("links") or [], f.get("hot") or [], fade=not f.get("all", False))}
                              for f in data["frames"]]
        return data


class Diagram(Strict):
    type: Literal["diagram"]
    title: str
    caption: str | None = None
    scene: dict

    @model_validator(mode="before")
    @classmethod
    def _shorthand(cls, data):
        if isinstance(data, dict) and "nodes" in data:
            data = dict(data)
            data["scene"] = scene(data.pop("nodes"), data.pop("links", None) or [], data.pop("hot", None) or [])
        return data


class Tab(Strict):
    label: str
    text: str


class Compare(Strict):
    type: Literal["compare"]
    title: str | None = None
    tabs: list[Tab] = Field(min_length=2)


class Card(Strict):
    front: str
    back: str


class Cards(Strict):
    type: Literal["cards"]
    title: str
    items: list[Card] = Field(min_length=2)


class Think(Strict):
    type: Literal["think"]
    prompt: str
    answer: str


class Order(Strict):
    type: Literal["order"]
    prompt: str
    items: list[str] = Field(min_length=3)   # in the right order; shown shuffled
    why: str


class SortItem(Strict):
    text: str
    into: str
    why: str


class Sort(Strict):
    type: Literal["sort"]
    prompt: str
    buckets: list[str] = Field(min_length=2, max_length=5)
    items: list[SortItem] = Field(min_length=3)

    @model_validator(mode="after")
    def _known(self):
        for i in self.items:
            if i.into not in self.buckets:
                raise ValueError(f"sort item {i.text!r}: no bucket {i.into!r}")
        return self


class Bar(Strict):
    label: str
    value: float
    note: str | None = None


class Bars(Strict):
    type: Literal["bars"]
    title: str
    unit: str = ""
    caption: str | None = None
    items: list[Bar] = Field(min_length=2)


Block = Annotated[
    Prose | Quiz | VideoBlock | Read | Note | Slides | Diagram | Compare | Cards | Think | Order | Sort | Bars,
    Field(discriminator="type")]

_BLOCK = TypeAdapter(Block)
#: Blocks the reader does something with, beyond reading.
INTERACTIVE = {"quiz", "slides", "compare", "cards", "think", "order", "sort"}


class Reference(Strict):
    kind: Literal["docs", "article", "video", "paper", "course", "code"]
    title: str
    url: str = Field(pattern=r"^https://")
    source: str
    minutes: int | None = None
    why: str


# ---------------------------------------------------------------- parsing ---


def parse(source: str, where: str) -> dict:
    """The lesson's fields plus `article`, its validated blocks. Raises ValueError with the place."""
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", source, re.S)
    if not m:
        raise ValueError(f"{where}: a lesson starts with front matter between --- lines")
    try:
        data = yaml.safe_load(m[1]) or {}
    except yaml.YAMLError as e:
        raise ValueError(f"{where}: front matter: {e}") from e
    data["goals"] = [{"text": t} for t in data.pop("outcomes", [])]
    data["article"] = _blocks(m[2], where)
    return data


def _blocks(body: str, where: str) -> list[dict]:
    out: list[dict] = []
    prose: list[str] = []
    name: str | None = None               # the open block, if any
    inner: list[str] = []
    fenced = False                        # inside a ``` code block, ::: is plain text

    def flush() -> None:
        text = "\n".join(prose).strip()
        if text:
            out.append({"type": "prose", "text": text})
        prose.clear()

    for line in body.splitlines():
        if name is None:
            if line.startswith("```"):
                fenced = not fenced
            opening = None if fenced else re.match(r"^:::(\w+)\s*$", line)
            if opening:
                flush()
                name, inner = opening[1], []
            else:
                prose.append(line)
        elif line.rstrip() == ":::":
            try:
                block = _BLOCK.validate_python({"type": name, **(yaml.safe_load("\n".join(inner)) or {})})
            except Exception as e:
                raise ValueError(f"{where}: block {len(out) + 1} ({name}): {e}") from e
            out.append(block.model_dump(mode="json"))
            name = None
        else:
            inner.append(line)
    if name is not None:
        raise ValueError(f"{where}: :::{name} is never closed")
    if fenced:
        raise ValueError(f"{where}: a ``` code block is never closed")
    flush()
    return out


def words(blocks: list[dict]) -> int:
    """Words a reader meets in the article: prose plus the text inside blocks."""
    def walk(x) -> int:
        if isinstance(x, str):
            return len(x.split())
        if isinstance(x, dict):
            return sum(walk(v) for k, v in x.items() if k not in ("type", "scene", "url", "youtube_id"))
        if isinstance(x, list):
            return sum(walk(v) for v in x)
        return 0
    return sum(walk(b) for b in blocks)
