"""The deterministic planner: budgets, order, reviews, overflow advice and ICS."""
import datetime as dt
from collections import defaultdict

from nexus.planner import LESSON_REVIEW_DAYS, Settings, WEEKDAYS, _with_languages, fit_plan, generate, generate_open, to_ics

MINUTES = {"mon": 90, "tue": 90, "wed": 90, "thu": 90, "fri": 60, "sat": 180, "sun": 180}


def _plan(content, catalog, **kw):
    tmpl = content.plans["senior-staff-26w"].model_dump()
    s = Settings(start=dt.date(2027, 1, 4), weeks=26, minutes=kw.pop("minutes", MINUTES), **kw)
    return s, generate(tmpl, catalog, s)


def test_days_respect_budget(content, catalog):
    s, plan = _plan(content, catalog)
    used = defaultdict(int)
    for i in plan.items:
        used[i.day] += i.minutes
        assert s.start <= i.day < s.end
    for day, m in used.items():
        cap = s.minutes[WEEKDAYS[day.weekday()]]
        # A single item larger than a whole day may take that day on its own; reviews may spill a little.
        assert m <= cap + 60, (day, m, cap)


def test_modules_in_order(content, catalog):
    _, plan = _plan(content, catalog)
    sd = [i.ref_id for i in plan.items if i.kind == "lesson" and i.ref_id.startswith("system-design/foundations")]
    assert sd == [f"system-design/foundations/{s}" for s in
                  ["request-lifecycle", "latency-throughput", "napkin-math", "networking-protocols"]]


def test_reviews_follow_lessons(content, catalog):
    _, plan = _plan(content, catalog)
    first = {i.ref_id: i.day for i in plan.items if i.kind == "lesson"}
    reviews = [i for i in plan.items if i.kind == "review"]
    assert reviews
    for r in reviews:
        gap = (r.day - first[r.ref_id]).days
        assert gap >= LESSON_REVIEW_DAYS[r.meta["round"] - 1], (r, gap)


def test_overflow_is_reported(content, catalog):
    tiny = {d: 0 for d in WEEKDAYS} | {"sat": 30}
    _, plan = _plan(content, catalog, minutes=tiny)
    s = plan.summary()
    assert not s["fits"] and "don't fit" in s["advice"]


def test_skip_modules(content, catalog):
    _, plan = _plan(content, catalog, skip_modules=["system-design/foundations"])
    assert not any(i.ref_id.startswith("system-design/foundations") for i in plan.items if i.kind == "lesson")


def test_ics_is_wellformed(content, catalog):
    _, plan = _plan(content, catalog)
    ics = to_ics([i.json() for i in plan.items[:20]], "Nexus plan")
    lines = ics.split("\r\n")
    assert lines[0] == "BEGIN:VCALENDAR" and "END:VCALENDAR" in lines
    assert lines.count("BEGIN:VEVENT") == lines.count("END:VEVENT") > 0
    assert all(len(l.encode()) <= 75 for l in lines)


def test_mocks_are_scheduled_and_rotate_tracks(content, catalog):
    _, plan = _plan(content, catalog)
    mocks = [i.ref_id for i in plan.items if i.kind == "mock"]
    assert mocks, "templates without an explicit interview list still get mock interviews"
    first = mocks[:4]
    assert any(m.startswith("ai/") for m in first) and any(m.startswith("sd/") for m in first)
    assert len(set(mocks[:len(catalog.interviews)])) == min(len(mocks), len(catalog.interviews))  # all prompts before repeats


def test_mocks_follow_tracks(content, catalog):
    _, plan = _plan(content, catalog, tracks=["system-design", "coding"])
    assert all(i.ref_id.startswith("sd/") for i in plan.items if i.kind == "mock")


def test_fresh_prompts_come_first(content, catalog):
    done = {"mock:sd/url-shortener"}
    tmpl = content.plans["senior-staff-26w"].model_dump()
    s = Settings(start=dt.date(2027, 1, 4), weeks=26, minutes=MINUTES)
    mocks = [i.ref_id for i in generate(tmpl, catalog, s, done=done).items if i.kind == "mock"]
    # A finished prompt goes to the back of the queue: absent when there are fewer slots than prompts.
    assert "sd/url-shortener" not in mocks[:len(catalog.interviews) - 1]


def test_coding_toggle_covers_dsa(content, catalog):
    _, with_coding = _plan(content, catalog)
    _, without = _plan(content, catalog, tracks=["system-design", "ai-system-design"])
    assert any(i.kind == "lesson" and i.ref_id.startswith("dsa/") for i in with_coding.items)
    assert not any(i.ref_id.startswith("dsa/") or i.kind == "problem" for i in without.items)


def _days(*names, per=120):
    return {d: (per if d in names else 0) for d in WEEKDAYS}


PATTERNS = [_days("sat"), _days("sat", "sun", per=240), _days("tue", "thu", "sat", per=150),
            _days("mon", "wed", "fri", "sat"), _days("mon", "tue", "wed", "thu", "fri", "sat"), _days(*WEEKDAYS)]


def _fit(content, catalog, minutes, weeks=26, **kw):
    s = Settings(start=dt.date(2027, 1, 4), weeks=weeks, minutes=minutes, **kw)
    return s, fit_plan(content.plans["senior-staff-26w"].model_dump(), catalog, s)


def test_fit_trims_until_the_chosen_days_are_enough(content, catalog):
    for minutes in PATTERNS[1:]:
        s, plan = _fit(content, catalog, minutes)
        assert not plan.overflow or plan.trimmed["weeks_needed"] > s.weeks, minutes
        for i in plan.items:
            assert s.minutes[WEEKDAYS[i.day.weekday()]] > 0 or i.kind == "milestone", i


def test_fit_reports_what_it_gave_up_and_says_when_it_cannot_fit(content, catalog):
    _, plan = _fit(content, catalog, _days("tue", "thu", "sat", per=120))
    t = plan.trimmed
    assert t["review_rounds"] < 3 and t["problems"][1] < t["problems"][0] and (t["dropped"] or t["skimmed"])
    assert sum(t["phase_weeks"]) == 26
    _, tiny = _fit(content, catalog, _days("sat", per=60))
    assert tiny.overflow and (tiny.trimmed["weeks_needed"] or 999) > 26


def test_fit_leaves_a_roomy_plan_alone(content, catalog):
    _, plan = _fit(content, catalog, _days(*WEEKDAYS, per=180))
    assert plan.trimmed is None and not plan.overflow


def test_fit_can_be_turned_off(content, catalog):
    _, plan = _fit(content, catalog, _days("sat", "sun", per=120), fit=False)
    assert plan.trimmed is None and plan.overflow


def test_fit_uses_the_time_before_it_cuts(content, catalog):
    """A light early phase must not sit half empty while later phases are trimmed."""
    for days in (3, 5):
        minutes = {d: (480 // days if i < days else 0) for i, d in enumerate(WEEKDAYS)}
        for tid, weeks in (("senior-staff-26w", 26), ("focused-12w", 12)):
            s = Settings(start=dt.date(2027, 1, 4), weeks=weeks, minutes=minutes)
            plan = fit_plan(content.plans[tid].model_dump(), catalog, s)
            assert not plan.overflow
            assert plan.planned_minutes >= 0.8 * plan.budget_minutes, (tid, days, plan.planned_minutes, plan.budget_minutes)


def test_labs_and_python_are_opt_in(content, catalog):
    _, plain = _plan(content, catalog)
    assert not [i for i in plain.items if i.kind == "lab" or i.ref_id.startswith("python/")]


def test_labs_follow_their_lessons(content, catalog):
    s, plan = _plan(content, catalog, labs=True, minutes=_days(*WEEKDAYS, per=240),
                    tracks=["system-design", "ai-system-design", "python"])
    order = [(i.kind, i.ref_id) for i in [*plan.items, *plan.overflow]]
    labs = [r for k, r in order if k == "lab"]
    assert labs and len(labs) == len(set(labs))
    for ref in labs:
        if ("lesson", ref) in order:
            assert order.index(("lesson", ref)) < order.index(("lab", ref)), ref
    assert any(r.startswith("python/") for k, r in order if k == "lesson")


def test_fit_gives_up_labs_first(content, catalog):
    minutes = _days("tue", "thu", "sat", per=150)
    _, without = _fit(content, catalog, minutes)
    _, with_labs = _fit(content, catalog, minutes, labs=True)
    offered, kept = with_labs.trimmed["labs"]
    assert offered > 0 and kept < offered
    assert with_labs.trimmed["dropped"] == without.trimmed["dropped"], "labs must not cost a module"


def _open(catalog, **kw):
    s = Settings(start=dt.date(2027, 1, 4), weeks=1, minutes=kw.pop("minutes", MINUTES), **kw)
    return s, generate_open(catalog, s)


def test_open_plan_covers_every_chosen_lesson_once(catalog):
    s, plan = _open(catalog, tracks=["system-design", "python", "coding"], labs=True)
    wanted = [lid for mid, ls in catalog.modules.items() if mid.split("/")[0] in ("system-design", "python", "dsa")
              for lid, _, _ in ls]
    got = [i.ref_id for i in plan.items if i.kind == "lesson"]
    assert sorted(got) == sorted(wanted) and not plan.overflow
    assert not any(i.ref_id.startswith("ai-system-design") for i in plan.items)
    assert all(s.minutes[WEEKDAYS[i.day.weekday()]] > 0 for i in plan.items)


def test_open_plan_mixes_tracks_in_teaching_order(catalog):
    _, plan = _open(catalog, tracks=["system-design", "python"], reviews=False)
    early = {i.ref_id.split("/")[0] for i in plan.items[:20] if i.kind == "lesson"}
    assert early == {"system-design", "python"}
    py = [i.ref_id for i in plan.items if i.kind == "lesson" and i.ref_id.startswith("python/")]
    assert py == [lid for mid, ls in catalog.modules.items() if mid.startswith("python/") for lid, _, _ in ls]


def test_open_plan_pace_sets_the_finish_and_respects_days(catalog):
    two = {d: 0 for d in WEEKDAYS} | {"sat": 120, "sun": 120}
    six = {d: 120 for d in WEEKDAYS} | {"fri": 0}
    _, slow = _open(catalog, minutes=two, tracks=["python"])
    _, fast = _open(catalog, minutes=six, tracks=["python"])
    assert slow.items[-1].day > fast.items[-1].day
    assert {WEEKDAYS[i.day.weekday()] for i in slow.items} <= {"sat", "sun"}


def test_open_plan_finishes_even_when_days_are_tiny(catalog):
    tiny = {d: 0 for d in WEEKDAYS} | {"sat": 15}
    _, plan = _open(catalog, minutes=tiny, tracks=["python"])
    assert len([i for i in plan.items if i.kind == "lesson"]) == 41 and not plan.overflow


def test_templated_plan_spreads_both_language_tracks(content, catalog):
    tpl = content.plans["senior-staff-26w"].model_dump()
    per_phase = _with_languages(tpl, catalog, Settings(start=dt.date(2027, 1, 4), weeks=26, minutes=_days(*WEEKDAYS, per=120), tracks=["system-design", "python", "java"]))
    for track in ("python", "java"):
        spread = [m for mods in per_phase for m in mods if m.startswith(f"{track}/")]
        assert spread == [m for m in catalog.modules if m.startswith(f"{track}/")]
    assert all(any(m.startswith("java/") for m in mods) for mods in per_phase)
