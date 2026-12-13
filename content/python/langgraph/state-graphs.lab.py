# %% [lab] 30 | First graph
# %%
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    text: str
    log: Annotated[list[str], operator.add]

def clean(s: State):
    return {"text": s["text"].strip().lower(), "log": ["clean"]}

def count(s: State):
    return {"log": [f"words={len(s['text'].split())}"]}

g = StateGraph(State)
g.add_node("clean", clean)
g.add_node("count", count)
g.add_edge(START, "clean")
g.add_edge("clean", "count")
g.add_edge("count", END)
g.compile().invoke({"text": "  Hello Graph World ", "log": []})
# %% [task] Add a redaction step
# Build `app`: a graph over `State` with nodes `redact` then `count`, where `redact` replaces any word
# containing `@` with `[email]` and logs `"redact"`.
# %% [starter]
def redact(s: State):
    return {}

app = None
# %% [solution]
def redact(s: State):
    words = ["[email]" if "@" in w else w for w in s["text"].split()]
    return {"text": " ".join(words), "log": ["redact"]}

b = StateGraph(State)
b.add_node("redact", redact)
b.add_node("count", count)
b.add_edge(START, "redact")
b.add_edge("redact", "count")
b.add_edge("count", END)
app = b.compile()
# %% [check]
out = app.invoke({"text": "mail ada@x.com today", "log": []})
assert out["text"] == "mail [email] today", out["text"]
assert out["log"] == ["redact", "words=3"], out["log"]
