"""System-design mock interview as a LangGraph graph.

    START ──action=="message"──▶ interviewer ──▶ END
          └─action=="grade"────▶ grade ───────▶ END

* interviewer: answers scoping questions from the prompt's scope notes (and only those facts),
  then, once the candidate has put a design forward, asks one probing follow-up at a time aimed
  at the weakest rubric dimensions so far. Never gives the answer away.
* grade: structured output against the rubric: a 1–4 score per dimension with evidence quoted
  from the transcript, what was missing, a level verdict (L4–L7) and a model answer to compare.

State lives in a LangGraph checkpointer (Postgres in the app, in-memory in tests), keyed by the
interview session id, so a session can be resumed any time.
"""

from __future__ import annotations

import json
from typing import Annotated, Any, Literal, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

from nexus.ai.llm import AIConfig, chat_model, structured_model, text_of

MAX_PROBES = 6


class DimensionScore(BaseModel):
    id: str = Field(description="The rubric dimension id")
    score: int = Field(ge=1, le=4, description="1 = missing, 2 = weak, 3 = solid, 4 = excellent/staff-level")
    evidence: list[str] = Field(default_factory=list, description="Short quotes from the candidate that justify the score")
    missing: list[str] = Field(default_factory=list, description="Important points the candidate did not cover")


class Grade(BaseModel):
    dimensions: list[DimensionScore]
    level: Literal["L3", "L4", "L5", "L6", "L7"] = Field(description="The level this answer would pass at")
    hire_signal: Literal["strong_no", "no", "lean_no", "lean_yes", "yes", "strong_yes"]
    strengths: list[str]
    improvements: list[str] = Field(description="The most valuable things to practise next, most important first")
    summary: str = Field(description="Two or three sentences of overall feedback, addressed to the candidate")
    model_answer: str = Field(description="A concise, well-structured model answer in markdown for comparison")


class State(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    prompt: dict
    action: Literal["message", "grade"]
    probes: int
    grade: dict | None


def _rubric_text(prompt: dict) -> str:
    lines = []
    for d in prompt["rubric"]:
        lines.append(f"- {d['id']} ({d['title']}, weight {d.get('weight', 1)}): must mention: "
                     + "; ".join(d.get("must_mention", [])))
        if d.get("staff_signals"):
            lines.append("    staff signals: " + "; ".join(d["staff_signals"]))
    return "\n".join(lines)


def interviewer_system(prompt: dict, probes: int) -> str:
    notes = "\n".join(f"- {n}" for n in prompt.get("scope_notes", [])) or "- (none: make reasonable assumptions)"
    return f"""You are a senior interviewer at a large tech company, running a {prompt['kind'].replace('-', ' ')} \
interview for a {prompt['level']} candidate. The question:

{prompt['prompt']}

Facts you may reveal ONLY when the candidate asks about them (do not volunteer them):
{notes}

The hidden rubric you will grade against:
{_rubric_text(prompt)}

How to behave:
- Keep every reply short (2–6 sentences), conversational, like a real interviewer. Use markdown sparingly.
- If the candidate asks a clarifying question, answer it from the facts above; if the facts don't cover it, \
give a sensible, realistic answer and say it's their call where appropriate.
- Never design the system for them, never list rubric items, never reveal the model answer.
- Once they have proposed a design, ask ONE probing follow-up at a time that targets the weakest or missing \
rubric area so far (e.g. a failure mode, a bottleneck at 10x scale, a consistency edge case, cost, a trade-off).
- You have asked {probes} probing follow-ups so far; after about {MAX_PROBES}, tell them they can wrap up and \
press "Finish & grade".
- If the candidate goes silent or seems stuck, give a small nudge in the form of a question, not an answer."""


def grade_system(prompt: dict) -> str:
    return f"""You are a calibrated hiring-committee reviewer grading a {prompt['kind'].replace('-', ' ')} interview \
for a {prompt['level']} candidate. Grade ONLY what the candidate actually said in the transcript (their messages \
and their written design), not what the interviewer said.

Question:
{prompt['prompt']}

Rubric (score every dimension, use exactly these ids):
{_rubric_text(prompt)}

Scoring: 1 = missing or wrong; 2 = mentioned but shallow; 3 = solid, correct, with trade-offs; 4 = excellent, \
quantified, anticipates failure modes and staff-level concerns (cost, operability, evolution, org impact).
Be strict and specific. Quote short evidence. The model answer should be a compact reference design (markdown, \
headings and bullets), drawing on this reference:

{prompt.get('reference_answer', '')}"""


def _transcript(messages: list[AnyMessage]) -> str:
    out = []
    for m in messages:
        who = "Candidate" if isinstance(m, HumanMessage) else "Interviewer"
        out.append(f"{who}: {text_of(m)}")
    return "\n\n".join(out)


def build_graph(cfg: AIConfig, checkpointer=None):
    async def interviewer(state: State) -> dict:
        model = chat_model(cfg, max_tokens=4000)
        probes = state.get("probes", 0)
        msgs = [SystemMessage(interviewer_system(state["prompt"], probes)), *state.get("messages", [])]
        reply = await model.ainvoke(msgs)
        text = text_of(reply).strip()
        asked = probes + (1 if text.endswith("?") and len(state.get("messages", [])) > 2 else 0)
        return {"messages": [AIMessage(text)], "probes": asked}

    async def grade(state: State) -> dict:
        model = structured_model(cfg, Grade, max_tokens=16000)
        transcript = _transcript(state.get("messages", []))
        result: Grade = await model.ainvoke([
            SystemMessage(grade_system(state["prompt"])),
            HumanMessage(f"Interview transcript:\n\n{transcript}\n\nGrade it now."),
        ])
        return {"grade": result.model_dump()}

    def route(state: State) -> str:
        return "grade" if state.get("action") == "grade" else "interviewer"

    g = StateGraph(State)
    g.add_node("interviewer", interviewer)
    g.add_node("grade", grade)
    g.add_conditional_edges(START, route, {"interviewer": "interviewer", "grade": "grade"})
    g.add_edge("interviewer", END)
    g.add_edge("grade", END)
    return g.compile(checkpointer=checkpointer)


def weighted_score(prompt: dict, grade: dict) -> float:
    weights = {d["id"]: float(d.get("weight", 1)) for d in prompt["rubric"]}
    total = sum(weights.values()) or 1
    got = sum(weights.get(d["id"], 0) * d["score"] for d in grade["dimensions"])
    return round(got / total, 2)


def opening(prompt: dict) -> str:
    return (f"Let's design **{prompt['title']}**.\n\n{prompt['prompt']}\n\n"
            "Take a minute to ask clarifying questions about scope and scale, then walk me through your design. "
            "You can also write your design in the notes panel; I'll read it when grading.")


def transcript_json(messages: list[AnyMessage]) -> list[dict[str, Any]]:
    return [{"role": "candidate" if isinstance(m, HumanMessage) else "interviewer", "text": text_of(m)}
            for m in messages]


def dumps(x: Any) -> str:
    return json.dumps(x, default=str)
