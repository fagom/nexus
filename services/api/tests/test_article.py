"""Reading lessons: the block parser, and what every published reading lesson must contain."""
from collections import Counter

import pytest

from nexus import article

LESSON = '''---
title: T
level: beginner
summary: S
outcomes: [Do it]
---
Intro.

```text
:::quiz is only text in a code block
```

:::quiz
q: Which?
options: [A, B]
answer: 2
why: Because.
:::

:::slides
title: Two frames
nodes:
  you: user 0,0 You | asks
  llm: llm 3,0 Claude
  db: db 6,0 Store
frames:
  - title: One
    text: You ask.
    links: ["you ~> llm: prompt"]
  - title: Two
    text: It stores.
    links: ["llm ..> db"]
    hot: [db]
:::

End.
'''


def test_parse_splits_prose_and_blocks():
    data = article.parse(LESSON, "x")
    assert [b["type"] for b in data["article"]] == ["prose", "quiz", "slides", "prose"]
    assert ":::quiz is only text" in data["article"][0]["text"]
    assert data["article"][1]["questions"][0]["answer"] == 2
    assert data["goals"] == [{"text": "Do it"}]
    one, two = (f["scene"] for f in data["article"][2]["frames"])
    assert one["flows"] == [{"route": ["l0"], "kind": "req"}] and one["entities"]["db"]["state"] == "faded"
    assert two["links"]["l0"]["style"] == "dashed" and two["entities"]["db"]["state"] == "new"
    assert one["entities"]["you"] == {"kind": "user", "x": 0.0, "y": 0.0, "label": "You", "sub": "asks"}


@pytest.mark.parametrize("old,new,message", [
    ("answer: 2", "answer: 3", "not one of 2 options"),
    ("you ~> llm: prompt", "you ~> nobody", "no node 'nobody'"),
    (":::quiz\nq", ":::riddle\nq", "riddle"),
    ("why: Because.\n:::", "why: Because.", "quiz"),
    ("you: user 0,0 You | asks", "you: somewhere", "node you"),
    ("---\ntitle", "title", "front matter"),
])
def test_mistakes_are_reported_with_their_place(old, new, message):
    with pytest.raises(ValueError, match=message) as e:
        article.parse(LESSON.replace(old, new), "a/b.lesson.md")
    assert "a/b.lesson.md" in str(e.value)


def _reading(content):
    return {lid: l for lid, l in content.lessons.items() if l.article}


def test_courses_are_made_of_reading_lessons(content):
    assert _reading(content)
    for t in content.tracks:
        kinds = {bool(content.lessons[f"{t.id}/{m.slug}/{s}"].article) for m in t.modules for s in m.lessons}
        assert kinds == {t.course is not None}, f"{t.id} mixes reading and step-through lessons"


def test_course_modules_run_from_beginner_to_advanced(content):
    order = ["beginner", "intermediate", "advanced", "staff"]
    for t in content.tracks:
        if t.course:
            levels = [order.index(m.level) for m in t.modules]
            assert levels == sorted(levels), t.id
            assert levels[0] == 0 and levels[-1] >= 2, t.id


def test_reading_lessons_are_complete(content):
    gaps = []
    for lid, l in _reading(content).items():
        blocks = [b.model_dump() for b in l.article]
        kinds = Counter(b["type"] for b in blocks)
        headings = [ln for b in blocks if b["type"] == "prose" for ln in b["text"].splitlines() if ln.startswith("## ")]
        checks = {
            "at least 900 words": article.words(blocks) >= 900,
            "a quiz": kinds["quiz"] >= 1,
            "three interactive blocks": sum(kinds[k] for k in article.INTERACTIVE) >= 3,
            "a diagram, comparison or chart": bool(kinds["slides"] + kinds["diagram"] + kinds["compare"] + kinds["bars"]),
            "three sections, no repeats": len(headings) >= 3 and len(set(headings)) == len(headings),
            "three references": len(l.references) >= 3,
            "three outcomes": len(l.goals) >= 3,
            "three key points": len(l.key_points) >= 3,
            "two interview questions": len(l.interview) >= 2,
        }
        gaps += [f"{lid}: needs {what}" for what, ok in checks.items() if not ok]
    assert not gaps, "\n".join(gaps)


def test_quiz_answers_are_not_all_in_one_place(content):
    picks = Counter(q["answer"] for l in _reading(content).values() for b in l.article if b.type == "quiz"
                    for q in b.model_dump()["questions"] if isinstance(q["answer"], int))
    assert max(picks.values()) <= 0.45 * picks.total(), picks


def test_frames_can_draw_panels_instead_of_a_scene():
    frame = {"title": "T", "text": "X"}
    panels = [{"type": "array", "values": [1, 2]}]
    assert article.Frame(**frame, viz=panels).viz == panels
    assert article.Frame(**frame, step=1).step == 1
    for wrong in ({}, {"viz": panels, "step": 1}):
        with pytest.raises(ValueError, match="exactly one"):
            article.Frame(**frame, **wrong)


def test_a_panel_next_to_nodes_is_an_error_and_not_dropped():
    panel = {"type": "table", "cells": [["a"]]}
    with pytest.raises(ValueError, match="viz can't be used together with nodes"):
        article.Slides(type="slides", title="t", nodes={}, frames=[{"title": x, "text": "x", "viz": [panel]} for x in "ab"])


def test_reading_lessons_keep_the_panels_and_problems_of_the_older_lesson(content):
    lesson = content.lessons["dsa/binary-search/bounds"]
    drawn = [f["viz"] if isinstance(f, dict) else f.viz for b in lesson.model_dump()["article"] if b["type"] == "slides"
             for f in b["frames"]]
    assert drawn and all(drawn)
    assert lesson.practice
    assert lesson.deeper[0].steps
