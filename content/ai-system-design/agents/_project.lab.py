# %% [lab] 55 | Project: a support agent you could ship
# Tools, approval and an audit trail, built on LangGraph.
# %%
import nexus_lab
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware, wrap_tool_call
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

ORDERS = {"A-1": {"status": "delayed", "total": 40}, "A-2": {"status": "delivered", "total": 900}}
"ready"
# %% [task] The tools
# Define tools `order_status(order_id)` and `refund(order_id)` in a list `TOOLS`. `order_status` returns the
# status or `"not found"`. `refund` appends the id to the list `REFUNDS` and returns `"refunded <total>"`,
# refusing an unknown order or one already refunded with a message.
# %% [starter]
REFUNDS = []
TOOLS = []
# %% [solution]
REFUNDS = []

@tool
def order_status(order_id: str) -> str:
    """Shipping status of an order."""
    return ORDERS.get(order_id, {}).get("status", "not found")

@tool
def refund(order_id: str) -> str:
    """Refund an order in full."""
    if order_id not in ORDERS:
        return "not found"
    if order_id in REFUNDS:
        return "already refunded"
    REFUNDS.append(order_id)
    return f"refunded {ORDERS[order_id]['total']}"

TOOLS = [order_status, refund]
# %% [check]
by = {t.name: t for t in TOOLS}
assert set(by) == {"order_status", "refund"}
assert by["order_status"].invoke({"order_id": "A-1"}) == "delayed" and by["order_status"].invoke({"order_id": "Z"}) == "not found"
assert by["refund"].invoke({"order_id": "A-1"}) == "refunded 40"
assert "already" in by["refund"].invoke({"order_id": "A-1"}) and REFUNDS == ["A-1"], "Refunding twice must do nothing"
# %% [task] Approval and audit
# Write `build(model, audit)`: an agent over `TOOLS` that pauses for approval before `refund` (not before
# `order_status`) and appends the name of every tool that actually runs to `audit`.
# %% [starter]
def build(model, audit):
    return create_agent(model, TOOLS)
# %% [solution]
def build(model, audit):
    @wrap_tool_call
    def record(request, handler):
        audit.append(request.tool_call["name"])
        return handler(request)

    return create_agent(model, TOOLS, checkpointer=InMemorySaver(),
                        middleware=[HumanInTheLoopMiddleware(interrupt_on={"refund": True}), record])
# %% [check]
cfg = {"configurable": {"thread_id": "1"}}
for decision, ran in [("approve", ["order_status", "refund"]), ("reject", ["order_status"])]:
    REFUNDS.clear()
    audit = []
    m = nexus_lab.model([{"tool": "order_status", "args": {"order_id": "A-1"}},
                         {"tool": "refund", "args": {"order_id": "A-1"}}, "done"])
    app = build(m, audit)
    paused = app.invoke({"messages": [("user", "my order is late")]}, cfg, version="v2")
    assert paused.interrupts and audit == ["order_status"] and not REFUNDS, "Pause before the refund only"
    app.invoke(Command(resume={"decisions": [{"type": decision}]}), cfg, version="v2")
    assert audit == ran and REFUNDS == (["A-1"] if decision == "approve" else []), (decision, audit, REFUNDS)
