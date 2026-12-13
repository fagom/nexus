# %% [lab] 35 | Loop until good
# %%
from typing import Annotated, TypedDict
import operator
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

class Work(TypedDict):
    items: list[str]
    done: Annotated[list[str], operator.add]

def fan(s: Work):
    return [Send("shout", {"item": i}) for i in s["items"]]

g = StateGraph(Work)
g.add_node("shout", lambda s: {"done": [s["item"].upper()]})
g.add_conditional_edges(START, fan, ["shout"])
g.add_edge("shout", END)
g.compile().invoke({"items": ["a", "b"], "done": []})
# %% [task] Revise until it passes
# State has `text` and `tries`. Build `app`: node `revise` appends `"!"` to the text and adds 1 to `tries`;
# loop while the text has fewer than 3 `"!"` **and** `tries < 5`.
# %% [starter]
class Draft(TypedDict):
    text: str
    tries: int

app = None
# %% [solution]
class Draft(TypedDict):
    text: str
    tries: int

def revise(s: Draft):
    return {"text": s["text"] + "!", "tries": s["tries"] + 1}

def route(s: Draft):
    return "revise" if s["text"].count("!") < 3 and s["tries"] < 5 else END

b = StateGraph(Draft)
b.add_node("revise", revise)
b.add_edge(START, "revise")
b.add_conditional_edges("revise", route, ["revise", END])
app = b.compile()
# %% [check]
assert app.invoke({"text": "go", "tries": 0}) == {"text": "go!!!", "tries": 3}
assert app.invoke({"text": "go!!!!", "tries": 0})["tries"] == 1, "Already good: one revision only"
assert app.invoke({"text": "x", "tries": 4})["tries"] == 5, "Stop at 5 tries"
