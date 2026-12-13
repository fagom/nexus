"""AI interview sessions (LangGraph), lesson answer checks, and the provider switch."""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException, Request
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import BaseModel, Field
from sqlalchemy import text
from sse_starlette.sse import EventSourceResponse

from nexus.ai import graders, llm
from nexus.ai.interview import build_graph, opening, transcript_json, weighted_score
from nexus.ai.llm import AIUnavailable, text_of
from nexus.api.deps import engine, j, mark_plan, row, rows, uid

router = APIRouter()


# --------------------------------------------------------------- settings ---


@router.get("/ai/settings")
def ai_settings(request: Request):
    return llm.status(engine(request))


class AIBody(BaseModel):
    provider: str
    model: str = Field(min_length=1, max_length=120)


@router.put("/ai/settings")
def save_ai_settings(body: AIBody, request: Request):
    try:
        llm.save(engine(request), body.provider, body.model)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    return llm.status(engine(request))


# ----------------------------------------------------------- lesson Q&A ---


class CheckBody(BaseModel):
    lesson_id: str
    index: int = Field(ge=0)
    answer: str = Field(min_length=3, max_length=20_000)


@router.post("/qa/check")
async def check(body: CheckBody, request: Request):
    with engine(request).connect() as c:
        l = row(c, "select body from lessons where id = :i", i=body.lesson_id)
    if l is None or body.index >= len(l["body"].get("interview", [])):
        raise HTTPException(404, "No such question")
    qa = l["body"]["interview"][body.index]
    try:
        r = await graders.check_answer(llm.current(engine(request)), qa["q"], qa["a"], body.answer, qa["level"])
    except AIUnavailable as e:
        raise HTTPException(400, str(e)) from e
    return r.model_dump()


# ------------------------------------------------------------- interviews ---


@router.get("/interviews/prompts")
def prompts(request: Request):
    with engine(request).connect() as c:
        return rows(c, """
            select p.id, p.kind, p.title, p.level, p.lesson_id, p.body->>'prompt' as prompt,
                   (select max(s.score) from interview_sessions s where s.prompt_id = p.id
                    and s.user_id = cast(:u as uuid)) as best,
                   (select count(*) from interview_sessions s where s.prompt_id = p.id
                    and s.user_id = cast(:u as uuid)) as attempts
            from interview_prompts p order by p.sort""", u=uid(request))


@router.get("/interviews")
def sessions(request: Request):
    with engine(request).connect() as c:
        return rows(c, """
            select s.id, s.prompt_id, p.title, p.kind, s.status, s.score, s.provider, s.model,
                   s.grade->>'level' as level, s.created_at, s.updated_at
            from interview_sessions s join interview_prompts p on p.id = s.prompt_id
            where s.user_id = cast(:u as uuid) order by s.created_at desc""", u=uid(request))


@router.get("/interviews/trends")
def trends(request: Request):
    """Average score per rubric dimension over time (graded sessions)."""
    with engine(request).connect() as c:
        rs = rows(c, """
            select s.created_at, d->>'id' as dim, (d->>'score')::int as score
            from interview_sessions s cross join lateral jsonb_array_elements(s.grade->'dimensions') d
            where s.user_id = cast(:u as uuid) and s.status = 'graded' order by s.created_at""", u=uid(request))
    return rs


class StartBody(BaseModel):
    prompt_id: str


def _graph(request: Request):
    return build_graph(llm.current(engine(request)), request.app.state.checkpointer)


@router.post("/interviews")
async def start(body: StartBody, request: Request):
    with engine(request).connect() as c:
        p = row(c, "select id, title, body from interview_prompts where id = :i", i=body.prompt_id)
    if p is None:
        raise HTTPException(404, "No such interview prompt")
    prompt = p["body"] | {"title": p["title"]}
    cfg = llm.current(engine(request))
    first = opening(prompt)
    with engine(request).begin() as c:
        sid = c.execute(text(
            "insert into interview_sessions (user_id, prompt_id, transcript, provider, model) "
            "values (cast(:u as uuid), :p, cast(:t as jsonb), :pr, :m) returning id"),
            {"u": uid(request), "p": p["id"], "t": j([{"role": "interviewer", "text": first}]),
             "pr": cfg.provider, "m": cfg.model}).scalar_one()
    graph = _graph(request)
    await graph.aupdate_state({"configurable": {"thread_id": str(sid)}},
                              {"messages": [AIMessage(first)], "prompt": prompt, "probes": 0})
    return {"id": str(sid)}


def _session(request: Request, sid: str) -> dict:
    with engine(request).connect() as c:
        s = row(c, "select s.*, p.title, p.kind, p.level, p.body as prompt from interview_sessions s "
                   "join interview_prompts p on p.id = s.prompt_id "
                   "where s.id = cast(:i as uuid) and s.user_id = cast(:u as uuid)", i=sid, u=uid(request))
    if s is None:
        raise HTTPException(404, "No such interview")
    return s


@router.get("/interviews/{sid}")
def session(sid: str, request: Request):
    s = _session(request, sid)
    body = s.pop("prompt")
    s["prompt"] = {"prompt": body["prompt"], "rubric": [{"id": d["id"], "title": d["title"]} for d in body["rubric"]]}
    if s["status"] == "graded":
        s["prompt"]["reference_answer"] = body.get("reference_answer")
    return s


class MessageBody(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)


@router.post("/interviews/{sid}/message")
async def message(sid: str, body: MessageBody, request: Request):
    s = _session(request, sid)
    if s["status"] != "active":
        raise HTTPException(409, "This interview is finished")
    try:
        graph = _graph(request)
        llm.chat_model(llm.current(engine(request)))  # fail fast with a clear message if no key
    except AIUnavailable as e:
        raise HTTPException(400, str(e)) from e
    cfg = {"configurable": {"thread_id": sid}}

    async def events():
        reply = ""
        try:
            async for chunk, meta in graph.astream({"messages": [HumanMessage(body.text)], "action": "message"},
                                                   cfg, stream_mode="messages"):
                if meta.get("langgraph_node") != "interviewer":
                    continue
                delta = text_of(chunk)
                if delta:
                    reply += delta
                    yield {"event": "delta", "data": json.dumps({"text": delta})}
            state = await graph.aget_state(cfg)
            transcript = transcript_json(state.values.get("messages", []))
            with engine(request).begin() as c:
                c.execute(text("update interview_sessions set transcript = cast(:t as jsonb), updated_at = now() "
                               "where id = cast(:i as uuid)"), {"t": j(transcript), "i": sid})
            yield {"event": "done", "data": json.dumps({"text": transcript[-1]["text"] if transcript else reply})}
        except Exception as e:  # noqa: BLE001 - surface provider errors to the UI
            yield {"event": "error", "data": json.dumps({"error": f"{type(e).__name__}: {e}"[:500]})}

    return EventSourceResponse(events())


class AnswerBody(BaseModel):
    answer: str = Field("", max_length=100_000)


@router.put("/interviews/{sid}/answer")
def save_answer(sid: str, body: AnswerBody, request: Request):
    _session(request, sid)
    with engine(request).begin() as c:
        c.execute(text("update interview_sessions set answer = :a, updated_at = now() where id = cast(:i as uuid)"),
                  {"a": body.answer, "i": sid})
    return {"ok": True}


@router.post("/interviews/{sid}/grade")
async def grade(sid: str, body: AnswerBody, request: Request):
    s = _session(request, sid)
    graph = _graph(request)
    cfg = {"configurable": {"thread_id": sid}}
    msgs = []
    if body.answer.strip():
        msgs.append(HumanMessage("My written design (notes panel):\n\n" + body.answer.strip()))
    try:
        result = await graph.ainvoke({"messages": msgs, "action": "grade"}, cfg)
    except AIUnavailable as e:
        raise HTTPException(400, str(e)) from e
    g = result["grade"]
    score = weighted_score(s["prompt"], g)
    ai = llm.current(engine(request))
    with engine(request).begin() as c:
        c.execute(text("update interview_sessions set status = 'graded', grade = cast(:g as jsonb), score = :s, "
                       "answer = :a, transcript = cast(:t as jsonb), provider = :p, model = :m, updated_at = now() "
                       "where id = cast(:i as uuid)"),
                  {"g": j(g), "s": score, "a": body.answer, "t": j(transcript_json(result["messages"])),
                   "p": ai.provider, "m": ai.model, "i": sid})
        mark_plan(c, uid(request), "mock", s["prompt_id"])
    return {"grade": g, "score": score}


@router.delete("/interviews/{sid}")
def abandon(sid: str, request: Request):
    _session(request, sid)
    with engine(request).begin() as c:
        c.execute(text("update interview_sessions set status = 'abandoned', updated_at = now() "
                       "where id = cast(:i as uuid) and status = 'active'"), {"i": sid})
    return {"ok": True}
