"""Curriculum, lessons, progress, notes, the whiteboard, bookmarks, paths and the dashboard summary."""

from __future__ import annotations

import datetime as dt
import json
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text

from nexus.api.deps import engine, mark_plan, row, rows, uid

router = APIRouter()


@router.get("/tracks")
def tracks(request: Request):
    u = uid(request)
    with engine(request).connect() as c:
        ts = rows(c, "select id, title, summary, course from tracks order by sort")
        ms = rows(c, "select id, track_id, slug, num, title, summary, color, level from modules order by sort")
        ls = rows(c, "select l.id, l.module_id, l.slug, l.title, l.summary, l.level, l.minutes, l.status, "
                     "p.status as progress, p.step, p.confidence, (b.lesson_id is not null) as bookmarked "
                     "from lessons l left join progress p on p.lesson_id = l.id and p.user_id = cast(:u as uuid) "
                     "left join bookmarks b on b.lesson_id = l.id and b.user_id = cast(:u as uuid) order by l.sort",
                  u=u)
    by_mod: dict[str, list] = {}
    for l in ls:
        by_mod.setdefault(l["module_id"], []).append(l)
    by_track: dict[str, list] = {}
    for m in ms:
        m["lessons"] = by_mod.get(m["id"], [])
        by_track.setdefault(m["track_id"], []).append(m)
    for t in ts:
        t["modules"] = by_track.get(t["id"], [])
    return ts


@router.get("/lessons/{lesson_id:path}")
def lesson(lesson_id: str, request: Request):
    u = uid(request)
    with engine(request).connect() as c:
        l = row(c, "select l.*, m.title as module_title, m.num as module_num, m.color as module_color, "
                   "m.track_id, t.title as track_title, t.course is not null as course from lessons l join modules m on m.id = l.module_id "
                   "join tracks t on t.id = m.track_id where l.id = :i", i=lesson_id)
        if l is None:
            raise HTTPException(404, "No such lesson")
        seq = rows(c, "select l.id, l.title from lessons l join modules m on m.id = l.module_id "
                      "where m.track_id = :t order by m.sort, l.sort", t=l["track_id"])
        p = row(c, "select status, step, confidence, completed_at from progress "
                   "where user_id = cast(:u as uuid) and lesson_id = :i", u=u, i=lesson_id)
        bm = row(c, "select 1 as x from bookmarks where user_id = cast(:u as uuid) and lesson_id = :i", u=u, i=lesson_id)
        notes = rows(c, "select id, body, created_at, updated_at from notes where user_id = cast(:u as uuid) "
                        "and lesson_id = :i order by updated_at desc", u=u, i=lesson_id)
        prompts = rows(c, "select id, title, level from interview_prompts where lesson_id = :i", i=lesson_id)
    ids = [s["id"] for s in seq]
    k = ids.index(lesson_id)
    return {**l, "progress": p, "bookmarked": bool(bm), "notes": notes, "interview_prompts": prompts,
            "prev": seq[k - 1] if k > 0 else None, "next": seq[k + 1] if k + 1 < len(seq) else None,
            "position": k + 1, "of": len(seq)}


class ProgressBody(BaseModel):
    step: int | None = Field(None, ge=0)
    status: Literal["started", "completed"] | None = None
    confidence: int | None = Field(None, ge=1, le=3)


@router.put("/progress/{lesson_id:path}")
def save_progress(lesson_id: str, body: ProgressBody, request: Request):
    u = uid(request)
    with engine(request).begin() as c:
        if row(c, "select 1 as x from lessons where id = :i", i=lesson_id) is None:
            raise HTTPException(404, "No such lesson")
        cur = row(c, "select status, step, confidence from progress where user_id = cast(:u as uuid) "
                     "and lesson_id = :i", u=u, i=lesson_id) or {"status": "started", "step": 0, "confidence": None}
        status = body.status or cur["status"]
        step = body.step if body.step is not None else cur["step"]
        conf = body.confidence if body.confidence is not None else cur["confidence"]
        c.execute(text(
            "insert into progress (user_id, lesson_id, status, step, confidence, completed_at) "
            "values (cast(:u as uuid), :i, :s, :st, :cf, case when :s = 'completed' then now() end) "
            "on conflict (user_id, lesson_id) do update set status = :s, step = :st, confidence = :cf, "
            "updated_at = now(), completed_at = case when :s = 'completed' "
            "then coalesce(progress.completed_at, now()) else null end"),
            {"u": u, "i": lesson_id, "s": status, "st": step, "cf": conf})
        if status == "completed" and cur["status"] != "completed":
            mark_plan(c, u, "lesson", lesson_id)
    return {"ok": True, "status": status, "step": step, "confidence": conf}


@router.put("/bookmarks/{lesson_id:path}")
def bookmark(lesson_id: str, request: Request, on: bool = True):
    u = uid(request)
    with engine(request).begin() as c:
        if on:
            c.execute(text("insert into bookmarks (user_id, lesson_id) values (cast(:u as uuid), :i) "
                           "on conflict do nothing"), {"u": u, "i": lesson_id})
        else:
            c.execute(text("delete from bookmarks where user_id = cast(:u as uuid) and lesson_id = :i"),
                      {"u": u, "i": lesson_id})
    return {"ok": True, "bookmarked": on}


# ------------------------------------------------------------------ notes ---


class NoteBody(BaseModel):
    body: str = Field(min_length=1, max_length=50_000)
    lesson_id: str | None = None


@router.get("/notes")
def notes(request: Request):
    with engine(request).connect() as c:
        return rows(c, "select n.id, n.body, n.lesson_id, l.title as lesson_title, n.created_at, n.updated_at "
                       "from notes n left join lessons l on l.id = n.lesson_id where n.user_id = cast(:u as uuid) "
                       "order by n.updated_at desc", u=uid(request))


@router.post("/notes")
def add_note(body: NoteBody, request: Request):
    with engine(request).begin() as c:
        r = c.execute(text("insert into notes (user_id, lesson_id, body) values (cast(:u as uuid), :l, :b) "
                           "returning id, body, lesson_id, created_at, updated_at"),
                      {"u": uid(request), "l": body.lesson_id, "b": body.body}).mappings().one()
    return dict(r)


@router.put("/notes/{note_id}")
def edit_note(note_id: str, body: NoteBody, request: Request):
    with engine(request).begin() as c:
        r = c.execute(text("update notes set body = :b, updated_at = now() where id = cast(:i as uuid) "
                           "and user_id = cast(:u as uuid) returning id"),
                      {"b": body.body, "i": note_id, "u": uid(request)}).one_or_none()
    if r is None:
        raise HTTPException(404, "No such note")
    return {"ok": True}


@router.delete("/notes/{note_id}")
def delete_note(note_id: str, request: Request):
    with engine(request).begin() as c:
        c.execute(text("delete from notes where id = cast(:i as uuid) and user_id = cast(:u as uuid)"),
                  {"i": note_id, "u": uid(request)})
    return {"ok": True}


# ------------------------------------------------------------------ board ---

MAX_BOARD_BYTES = 1_500_000  # under the 2 MB request limit in deploy/nginx.conf


class BoardBody(BaseModel):
    scene: dict
    version: int = Field(ge=0, description="The version this change was made from; 0 for a new board")


@router.get("/board")
def board(request: Request):
    with engine(request).connect() as c:
        r = row(c, "select scene, version from boards where user_id = cast(:u as uuid)", u=uid(request))
    return r or {"scene": None, "version": 0}


@router.put("/board")
def save_board(body: BoardBody, request: Request):
    scene = json.dumps(body.scene, separators=(",", ":"))
    if len(scene.encode()) > MAX_BOARD_BYTES:
        raise HTTPException(413, "The board is too large to save. Remove some drawings.")
    sql = ("insert into boards (user_id, scene) values (cast(:u as uuid), cast(:s as jsonb)) "
           "on conflict (user_id) do nothing returning version" if body.version == 0 else
           "update boards set scene = cast(:s as jsonb), version = version + 1, updated_at = now() "
           "where user_id = cast(:u as uuid) and version = :v returning version")
    with engine(request).begin() as c:
        saved = c.execute(text(sql), {"u": uid(request), "s": scene, "v": body.version}).scalar_one_or_none()
    if saved is None:
        raise HTTPException(409, "The board was changed somewhere else")
    return {"version": saved}


# ------------------------------------------------------------------ paths ---


@router.get("/paths")
def paths(request: Request):
    u = uid(request)
    with engine(request).connect() as c:
        ps = rows(c, "select id, title, level, summary, expectations from paths order by sort")
        counts = rows(c, """
            select pi.path_id, count(*) filter (where pi.kind <> 'milestone') as total,
                   count(*) filter (where (pi.kind = 'lesson' and pr.status = 'completed')
                                       or (pi.kind = 'problem' and s.problem is not null)) as done
            from path_items pi
            left join progress pr on pi.kind = 'lesson' and pr.lesson_id = pi.ref_id and pr.user_id = cast(:u as uuid)
            left join (select distinct problem from submissions where user_id = cast(:u as uuid)
                       and verdict = 'accepted') s on pi.kind = 'problem' and s.problem = pi.ref_id
            group by pi.path_id""", u=u)
    by = {c["path_id"]: c for c in counts}
    for p in ps:
        p["total"] = by.get(p["id"], {}).get("total", 0)
        p["done"] = by.get(p["id"], {}).get("done", 0)
    return ps


@router.get("/paths/{path_id}")
def path(path_id: str, request: Request):
    u = uid(request)
    with engine(request).connect() as c:
        p = row(c, "select id, title, level, summary, expectations from paths where id = :i", i=path_id)
        if p is None:
            raise HTTPException(404, "No such path")
        items = rows(c, """
            select pi.position, pi.week, pi.kind, pi.ref_id, pi.note,
                   coalesce(l.title, pb.title, pi.ref_id) as title, l.minutes, l.level, l.status as lesson_status,
                   pb.difficulty, m.title as module_title, m.track_id,
                   case when pi.kind = 'lesson' then pr.status
                        when pi.kind = 'problem' then (select case when bool_or(verdict = 'accepted') then 'completed'
                             else 'started' end from submissions where user_id = cast(:u as uuid) and problem = pi.ref_id)
                   end as progress
            from path_items pi
            left join lessons l on pi.kind = 'lesson' and l.id = pi.ref_id
            left join modules m on m.id = l.module_id
            left join problems pb on pi.kind = 'problem' and pb.slug = pi.ref_id
            left join progress pr on pr.lesson_id = pi.ref_id and pr.user_id = cast(:u as uuid)
            where pi.path_id = :p order by pi.position""", u=u, p=path_id)
    p["items"] = items
    return p


# -------------------------------------------------------------- dashboard ---


@router.get("/summary")
def summary(request: Request):
    u = uid(request)
    with engine(request).connect() as c:
        per_track = rows(c, """
            select t.id, t.title, count(l.id) as lessons,
                   count(l.id) filter (where l.status = 'ready') as ready,
                   count(p.lesson_id) filter (where p.status = 'completed') as completed
            from tracks t join modules m on m.track_id = t.id join lessons l on l.module_id = m.id
            left join progress p on p.lesson_id = l.id and p.user_id = cast(:u as uuid)
            group by t.id, t.title, t.sort order by t.sort""", u=u)
        recent = rows(c, """
            select p.lesson_id as id, l.title, p.status, p.step, p.updated_at, m.title as module_title
            from progress p join lessons l on l.id = p.lesson_id join modules m on m.id = l.module_id
            where p.user_id = cast(:u as uuid) order by p.updated_at desc limit 5""", u=u)
        problems = row(c, """
            select count(*) as total,
                   (select count(distinct problem) from submissions where user_id = cast(:u as uuid)
                    and verdict = 'accepted') as solved,
                   (select count(distinct problem) from submissions where user_id = cast(:u as uuid)) as attempted
            from problems""", u=u)
        by_diff = rows(c, """
            select pb.difficulty, count(*) as total, count(s.problem) as solved from problems pb
            left join (select distinct problem from submissions where user_id = cast(:u as uuid)
                       and verdict = 'accepted') s on s.problem = pb.slug group by pb.difficulty""", u=u)
        topics = rows(c, """
            select t.topic, count(*) as total, count(s.problem) as solved
            from problems pb cross join lateral unnest(pb.topics) as t(topic)
            left join (select distinct problem from submissions where user_id = cast(:u as uuid)
                       and verdict = 'accepted') s on s.problem = pb.slug
            group by t.topic order by t.topic""", u=u)
        days = rows(c, """
            select distinct d from (
              select (updated_at at time zone 'utc')::date as d from progress where user_id = cast(:u as uuid)
              union select (created_at at time zone 'utc')::date from submissions where user_id = cast(:u as uuid)
              union select (updated_at at time zone 'utc')::date from interview_sessions where user_id = cast(:u as uuid)
            ) x where d is not null order by d desc limit 400""", u=u)
        interviews = rows(c, """
            select s.id, s.prompt_id, p.title, s.score, s.status, s.created_at from interview_sessions s
            join interview_prompts p on p.id = s.prompt_id where s.user_id = cast(:u as uuid)
            order by s.created_at desc limit 5""", u=u)
    ds = [d["d"] for d in days]
    streak, cur = 0, dt.datetime.now(dt.timezone.utc).date()
    if ds and ds[0] < cur:
        cur = cur - dt.timedelta(days=1)  # yesterday still counts until today ends
    for d in ds:
        if d == cur:
            streak += 1
            cur -= dt.timedelta(days=1)
        elif d < cur:
            break
    return {"tracks": per_track, "recent": recent, "problems": problems, "by_difficulty": by_diff,
            "topics": topics, "streak": streak, "active_days": [d.isoformat() for d in ds[:120]],
            "interviews": interviews}
