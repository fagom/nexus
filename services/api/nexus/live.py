"""Answers a lab's model requests with the learner's real model, within hard limits.

The sandbox has no network and never sees a key: it writes a request to stdout, this calls the
provider chosen in Settings, and the reply goes back on the program's stdin.
"""

from __future__ import annotations

import logging

from langchain_core.messages import messages_from_dict

from nexus import tracing
from nexus.ai.llm import AIConfig, AIUnavailable, chat_model, text_of

log = logging.getLogger("nexus.live")

MAX_CALLS = 12
MAX_OUTPUT_TOKENS = 4000
MAX_PROMPT_CHARS = 60_000
TIMEOUT_S = 180


def ready(cfg: AIConfig) -> bool:
    try:
        chat_model(cfg)
    except AIUnavailable:
        return False
    return True


class Bridge:
    def __init__(self, cfg: AIConfig):
        self.cfg = cfg
        self.calls = self.input_tokens = self.output_tokens = 0

    def usage(self) -> dict:
        return {"model": self.cfg.model, "calls": self.calls, "input_tokens": self.input_tokens,
                "output_tokens": self.output_tokens}

    async def __call__(self, request: dict) -> dict:
        if self.calls >= MAX_CALLS:
            return {"error": f"This run reached its limit of {MAX_CALLS} model calls."}
        if len(str(request.get("messages", ""))) > MAX_PROMPT_CHARS:
            return {"error": "That prompt is larger than a lab run may send."}
        self.calls += 1
        try:
            model = chat_model(self.cfg, max_tokens=MAX_OUTPUT_TOKENS)
            tools = request.get("tools")
            if tools:
                choice = request.get("tool_choice")
                model = model.bind_tools(tools, **({"tool_choice": choice} if choice else {}))
            reply = await model.ainvoke(messages_from_dict(request["messages"]), config=tracing.config("lab"))
        except AIUnavailable as e:
            return {"error": str(e)}
        except Exception as e:  # noqa: BLE001 - provider errors are shown to the learner
            log.warning("live lab call failed: %s", type(e).__name__)
            return {"error": f"The model call failed: {type(e).__name__}: {str(e)[:300]}"}
        usage = getattr(reply, "usage_metadata", None) or {}
        self.input_tokens += usage.get("input_tokens", 0)
        self.output_tokens += usage.get("output_tokens", 0)
        return {"content": text_of(reply), "tool_calls": getattr(reply, "tool_calls", []) or [],
                "usage": usage or None, "model": self.cfg.model}
