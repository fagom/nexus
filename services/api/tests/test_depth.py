"""Every step-through lesson must say what an engineer has to weigh, not only how the thing works."""
import re

ENGINEERING = (("Decisions and trade-offs",), ("How it fails", "Failure modes"), ("In production",))
DSA = (("Real costs and memory",), ("Where it is used",))
MIN_WORDS = {"system-design": 160, "ai-system-design": 100, "machine-learning": 100, "low-level-design": 300,
             "python": 800, "java": 160, "dsa": 110, "git": 800, "neovim": 800}


def _older(content):
    """Step-by-step lessons, on their own or as "Go deeper". Reading lessons are checked in test_article.py."""
    return [*((lid, l) for lid, l in content.lessons.items() if not l.article),
            *((d.id, d) for l in content.lessons.values() for d in l.deeper)]


def test_every_lesson_has_its_depth_sections(content):
    gaps = []
    for lid, lesson in _older(content):
        headings = set(re.findall(r"^## (.+)$", lesson.explanation, re.M))
        for alternatives in DSA if lid.startswith("dsa/") else ENGINEERING:
            if not headings.intersection(alternatives):
                gaps.append(f"{lid}: {alternatives[0]}")
    assert not gaps, gaps


def test_no_heading_is_repeated(content):
    for lid, lesson in _older(content):
        headings = re.findall(r"^## (.+)$", lesson.explanation, re.M)
        assert len(headings) == len(set(headings)), lid


def test_write_ups_are_not_stubs(content):
    short = [(lid, len(l.explanation.split())) for lid, l in _older(content)
             if len(l.explanation.split()) < MIN_WORDS[lid.split("/")[0]]]
    assert not short, short
