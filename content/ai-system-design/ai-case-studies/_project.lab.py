# %% [lab] 60 | Project: an internal assistant, whole system
# Retrieval with permissions, a graph that decides, and a trace to look at.
# %%
from typing import TypedDict
import nexus_lab
from langgraph.graph import StateGraph, START, END

DOCS = [{"text": "Laptops are replaced every three years.", "group": "all"},
        {"text": "The acquisition of Widget Co closes in March.", "group": "exec"}]
tracing = nexus_lab.tracing()

class State(TypedDict):
    user_groups: list[str]
    question: str
    passages: list[str]
    answer: str
# %% [task] The retrieval node
# Write `retrieve(state)` returning `{"passages": [...]}`: texts the user's groups may read that share a word
# of 4+ letters with the question.
# %% [starter]
def retrieve(state):
    return {"passages": [d["text"] for d in DOCS]}
# %% [solution]
import re

def retrieve(state):
    words = lambda t: set(re.findall(r"[a-z]{4,}", t.lower()))
    groups = {"all", *state["user_groups"]}
    return {"passages": [d["text"] for d in DOCS
                         if d["group"] in groups and words(d["text"]) & words(state["question"])]}
# %% [check]
assert retrieve({"user_groups": [], "question": "when are laptops replaced?"})["passages"] == [DOCS[0]["text"]]
assert retrieve({"user_groups": [], "question": "acquisition of Widget"})["passages"] == [], "A leak"
assert retrieve({"user_groups": ["exec"], "question": "acquisition of Widget"})["passages"] == [DOCS[1]["text"]]
# %% [task] The graph
# Write `build(model)`: START → `retrieve`; if there are passages go to `generate` (model sees them in a
# system message), else to `refuse` (answer `"I don't have that."`, no model call).
# %% [starter]
def build(model):
    return None
# %% [solution]
def build(model):
    def generate(s):
        reply = model.invoke([("system", "Use only:\n" + "\n".join(s["passages"])), ("human", s["question"])])
        return {"answer": reply.content}

    g = StateGraph(State)
    g.add_node("retrieve", retrieve)
    g.add_node("generate", generate)
    g.add_node("refuse", lambda s: {"answer": "I don't have that."})
    g.add_edge(START, "retrieve")
    g.add_conditional_edges("retrieve", lambda s: "generate" if s["passages"] else "refuse", ["generate", "refuse"])
    g.add_edge("generate", END)
    g.add_edge("refuse", END)
    return g.compile()
# %% [check]
def script(messages):
    assert "three years" in messages[0].content
    return "Every three years."
m = nexus_lab.model(script)
app = build(m)
assert app.invoke({"user_groups": [], "question": "laptops replaced how often?"})["answer"] == "Every three years."
assert app.invoke({"user_groups": [], "question": "acquisition date?"})["answer"] == "I don't have that." and m.calls == 1
# %% [md]
# Read the trace of one request.
# %%
tracing.clear()
build(nexus_lab.model(["Every three years."])).invoke({"user_groups": [], "question": "when are laptops replaced?"})
print(tracing.tree())
