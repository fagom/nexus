"""The interview graph and graders with a fake chat model — no network, no keys."""
import asyncio
import json

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableLambda

from nexus.ai import llm
from nexus.ai.interview import Grade, build_graph, opening, weighted_score


class FakeModel(FakeListChatModel):
    structured: dict = {}

    def with_structured_output(self, schema, **_):
        return RunnableLambda(lambda _: schema.model_validate(self.structured))


def _prompt(content):
    return content.interviews["sd/url-shortener"].model_dump()


def _grade(prompt):
    return {"dimensions": [{"id": d["id"], "score": 3, "evidence": ["…"], "missing": []} for d in prompt["rubric"]],
            "level": "L6", "hire_signal": "yes", "strengths": ["clear"], "improvements": ["estimates"],
            "summary": "Good.", "model_answer": "…"}


def test_interviewer_then_grade(content):
    prompt = _prompt(content)
    fake = FakeModel(responses=["How many links per month do you expect?"], structured=_grade(prompt))
    cfg = llm.AIConfig("anthropic", "fake")
    with llm.override(fake):
        g = build_graph(cfg)
        s1 = asyncio.run(g.ainvoke({"prompt": prompt, "action": "message",
                                    "messages": [HumanMessage("I'd like to clarify scale.")]}))
        assert s1["messages"][-1].content.endswith("?")
        s2 = asyncio.run(g.ainvoke({**s1, "action": "grade"}))
    Grade.model_validate(s2["grade"])
    assert weighted_score(prompt, s2["grade"]) == 3.0


def test_opening_mentions_prompt(content):
    p = _prompt(content)
    assert p["title"].split()[-1].lower() in opening(p).lower() or p["prompt"][:20] in opening(p)


def test_provider_switch_without_restart(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("OPENAI_API_KEY", "y")
    a = llm.chat_model(llm.AIConfig("anthropic", "claude-sonnet-5-5"))
    o = llm.chat_model(llm.AIConfig("openai", "gpt-5-mini"))
    assert type(a).__name__ != type(o).__name__
