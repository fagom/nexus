---
title: A file moves from desk to desk
level: intermediate
minutes: 10
summary: "In an office, a file travels from desk to desk. Everybody reads it, adds something, passes it on. That's a state graph. And one small detail, the reducer, decides whether a note's added or an old one overwritten."
outcomes:
  - Build a graph from state, nodes and edges
  - Use reducers so that nothing gets lost
  - Return only changes from nodes
  - Decide when a graph is worth it over ordinary functions
key_points:
  - State = the file. Node = a desk. Edge = the way to the next one.
  - A node reads everything, and returns only what's new.
  - Without a reducer the last one wins. With one, things are combined.
  - Without needing pauses, branches or saving, three functions suffice.
references:
  - {kind: docs, title: "LangGraph overview", url: "https://docs.langchain.com/oss/python/langgraph/overview", source: LangChain, minutes: 6, why: "What it's for, and what it isn't for."}
  - {kind: docs, title: "Graph API", url: "https://docs.langchain.com/oss/python/langgraph/graph-api", source: LangChain, minutes: 25, why: "The reference for state, reducers, nodes, edges, Send and Command."}
  - {kind: docs, title: "Workflows and agents", url: "https://docs.langchain.com/oss/python/langgraph/workflows-agents", source: LangChain, minutes: 20, why: "The common patterns as small graphs, for copying."}
interview:
  - q: What's a reducer in LangGraph and why do you need it?
    level: intermediate
    a: "It says how a node's returned value is combined with the existing one. By default it's overwritten. With operator.add a list is appended, with add_messages messages are appended or replaced by ID. If two nodes run at the same time and write to the same field, it's mandatory, otherwise there's an InvalidUpdateError, since it would be unclear who wins."
  - q: When LangGraph and not simply Python?
    level: intermediate
    a: "If the run has to pause and go on later, for instance waiting for an approval, if it's to survive a crash, if there are loops with several exits, or if I want to stream every step. A fixed chain of three calls I write as functions. For a normal tool agent I take create_agent, that's already a graph. LangGraph itself, when I need to determine the flow."
---
An application in an office. The file lands on the first desk, somebody checks it for completeness. On the second it's looked up. On the third, somebody writes the reply. Every desk **reads the entire file**, puts its own sheet in, and passes it on.

A LangGraph graph is this office:

:::cards
title: Three words
items:
  - {front: "State", back: "The file. A TypedDict with fixed fields."}
  - {front: "Node", back: "A desk. An ordinary function: gets the state, returns what's new."}
  - {front: "Edge", back: "Which desk comes next."}
:::

```python
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END

class File(TypedDict):
    question: str
    notes: Annotated[list[str], operator.add]     # collect
    reply: str                                    # overwrite

def look_up(state: File) -> dict:
    return {"notes": [f"looked up: {state['question']}"]}

def write(state: File) -> dict:
    return {"notes": ["reply written"], "reply": f"Based on {len(state['notes'])} note(s): five days."}

office = StateGraph(File)
office.add_node("look_up", look_up)
office.add_node("write", write)
office.add_edge(START, "look_up")
office.add_edge("look_up", "write")
office.add_edge("write", END)
graph = office.compile()

graph.invoke({"question": "How long do refunds take?", "notes": []})
```

:::slides
title: The file on its way
nodes:
  s: user 0,1.2 START
  a: worker 3.8,1.2 look_up
  b: worker 7.8,1.2 write
  e: doc 11.6,1.2 END
frames:
  - title: "Start"
    text: "State: only the question, `notes` empty."
    links: ["s ~> a"]
    hot: [s]
  - title: "look_up returns {notes: […]}"
    text: "Only the change. LangGraph puts it into the state: `[] + [\"looked up …\"]`."
    links: ["s -> a", "a ~> b"]
    hot: [a]
  - title: "write returns notes and reply"
    text: "`notes` is **appended to** (2 entries), `reply` is **set**."
    links: ["s -> a", "a -> b", "b ~> e"]
    hot: [b]
:::

## Append or overwrite?

It's one line, and the most common mistake with LangGraph:

:::compare
title: "Two nodes each return {\"notes\": [\"x\"]}"
tabs:
  - label: "notes: list[str]"
    text: |
      The second replaces the first. At the end: **one** note. No error, the first one is simply gone.
  - label: "Annotated[list[str], operator.add]"
    text: |
      The function in second place (the **reducer**) says how old and new come together: `old + new`. At the end: two notes.
  - label: "Annotated[list, add_messages]"
    text: |
      For chat histories. Appends, but replaces a message with the same ID. Already included in `MessagesState`:

      ```python
      from langgraph.graph import MessagesState
      ```
:::

:::quiz
questions:
  - q: "`notes` has operator.add. A node returns `{\"notes\": state[\"notes\"] + [\"new\"]}`. What happens?"
    options: ["All the old notes are in there twice: the node appends, and the reducer appends again", "Right, one new note", "Error", "The old ones disappear"]
    answer: 1
    why: "Always return only what's **new**. With a reducer: `{\"notes\": [\"new\"]}`."
  - q: "Two nodes run at the same time, and both write to `reply` (without a reducer). What does LangGraph do?"
    options: ["The faster one wins", "Appends both", "Ignores both", "It raises an error (InvalidUpdateError), since it's unclear which one counts"]
    answer: 4
    why: "Better a loud error than chance. Two fields, or a reducer."
:::

## At the same time

Two edges from the same node, and both desks work in parallel. The next waits until all have finished:

```python
class Trip(TypedDict):
    city: str
    facts: Annotated[list[str], operator.add]

g = StateGraph(Trip)
g.add_node("weather", lambda s: {"facts": ["32 °C"]})
g.add_node("hotels", lambda s: {"facts": ["3 rooms free"]})
g.add_node("plan", lambda s: {"facts": [f"plan from {len(s['facts'])} facts"]})
g.add_edge(START, "weather")
g.add_edge(START, "hotels")
g.add_edge(["weather", "hotels"], "plan")       # waits for both
g.add_edge("plan", END)
g.compile().invoke({"city": "Goa", "facts": []})["facts"][-1]      # 'plan from 2 facts'
```

:::diagram
title: Fan out and collect again
nodes:
  s: user 0,1.4 START
  w: worker 4.4,0 weather
  h: worker 4.4,2.8 hotels
  p: worker 9,1.4 plan
links: ["s -> w", "s -> h", "w -> p", "h -> p"]
hot: [p]
caption: "Each such round is called a superstep: weather and hotels in one, plan in the next. After each one, the state's put together."
:::

:::note
kind: tip
title: Have it drawn
text: "`print(graph.get_graph().draw_mermaid())` gives a diagram that GitHub and many editors display. If the drawing isn't what you meant, you've found the mistake before you've run anything. Put it into the README, and new colleagues understand the flow in a minute."
:::

## Do you need this?

:::sort
prompt: Graph or simple functions?
buckets: [Simple functions, create_agent, A graph of your own]
items:
  - {text: "Summarise, then translate", into: Simple functions, why: "`translate(summarise(text))`. Done."}
  - {text: "An assistant with five tools", into: create_agent, why: "This loop is already built (and is itself a LangGraph graph)."}
  - {text: "Check an application, wait two days for a manager, go on", into: A graph of your own, why: "Pausing and continuing, that's what it's for."}
  - {text: "Write, have it checked, rework, three times at most", into: A graph of your own, why: "A loop with an exit, and you'd like to see each round."}
:::

:::order
prompt: "Design a graph"
items:
  - "What does the end result consist of?"
  - "Which steps lead there, and what does each one need?"
  - "From this, the fields of the state"
  - "For every field: overwrite or collect?"
  - "Nodes as normal functions, test them singly"
  - "Connect with edges"
why: "Nodes are functions `dict → dict`. You can test them without a graph and without a model: `assert look_up({...}) == {...}`."
:::

Keep the state **small**. Whatever's in it is stored after every step (that's coming in two lessons). A document of 20 MB belongs on the disk, in the state only its path.

:::video
youtube_id: cUfLrn3TM3M
title: "LangGraph Explained for Beginners"
channel: KodeKloud
minutes: 13
why: "State, nodes and edges with one continuous example."
:::

:::think
prompt: |
  A colleague's graph has a state with one field: `data: dict`. Every node puts in or changes something. "Very flexible." What goes wrong, and how would you do it?
answer: |
  1. **Overwriting.** `data` has no reducer. If a node returns `{"data": {"price": 5}}`, everything else in it is gone. So each node copies the whole dict and adds to it. One forgets it, and three fields disappear.
  2. **In parallel, it doesn't work at all.** Two nodes writing `data` at the same time: error.
  3. **Nobody knows what's in it.** Does `write` need `data["user"]` or `data["customer"]`? Only running it tells you.
  4. Tests need the complete dict, although the node only uses two values.

  Better: one named field per matter, with a type, and a deliberate decision on overwriting or collecting:

  ```python
  class Order(TypedDict):
      question: str
      customer: dict
      price: int
      log: Annotated[list[str], operator.add]
  ```

  That's the same as with function parameters: `def f(**kwargs)` is flexible too, and nobody likes to use it. The state is the **interface** between your nodes. It deserves ten minutes of thought.
:::
