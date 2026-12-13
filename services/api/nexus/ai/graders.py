"""Small one-shot graders: lesson Q&A answers and code reviews of accepted submissions."""

from __future__ import annotations

from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from nexus.ai.llm import AIConfig, chat_model


class AnswerCheck(BaseModel):
    verdict: Literal["correct", "partially_correct", "incorrect"]
    score: int = Field(ge=1, le=4, description="1 wrong … 4 complete and interview-ready")
    feedback: str = Field(description="2–4 sentences addressed to the learner")
    missing: list[str] = Field(default_factory=list, description="Key points the answer left out")
    better_answer: str = Field(description="A concise interview-quality answer in markdown")


class CodeReview(BaseModel):
    summary: str
    time_complexity: str
    space_complexity: str
    is_optimal: bool = Field(description="Is this the best known asymptotic complexity for the problem?")
    issues: list[str] = Field(default_factory=list, description="Bugs, edge cases, or risky constructs")
    suggestions: list[str] = Field(default_factory=list, description="Readability or idiom improvements")
    interview_tips: list[str] = Field(default_factory=list,
                                      description="How to talk through this solution in an interview")


async def check_answer(cfg: AIConfig, question: str, reference: str, answer: str, level: str) -> AnswerCheck:
    model = chat_model(cfg, max_tokens=2000).with_structured_output(AnswerCheck)
    return await model.ainvoke([
        SystemMessage(f"You grade interview answers for a {level}-level software engineer. Compare the learner's "
                      "answer with the reference answer for substance, not wording. Be encouraging but strict."),
        HumanMessage(f"Question:\n{question}\n\nReference answer:\n{reference}\n\nLearner's answer:\n{answer}"),
    ])


async def review_code(cfg: AIConfig, problem: str, statement: str, language: str, code: str) -> CodeReview:
    model = chat_model(cfg, max_tokens=2500).with_structured_output(CodeReview)
    return await model.ainvoke([
        SystemMessage("You are a senior engineer reviewing an accepted coding-interview solution. Be concise and "
                      "concrete; reference line content, not line numbers."),
        HumanMessage(f"Problem: {problem}\n\n{statement}\n\nLanguage: {language}\n\n```{language}\n{code}\n```"),
    ])
