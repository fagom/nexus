"""Hands-on labs: list, read, run a cell, check a task."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text

from nexus import labs, live, tracing
from nexus.ai.llm import current
from nexus.api.code import throttle
from nexus.api.deps import engine, mark_plan, row, rows, uid
from nexus.runner import MAX_LAB_OUTPUT, RunnerError

router = APIRouter()


@router.get("/labs")
def lab_list(request: Request):
    with engine(request).connect() as c:
        return rows(c, """
            select l.id, l.module_id, l.lesson_id, l.title, l.minutes,
                   (select count(*) from jsonb_array_elements(l.body->'items') i where i->>'type' = 'task') as tasks,
                   count(p.item) filter (where p.passed) as passed
            from labs l left join lab_progress p on p.lab_id = l.id and p.user_id = cast(:u as uuid)
            group by l.id order by l.sort""", u=uid(request))


def _lab(request: Request, lab_id: str) -> dict:
    with engine(request).connect() as c:
        lab = row(c, "select id, module_id, lesson_id, title, minutes, body from labs where id = :i", i=lab_id)
    if lab is None:
        raise HTTPException(404, "No such lab")
    return lab


class RunBody(BaseModel):
    item: int
    #: The learner's source per item index: edited cells, the current task, and earlier passed tasks.
    code: dict[int, str] = Field(default_factory=dict)
    live: bool = False


async def _execute(request: Request, lab: dict, body: RunBody, check: bool) -> dict:
    throttle.check(uid(request))
    if sum(len(v) for v in body.code.values()) > 48 * 1024:
        raise HTTPException(400, "That is more code than a lab can run (48 KB).")
    items = lab["body"]["items"]
    try:
        bridge = None
        if body.live:
            if lab["body"].get("language", "python") != "python":
                raise labs.LabError("only Python labs can use a real model")
            bridge = live.Bridge(current(engine(request)))
        runtime, source = labs.request(lab["body"], body.item, body.code, check=check,
                                       mode="live" if body.live else "sim", trace=tracing.enabled())
        res = await request.app.state.runner.run(
            runtime, source, max_output=MAX_LAB_OUTPUT, bridge=bridge,
            timeout_s=live.TIMEOUT_S if body.live else None)
    except (labs.LabError, RunnerError) as e:
        raise HTTPException(400, str(e)) from e
    out = labs.split_output(res.stdout)
    for spans in out.spans:
        tracing.forward(spans, user=uid(request), lab=lab["id"])
    return {"stdout": out.stdout, "stderr": res.stderr, "exit_code": res.exit_code, "ms": res.ms,
            "timed_out": res.timed_out, "truncated": res.truncated, "error": res.error, "images": out.images, "result": out.result,
            "traced": bool(out.spans), "usage": bridge.usage() if bridge else None}


@router.get("/labs/{lab_id:path}/detail")
def lab_detail(lab_id: str, request: Request):
    lab = _lab(request, lab_id)
    with engine(request).connect() as c:
        done = {p["item"]: p for p in rows(
            c, "select item, passed, code from lab_progress where user_id = cast(:u as uuid) and lab_id = :l",
            u=uid(request), l=lab_id)}
    items = []
    for i, item in enumerate(lab["body"]["items"]):
        public = {k: v for k, v in item.items() if k not in ("solution", "check")}
        if item["type"] == "task":
            public["passed"] = bool(done.get(i, {}).get("passed"))
            public["saved"] = done.get(i, {}).get("code") or None
        items.append(public)
    cfg = current(engine(request))
    return {"id": lab["id"], "title": lab["title"], "minutes": lab["minutes"], "lesson_id": lab["lesson_id"],
            "module_id": lab["module_id"], "language": lab["body"].get("language", "python"), "items": items,
            "brief": lab["body"].get("brief"),
            "live": {"ready": live.ready(cfg), "provider": cfg.provider, "model": cfg.model,
                     "max_calls": live.MAX_CALLS},
            "tracing": tracing.public_url()}


@router.post("/labs/{lab_id:path}/run")
async def run_item(lab_id: str, body: RunBody, request: Request):
    return await _execute(request, _lab(request, lab_id), body, check=False)


@router.post("/labs/{lab_id:path}/check")
async def check_task(lab_id: str, body: RunBody, request: Request):
    lab = _lab(request, lab_id)
    items = lab["body"]["items"]
    if not 0 <= body.item < len(items) or items[body.item]["type"] != "task":
        raise HTTPException(400, "That item has no check")
    body.live = False  # grading is always against the scripted model
    out = await _execute(request, lab, body, check=True)
    result = out["result"]
    if result is None:
        result = {"passed": False, "message": "The code did not finish, so it could not be checked."}
        out["result"] = result
    if not out["error"]:
        with engine(request).begin() as c:
            c.execute(text(
                "insert into lab_progress (user_id, lab_id, item, passed, code) "
                "values (cast(:u as uuid), :l, :i, :p, :c) on conflict (user_id, lab_id, item) do update set "
                "passed = lab_progress.passed or excluded.passed, code = excluded.code, updated_at = now()"),
                {"u": uid(request), "l": lab_id, "i": body.item, "p": result["passed"],
                 "c": body.code.get(body.item, items[body.item]["starter"])})
            passed = {r["item"] for r in rows(c, "select item from lab_progress where user_id = cast(:u as uuid) "
                                                 "and lab_id = :l and passed", u=uid(request), l=lab_id)}
            if passed >= {i for i, it in enumerate(items) if it["type"] == "task"}:
                mark_plan(c, uid(request), "lab", lab_id)
    return out


@router.get("/labs/{lab_id:path}/solution/{item}")
def solution(lab_id: str, item: int, request: Request):
    items = _lab(request, lab_id)["body"]["items"]
    if not 0 <= item < len(items) or items[item]["type"] != "task":
        raise HTTPException(404, "No such task")
    return {"solution": items[item]["solution"]}
