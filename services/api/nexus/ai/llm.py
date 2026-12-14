"""One place that builds the chat model, from the provider/model chosen in Settings.

API keys come from the environment (ANTHROPIC_API_KEY / OPENAI_API_KEY in services/api/.env) and
never touch the database. Tests inject a fake model with `override()`.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from dataclasses import dataclass

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from sqlalchemy import Engine, text

PROVIDERS = {
    "anthropic": {"label": "Anthropic (Claude)", "env": "ANTHROPIC_API_KEY",
                  "models": ["claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5", "claude-fable-5-2"]},
    "openai": {"label": "OpenAI", "env": "OPENAI_API_KEY",
               "models": ["gpt-5", "gpt-5-mini", "gpt-4.1"]},
}

_override: BaseChatModel | None = None


@dataclass
class AIConfig:
    provider: str
    model: str

    @property
    def has_key(self) -> bool:
        return bool(os.environ.get(PROVIDERS[self.provider]["env"]))


class AIUnavailable(Exception):
    pass


def current(engine: Engine) -> AIConfig:
    with engine.connect() as c:
        row = c.execute(text("select provider, model from ai_settings")).one_or_none()
    return AIConfig(*row) if row else AIConfig("anthropic", "claude-sonnet-5-5")


def save(engine: Engine, provider: str, model: str) -> AIConfig:
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider {provider!r}")
    model = model.strip()
    if not model:
        raise ValueError("Model name is required")
    with engine.begin() as c:
        c.execute(text("update ai_settings set provider = :p, model = :m, updated_at = now()"),
                  {"p": provider, "m": model})
    return AIConfig(provider, model)


def status(engine: Engine) -> dict:
    cfg = current(engine)
    return {"provider": cfg.provider, "model": cfg.model, "ready": _override is not None or cfg.has_key,
            "providers": {k: {"label": v["label"], "models": v["models"], "has_key": bool(os.environ.get(v["env"])),
                              "env": v["env"]} for k, v in PROVIDERS.items()}}


def chat_model(cfg: AIConfig, *, max_tokens: int = 4096) -> BaseChatModel:
    if _override is not None:
        return _override
    if not cfg.has_key:
        raise AIUnavailable(f"No API key for {PROVIDERS[cfg.provider]['label']}. Set "
                            f"{PROVIDERS[cfg.provider]['env']} in services/api/.env and restart, or switch the "
                            "provider in Settings.")
    return init_chat_model(cfg.model, model_provider=cfg.provider, max_tokens=max_tokens, timeout=120,
                           max_retries=2)


def structured_model(cfg: AIConfig, schema: type, *, max_tokens: int):
    """A model that answers with an instance of `schema`."""
    model = chat_model(cfg, max_tokens=max_tokens)
    if _override is None and cfg.provider == "anthropic":
        # Claude's own structured output. LangChain's default forces a tool call, which current Claude
        # models either reject or can ignore while thinking.
        return model.with_structured_output(schema, method="json_schema")
    return model.with_structured_output(schema)


@contextmanager
def override(model: BaseChatModel):
    """Use `model` for every call inside the block (tests, offline demos)."""
    global _override
    prev, _override = _override, model
    try:
        yield
    finally:
        _override = prev


def text_of(msg) -> str:
    """Plain text of a message or chunk, whatever the provider's content shape."""
    content = getattr(msg, "content", msg)
    if isinstance(content, str):
        return content
    out = []
    for block in content or []:
        if isinstance(block, str):
            out.append(block)
        elif isinstance(block, dict) and block.get("type") == "text":
            out.append(block.get("text", ""))
    return "".join(out)
