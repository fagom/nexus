"""Content integrity: everything parses strictly and every cross-reference resolves."""
import re


def test_every_lesson_has_content(content):
    assert len(content.lessons) >= 118
    assert not content.missing
    for lid, l in content.lessons.items():
        assert l.summary and l.summary != "Being written — check back soon.", lid
        assert l.goals or l.steps, f"{lid} has no goals"


def test_lessons_have_practice(content):
    no_questions = [lid for lid, l in content.lessons.items() if not l.interview]
    assert not no_questions, no_questions


def test_problems_complete(content):
    for slug, p in content.problems.items():
        assert p.tests and p.hidden, slug
        assert set(p.solutions) == {"python", "go", "java"}, slug


def test_paths_and_plans_resolve(content):
    assert len(content.paths) >= 6
    for pid, p in content.paths.items():
        weeks = [i.week for i in p.items if i.week]
        assert weeks == sorted(weeks), pid
    for tid, t in content.plans.items():
        mods = {f"{tr.id}/{m.slug}" for tr in content.tracks for m in tr.modules}
        for ph in t.phases:
            assert set(ph.modules) <= mods, (tid, set(ph.modules) - mods)


def test_interview_rubrics(content):
    for iid, ip in content.interviews.items():
        ids = [d.id for d in ip.rubric]
        assert len(ids) == len(set(ids)) >= 4, iid
        assert ip.reference_answer.strip(), iid


def test_no_lesson_is_thin(content):
    assert content.thin_lessons() == []


def test_dsa_lessons_are_complete(content):
    assert all(l.practice and l.interview and l.key_points for lid, l in content.lessons.items() if lid.startswith("dsa/"))
    dsa = {lid: l for lid, l in _step_through(content).items() if lid.startswith("dsa/")}
    assert len(dsa) >= 45
    for lid, l in dsa.items():
        assert l.steps and all(s.viz for s in l.steps), f"{lid}: every step needs a visual"
        assert l.explanation, lid
        assert l.code and all(c.python and c.go and c.java for c in l.code), f"{lid}: code in all three languages"


def _step_through(content):
    """Step-by-step lessons, on their own or as the "Go deeper" of a reading lesson."""
    return {lid: l for lid, l in content.lessons.items() if not l.article} | {
        d.id: d for l in content.lessons.values() for d in l.deeper}


def test_every_older_lesson_is_step_through(content):
    for lid, l in _step_through(content).items():
        assert len(l.steps) >= 3, f"{lid} has {len(l.steps)} steps"


def test_at_scale_lessons_keep_their_depth(content):
    """A floor, not a target: the at-scale modules and the case studies must not slide back to sketches."""
    training = ("distributed-training", "moe-long-context", "gpu-cluster-scheduling", "post-training-pipeline")
    deep = ("system-design/infrastructure-scale/", "system-design/product-scale/", "system-design/case-studies/",
            "machine-learning/ranking-scale/", "machine-learning/ml-case-studies/",
            *(f"machine-learning/training-at-scale/{s}" for s in training))
    thin = {}
    lessons = _step_through(content)
    assert {lid for lid in content.lessons if lid.startswith(deep)} <= set(lessons)
    for lid, lesson in lessons.items():
        if lid.startswith(deep):
            text = " ".join([lesson.explanation,
                             *(line for s in lesson.steps for line in (s.title, *s.body))])
            if len(text.split()) < 1750 or len(lesson.steps) < 7:
                thin[lid] = (len(text.split()), len(lesson.steps))
    assert not thin, thin


def test_every_step_is_explained(content):
    """Each diagram step has its own longer explanation in `<lesson>.steps.md`."""
    for lid, l in _step_through(content).items():
        extra = content.root / f"{lid}.steps.md"
        assert extra.exists(), f"{lid} has no .steps.md"
        sections = re.split(r"^## +(\d+)[^\S\n]*$", extra.read_text(encoding="utf-8"), flags=re.MULTILINE)
        explained = {int(n) for n, t in zip(sections[1::2], sections[2::2]) if t.strip()}
        assert explained == set(range(1, len(l.steps) + 1)), f"{lid}: steps without an explanation"
        for i, s in enumerate(l.steps, 1):
            words = sum(len(b.split()) for b in s.body)
            assert words >= 25, f"{lid} step {i} has only {words} words"


def test_dsa_and_java_write_ups_are_full(content):
    short = {lid: len(l.explanation.split()) for lid, l in _step_through(content).items()
             if lid.startswith(("dsa/", "java/")) and len(l.explanation.split()) < 800}
    assert not short, short


def test_go_deeper_is_kept(content):
    """System Design keeps an in-depth version under every earlier lesson; AI System Design where there was one."""
    # These two modules were written as reading lessons from the start, so there is no earlier version to keep.
    new = ("system-design/designs-at-scale/", "system-design/how-to-stand-out/")
    without = [lid for lid, l in content.lessons.items() if lid.startswith("system-design/")
               and not lid.startswith(new) and not l.deeper]
    assert not without, without
    assert sum(len(l.deeper) for lid, l in content.lessons.items() if lid.startswith("ai-system-design/")) == 48
