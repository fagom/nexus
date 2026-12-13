# %% [lab] 25 | Define and run tools
# %%
from typing import Literal
from langchain_core.tools import tool

@tool
def convert(amount: float, to: Literal["usd", "eur"]) -> float:
    """Convert an amount in INR to another currency at a fixed demo rate."""
    return round(amount * {"usd": 0.012, "eur": 0.011}[to], 2)

convert.name, convert.description, convert.args
# %%
convert.invoke({"amount": 1000, "to": "usd"})
# %% [task] Run the calls safely
# Write `run_calls(tools, calls)` returning a `ToolMessage` for every call. An unknown tool or invalid
# arguments must produce a message with `status="error"` instead of raising.
# %% [starter]
from langchain_core.messages import ToolMessage

def run_calls(tools, calls):
    return []
# %% [solution]
from langchain_core.messages import ToolMessage

def run_calls(tools, calls):
    by_name = {t.name: t for t in tools}
    out = []
    for c in calls:
        try:
            out.append(ToolMessage(str(by_name[c["name"]].invoke(c["args"])), tool_call_id=c["id"]))
        except Exception as e:
            out.append(ToolMessage(f"{type(e).__name__}: {e}", tool_call_id=c["id"], status="error"))
    return out
# %% [check]
out = run_calls([convert], [{"name": "convert", "args": {"amount": 100, "to": "usd"}, "id": "1"},
                            {"name": "convert", "args": {"amount": 100, "to": "gbp"}, "id": "2"},
                            {"name": "nope", "args": {}, "id": "3"}])
assert [m.tool_call_id for m in out] == ["1", "2", "3"], "One message per call"
assert out[0].content == "1.2" and out[0].status == "success"
assert out[1].status == "error" and out[2].status == "error", "Bad calls become error messages"
