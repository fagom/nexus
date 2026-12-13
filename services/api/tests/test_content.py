"""Content integrity: everything parses strictly and every cross-reference resolves."""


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
    dsa = {lid: l for lid, l in content.lessons.items() if lid.startswith("dsa/")}
    assert len(dsa) >= 45
    for lid, l in dsa.items():
        assert l.steps and all(s.viz for s in l.steps), f"{lid}: every step needs a visual"
        assert l.explanation and l.interview and l.key_points, lid
        assert l.code and all(c.python and c.go and c.java for c in l.code), f"{lid}: code in all three languages"
        assert l.practice, f"{lid}: needs practice problems"


def test_every_lesson_is_step_through(content):
    for lid, l in content.lessons.items():
        assert len(l.steps) >= 3, f"{lid} has {len(l.steps)} steps"


def test_at_scale_lessons_keep_their_depth(content):
    """A floor, not a target: the at-scale modules and the case studies must not slide back to sketches."""
    deep = ("system-design/infrastructure-scale/", "system-design/product-scale/", "ai-system-design/llm-platform/",
            "ai-system-design/ranking-scale/", "system-design/case-studies/", "ai-system-design/ai-case-studies/")
    thin = {}
    for lid, lesson in content.lessons.items():
        if lid.startswith(deep):
            text = " ".join([lesson.explanation, lesson.summary, *lesson.key_points,
                             *(q.q + " " + q.a for q in lesson.interview),
                             *(line for s in lesson.steps for line in (s.title, *s.body))])
            if len(text.split()) < 1750 or len(lesson.steps) < 7:
                thin[lid] = (len(text.split()), len(lesson.steps))
    assert not thin, thin
