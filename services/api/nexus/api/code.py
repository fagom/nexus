"""Code runner, snippets, problems, the judge and submissions."""

from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text

from nexus.ai import graders
from nexus.ai.llm import AIUnavailable, current
from nexus.api.deps import engine, j, mark_plan, row, rows, uid
from nexus.judge import judge
from nexus.runner import RunnerError, languages

router = APIRouter()


class _Throttle:
    """Per-user run rate limit (matters once Nexus is on a server)."""

    def __init__(self, limit: int = 30, window: float = 60):
        self.limit, self.window = limit, window
        self.hits: dict[str, deque] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        q = self.hits[key]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            raise HTTPException(429, "Too many runs in the last minute. Wait a moment and try again.")
        q.append(now)


throttle = _Throttle()


def _runner(request: Request):
    return request.app.state.runner


@router.get("/languages")
def list_languages():
    return [l.public() for l in languages().values()]


@router.get("/runtimes")
async def runtimes(request: Request):
    return await _runner(request).status()


class RunBody(BaseModel):
    language: str
    code: str = Field(max_length=64 * 1024)
    stdin: str = Field("", max_length=256 * 1024)
    source: Literal["playground", "lesson", "problem"] = "playground"


@router.post("/run")
async def run(body: RunBody, request: Request):
    u = uid(request)
    throttle.check(u)
    try:
        res = await _runner(request).run(body.language, body.code, body.stdin)
    except RunnerError as e:
        raise HTTPException(400, str(e)) from e
    if not res.error:
        with engine(request).begin() as c:
            c.execute(text("insert into runs (user_id, language, source, exit_code, timed_out, ms) "
                           "values (cast(:u as uuid), :l, :s, :e, :t, :m)"),
                      {"u": u, "l": body.language, "s": body.source, "e": res.exit_code, "t": res.timed_out,
                       "m": res.ms})
    return res.dict()


# --------------------------------------------------------------- snippets ---


class SnippetBody(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    language: str
    code: str = Field(max_length=64 * 1024)
    stdin: str = Field("", max_length=256 * 1024)


@router.get("/snippets")
def snippets(request: Request):
    with engine(request).connect() as c:
        return rows(c, "select id, title, language, code, stdin, created_at, updated_at from snippets "
                       "where user_id = cast(:u as uuid) order by updated_at desc", u=uid(request))


@router.post("/snippets")
def add_snippet(body: SnippetBody, request: Request):
    with engine(request).begin() as c:
        r = c.execute(text("insert into snippets (user_id, title, language, code, stdin) values "
                           "(cast(:u as uuid), :t, :l, :c, :s) returning id"),
                      {"u": uid(request), "t": body.title, "l": body.language, "c": body.code,
                       "s": body.stdin}).one()
    return {"id": str(r[0])}


@router.put("/snippets/{sid}")
def edit_snippet(sid: str, body: SnippetBody, request: Request):
    with engine(request).begin() as c:
        c.execute(text("update snippets set title = :t, language = :l, code = :c, stdin = :s, updated_at = now() "
                       "where id = cast(:i as uuid) and user_id = cast(:u as uuid)"),
                  {"t": body.title, "l": body.language, "c": body.code, "s": body.stdin, "i": sid, "u": uid(request)})
    return {"ok": True}


@router.delete("/snippets/{sid}")
def delete_snippet(sid: str, request: Request):
    with engine(request).begin() as c:
        c.execute(text("delete from snippets where id = cast(:i as uuid) and user_id = cast(:u as uuid)"),
                  {"i": sid, "u": uid(request)})
    return {"ok": True}


# --------------------------------------------------------------- problems ---


@router.get("/problems")
def problems(request: Request):
    with engine(request).connect() as c:
        return rows(c, """
            select p.slug, p.title, p.difficulty, p.topics, p.sort,
                   case when bool_or(s.verdict = 'accepted') then 'solved'
                        when count(s.id) > 0 then 'attempted' else 'todo' end as status,
                   count(s.id) as attempts, max(s.created_at) as last_at
            from problems p left join submissions s on s.problem = p.slug and s.user_id = cast(:u as uuid)
            group by p.slug order by p.sort""", u=uid(request))


@router.get("/problem-lists")
def problem_lists(request: Request):
    with engine(request).connect() as c:
        return rows(c, "select id, title, summary, slugs from problem_lists order by sort")


@router.get("/problems/{slug}")
def problem(slug: str, request: Request):
    with engine(request).connect() as c:
        p = row(c, "select slug, title, difficulty, topics, statement, body, tests, "
                   "jsonb_array_length(hidden_tests) as hidden_count from problems where slug = :s", s=slug)
        if p is None:
            raise HTTPException(404, "No such problem")
        last = row(c, "select language, code from submissions where user_id = cast(:u as uuid) and problem = :s "
                      "order by created_at desc limit 1", u=uid(request), s=slug)
        seq = rows(c, "select slug, title from problems order by sort")
    slugs = [x["slug"] for x in seq]
    k = slugs.index(slug)
    p["last"] = last
    p["prev"] = seq[k - 1] if k > 0 else None
    p["next"] = seq[k + 1] if k + 1 < len(seq) else None
    return p


class JudgeBody(BaseModel):
    language: str
    code: str = Field(max_length=64 * 1024)


async def _judge(request: Request, slug: str, body: JudgeBody, with_hidden: bool):
    throttle.check(uid(request))
    with engine(request).connect() as c:
        p = row(c, "select body, tests, hidden_tests from problems where slug = :s", s=slug)
    if p is None:
        raise HTTPException(404, "No such problem")
    if body.language not in languages() or not languages()[body.language].judge:
        raise HTTPException(400, f"Unknown language {body.language}")
    tests = list(p["tests"]) + (list(p["hidden_tests"]) if with_hidden else [])
    try:
        return await judge(request.app.state.runner, body.language, p["body"]["signature"], body.code, tests,
                           hidden_from=len(p["tests"]), compare=p["body"].get("compare", "exact"),
                           timeout_s=p["body"].get("timeout_s"), support=p["body"].get("support", {}).get(body.language, ""))
    except RunnerError as e:
        raise HTTPException(400, str(e)) from e


@router.post("/problems/{slug}/run")
async def run_tests(slug: str, body: JudgeBody, request: Request):
    return (await _judge(request, slug, body, with_hidden=False)).public()


@router.post("/problems/{slug}/submit")
async def submit(slug: str, body: JudgeBody, request: Request):
    res = await _judge(request, slug, body, with_hidden=True)
    out = res.public()
    if res.verdict == "internal_error":
        return out | {"id": None}
    first_fail = next((t.public() for t in res.tests if not t.passed), None)
    u = uid(request)
    with engine(request).begin() as c:
        r = c.execute(text(
            "insert into submissions (user_id, problem, language, code, verdict, passed, total, ms, detail) "
            "values (cast(:u as uuid), :p, :l, :c, :v, :pa, :t, :m, cast(:d as jsonb)) returning id"),
            {"u": u, "p": slug, "l": body.language, "c": body.code, "v": res.verdict, "pa": res.passed,
             "t": res.total, "m": res.ms, "d": j({"first_failure": first_fail, "message": res.message,
                                                 "stderr": res.stderr[-2000:]})}).one()
        if res.verdict == "accepted":
            mark_plan(c, u, "problem", slug)
            mark_plan(c, u, "review", slug)
    return out | {"id": str(r[0])}


@router.get("/submissions")
def submissions(request: Request, problem: str | None = None, limit: int = 100):
    with engine(request).connect() as c:
        return rows(c, """
            select s.id, s.problem, p.title, p.difficulty, s.language, s.verdict, s.passed, s.total, s.ms,
                   s.created_at, (s.review is not null) as reviewed
            from submissions s join problems p on p.slug = s.problem
            where s.user_id = cast(:u as uuid) and (cast(:p as text) is null or s.problem = :p)
            order by s.created_at desc limit :n""", u=uid(request), p=problem, n=min(limit, 500))


@router.get("/submissions/{sid}")
def submission(sid: str, request: Request):
    with engine(request).connect() as c:
        s = row(c, "select s.*, p.title from submissions s join problems p on p.slug = s.problem "
                   "where s.id = cast(:i as uuid) and s.user_id = cast(:u as uuid)", i=sid, u=uid(request))
    if s is None:
        raise HTTPException(404, "No such submission")
    return s


@router.post("/submissions/{sid}/review")
async def review(sid: str, request: Request):
    with engine(request).connect() as c:
        s = row(c, "select s.code, s.language, s.verdict, p.title, p.statement from submissions s "
                   "join problems p on p.slug = s.problem where s.id = cast(:i as uuid) and s.user_id = cast(:u as uuid)",
                i=sid, u=uid(request))
    if s is None:
        raise HTTPException(404, "No such submission")
    cfg = current(engine(request))
    try:
        r = await graders.review_code(cfg, s["title"], s["statement"], s["language"], s["code"])
    except AIUnavailable as e:
        raise HTTPException(400, str(e)) from e
    data = r.model_dump() | {"provider": cfg.provider, "model": cfg.model}
    with engine(request).begin() as c:
        c.execute(text("update submissions set review = cast(:r as jsonb) where id = cast(:i as uuid)"),
                  {"r": j(data), "i": sid})
    return data
