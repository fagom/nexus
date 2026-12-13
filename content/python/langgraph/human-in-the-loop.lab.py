# %% [lab] 30 | Approve before acting
# %%
from typing import TypedDict
from langgraph.graph import StateGraph, START
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command

class State(TypedDict):
    amount: int
    status: str

def pay(s: State):
    ok = interrupt({"question": "Send payment?", "amount": s["amount"]})
    return {"status": "sent" if ok else "cancelled"}

g = StateGraph(State)
g.add_node("pay", pay)
g.add_edge(START, "pay")
app = g.compile(checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "1"}}
paused = app.invoke({"amount": 500, "status": "new"}, cfg, version="v2")
paused.interrupts[0].value
# %%
app.invoke(Command(resume=True), cfg, version="v2").value
# %% [task] Only ask when it matters
# Write node `pay` so amounts up to 100 are sent without asking, and larger amounts interrupt. The answer
# `True` sends, `False` cancels, and a number sends **that** amount instead.
# %% [starter]
def pay(s: State):
    return {"status": "sent"}
# %% [solution]
def pay(s: State):
    if s["amount"] <= 100:
        return {"status": "sent"}
    answer = interrupt({"question": "Send payment?", "amount": s["amount"]})
    if answer is False:
        return {"status": "cancelled"}
    amount = s["amount"] if answer is True else answer
    return {"status": "sent", "amount": amount}
# %% [check]
def make():
    b = StateGraph(State)
    b.add_node("pay", pay)
    b.add_edge(START, "pay")
    return b.compile(checkpointer=InMemorySaver())
c = {"configurable": {"thread_id": "t"}}
small = make().invoke({"amount": 50, "status": "new"}, c, version="v2")
assert not small.interrupts and small.value["status"] == "sent", "Small amounts need no approval"
for answer, want in [(True, ("sent", 900)), (False, ("cancelled", 900)), (200, ("sent", 200))]:
    a = make()
    assert a.invoke({"amount": 900, "status": "new"}, c, version="v2").interrupts, "Large amounts must pause"
    out = a.invoke(Command(resume=answer), c, version="v2").value
    assert (out["status"], out["amount"]) == want, (answer, out)
