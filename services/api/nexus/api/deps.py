"""Shared helpers for route modules."""

from __future__ import annotations

import json
from typing import Any

from fastapi import Request
from sqlalchemy import Connection, Engine, text

from nexus.db import LOCAL_USER_ID


def engine(request: Request) -> Engine:
    return request.app.state.engine


def uid(request: Request) -> str:
    """The signed-in user's id; the fixed local user when sign-in is off."""
    user = getattr(request.state, "user", None)
    return user["id"] if user else LOCAL_USER_ID


def rows(c: Connection, sql: str, **params: Any) -> list[dict]:
    return [dict(r) for r in c.execute(text(sql), params).mappings()]


def row(c: Connection, sql: str, **params: Any) -> dict | None:
    r = c.execute(text(sql), params).mappings().one_or_none()
    return dict(r) if r else None


def j(x: Any) -> str:
    return json.dumps(x, default=str)


def mark_plan(c: Connection, user_id: str, kind: str, ref: str) -> None:
    """Tick the matching item on the active study plan (the earliest open one)."""
    c.execute(text(
        "update plan_items set status = 'done', done_at = now() where id = ("
        " select i.id from plan_items i join study_plans p on p.id = i.plan_id"
        " where p.user_id = cast(:u as uuid) and p.active and i.kind = :k and i.ref_id = :r and i.status = 'todo'"
        " order by i.day, i.position limit 1)"), {"u": user_id, "k": kind, "r": ref})
