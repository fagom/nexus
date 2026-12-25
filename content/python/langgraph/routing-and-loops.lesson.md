---
title: Set the points
level: intermediate
minutes: 11
summary: "At a railway junction, the lever decides where the train goes. In graphs that's a small function. With it you build branches, loops with a guaranteed exit, and a worksheet for every pupil."
outcomes:
  - Build branches with a routing function
  - Limit loops safely
  - Start as many parallel tasks as there are items
  - Know what belongs to code and what to the model
key_points:
  - A routing function reads the state and returns the name of the next node.
  - Every loop needs a counter of its own.
  - "Send: one task per item, as many as there happen to be."
  - If a rule can decide it, don't ask a model.
references:
  - {kind: docs, title: "Graph API: edges, Send and Command", url: "https://docs.langchain.com/oss/python/langgraph/graph-api", source: LangChain, minutes: 25, why: "Conditional edges, Send, Command and the recursion limit."}
  - {kind: docs, title: "Workflows and agents", url: "https://docs.langchain.com/oss/python/langgraph/workflows-agents", source: LangChain, minutes: 20, why: "Routing, orchestrator-worker and evaluator-optimizer as finished graphs."}
  - {kind: article, title: "Building effective agents", url: "https://www.anthropic.com/engineering/building-effective-agents", source: Anthropic, minutes: 20, why: "The patterns behind it, independent of any framework."}
interview:
  - q: How do you make sure that a loop in a graph ends?
    level: intermediate
    a: "I put a counter into the state and check it in the routing function, before the condition on quality. After n rounds it goes to an orderly end, with the best result so far or handing over to a person. The recursion_limit is only the emergency brake, it throws an exception and the result is gone. And I look at whether the rounds bring anything, usually most of the gain is in the first."
  - q: What's Send for?
    level: intermediate
    a: "For when the number of parallel tasks is only known at runtime. The routing function returns a list of Send objects, each with a node name and its own small input. The results come together through a reducer. That's map-reduce. With max_concurrency I limit how many run at once, because of the provider's rate limits."
---
A railway junction. The train comes in, a look at the sign, and the lever is set: left to Pune, right to Nashik. The train doesn't decide anything. The **points** decide.

## Branching off

In LangGraph a small function sets the points. It reads the state, and returns a name:

```python
import operator
from typing import Annotated, Literal, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

class Mail(TypedDict):
    text: str
    reply: str

def points(state: Mail) -> Literal["refund", "general"]:
    return "refund" if "money back" in state["text"] else "general"

g = StateGraph(Mail)
g.add_node("refund", lambda s: {"reply": "We'll check your refund."})
g.add_node("general", lambda s: {"reply": "Thanks for your message."})
g.add_conditional_edges(START, points)
g.add_edge("refund", END)
g.add_edge("general", END)
g.compile().invoke({"text": "I want my money back"})["reply"]     # "We'll check your refund."
```

The `Literal` in the return type isn't decoration: from it, LangGraph knows which ways exist, and draws them.

Here a word decides. For real emails, a node beforehand would have the model classify the text into a **fixed list** (structured output), and `points` reads the result. This division is a good one: the model *judges*, the code *steers*.

:::note
kind: insight
title: If a rule is enough, take the rule
text: "\"Amount over 500 → manager\" is a comparison. It costs nothing, takes a microsecond and is never wrong. Don't have a model decide on that."
:::

## A loop with an exit

Write, have it checked, improve, check again:

```python
class Draft(TypedDict):
    text: str
    ok: bool
    rounds: int

def write(s: Draft) -> dict:
    n = s.get("rounds", 0) + 1
    return {"text": f"draft {n}", "rounds": n}

def review(s: Draft) -> dict:
    return {"ok": s["rounds"] >= 2}              # a model or a test in reality

def again(s: Draft) -> Literal["write", "__end__"]:
    if s["ok"] or s["rounds"] >= 3:              # the exit ALWAYS exists
        return END
    return "write"

loop = StateGraph(Draft)
loop.add_node(write)
loop.add_node(review)
loop.add_edge(START, "write")
loop.add_edge("write", "review")
loop.add_conditional_edges("review", again)
loop.compile().invoke({})["text"]                # 'draft 2'
```

:::slides
title: Round and round, but not for ever
nodes:
  w: worker 0,1.4 write
  r: guardrail 5,1.4 review
  e: doc 10,1.4 END
frames:
  - title: "Round 1"
    text: "Not good enough. Back, with the criticism in the state."
    links: ["w ~> r", "r ~> w: again"]
    hot: [r]
  - title: "Round 2"
    text: "Good. Out."
    links: ["w -> r", "r ~> e: ok"]
    hot: [e]
  - title: "Or: round 3 reached"
    text: "Out too, even if it isn't perfect. With the best that's there, or to a person."
    links: ["w -> r", "r ~> e: enough"]
    hot: [e]
:::

:::quiz
questions:
  - q: "You forget the counter, and the checker is never satisfied. What happens?"
    options: ["LangGraph stops after 25 steps", "It goes on up to the recursion_limit (in current versions about 10,000 steps) and then ends with an exception", "Nothing", "The model gives up"]
    answer: 2
    why: "Earlier the limit was 25, and many texts still say so. 10,000 steps with model calls are a hefty bill. So: a counter of your own, and `config={\"recursion_limit\": 50}` in addition."
  - q: "Why is a counter better than the recursion_limit?"
    options: ["It's faster", "No difference", "The counter leads to an orderly end with a result. The limit throws an exception, and the work so far is gone", "The limit costs money"]
    answer: 3
    why: "One is the exit, the other the emergency brake."
:::

## A worksheet for every pupil

A teacher has 30 pupils today, 28 tomorrow. They don't plan "30 desks" but: **one sheet for each one who's there**. Then collect them.

```python
class Class(TypedDict):
    topics: list[str]
    summaries: Annotated[list[str], operator.add]

def hand_out(s: Class) -> list[Send]:
    return [Send("summarise", {"topic": t}) for t in s["topics"]]

def summarise(sheet: dict) -> dict:
    return {"summaries": [f"about {sheet['topic']}"]}

m = StateGraph(Class)
m.add_node("summarise", summarise)
m.add_node("collect", lambda s: {})
m.add_conditional_edges(START, hand_out, ["summarise"])
m.add_edge("summarise", "collect")
m.add_edge("collect", END)
m.compile().invoke({"topics": ["tea", "rice", "salt"], "summaries": []})["summaries"]
# ['about tea', 'about rice', 'about salt']
```

:::diagram
title: "Send: as many as there are"
nodes:
  h: worker 0,1.6 hand_out
  a: worker 4.8,0 summarise | tea
  b: worker 4.8,1.6 summarise | rice
  c: worker 4.8,3.2 summarise | salt
  e: panel 9.6,1.6 collect
links: ["h -> a", "h -> b", "h -> c", "a -> e", "b -> e", "c -> e"]
hot: [h]
caption: "Every one gets only its own sheet, not the entire state. The results come together through the reducer."
:::

With 500 topics, don't start 500 model calls at once, the provider's rate limit won't have it: `graph.invoke(…, config={"max_concurrency": 8})`.

:::sort
prompt: Which building block?
buckets: [Fixed edge, Conditional edge, Send]
items:
  - {text: "After looking up, always write", into: Fixed edge, why: "There's nothing to decide."}
  - {text: "Complaints one way, praise another", into: Conditional edge, why: "One of several ways."}
  - {text: "Check every page of a PDF, however many there are", into: Send, why: "Number known only at runtime."}
  - {text: "Test fails → back to writing", into: Conditional edge, why: "Can also lead backwards."}
:::

There's also `Command(goto="…", update={…})`: a node returns the change **and** the next stop at once. Practical if both come from the same thought, for example "I hand over to accounting, and here's why".

:::order
prompt: "A checking loop that's worth it"
items:
  - "First measure how good the first attempt is"
  - "A checker with clear criteria, preferably code or tests"
  - "Return the criticism to the writer concretely"
  - "A counter with an orderly end"
  - "Measure whether round 2 and 3 improve anything"
why: "If a model checks its own text with \"is this good?\", it usually says yes. With a list (\"does it name a price? under 100 words?\") the check becomes useful."
:::

:::video
youtube_id: JQznvlSatPQ
title: "LangGraph - Controllability with Map Reduce"
channel: LangChain
minutes: 9
why: "Send on a real example: any number of topics, in parallel, then choose the best."
:::

:::think
prompt: |
  You summarise 200 contracts with Send. Number 137 is a damaged PDF, and its node throws an exception. What happens to the other 199? How do you build it so that it doesn't matter?
answer: |
  An exception in one node breaks off the whole run. All 200 run in the same step (superstep), and their results are only put into the final state when the step is complete. With a checkpointer the finished ones are kept, and a restart repeats only the failed one. Without one, everything has been in vain.

  Three levels, from the inside out:

  1. **Treat the expected as a result:** in the node, catch exactly this error and return it:

     ```python
     def summarise_file(s: dict) -> dict:
         try:
             return {"done": [f"summary of {s['path']}"]}
         except ValueError as e:                      # unreadable file
             return {"failed": [f"{s['path']}: {e}"]}
     ```
     Then `collect` says: "199 finished, 1 unreadable: contract_137.pdf."
  2. **Repeat the temporary:** `add_node(…, retry_policy=RetryPolicy(max_attempts=3))` for network errors.
  3. **Save the state in between** with a checkpointer (next lesson).

  What you mustn't do: `except Exception: pass`. Then there are 199 summaries, and nobody notices that a contract's missing. If you leave something out, **say so** in the result.
:::
