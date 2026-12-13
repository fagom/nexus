# %% [lab] 20 | Watch a graph run
# %%
from typing import TypedDict
from langgraph.graph import StateGraph, START
from langgraph.config import get_stream_writer

class State(TypedDict):
    n: int

def work(s: State):
    write = get_stream_writer()
    for i in range(s["n"]):
        write({"progress": i + 1})
    return {"n": s["n"] * 10}

g = StateGraph(State)
g.add_node("work", work)
g.add_edge(START, "work")
app = g.compile()
for chunk in app.stream({"n": 3}, stream_mode=["updates", "custom"], version="v2"):
    print(chunk["type"], chunk["data"])
# %% [task] Collect the progress
# Write `run(app, n)` returning `(progress_values, final_n)` from a single stream.
# %% [starter]
def run(app, n):
    return [], 0
# %% [solution]
def run(app, n):
    progress, final = [], None
    for chunk in app.stream({"n": n}, stream_mode=["updates", "custom"], version="v2"):
        if chunk["type"] == "custom":
            progress.append(chunk["data"]["progress"])
        else:
            final = chunk["data"]["work"]["n"]
    return progress, final
# %% [check]
assert run(app, 4) == ([1, 2, 3, 4], 40), run(app, 4)
