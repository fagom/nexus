"""The learner's own account: onboarding profile and resetting progress."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import Connection, text

from nexus.api.deps import engine, row, uid
from nexus.planner import WEEKDAYS

router = APIRouter()

Scope = Literal["progress", "submissions", "interviews", "plan", "library"]

# Plan item kinds that go back to to-do when the matching history is cleared but the plan is kept.
_PLAN_KINDS = {"progress": ["lesson", "review"], "submissions": ["problem", "lab"], "interviews": ["mock"]}


class ProfileBody(BaseModel):
    level: Literal["L3", "L4", "L5", "L6", "L7"]
    target_date: dt.date | None = None
    days: list[str] = Field(default=[], max_length=7)
    minutes: int = Field(default=90, ge=15, le=600)
    tracks: list[str] = []
    strong: list[str] = []


@router.get("/profile")
def get_profile(request: Request):
    with engine(request).connect() as c:
        p = row(c, "select level, target_date, days, minutes, tracks, strong, onboarded_at from user_profile "
                   "where user_id = cast(:u as uuid)", u=uid(request))
    return {"profile": p, "needs_onboarding": p is None}


@router.put("/profile")
def put_profile(body: ProfileBody, request: Request):
    bad = set(body.days) - set(WEEKDAYS)
    if bad:
        raise HTTPException(422, f"Unknown weekday(s): {sorted(bad)}")
    with engine(request).begin() as c:
        c.execute(text(
            "insert into user_profile (user_id, level, target_date, days, minutes, tracks, strong) "
            "values (cast(:u as uuid), :l, :t, :d, :m, :tr, :s) on conflict (user_id) do update set "
            "level = excluded.level, target_date = excluded.target_date, days = excluded.days, "
            "minutes = excluded.minutes, tracks = excluded.tracks, strong = excluded.strong, onboarded_at = now()"),
            {"u": uid(request), "l": body.level, "t": body.target_date, "d": body.days, "m": body.minutes,
             "tr": body.tracks, "s": body.strong})
    return {"ok": True}


class ResetBody(BaseModel):
    scopes: list[Scope] = Field(min_length=1)
    confirm: str


def _delete(c: Connection, table: str, user: str) -> int:
    return c.execute(text(f"delete from {table} where user_id = cast(:u as uuid)"), {"u": user}).rowcount


def reset(c: Connection, user: str, scopes: set[str]) -> dict[str, int]:
    """Delete one learner's history in the chosen areas. Returns rows removed per table."""
    removed: dict[str, int] = {}
    if "interviews" in scopes:
        # The interviewer's conversation memory is keyed by session id (LangGraph creates these lazily).
        for table in ("checkpoint_writes", "checkpoint_blobs", "checkpoints"):
            if c.execute(text("select to_regclass(:t)"), {"t": f"public.{table}"}).scalar_one():
                c.execute(text(f"delete from {table} where thread_id in (select id::text from interview_sessions "
                               "where user_id = cast(:u as uuid))"), {"u": user})
        removed["interview_sessions"] = _delete(c, "interview_sessions", user)
    if "progress" in scopes:
        removed["progress"] = _delete(c, "progress", user)
    if "submissions" in scopes:
        removed["submissions"] = _delete(c, "submissions", user)
        removed["runs"] = _delete(c, "runs", user)
        removed["lab_progress"] = _delete(c, "lab_progress", user)
    if "library" in scopes:
        for table in ("notes", "snippets", "bookmarks", "boards"):
            removed[table] = _delete(c, table, user)
    if "plan" in scopes:
        removed["study_plans"] = _delete(c, "study_plans", user)
    else:
        kinds = [k for s in scopes for k in _PLAN_KINDS.get(s, [])]
        if kinds:
            c.execute(text("update plan_items set status = 'todo', done_at = null where kind = any(:k) "
                           "and status <> 'todo' and plan_id in (select id from study_plans "
                           "where user_id = cast(:u as uuid))"), {"k": kinds, "u": user})
    return removed


@router.post("/reset")
def reset_route(body: ResetBody, request: Request):
    if body.confirm != "RESET":
        raise HTTPException(422, "Type RESET to confirm")
    with engine(request).begin() as c:
        removed = reset(c, uid(request), set(body.scopes))
    return {"ok": True, "removed": removed}
