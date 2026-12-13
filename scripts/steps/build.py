"""Turn storyboards (*.txt) into the step-through part of concept and case-study lessons.

Each step reveals parts of the lesson's `diagram`, so layouts stay consistent. Output goes into
content/<track>/<module>/<slug>.yaml (diagram kept, goals + steps written). Edit the storyboards,
not the YAML, then:  cd services/api && uv run python ../../scripts/steps/build.py

Storyboard syntax
  @<track>/<module>/<slug>
  > short label | chapter | Title
  + a b        add entities (new ones are highlighted)      = a b   show only these     *   show all
  hot: a       also dead: faded: (state for this step)      tag: a red some text
  sub: a text  caption under a node for this step (no text removes it)      cut: a text  drop a panel line
  f: x y; z ~err; w <>      flows along link ids; kinds ~req ~res ~ping ~err ~data; <> round trip
  tip: … / warn: … / insight: … / int: … / staff: …          callout
  ch: + thing              change-list entry
  any other line           a body paragraph

A new lesson declares itself before its first step, and build.py writes its whole YAML:
  title: level: minutes: summary:      goal: …   kp: …   qa: question || answer
  ref: title | url | source            video: youtube_id | title | channel
  code: title | stem | note             runnable sample from code/<stem>.{py,go,java}
  practice: slug slug                   exercises on the Problems page
  e id kind x y label | sub            size id w h       line id panel text
  l id from to [~dashed|~faint] [<>] [label]
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONTENT = ROOT / "content"
HERE = Path(__file__).parent
CALLOUTS = {"tip": "tip", "warn": "warning", "insight": "insight", "int": "interview", "staff": "staff"}
CHAPTERS = {"setup", "problem", "technique", "solution", "tradeoff", "insight", "recap"}


class _Dumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


_Dumper.add_representer(str, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style="|" if "\n" in s else None))


def parse(path: Path):
    lessons, lid, step, meta = {}, None, None, None
    for n, raw in enumerate(path.read_text().splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("@"):
            lid, step = line[1:], None
            lessons[lid] = []
            meta = None
        elif line.startswith("> "):
            short, chapter, title = (p.strip() for p in line[2:].split("|", 2))
            assert chapter in CHAPTERS, f"{path.name}:{n} chapter {chapter}"
            step = {"short": short, "chapter": chapter, "title": title, "body": [], "ops": [], "at": f"{path.name}:{n}"}
            lessons[lid].append(step)
        elif step is None:
            meta = meta if meta is not None else META.setdefault(lid, {"diagram": {"entities": {}, "links": {}, "flows": []}})
            declare(meta, line, f"{path.name}:{n}")
        else:
            head, _, rest = line.partition(" ")
            if head in ("+", "=", "*"):
                step["ops"].append((head, rest.split()))
            elif head in ("hot:", "dead:", "faded:", "tag:", "sub:", "cut:", "f:", "ch:"):
                step["ops"].append((head[:-1], rest.strip()))
            elif head.endswith(":") and head[:-1] in CALLOUTS:
                step["callout"] = {"kind": CALLOUTS[head[:-1]], "text": rest.strip()}
            else:
                step["body"].append(line)
    return lessons


META: dict[str, dict] = {}


def declare(meta, line, at):
    d = meta["diagram"]
    head, _, rest = line.partition(" ")
    rest = rest.strip()
    if head in ("title:", "summary:", "level:"):
        meta[head[:-1]] = rest
    elif head == "minutes:":
        meta["minutes"] = int(rest)
    elif head == "goal:":
        meta.setdefault("goals", []).append(rest)
    elif head == "kp:":
        meta.setdefault("key_points", []).append(rest)
    elif head == "qa:":
        q, a = (x.strip() for x in rest.split("||"))
        meta.setdefault("interview", []).append({"q": q, "a": a, "level": "advanced"})
    elif head == "code:":
        title, stem, note = (x.strip() for x in rest.split("|"))
        sample = {"title": title, "note": note}
        for lang, ext in (("python", "py"), ("go", "go"), ("java", "java")):
            f = HERE / "code" / f"{stem}.{ext}"
            assert f.exists(), f"{at}: missing {f}"
            sample[lang] = f.read_text()
        meta.setdefault("code", []).append(sample)
    elif head == "practice:":
        meta["practice"] = rest.split()
    elif head in ("ref:", "video:"):
        a, b, c = (x.strip() for x in rest.split("|"))
        if head == "ref:":
            meta.setdefault("further_reading", []).append({"title": a, "url": b, "source": c})
        else:
            meta.setdefault("videos", []).append({"youtube_id": a, "title": b, "channel": c})
    elif head == "e":
        eid, kind, x, y, label = rest.split(" ", 4)
        label, _, sub = (p.strip() for p in label.partition("|"))
        d["entities"][eid] = {"kind": kind, "x": float(x), "y": float(y), "label": label, **({"sub": sub} if sub else {})}
    elif head == "size":
        eid, w, h = rest.split()
        d["entities"][eid].update(w=float(w), h=float(h))
    elif head == "line":
        eid, _, text = rest.partition(" ")
        d["entities"][eid].setdefault("lines", []).append(text)
    elif head == "l":
        lid_, a, b, *words = rest.split()
        assert a in d["entities"] and b in d["entities"], f"{at}: link to unknown entity"
        link = {"from": a, "to": b}
        style = next((w[1:] for w in words if w.startswith("~")), None)
        if style:
            link["style"] = style
        if "<>" in words:
            link["both"] = True
        label = " ".join(w for w in words if w != "<>" and not w.startswith("~"))
        if label:
            link["label"] = label
        d["links"][lid_] = link
    else:
        raise AssertionError(f"{at}: unknown header line {line!r}")


def scene_for(diagram, shown, new, ops, at):
    ents, links = diagram["entities"], diagram.get("links", {})
    out_e = {k: dict(ents[k]) for k in ents if k in shown}
    for k in new:
        out_e[k]["state"] = out_e[k].get("state", "new")
    out_l = {k: v for k, v in links.items() if v["from"] in out_e and v["to"] in out_e}
    flows = None
    for op, arg in ops:
        if op in ("hot", "dead", "faded"):
            for k in arg.split():
                assert k in out_e, f"{at}: {op} on hidden or unknown entity {k}"
                out_e[k]["state"] = op
        elif op in ("sub", "cut"):
            k, _, text = arg.partition(" ")
            assert k in out_e, f"{at}: {op} on hidden or unknown entity {k}"
            if op == "cut":
                lines = out_e[k].get("lines", [])
                out_e[k]["lines"] = [x for x in lines if text not in str(x)]
                assert len(out_e[k]["lines"]) < len(lines), f"{at}: no line with {text!r}"
            elif text:
                out_e[k]["sub"] = text
            else:
                out_e[k].pop("sub", None)
        elif op == "tag":
            k, tone, text = arg.split(" ", 2)
            assert k in out_e, f"{at}: tag on hidden or unknown entity {k}"
            out_e[k]["tags"] = out_e[k].get("tags", []) + [{"text": text, "tone": tone}]
        elif op == "f":
            flows = []
            for seg in filter(None, (s.strip() for s in arg.split(";"))):
                words = seg.split()
                kind = next((w[1:] for w in words if w.startswith("~")), "req")
                route = [w for w in words if w != "<>" and not w.startswith("~")]
                for r in route:
                    assert r in out_l, f"{at}: flow uses hidden or unknown link {r}"
                f = {"route": route, "kind": kind}
                if "<>" in words:
                    f["bounce"] = True
                flows.append(f)
    if flows is None:
        flows = [f for f in diagram.get("flows", []) if all(r in out_l for r in f["route"])]
    return {"entities": out_e, "links": out_l, "flows": flows}


def build(lid, steps, goals):
    path = CONTENT / f"{lid}.yaml"
    if lid in META:
        data = {k: v for k, v in META[lid].items() if k != "goals"}
        path.parent.mkdir(parents=True, exist_ok=True)
        data["diagram"] = {**data["diagram"], "entities": {k: dict(v) for k, v in data["diagram"]["entities"].items()}}
    else:
        data = yaml.safe_load(path.read_text())
    diagram = data["diagram"]
    shown: set[str] = set()
    out = []
    for i, s in enumerate(steps):
        before = set(shown)
        for op, arg in s["ops"]:
            if op in ("+", "=", "*"):
                ids = list(diagram["entities"]) if op == "*" else arg
                for k in ids:
                    assert k in diagram["entities"], f"{s['at']}: unknown entity {k} in {lid}"
                shown = set(ids) if op == "=" else shown | set(ids)
        assert shown, f"{s['at']}: nothing to show"
        item = {"short": s["short"], "chapter": s["chapter"], "title": s["title"], "body": s["body"]}
        assert item["body"], f"{s['at']}: empty body"
        if "callout" in s:
            item["callout"] = s["callout"]
        changes = [a for op, a in s["ops"] if op == "ch"]
        if changes:
            item["changes"] = changes
        item["scene"] = scene_for(diagram, shown, shown - before if i else set(), s["ops"], s["at"])
        out.append(item)
    data.pop("goals", None)
    data.pop("steps", None)
    if goals:
        data["goals"] = [{"text": g, "step": min(len(out) - 1, round((k + 1) * len(out) / (len(goals) + 1)))}
                         for k, g in enumerate(goals)]
    data["steps"] = out
    path.write_text("# Steps generated from scripts/steps — edit the storyboard and re-run build.py.\n"
                    + yaml.dump(data, Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=110))


def main():
    from nexus.content import Content
    from nexus.settings import get_settings
    content = Content(get_settings().content_dir, allow_missing=True)
    n = 0
    for f in sorted(HERE.glob("*.txt")):
        for lid, steps in parse(f).items():
            goals = META[lid].get("goals", []) if lid in META else [g.text for g in content.lessons[lid].goals]
            build(lid, steps, goals)
            n += 1
    print(f"built {n} step-through lessons")


if __name__ == "__main__":
    sys.exit(main())
