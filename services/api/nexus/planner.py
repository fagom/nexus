"""Study planner: turns a plan template + your availability into dated calendar items.

Deterministic (no LLM). Each template phase contributes, in order:
  * the lessons of its modules (skipped modules dropped, skimmed modules at half time),
  * problems from its lists / topics / difficulties (problems_per_week × weeks),
  * mock interviews (mocks_per_week × weeks), each on the week's roomiest day.

Days are packed up to their time budget; what does not fit rolls to the next study day. Lessons
come back as short reviews 3, 10 and 30 days after they are planned (spaced repetition), and
problems you failed come back after 2 and 7 days on a rebalance. Whatever cannot fit before the
end date is returned as overflow, so the UI can warn ("add 2 h/week or drop optional items").
"""

from __future__ import annotations

import copy
import datetime as dt
from collections import deque
from dataclasses import dataclass, field, replace
from typing import Iterable

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
PROBLEM_MINUTES = {"easy": 25, "medium": 40, "hard": 60}
MOCK_MINUTES = 60
REVIEW_MINUTES = 15
REVIEW_SPILL_MINUTES = 30   # how far an overdue review may push a day past its budget
LESSON_REVIEW_DAYS = (3, 10, 30)
TRACKS = ("system-design", "ai-system-design", "machine-learning", "low-level-design", "coding")
OPEN_MOCK_EVERY = 2          # weeks between mock interviews in an open-ended plan
OPEN_MOCK_FROM_WEEK = 4      # … starting once there is something to be asked about
OPEN_MAX_WEEKS = 520
PROBLEM_RETRY_DAYS = (2, 7)


@dataclass
class Catalog:
    #: module id → ordered [(lesson id, title, minutes)]
    modules: dict[str, list[tuple[str, str, int]]]
    #: slug → (title, difficulty, topics)
    problems: dict[str, tuple[str, str, list[str]]]
    lists: dict[str, list[str]]
    #: interview prompt id → title
    interviews: dict[str, str]
    #: lesson id, or '<module id>/_project' → (title, minutes)
    labs: dict[str, tuple[str, int]] = field(default_factory=dict)


@dataclass
class Settings:
    start: dt.date
    weeks: int
    minutes: dict[str, int]                         # per weekday, 0 = rest day
    tracks: list[str] = field(default_factory=lambda: list(TRACKS))
    skip_modules: list[str] = field(default_factory=list)
    skim_modules: list[str] = field(default_factory=list)
    reviews: bool = True
    fit: bool = True                                # trim by priority when the days chosen are too few
    labs: bool = False                              # put hands-on labs after their lessons
    problems_per_week: int = 3                      # open-ended plans only
    #: Set by fit_plan while trimming; not learner input.
    review_rounds: int = 3
    problem_scale: float = 1.0
    mock_scale: float = 1.0
    pack: bool = False                              # a phase with spare time starts the next phase's work

    @property
    def end(self) -> dt.date:
        return self.start + dt.timedelta(weeks=self.weeks)

    @staticmethod
    def from_json(d: dict) -> "Settings":
        return Settings(start=dt.date.fromisoformat(d["start"]), weeks=int(d["weeks"]),
                        minutes={k: int(d["minutes"].get(k, 0)) for k in WEEKDAYS},
                        tracks=list(d.get("tracks") or TRACKS),
                        skip_modules=list(d.get("skip_modules") or []), skim_modules=list(d.get("skim_modules") or []),
                        reviews=bool(d.get("reviews", True)), fit=bool(d.get("fit", True)), labs=bool(d.get("labs", False)),
                        problems_per_week=int(d.get("problems_per_week", 3)))

    def to_json(self) -> dict:
        return {"start": self.start.isoformat(), "weeks": self.weeks, "minutes": self.minutes, "tracks": self.tracks,
                "skip_modules": self.skip_modules, "skim_modules": self.skim_modules, "reviews": self.reviews,
                "fit": self.fit, "labs": self.labs, "problems_per_week": self.problems_per_week}


@dataclass
class Item:
    day: dt.date
    kind: str            # lesson | problem | review | mock | milestone
    ref_id: str
    title: str
    minutes: int
    phase: int
    position: int = 0
    meta: dict = field(default_factory=dict)

    def json(self) -> dict:
        return {"day": self.day.isoformat(), "kind": self.kind, "ref_id": self.ref_id, "title": self.title,
                "minutes": self.minutes, "phase": self.phase, "position": self.position, "meta": self.meta}


@dataclass
class Work:
    kind: str
    ref_id: str
    title: str
    minutes: int
    phase: int
    meta: dict = field(default_factory=dict)


@dataclass
class Plan:
    items: list[Item]
    overflow: list[Work]
    budget_minutes: int
    planned_minutes: int
    trimmed: dict | None = None                     # what fit_plan gave up to make it fit
    phase_weeks: list[int] | None = None

    def summary(self) -> dict:
        over = sum(w.minutes for w in self.overflow)
        return {"items": len(self.items), "budget_minutes": self.budget_minutes,
                "planned_minutes": self.planned_minutes, "overflow_items": len(self.overflow),
                "overflow_minutes": over,
                "fits": not self.overflow,
                "advice": _advice(over, self) if self.overflow else None,
                "trimmed": self.trimmed}


def _advice(over_min: int, plan: Plan) -> str:
    weeks = max(1, len({i.day.isocalendar()[:2] for i in plan.items}))
    per_week = -(-over_min // weeks)
    return (f"{len(plan.overflow)} items ({over_min // 60} h {over_min % 60} min) don't fit before the end date. "
            f"Add about {per_week} min a week, extend the plan, or mark some modules as skim/skip.")


def _phase_weeks(template: dict) -> list[tuple[int, dict, int, int]]:
    out, w = [], 0
    for i, ph in enumerate(template["phases"], start=1):
        out.append((i, ph, w, w + ph["weeks"]))
        w += ph["weeks"]
    return out


def _track_of(module_id: str) -> str:
    track = module_id.split("/", 1)[0]
    return "coding" if track == "dsa" else track


# Tracks no template lists (languages, tools and behavioural interviews). When one is chosen, its modules are spread over the template's phases.
LANGUAGE_TRACKS = ("python", "java", "git", "claude", "plugins", "neovim", "behavioral", "sql", "cloud-native", "computer-systems", "go", "frontend")


def _with_languages(template: dict, cat: Catalog, s: Settings) -> list[list[str]]:
    """Each phase's modules. Each chosen language track is spread over the phases in teaching order,
    at the front of its phase."""
    per_phase = [list(ph.get("modules", [])) for ph in template["phases"]]
    listed = {m for mods in per_phase for m in mods}
    spread: list[list[str]] = [[] for _ in per_phase]
    for track in LANGUAGE_TRACKS:
        if track not in s.tracks:
            continue
        chosen = [m for m in cat.modules if m.startswith(f"{track}/") and m not in listed]
        for i, mods in enumerate(spread):
            mods += chosen[i * len(chosen) // len(per_phase): (i + 1) * len(chosen) // len(per_phase)]
    return [extra + mods for extra, mods in zip(spread, per_phase)]


def phase_work(template: dict, cat: Catalog, s: Settings, done: set[str]) -> list[tuple[int, int, int, list[Work], list[Work], list[Work]]]:
    """Per phase: (index, first week, end week, lessons, problems, mocks), minus what is done."""
    used_problems: set[str] = set()
    out = []
    rotation, mock_cursor = _mock_rotation(list(cat.interviews), cat, s.tracks, done), 0
    modules = _with_languages(template, cat, s)
    for idx, ph, w0, w1 in _phase_weeks(template):
        lessons: list[Work] = []

        def add_lab(key: str, mid: str) -> None:
            if s.labs and key in cat.labs and f"lab:{key}" not in done:
                title, minutes = cat.labs[key]
                lessons.append(Work("lab", key, f"Lab: {title}", minutes, idx, {"module": mid}))

        for mid in modules[idx - 1]:
            if mid in s.skip_modules or _track_of(mid) not in s.tracks:
                continue
            skim = mid in s.skim_modules
            for lid, title, minutes in cat.modules.get(mid, []):
                if f"lesson:{lid}" not in done:
                    lessons.append(Work("lesson", lid, title, max(5, minutes // 2) if skim else minutes, idx,
                                        {"module": mid, "skim": skim}))
                add_lab(lid, mid)
            add_lab(f"{mid}/_project", mid)
        problems: list[Work] = []
        if "coding" in s.tracks:
            base = ph.get("problems_per_week", 0) * ph.get("base_weeks", ph["weeks"])
            # Trimming never goes below two problems a week: coding goes stale without practice.
            want = max(min(base, 2 * ph.get("base_weeks", ph["weeks"])), round(base * s.problem_scale))
            pool: list[str] = []
            for lid in ph.get("problem_lists", []):
                pool += cat.lists.get(lid, [])
            topics = set(ph.get("problem_topics", []))
            diffs = set(ph.get("difficulties", ["easy", "medium"]))
            for slug, (_, diff, tps) in cat.problems.items():
                if diff in diffs and (not topics or topics & set(tps)):
                    pool.append(slug)
            seen: set[str] = set()
            for slug in pool:
                if len(problems) >= want:
                    break
                if slug in seen or slug in used_problems or slug not in cat.problems:
                    continue
                seen.add(slug)
                used_problems.add(slug)
                if f"problem:{slug}" in done:
                    continue
                title, diff, _ = cat.problems[slug]
                problems.append(Work("problem", slug, title, PROBLEM_MINUTES[diff], idx, {"difficulty": diff}))
        mocks: list[Work] = []
        n = ph.get("mocks_per_week", 0) * ph.get("base_weeks", ph["weeks"])
        n = max(1, round(n * s.mock_scale)) if n else 0
        if ph.get("interviews"):  # a phase may name its own prompts
            prompts, start = _mock_rotation(ph["interviews"], cat, s.tracks, done), 0
        else:  # otherwise continue one rotation across the whole plan, so every prompt comes up before any repeats
            prompts, start = rotation, mock_cursor
            mock_cursor += n
        for k in range(n if prompts else 0):
            pid = prompts[(start + k) % len(prompts)]  # cycling back later is deliberate practice
            mocks.append(Work("mock", pid, "Mock interview: " + cat.interviews[pid], MOCK_MINUTES, idx))
        out.append((idx, w0, w1, lessons, problems, mocks))
    return out


def _mock_rotation(ids: list[str], cat: "Catalog", tracks: list[str], done: set[str]) -> list[str]:
    """Prompts in the plan's tracks, alternating system design and AI, ones not yet done first."""
    ok = [p for p in ids if p in cat.interviews and
          (bool({"ai-system-design", "machine-learning"} & set(tracks)) if p.startswith("ai/") else ("system-design" in tracks))]
    fresh, seen = [p for p in ok if f"mock:{p}" not in done], [p for p in ok if f"mock:{p}" in done]
    out: list[str] = []
    for group in (fresh, seen):
        sd, ai = [p for p in group if not p.startswith("ai/")], [p for p in group if p.startswith("ai/")]
        while sd or ai:
            if sd:
                out.append(sd.pop(0))
            if ai:
                out.append(ai.pop(0))
    return out


def _interleave(lessons: Iterable[Work], problems: Iterable[Work]) -> deque[Work]:
    """Two lessons, one problem, … so concepts and coding alternate through each week."""
    ls, ps = deque(lessons), deque(problems)
    out: deque[Work] = deque()
    while ls or ps:
        for _ in range(2):
            if ls:
                out.append(ls.popleft())
        if ps:
            out.append(ps.popleft())
    return out


def generate(template: dict, cat: Catalog, s: Settings, *, done: set[str] | None = None,
             from_day: dt.date | None = None, extra: list[tuple[dt.date, Work]] | None = None) -> Plan:
    """Pack the template's work into days from `from_day` (default: the start) to the end date.

    `done` holds 'lesson:<id>', 'problem:<slug>', 'mock:<id>' keys already completed (skipped on a
    rebalance). `extra` are dated items that must be placed on/after their day (retries, remedial)."""
    done = done or set()
    first = max(s.start, from_day or s.start)
    end = s.end
    items: list[Item] = []
    used: dict[dt.date, int] = {}
    pos: dict[dt.date, int] = {}
    reviews: list[tuple[dt.date, Work]] = list(extra or [])

    def cap(d: dt.date) -> int:
        return s.minutes.get(WEEKDAYS[d.weekday()], 0)

    def free(d: dt.date) -> int:
        return cap(d) - used.get(d, 0)

    def put(d: dt.date, w: Work) -> None:
        used[d] = used.get(d, 0) + w.minutes
        pos[d] = pos.get(d, 0) + 1
        items.append(Item(d, w.kind, w.ref_id, w.title, w.minutes, w.phase, pos[d], dict(w.meta)))

    def place_reviews(d: dt.date) -> None:
        due = [r for r in reviews if r[0] <= d]
        for r in due:
            overdue = r[0] < d - dt.timedelta(days=3)
            if free(d) >= r[1].minutes or (overdue and free(d) + REVIEW_SPILL_MINUTES >= r[1].minutes):
                put(d, r[1])
                reviews.remove(r)

    budget = 0
    d = first
    while d < end:
        budget += cap(d)
        d += dt.timedelta(days=1)

    carry: deque[Work] = deque()
    phases = phase_work(template, cat, s, done)
    queues = [_interleave(lessons, problems) for *_, lessons, problems, _ in phases]

    def refill(queue: deque[Work], i: int) -> None:
        if s.pack and not queue:
            later = next((q for q in queues[i + 1:] if q), None)
            if later:
                queue.append(later.popleft())

    for i, (idx, w0, w1, _, _, mocks) in enumerate(phases):
        p_start = s.start + dt.timedelta(weeks=w0)
        p_end = s.start + dt.timedelta(weeks=w1)
        if p_end <= first:
            # Phase is in the past: anything still undone joins the queue.
            carry.extend(queues[i])
            queues[i].clear()
            continue
        weeks = [(p_start + dt.timedelta(weeks=k)) for k in range(w1 - w0)]
        weeks = [wk for wk in weeks if wk + dt.timedelta(days=7) > first]
        queue: deque[Work] = deque(carry)
        carry = deque()
        queue.extend(queues[i])
        queues[i].clear()
        mock_q = deque(mocks)
        mocks_per_week = max(1, -(-len(mocks) // max(1, len(weeks)))) if mocks else 0
        # Spread the phase evenly: each week gets its share of the phase's minutes, not "as much as fits".
        share = -(-sum(w.minutes for w in queue) // max(1, len(weeks)))
        for wi, wk in enumerate(weeks):
            days = [wk + dt.timedelta(days=k) for k in range(7)]
            days = [x for x in days if first <= x < end and cap(x) > 0]
            if not days:
                continue
            # Mocks go on the roomiest days of the week.
            for x in sorted(days, key=lambda x: -cap(x))[:mocks_per_week]:
                if mock_q:
                    put(x, mock_q.popleft())
            week_used = 0
            last_week = wi == len(weeks) - 1
            week_cap = sum(cap(x) for x in days) or 1
            goal = share
            if s.pack:  # keep at least the pace that finishes everything by the end date
                left = sum(w.minutes for q in [queue, *queues[i + 1:]] for w in q)
                goal = max(share, -(-left // max(1, -(-(end - wk).days // 7))))
            for k, x in enumerate(days):
                place_reviews(x)
                # Each day gets work in proportion to its budget, so a light phase is spread across the
                # week instead of front-loading the first day.
                target = goal if last_week else min(goal, -(-goal * sum(cap(y) for y in days[:k + 1]) // week_cap))
                refill(queue, i)
                while queue and free(x) >= queue[0].minutes and (last_week or week_used < target):
                    w = queue.popleft()
                    put(x, w)
                    week_used += w.minutes
                    if w.kind == "lesson" and s.reviews:
                        for k, gap in enumerate(LESSON_REVIEW_DAYS[:s.review_rounds], start=1):
                            reviews.append((x + dt.timedelta(days=gap),
                                            Work("review", w.ref_id, f"Review: {w.title}", REVIEW_MINUTES, idx,
                                                 {"round": k})))
                    refill(queue, i)
                # An item bigger than any day still has to go somewhere: give it a whole day.
                if queue and used.get(x, 0) == 0 and queue[0].minutes > cap(x) and (last_week or week_used < goal):
                    w = queue.popleft()
                    put(x, w)
                    week_used += w.minutes
            if days:
                last = days[-1]
                pos[last] = pos.get(last, 0) + 1
                week_no = (wk - s.start).days // 7 + 1
                items.append(Item(last, "milestone", f"week-{week_no}", f"Week {week_no} checkpoint", 0, idx,
                                  pos[last], {"week": week_no}))
        carry = queue
        carry.extend(mock_q)

    # Reviews due after the last item but before the end still get placed.
    d = first
    while d < end and reviews:
        if cap(d) > 0:
            place_reviews(d)
        d += dt.timedelta(days=1)

    overflow = list(carry)
    items.sort(key=lambda i: (i.day, i.position))
    return Plan(items, overflow, budget, sum(i.minutes for i in items))


# ----------------------------------------------------------- open-ended ---


def _open_concepts(cat: Catalog, s: Settings, done: set[str]) -> list[Work]:
    """Every chosen lesson (and lab) still to do. Each track keeps its teaching order, and the tracks
    are merged in proportion to their size, so they advance together and finish together."""
    per_track: dict[str, list[Work]] = {}
    for mid, lessons in cat.modules.items():
        track = _track_of(mid)
        if mid in s.skip_modules or track not in s.tracks:
            continue
        queue = per_track.setdefault(track, [])

        def add_lab(key: str) -> None:
            if s.labs and key in cat.labs and f"lab:{key}" not in done:
                title, minutes = cat.labs[key]
                queue.append(Work("lab", key, f"Lab: {title}", minutes, 1, {"module": mid}))

        skim = mid in s.skim_modules
        for lid, title, minutes in lessons:
            if f"lesson:{lid}" not in done:
                queue.append(Work("lesson", lid, title, max(5, minutes // 2) if skim else minutes, 1,
                                  {"module": mid, "skim": skim}))
            add_lab(lid)
        add_lab(f"{mid}/_project")

    ranked: list[tuple[float, int, int, Work]] = []
    for t, queue in enumerate(per_track.values()):
        total, before = sum(w.minutes for w in queue) or 1, 0
        for n, w in enumerate(queue):
            ranked.append((before / total, t, n, w))
            before += w.minutes
    return [w for *_, w in sorted(ranked, key=lambda r: r[:3])]


def _open_problems(cat: Catalog, s: Settings, done: set[str]) -> list[Work]:
    """The curated lists first, then everything else from easy to hard."""
    if "coding" not in s.tracks or not s.problems_per_week:
        return []
    rank = {"easy": 0, "medium": 1, "hard": 2}
    pool = [slug for slugs in cat.lists.values() for slug in slugs]
    pool += sorted(cat.problems, key=lambda slug: rank[cat.problems[slug][1]])
    out: list[Work] = []
    for slug in dict.fromkeys(pool):
        if slug in cat.problems and f"problem:{slug}" not in done:
            title, diff, _ = cat.problems[slug]
            out.append(Work("problem", slug, title, PROBLEM_MINUTES[diff], 1, {"difficulty": diff}))
    return out


def generate_open(cat: Catalog, s: Settings, *, done: set[str] | None = None, from_day: dt.date | None = None,
                  extra: list[tuple[dt.date, Work]] | None = None) -> Plan:
    """A plan with no end date: week after week until every chosen lesson has been scheduled.

    Nothing is trimmed. Coding problems run alongside at a fixed weekly number while lessons remain,
    and a mock interview comes every other week. The last item's day is the projected finish."""
    done = done or set()
    first = max(s.start, from_day or s.start)
    lessons, problems = deque(_open_concepts(cat, s, done)), deque(_open_problems(cat, s, done))
    mocks = _mock_rotation(list(cat.interviews), cat, s.tracks, done)
    reviews: list[tuple[dt.date, Work]] = list(extra or [])
    items: list[Item] = []
    used: dict[dt.date, int] = {}
    pos: dict[dt.date, int] = {}
    budget = 0

    def cap(d: dt.date) -> int:
        return s.minutes.get(WEEKDAYS[d.weekday()], 0)

    def fits(d: dt.date, w: Work) -> bool:
        # An item longer than the whole day takes an otherwise empty day.
        return cap(d) - used.get(d, 0) >= w.minutes or (not used.get(d) and w.minutes > cap(d))

    def put(d: dt.date, w: Work) -> None:
        used[d] = used.get(d, 0) + w.minutes
        pos[d] = pos.get(d, 0) + 1
        items.append(Item(d, w.kind, w.ref_id, w.title, w.minutes, w.phase, pos[d], dict(w.meta)))

    def put_lesson(d: dt.date) -> None:
        w = lessons.popleft()
        put(d, w)
        if w.kind == "lesson" and s.reviews:
            for k, gap in enumerate(LESSON_REVIEW_DAYS, start=1):
                reviews.append((d + dt.timedelta(days=gap),
                                Work("review", w.ref_id, f"Review: {w.title}", REVIEW_MINUTES, 1, {"round": k})))

    mock_no = 0
    for week in range((first - s.start).days // 7, OPEN_MAX_WEEKS):
        if not lessons and not reviews:
            break
        monday = s.start + dt.timedelta(weeks=week)
        days = [d for d in (monday + dt.timedelta(days=k) for k in range(7)) if d >= first and cap(d) > 0]
        if not days:
            continue
        studying = bool(lessons)
        if studying:
            budget += sum(cap(d) for d in days)
        if studying and mocks and week + 1 >= OPEN_MOCK_FROM_WEEK and (week + 1) % OPEN_MOCK_EVERY == 0:
            pid = mocks[mock_no % len(mocks)]
            put(max(days, key=cap), Work("mock", pid, "Mock interview: " + cat.interviews[pid], MOCK_MINUTES, 1))
            mock_no += 1
        placed = solved = 0
        for k, d in enumerate(days):
            for r in [r for r in reviews if r[0] <= d]:
                overdue = r[0] < d - dt.timedelta(days=3)
                if fits(d, r[1]) or (overdue and cap(d) - used.get(d, 0) + REVIEW_SPILL_MINUTES >= r[1].minutes):
                    put(d, r[1])
                    reviews.remove(r)
            due = round(s.problems_per_week * (k + 1) / len(days)) if studying else 0
            while problems and solved < due and fits(d, problems[0]):
                put(d, problems.popleft())
                solved += 1
            while lessons and fits(d, lessons[0]):
                put_lesson(d)
                placed += 1
        # Reviews and problems must never starve the lessons: at least one a week.
        if lessons and not placed:
            put_lesson(max(days, key=lambda d: cap(d) - used.get(d, 0)))
        if studying:
            pos[days[-1]] = pos.get(days[-1], 0) + 1
            items.append(Item(days[-1], "milestone", f"week-{week + 1}", f"Week {week + 1} checkpoint", 0, 1,
                              pos[days[-1]], {"week": week + 1}))

    items.sort(key=lambda i: (i.day, i.position))
    return Plan(items, list(lessons), budget, sum(i.minutes for i in items))


# --------------------------------------------------------------- fitting ---


def _resize(template: dict, cat: Catalog, s: Settings, done: set[str]) -> dict:
    """Give each phase weeks in proportion to its work (same total), so a heavy phase isn't squeezed
    while a light one has spare time."""
    t = copy.deepcopy(template)
    for ph in t["phases"]:
        ph.setdefault("base_weeks", ph["weeks"])
    loads = []
    for _, _, _, lessons, problems, mocks in phase_work(t, cat, s, done):
        reviews = len(lessons) * REVIEW_MINUTES * (s.review_rounds if s.reviews else 0)
        loads.append(sum(w.minutes for w in [*lessons, *problems, *mocks]) + reviews)
    total, weeks = sum(loads), s.weeks
    if not total or weeks < len(loads):
        return t
    exact = [load / total * weeks for load in loads]
    share = [max(1, int(x)) for x in exact]
    while sum(share) < weeks:
        share[max(range(len(share)), key=lambda i: exact[i] - share[i])] += 1
    while sum(share) > weeks:
        share[max((i for i in range(len(share)) if share[i] > 1), key=lambda i: share[i] - exact[i])] -= 1
    for ph, n in zip(t["phases"], share):
        ph["weeks"] = n
    return t


def _ladder(template: dict, cat: Catalog, s: Settings):
    """Ever leaner settings, cheapest loss first: labs, extra reviews, coding volume, mocks, then optional
    modules."""
    cur = replace(s, skip_modules=list(s.skip_modules), skim_modules=list(s.skim_modules))
    yield cur
    if cur.labs:
        cur = replace(cur, labs=False)
        yield cur
    for rounds in (2, 1):
        if cur.reviews:
            cur = replace(cur, review_rounds=rounds)
            yield cur
    for scale in (0.75, 0.55, 0.4):
        cur = replace(cur, problem_scale=scale)
        yield cur
    for scale in (0.66, 0.4):
        cur = replace(cur, mock_scale=scale)
        yield cur
    used = {m for mods in _with_languages(template, cat, s) for m in mods}
    optional = [m for m in template.get("optional", [])
                if m in used and m not in s.skip_modules and _track_of(m) in s.tracks]
    for m in optional:
        if m not in cur.skim_modules:
            cur = replace(cur, skim_modules=[*cur.skim_modules, m])
            yield cur
    for m in optional:
        cur = replace(cur, skip_modules=[*cur.skip_modules, m])
        yield cur
    # Last resort: read everything that is left at skim pace.
    yield replace(cur, skim_modules=sorted({*cur.skim_modules, *used} - set(cur.skip_modules)))


def fit_plan(template: dict, cat: Catalog, s: Settings, *, done: set[str] | None = None,
             from_day: dt.date | None = None, extra: list[tuple[dt.date, Work]] | None = None) -> Plan:
    """`generate`, trimming by priority until everything fits before the end date."""
    done = done or set()

    def run(st: Settings, t: dict) -> Plan:
        p = generate(t, cat, st, done=done, from_day=from_day, extra=list(extra or []))
        p.phase_weeks = [ph["weeks"] for ph in t["phases"]]
        return p

    full = run(s, template)
    if not s.fit or not full.overflow:
        return full
    def attempt(st: Settings):
        """The first layout of `st` that fits, else the one with least left over."""
        resized = _resize(template, cat, st, done)
        found = None
        # Try the template's own phase lengths before reshaping them: keep the plan's shape when we can.
        for t, pack in ((template, False), (resized, False), (template, True), (resized, True)):
            tried = replace(st, pack=pack)
            plan = run(tried, t)
            if found is None or len(plan.overflow) < len(found[0].overflow):
                found = plan, tried
            if not plan.overflow:
                break
        return found

    best, used = full, s
    for st in _ladder(template, cat, s):
        plan, tried = attempt(st)
        if len(plan.overflow) < len(best.overflow):
            best, used = plan, tried
        if not best.overflow:
            break
    if not best.overflow:
        best, used = _restore(template, s, best, used, attempt)
    best.trimmed = _trimmed(full, best, s, used)
    if best.overflow:  # even the leanest version is too big: say how long it would really take
        for weeks in range(s.weeks + 2, 105, 2):
            longer = replace(used, weeks=weeks)
            longer = replace(longer, pack=True)
            stretched = _resize(template, cat, longer, done)
            if not run(longer, stretched).overflow:
                best.trimmed["weeks_needed"] = weeks
                break
    return best


def _restore(template: dict, asked: Settings, best: Plan, used: Settings, attempt):
    """The ladder cuts in a fixed order and can overshoot; take back whatever still fits, most valuable first."""
    def keep(st: Settings) -> None:
        nonlocal best, used
        plan, tried = attempt(st)
        if not plan.overflow:
            best, used = plan, tried

    if asked.labs and not used.labs:
        keep(replace(used, labs=True))
    order = list(reversed(template.get("optional", [])))  # the last one listed is cut last, so it returns first
    for m in order:
        if m in used.skip_modules and m not in asked.skip_modules:
            keep(replace(used, skip_modules=[x for x in used.skip_modules if x != m],
                         skim_modules=sorted({*used.skim_modules, m})))
    for m in order + [m for m in used.skim_modules if m not in order]:
        if m in used.skim_modules and m not in asked.skim_modules:
            keep(replace(used, skim_modules=[x for x in used.skim_modules if x != m]))
    for field_name, steps in (("mock_scale", (0.66, 1.0)), ("problem_scale", (0.45, 0.5, 0.55, 0.65, 0.75, 1.0))):
        for value in steps:
            if value > getattr(used, field_name):
                keep(replace(used, **{field_name: value}))
    for rounds in range(used.review_rounds + 1, asked.review_rounds + 1):
        keep(replace(used, review_rounds=rounds))
    return best, used


def _trimmed(full: Plan, best: Plan, asked: Settings, used: Settings) -> dict:
    def count(p: Plan, kind: str) -> int:
        return sum(1 for w in [*p.items, *p.overflow] if w.kind == kind)

    dropped = [m for m in used.skip_modules if m not in asked.skip_modules]
    return {"review_rounds": used.review_rounds if used.reviews else 0,
            "labs": [count(full, "lab"), count(best, "lab")],
            "problems": [count(full, "problem"), count(best, "problem")],
            "mocks": [count(full, "mock"), count(best, "mock")],
            "skimmed": [m for m in used.skim_modules if m not in asked.skim_modules and m not in dropped],
            "dropped": dropped, "phase_weeks": best.phase_weeks, "weeks_needed": None}


def to_ics(items: list[dict], title: str, start_hour: int = 19) -> str:
    """An iCalendar feed: one event per study day, listing that day's items."""
    by_day: dict[str, list[dict]] = {}
    for it in items:
        if it["kind"] == "milestone":
            continue
        by_day.setdefault(it["day"], []).append(it)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Nexus//Study plan//EN", "CALSCALE:GREGORIAN",
             f"X-WR-CALNAME:{esc(title)}"]
    for day, its in sorted(by_day.items()):
        d = dt.date.fromisoformat(day)
        minutes = sum(i["minutes"] for i in its)
        start = dt.datetime.combine(d, dt.time(start_hour, 0))
        end = start + dt.timedelta(minutes=max(15, minutes))
        desc = "\n".join(f"• {i['title']} ({i['minutes']} min){' ✓' if i.get('status') == 'done' else ''}" for i in its)
        lines += ["BEGIN:VEVENT", f"UID:nexus-{day}@nexus.local", f"DTSTAMP:{stamp}",
                  f"DTSTART:{start.strftime('%Y%m%dT%H%M%S')}", f"DTEND:{end.strftime('%Y%m%dT%H%M%S')}",
                  f"SUMMARY:{esc(f'Interview prep: {len(its)} items, {minutes} min')}",
                  f"DESCRIPTION:{esc(desc)}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(ln) for ln in lines) + "\r\n"


def _fold(line: str) -> str:
    """RFC 5545: lines longer than 75 octets continue on the next line after a space."""
    b = line.encode()
    if len(b) <= 75:
        return line
    parts, cur = [], b""
    for ch in line:
        e = ch.encode()
        if len(cur) + len(e) > (75 if not parts else 74):
            parts.append(cur.decode())
            cur = b""
        cur += e
    parts.append(cur.decode())
    return "\r\n ".join(parts)
