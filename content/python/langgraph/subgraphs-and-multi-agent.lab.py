# %% [lab] 30 | A supervisor and two specialists
# %%
from typing import Annotated, TypedDict
import operator
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    task: str
    notes: Annotated[list[str], operator.add]

def specialist(name):
    g = StateGraph(State)
    g.add_node("work", lambda s: {"notes": [f"{name}: {s['task']}"]})
    g.add_edge(START, "work")
    return g.compile()

specialist("researcher").invoke({"task": "vector search", "notes": []})
# %% [task] Route the work
# Build `app`: from START, a routing function sends the task to node `math` if it contains a digit,
# otherwise to `writer`. Each node adds `"<name>: <task>"` to the notes, and the graph ends.
# %% [starter]
app = None
# %% [solution]
def route(s: State):
    return "math" if any(c.isdigit() for c in s["task"]) else "writer"

def worker(name):
    return lambda s: {"notes": [f"{name}: {s['task']}"]}

b = StateGraph(State)
b.add_node("math", worker("math"))
b.add_node("writer", worker("writer"))
b.add_conditional_edges(START, route, ["math", "writer"])
b.add_edge("math", END)
b.add_edge("writer", END)
app = b.compile()
# %% [check]
assert app.invoke({"task": "add 2 and 3", "notes": []})["notes"] == ["math: add 2 and 3"]
assert app.invoke({"task": "write a poem", "notes": []})["notes"] == ["writer: write a poem"]
