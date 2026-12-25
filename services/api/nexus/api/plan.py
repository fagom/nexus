"""Study plan: templates, preview, create, calendar items, rebalance, today, and the ICS feed."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import Connection, text

from nexus.api.deps import engine, j, row, rows, uid
from nexus.planner import (LESSON_REVIEW_DAYS, PROBLEM_RETRY_DAYS, REVIEW_MINUTES, TRACKS, WEEKDAYS, Catalog, Settings,
                           Work, fit_plan, generate_open, to_ics)

router = APIRouter()


def catalog(c: Connection) -> Catalog:
    mods: dict[str, list] = {}
    # Module order matters: tracks that no template lists (Python, Java) are scheduled in this order.
    for l in rows(c, "select l.id, l.module_id, l.title, l.minutes from lessons l join modules m on m.id = l.module_id "
                     "order by m.track_id, m.sort, l.sort"):
        mods.setdefault(l["module_id"], []).append((l["id"], l["title"], l["minutes"]))
    probs = {p["slug"]: (p["title"], p["difficulty"], list(p["topics"]))
             for p in rows(c, "select slug, title, difficulty, topics from problems order by sort")}
    lists = {l["id"]: list(l["slugs"]) for l in rows(c, "select id, slugs from problem_lists order by sort")}
    ints = {p["id"]: p["title"] for p in rows(c, "select id, title from interview_prompts order by sort")}
    labs = {l["id"]: (l["title"], l["minutes"]) for l in rows(c, "select id, title, minutes from labs order by sort")}
    return Catalog(mods, probs, lists, ints, labs)


def _template(c: Connection, tid: str) -> dict:
    t = row(c, "select id, title, weeks, body from plan_templates where id = :i", i=tid)
    if t is None:
        raise HTTPException(404, "No such plan template")
    return t


class SettingsBody(BaseModel):
    start: dt.date
    weeks: int = Field(26, ge=1, le=104)          # ignored by open-ended plans
    problems_per_week: int = Field(3, ge=0, le=14)  # open-ended plans only
    minutes: dict[str, int]
    tracks: list[Literal["system-design", "ai-system-design", "machine-learning", "low-level-design", "coding", "python",
                         "java", "git", "claude", "plugins", "neovim", "behavioral", "sql", "cloud-native", "computer-systems", "go", "frontend"]] = list(TRACKS)
    skip_modules: list[str] = []
    skim_modules: list[str] = []
    reviews: bool = True
    fit: bool = True
    labs: bool = False

    def settings(self) -> Settings:
        bad = set(self.minutes) - set(WEEKDAYS)
        if bad:
            raise HTTPException(422, f"Unknown weekday(s): {sorted(bad)}")
        if not any(v > 0 for v in self.minutes.values()):
            raise HTTPException(422, "Pick at least one study day")
        return Settings.from_json(self.model_dump(mode="json"))


class PlanBody(BaseModel):
    template_id: str | None = None                # none: an open-ended plan with no end date
    title: str | None = None
    settings: SettingsBody


@router.get("/plan/templates")
def templates(request: Request):
    with engine(request).connect() as c:
        return rows(c, "select id, title, weeks, level, summary, body from plan_templates order by sort")


def _weekly(items) -> list[dict]:
    weeks: dict[str, dict] = {}
    for it in items:
        d = it.day if hasattr(it, "day") else dt.date.fromisoformat(it["day"])
        kind = it.kind if hasattr(it, "kind") else it["kind"]
        mins = it.minutes if hasattr(it, "minutes") else it["minutes"]
        monday = (d - dt.timedelta(days=d.weekday())).isoformat()
        w = weeks.setdefault(monday, {"week": monday, "minutes": 0, "lesson": 0, "lab": 0, "problem": 0, "review": 0, "mock": 0})
        w["minutes"] += mins
        if kind in w:
            w[kind] += 1
    return list(weeks.values())


@router.post("/plan/preview")
def preview(body: PlanBody, request: Request):
    s = body.settings.settings()
    with engine(request).connect() as c:
        if body.template_id is None:
            plan = generate_open(catalog(c), s, done=_done_keys(c, uid(request), None))
            end = plan.items[-1].day if plan.items else s.start
        else:
            plan = fit_plan(_template(c, body.template_id)["body"], catalog(c), s)
            end = s.end
    return {"summary": plan.summary(), "weeks": _weekly(plan.items),
            "overflow": [w.__dict__ for w in plan.overflow[:50]], "end": end.isoformat()}


def _insert_items(c: Connection, plan_id: str, items) -> None:
    for it in items:
        c.execute(text("insert into plan_items (plan_id, day, position, kind, ref_id, title, minutes, phase, meta) "
                       "values (cast(:p as uuid), :d, :pos, :k, :r, :t, :m, :ph, cast(:meta as jsonb))"),
                  {"p": plan_id, "d": it.day, "pos": it.position, "k": it.kind, "r": it.ref_id, "t": it.title,
                   "m": it.minutes, "ph": it.phase, "meta": j(it.meta)})


def _done_keys(c: Connection, user_id: str, plan_id: str | None) -> set[str]:
    done = {f"lesson:{r['lesson_id']}" for r in rows(
        c, "select lesson_id from progress where user_id = cast(:u as uuid) and status = 'completed'", u=user_id)}
    done |= {f"problem:{r['problem']}" for r in rows(
        c, "select distinct problem from submissions where user_id = cast(:u as uuid) and verdict = 'accepted'",
        u=user_id)}
    done |= {f"lab:{r['lab_id']}" for r in rows(c, """
        select p.lab_id from lab_progress p join labs l on l.id = p.lab_id
        where p.user_id = cast(:u as uuid) and p.passed
        group by p.lab_id, l.body
        having count(*) >= (select count(*) from jsonb_array_elements(l.body -> 'items') i where i ->> 'type' = 'task')
        """, u=user_id)}
    if plan_id:
        done |= {f"{r['kind']}:{r['ref_id']}" for r in rows(
            c, "select kind, ref_id from plan_items where plan_id = cast(:p as uuid) and status = 'done' "
               "and kind in ('lesson','lab','problem','mock')", p=plan_id)}
    return done


@router.post("/plan")
def create(body: PlanBody, request: Request):
    s = body.settings.settings()
    u = uid(request)
    with engine(request).begin() as c:
        if body.template_id is None:
            tid, title, end = None, "My plan", None
            plan = generate_open(catalog(c), s, done=_done_keys(c, u, None))
            if not plan.items:
                raise HTTPException(422, "Nothing left to schedule in the tracks you picked")
        else:
            t = _template(c, body.template_id)
            tid, title, end = t["id"], t["title"], s.end
            plan = fit_plan(t["body"], catalog(c), s, done=_done_keys(c, u, None))
        c.execute(text("update study_plans set active = false, updated_at = now() "
                       "where user_id = cast(:u as uuid) and active"), {"u": u})
        pid = c.execute(text(
            "insert into study_plans (user_id, template_id, title, start_date, end_date, settings) "
            "values (cast(:u as uuid), :t, :ti, :s, :e, cast(:st as jsonb)) returning id"),
            {"u": u, "t": tid, "ti": body.title or title, "s": s.start, "e": end,
             "st": j(s.to_json() | {"phase_weeks": plan.phase_weeks})}).scalar_one()
        _insert_items(c, str(pid), plan.items)
    return {"id": str(pid), "summary": plan.summary()}


def _active(c: Connection, u: str) -> dict | None:
    return row(c, "select p.*, t.title as template_title, t.body as template from study_plans p "
                  "left join plan_templates t on t.id = p.template_id where p.user_id = cast(:u as uuid) and p.active", u=u)


@router.get("/plan")
def active(request: Request):
    u = uid(request)
    today = dt.date.today()
    with engine(request).connect() as c:
        p = _active(c, u)
        if p is None:
            return None
        stats = row(c, """
            select count(*) filter (where kind <> 'milestone') as total,
                   count(*) filter (where status = 'done' and kind <> 'milestone') as done,
                   count(*) filter (where status = 'todo' and day < :d and kind <> 'milestone') as overdue,
                   coalesce(sum(minutes) filter (where kind <> 'milestone'), 0) as minutes,
                   coalesce(sum(minutes) filter (where status = 'done'), 0) as done_minutes,
                   coalesce(sum(minutes) filter (where day < :d and kind <> 'milestone'), 0) as due_minutes
            from plan_items where plan_id = :p""", p=p["id"], d=today)
        # By day: what was scheduled then, and what was finished then (also work done ahead of schedule).
        burn = rows(c, """
            select day, sum(planned) as planned, sum(done) as done from (
              select day, minutes as planned, 0 as done from plan_items where plan_id = :p and kind <> 'milestone'
              union all
              select coalesce(done_at::date, day), 0, minutes from plan_items
              where plan_id = :p and kind <> 'milestone' and status = 'done'
            ) d group by day order by day""", p=p["id"])
        rows_end = row(c, "select max(day) as d from plan_items where plan_id = :p", p=p["id"])["d"]
    tmpl = p.pop("template") or {"phases": []}
    open_ended = p["template_id"] is None
    for ph, n in zip(tmpl["phases"], p["settings"].get("phase_weeks") or []):
        ph["weeks"] = n  # phases may have been resized to fit
    weeks_in = max(0, (today - p["start_date"]).days // 7)
    phase, acc = None, 0
    for i, ph in enumerate(tmpl["phases"], start=1):
        if weeks_in < acc + ph["weeks"]:
            phase = {"index": i, "title": ph["title"], "focus": ph["focus"], "week_from": acc + 1,
                     "week_to": acc + ph["weeks"]}
            break
        acc += ph["weeks"]
    total_weeks = max(1, (rows_end - p["start_date"]).days // 7 + 1) if rows_end else 1
    return {**p, "stats": stats, "burn": burn, "phase": phase, "phases": tmpl["phases"],
            "open": open_ended, "projected_end": rows_end if open_ended else p["end_date"],
            "week": min(weeks_in + 1, total_weeks if open_ended else tmpl["weeks"])}


@router.get("/plan/items")
def items(request: Request, start: dt.date, end: dt.date):
    with engine(request).connect() as c:
        p = _active(c, uid(request))
        if p is None:
            return []
        return rows(c, "select id, day, position, kind, ref_id, title, minutes, phase, status, meta from plan_items "
                       "where plan_id = :p and day >= :s and day < :e order by day, position",
                    p=p["id"], s=start, e=end)


class ItemPatch(BaseModel):
    status: Literal["todo", "done", "skipped"] | None = None
    day: dt.date | None = None


@router.patch("/plan/items/{item_id}")
def patch_item(item_id: str, body: ItemPatch, request: Request):
    with engine(request).begin() as c:
        it = row(c, "select i.id from plan_items i join study_plans p on p.id = i.plan_id "
                    "where i.id = cast(:i as uuid) and p.user_id = cast(:u as uuid)", i=item_id, u=uid(request))
        if it is None:
            raise HTTPException(404, "No such item")
        if body.status:
            c.execute(text("update plan_items set status = :s, done_at = case when :s = 'done' then now() end "
                           "where id = cast(:i as uuid)"), {"s": body.status, "i": item_id})
        if body.day:
            c.execute(text("update plan_items set day = :d, position = coalesce((select max(position) + 1 "
                           "from plan_items where plan_id = (select plan_id from plan_items where id = cast(:i as uuid)) "
                           "and day = :d), 0) where id = cast(:i as uuid)"), {"d": body.day, "i": item_id})
    return {"ok": True}


@router.post("/plan/rebalance")
def rebalance(request: Request):
    """Repack everything not done from today to the end date; add retries and remedial reviews."""
    u = uid(request)
    today = dt.date.today()
    with engine(request).begin() as c:
        p = _active(c, u)
        if p is None:
            raise HTTPException(404, "No active plan")
        s = Settings.from_json(p["settings"])
        done = _done_keys(c, u, str(p["id"]))
        if p["template_id"] is None:  # "skip" sticks: an open-ended plan would otherwise bring it back
            done |= {f"{r['kind']}:{r['ref_id']}" for r in rows(
                c, "select kind, ref_id from plan_items where plan_id = cast(:p as uuid) and status = 'skipped'",
                p=str(p["id"]))}
        extra: list[tuple[dt.date, Work]] = []
        # Spaced reviews for lessons already completed.
        reviewed = {r["ref_id"]: r["n"] for r in rows(
            c, "select ref_id, count(*) as n from plan_items where plan_id = :p and kind = 'review' and status = 'done' "
               "group by ref_id", p=p["id"])}
        for r in rows(c, "select p.lesson_id, l.title, p.completed_at::date as d, p.confidence from progress p "
                         "join lessons l on l.id = p.lesson_id where p.user_id = cast(:u as uuid) "
                         "and p.status = 'completed'", u=u):
            for k, gap in enumerate(LESSON_REVIEW_DAYS, start=1):
                if k <= reviewed.get(r["lesson_id"], 0):
                    continue
                due = r["d"] + dt.timedelta(days=gap if (r["confidence"] or 2) >= 2 else max(1, gap // 2))
                if due >= today - dt.timedelta(days=3):
                    extra.append((max(due, today), Work("review", r["lesson_id"], f"Review: {r['title']}",
                                                        REVIEW_MINUTES, 0, {"round": k})))
        # Failed problems come back after 2 and 7 days.
        for r in rows(c, """
                select s.problem, pb.title, max(s.created_at)::date as d from submissions s
                join problems pb on pb.slug = s.problem where s.user_id = cast(:u as uuid)
                group by s.problem, pb.title having not bool_or(s.verdict = 'accepted')""", u=u):
            for k, gap in enumerate(PROBLEM_RETRY_DAYS, start=1):
                due = r["d"] + dt.timedelta(days=gap)
                if due >= today:
                    extra.append((due, Work("review", r["problem"], f"Retry: {r['title']}", 30, 0,
                                            {"round": k, "retry": True})))
        # Weak interview dimensions: revisit the lesson behind that prompt.
        for r in rows(c, """
                select distinct ip.lesson_id, l.title from interview_sessions s
                join interview_prompts ip on ip.id = s.prompt_id join lessons l on l.id = ip.lesson_id
                where s.user_id = cast(:u as uuid) and s.status = 'graded' and s.score < 2.5
                and s.updated_at > now() - interval '30 days'""", u=u):
            extra.append((today + dt.timedelta(days=1), Work("review", r["lesson_id"], f"Remedial: {r['title']}",
                                                             25, 0, {"remedial": True})))
        c.execute(text("delete from plan_items where plan_id = :p and status <> 'done' "
                       "and (day >= :d or status = 'todo')"), {"p": p["id"], "d": today})
        if p["template_id"] is None:
            plan = generate_open(catalog(c), s, done=done, from_day=today, extra=extra)
        else:
            plan = fit_plan(p["template"], catalog(c), s, done=done, from_day=today, extra=extra)
        _insert_items(c, str(p["id"]), plan.items)
        c.execute(text("update study_plans set updated_at = now(), settings = cast(:st as jsonb) where id = :p"),
                  {"p": p["id"], "st": j(s.to_json() | {"phase_weeks": plan.phase_weeks})})
    return plan.summary()


@router.delete("/plan")
def end_plan(request: Request):
    with engine(request).begin() as c:
        c.execute(text("update study_plans set active = false, updated_at = now() "
                       "where user_id = cast(:u as uuid) and active"), {"u": uid(request)})
    return {"ok": True}


@router.get("/today")
def today_items(request: Request):
    d = dt.date.today()
    with engine(request).connect() as c:
        p = _active(c, uid(request))
        if p is None:
            return {"plan": None, "today": [], "overdue": []}
        today = rows(c, "select id, day, kind, ref_id, title, minutes, status, meta from plan_items "
                        "where plan_id = :p and day = :d order by position", p=p["id"], d=d)
        overdue = rows(c, "select id, day, kind, ref_id, title, minutes, status, meta from plan_items "
                          "where plan_id = :p and day < :d and status = 'todo' and kind <> 'milestone' "
                          "order by day, position limit 30", p=p["id"], d=d)
        tok = row(c, "select ics_token from app_users where id = cast(:u as uuid)", u=uid(request))
    return {"plan": {"id": p["id"], "title": p["title"]}, "today": today, "overdue": overdue,
            "ics_token": tok["ics_token"] if tok else None}


@router.get("/plan.ics")
def ics(request: Request, token: str):
    with engine(request).connect() as c:
        u = row(c, "select id::text as id from app_users where ics_token = :t", t=token)
        if u is None:
            raise HTTPException(404, "Unknown calendar")
        p = _active(c, u["id"])
        if p is None:
            raise HTTPException(404, "No active plan")
        its = rows(c, "select day::text as day, kind, title, minutes, status from plan_items where plan_id = :p "
                      "order by day, position", p=p["id"])
    return Response(to_ics(its, p["title"]), media_type="text/calendar",
                    headers={"Content-Disposition": 'inline; filename="nexus-plan.ics"'})
