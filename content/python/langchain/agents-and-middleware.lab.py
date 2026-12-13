# %% [lab] 35 | An agent with guardrails
# %%
import nexus_lab
from langchain.agents import create_agent
from langchain_core.tools import tool

@tool
def lookup(user: str) -> str:
    """Return a user's email address."""
    return f"{user}@example.com"

model = nexus_lab.model([{"tool": "lookup", "args": {"user": "ada"}}, "Ada's address is ada@example.com."])
state = create_agent(model, [lookup]).invoke({"messages": [{"role": "user", "content": "Ada's email?"}]})
state["messages"][-1].content
# %% [task] Block a forbidden tool
# Write middleware with `@wrap_tool_call` that refuses the tool `delete_user`: return a `ToolMessage` with
# content `"blocked"` instead of running it. Other tools run normally. Name the middleware `guard`.
# %% [starter]
from langchain.agents.middleware import wrap_tool_call
from langchain_core.messages import ToolMessage

@wrap_tool_call
def guard(request, handler):
    return handler(request)
# %% [hint]
# `request.tool_call` is a dict with `name`, `args` and `id`.
# %% [solution]
from langchain.agents.middleware import wrap_tool_call
from langchain_core.messages import ToolMessage

@wrap_tool_call
def guard(request, handler):
    if request.tool_call["name"] == "delete_user":
        return ToolMessage("blocked", tool_call_id=request.tool_call["id"])
    return handler(request)
# %% [check]
deleted = []
@tool
def delete_user(user: str) -> str:
    """Delete a user."""
    deleted.append(user)
    return "deleted"
m = nexus_lab.model([[{"tool": "delete_user", "args": {"user": "ada"}}, {"tool": "lookup", "args": {"user": "ada"}}], "done"])
out = create_agent(m, [delete_user, lookup], middleware=[guard]).invoke({"messages": [{"role": "user", "content": "x"}]})
results = [msg.content for msg in out["messages"] if msg.type == "tool"]
assert not deleted, "delete_user must not run"
assert results == ["blocked", "ada@example.com"], results
