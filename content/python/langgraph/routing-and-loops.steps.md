## 1
### Branch: conditional edges

Think of a **railway junction**. A train arrives, and a signalman looks at its destination board: express to Delhi, local to Pune, goods wagon to the yard. He sets the points so the train takes the right track. Nothing in the train changes; the *route* depends on a fact about it. A **conditional edge** is that signalman: after a node finishes, a small function looks at the state and names the next node.

The caption: *"`add_conditional_edges("check", route)`"*. The picture shows one box: `START`.

### The first example: question or statement?

```python
import operator
from typing import Annotated, Literal, TypedDict
from langgraph.graph import StateGraph, START, END

class T(TypedDict):
    text: str
    kind: str
    log: Annotated[list[str], operator.add]

def classify(s: T):
    kind = "question" if s["text"].endswith("?") else "statement"
    return {"kind": kind, "log": ["classify"]}

def route(s: T) -> Literal["answer", "store"]:
    return "answer" if s["kind"] == "question" else "store"

g = StateGraph(T)
g.add_node("classify", classify)
g.add_node("answer", lambda s: {"log": ["answer"]})
g.add_node("store",  lambda s: {"log": ["store"]})
g.add_edge(START, "classify")
g.add_conditional_edges("classify", route)       # after classify, ask route() where to go
g.add_edge("answer", END)
g.add_edge("store", END)
app = g.compile()

print(app.invoke({"text": "why?", "kind": "", "log": []})["log"])    # ['classify', 'answer']
print(app.invoke({"text": "ok",   "kind": "", "log": []})["log"])    # ['classify', 'store']
```

Three pieces:

1. **A node that gathers the facts** (`classify` writes `kind` into state)
2. **A routing function** that takes the state and returns the **name of the next node** (or `END`). It does no work except decide
3. **`add_conditional_edges(source, router)`**, which says "when `source` finishes, call `router`"

The `Literal["answer", "store"]` return type isn't decoration: LangGraph reads it to know which nodes this edge can reach and to draw the graph correctly. If the type hint is missing, you can pass the possible destinations explicitly: `add_conditional_edges("classify", route, ["answer", "store"])`, or a **dictionary mapping** return values to nodes:

```python
g.add_conditional_edges("classify", lambda s: s["kind"], {"question": "answer", "statement": "store"})
```

The dictionary form is handy when the router returns labels (`"question"`) rather than node names.

### Router versus node: keep them separate

| Node | Router (conditional edge function) |
|---|---|
| Does work, returns state updates | Only decides, returns a destination name |
| May call models, tools, databases | Should be **fast and deterministic**: read the state, compare, return |
| Appears in traces as a step | Not a step; a decision point |

If the decision needs a model ("is this a refund request?"), put the **model call in a node** that writes the label into state (like `classify`), and let the router just read that label. That keeps decisions inspectable (the label is in the saved state), testable and replayable.

### Routing on model output, safely

When an LLM does the classifying, use **structured output** (the LangChain module) so the label is one of a fixed set:

```python
class Route(BaseModel):
    kind: Literal["billing", "bug", "other"]

def classify(s):
    r = model.with_structured_output(Route).invoke(s["text"])
    return {"kind": r.kind}
```

and always give the router a **fallback** so an unexpected value cannot strand the run: `return table.get(s["kind"], "human_review")`. A graph with a path for "none of the above" never silently dies.

### `Command`: decide and update in one place

A node can also *choose its own next step* by returning a `Command`, combining a state update and a destination:

```python
from langgraph.types import Command

def decide(s: T) -> Command[Literal["a", "b"]]:
    return Command(update={"log": ["decide"]}, goto="a" if s["text"] == "x" else "b")
```

With input `"x"` the log is `['decide', 'a']`. Use conditional edges when the routing logic is a small function over state and you want the graph's shape visible in the diagram; use `Command` when a node has just computed something that naturally determines where to go (and in multi-agent hand-offs, covered in the next lesson).

### Branching patterns you'll use

| Pattern | Shape |
|---|---|
| **Classify and route** | One decision picks one of several specialised nodes (support triage) |
| **Guard** | A check node routes to "continue" or "refuse/escalate" |
| **Tool or finish** | After the model node: tool calls present → tools node; otherwise → END (this is the agent loop) |
| **Validate** | After generation: valid → next step; invalid → repair node |
| **Fallback** | Primary path fails → alternative path |

The agent loop from the previous module is exactly a conditional edge: *"if the model's last message has tool calls, go to `tools`; else END."*

### Testing branches

Because a router is a plain function, unit-test it directly with small state dictionaries (`route({"kind": "question"}) == "answer"`), and test the whole graph on one input per branch, asserting the path taken (`log == ["classify", "answer"]`). A branch with no test is a branch that will surprise you.

### Reading the diagram

One box: `START`. **The run begins here, and the first real decision is where to send it next; a conditional edge is the only place where the path depends on the data, and it reads the state rather than calling another node.** Say which part does the work of classifying, which does the deciding, and why they are separate.

### What an interviewer will push on

*"How does conditional routing work in LangGraph?"* "`add_conditional_edges(source, router)` registers a function that is called after the source node with the state and returns the name of the next node or END; the router should be fast and deterministic, with any model-based classification done in a node that writes a label to state."

*"How do you stop routing on LLM output from breaking the graph?"* "Constrain the label with structured output and a Literal type, map it through a dictionary, and include a default branch such as human review so an unexpected value still goes somewhere."

> **New words**
> - **Conditional edge:** an edge chosen by a function at run time.
> - **Router:** the function that returns the next node's name.
> - **`Literal` return type:** declares the possible destinations.
> - **`Command(goto=...)`:** a node's own routing decision.
> - **Fallback branch:** a path for unexpected values.
> - **Guard:** a check that routes to refuse or continue.
> - **Path:** the sequence of nodes a run took.
> - **Label:** a short category written to state.

### Check yourself

**1. Where should an LLM call that classifies the input live?**
In a node that writes the label to state; the router just reads it.

**2. What does a router return?**
The name of the next node, or `END`.

## 2
### Cycle: back to an earlier node

The caption: *"Draft, check, revise until good enough."* The picture adds `draft` and `check`: `START → draft → check`.

### Loops are why graphs exist

A plain pipeline can only move forward. Real work **repeats**: write a draft, check it, fix it, check again; call a tool, look at the result, call another; retry a failed step. In LangGraph a loop is simply an edge that points **back to an earlier node**, usually through a conditional edge that decides "again, or done?".

```python
class Draft(TypedDict):
    text: str
    tries: int

def revise(s: Draft):
    return {"text": s["text"] + "!", "tries": s["tries"] + 1}

def route(s: Draft):
    return "revise" if s["text"].count("!") < 3 and s["tries"] < 5 else END

g = StateGraph(Draft)
g.add_node("revise", revise)
g.add_edge(START, "revise")
g.add_conditional_edges("revise", route, ["revise", END])     # back to itself, or finish
app = g.compile()

print(app.invoke({"text": "hi", "tries": 0}))     # {'text': 'hi!!!', 'tries': 3}
```

Trace: start at `revise`: text `hi!`, tries 1; route sees one `!` and tries < 5 → loop; `hi!!`, tries 2 → loop; `hi!!!`, tries 3 → three `!` → END. The condition has **two parts joined by `and`**: *quality* (the text has three `!`) and a **safety cap** (`tries < 5`), which brings us to the most important rule about loops.

### Every loop needs a stopping rule that cannot fail

A loop that waits for a model to say "good enough" can wait forever: the model may never be satisfied, a tool may keep failing, or a bug may make the condition unreachable. Always combine **success criteria** with a **hard budget**:

| Stopping rule | Example |
|---|---|
| Success | Score ≥ 8, validator passes, answer contains a citation |
| **Attempt counter in state** | `tries < 5` (as above) |
| Time or cost budget | Elapsed seconds, tokens spent, rupees used |
| No progress | The new draft is identical to the last |
| LangGraph's own backstop | The **recursion limit** |

The recursion limit is the number of steps a single run may take (default 25 supersteps, configurable); exceed it and LangGraph raises an error rather than spinning forever:

```python
# a graph whose router always returns "revise"
app.invoke({"text": "", "tries": 0}, {"recursion_limit": 6})
# GraphRecursionError: Recursion limit of 6 reached without hitting a stop condition.
```

Treat the recursion limit as a **safety net, not a design tool**: your own counter should stop the loop gracefully and *do something sensible* ("return the best draft so far, flagged as unreviewed") long before the net catches it.

### Draft, check, revise

The typical LLM pattern separates the three jobs into nodes:

```python
class D2(TypedDict):
    draft: str
    score: int
    round: int

def draft(s):   return {"draft": s["draft"] + "x", "round": s["round"] + 1}     # a model call in real life
def check(s):   return {"score": len(s["draft"])}                                # a grader, ideally with a rubric
def gate(s):    return "draft" if s["score"] < 4 and s["round"] < 10 else END

g = StateGraph(D2)
g.add_node("draft", draft); g.add_node("check", check)
g.add_edge(START, "draft"); g.add_edge("draft", "check")
g.add_conditional_edges("check", gate, ["draft", END])

print(g.compile().invoke({"draft": "", "score": 0, "round": 0}))
# {'draft': 'xxxx', 'score': 4, 'round': 4}
```

Four rounds: each adds an `x` and re-scores; at length 4 the score reaches the threshold and the gate sends the run to END. In a real system `draft` calls a model (feeding it the previous draft and the checker's feedback), `check` is a rule, a test run or an LLM-as-judge, and the loop ends on a good score or the round cap. Feedback must travel through state (`feedback: str`) so the next draft can act on it; otherwise you are just rolling the dice again.

### Loops make cost and latency variable

| Aspect | Effect |
|---|---|
| Cost | Each lap costs model calls and tokens; a 5-lap loop costs about 5× one pass |
| Latency | Seconds per lap multiply |
| Testing | More paths: test zero laps, one lap, hitting the cap |
| Quality | Self-critique often helps, but the same model grading itself can approve its own errors; use tests, rules or a different model as checker where you can |

Set the cap from the economics: if a second lap improves quality from 70% to 90% but a third only to 91%, cap at two.

### What belongs in state for loops

- A **counter** (`tries`, `round`)
- The **latest artefact** (draft) and the **latest feedback**
- A **history list** with a reducer if you want to inspect every attempt (`attempts: Annotated[list, operator.add]`)
- A **reason for stopping** (`stopped_by: "score" | "cap"`) so the caller knows whether to trust the result

### Debugging a loop

Stream the run (`stream_mode="updates"`) and read the sequence of node updates: you'll see exactly which lap changed what and why the gate kept going. Typical bugs: the counter incremented in the wrong node (so never reaching the cap), feedback not written to state, a score that can never reach the threshold, or a router that compares a string to an integer.

### Reading the diagram

Three boxes: `START`, `draft` and `check`. **The arrow from `check` back to `draft`, which the picture's line only hints at, is what makes it a loop; the check node produces a score, and the gate function either sends the run round again or lets it leave.** Say which two conditions stopped our `revise` loop from running forever.

### What an interviewer will push on

*"How do you build a loop in LangGraph and keep it safe?"* "Add a conditional edge from a later node back to an earlier one, and make the routing function combine the success condition with a hard cap such as an attempt counter or budget held in state; the recursion limit remains a backstop that raises `GraphRecursionError`, but I want my own cap to end the run gracefully first."

*"What are the risks of self-critique loops?"* "They multiply cost and latency, a model may approve its own mistakes, and without feedback passing through state a retry is just another dice roll; I use objective checkers where possible, cap rounds from the marginal gain, and record why the loop stopped."

> **New words**
> - **Cycle / loop:** an edge back to an earlier node.
> - **Stopping rule:** the condition that ends the loop.
> - **Attempt counter:** a number in state limiting laps.
> - **Recursion limit:** LangGraph's cap on steps per run.
> - **`GraphRecursionError`:** raised when the cap is reached.
> - **Gate:** a router that decides repeat or finish.
> - **Self-critique:** the model checking its own output.
> - **Feedback (in state):** the checker's notes for the next lap.

### Check yourself

**1. Why combine a quality condition with `tries < 5`?**
The quality condition may never be met; the counter guarantees the loop ends.

**2. What does the recursion limit do?**
Raises `GraphRecursionError` when a run takes too many steps without stopping.

## 3
### Fan out: `Send`

The caption: *"`[Send("work", {"item": i}) for i in items]`"*. The picture's last box: `END`.

### When the number of tasks isn't known in advance

A teacher hands out **one worksheet per student**: 28 students today, 31 tomorrow. She doesn't write 28 separate instructions; she says "everyone, do this sheet" and collects the answers. In a graph, "process each document" or "check each claim" has the same shape: the **number of parallel tasks depends on the data**, so you can't draw one edge per task in advance. `Send` creates a task per item at run time, **fan-out**, and a reducer collects the results, **fan-in**.

```python
import operator
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

class Work(TypedDict):
    items: list[str]
    done: Annotated[list[str], operator.add]

def fan(s: Work):
    return [Send("shout", {"item": i}) for i in s["items"]]      # one task per item

g = StateGraph(Work)
g.add_node("shout", lambda s: {"done": [s["item"].upper()]})     # the worker sees ITS OWN small input
g.add_conditional_edges(START, fan, ["shout"])
g.add_edge("shout", END)

print(g.compile().invoke({"items": ["a", "b", "c"], "done": []}))
# {'items': ['a', 'b', 'c'], 'done': ['A', 'B', 'C']}
```

What happens:

1. The conditional edge function `fan` returns **a list of `Send` objects**. Each `Send(node_name, payload)` says "run this node with this payload"
2. LangGraph launches the `shout` node **three times in parallel**, each with `{"item": ...}` as its input. The payload is **not** the graph state; it is whatever small dictionary you build for that task
3. Each task returns `{"done": [...]}`; the **reducer** (`operator.add`) merges the three lists into one `done` list
4. When all three have finished, the run continues to END

Because the workers run concurrently (threads, or asyncio for async nodes), N slow I/O tasks (model calls) take about the time of one, subject to rate limits. This is **map-reduce**: map a function over items, reduce the results.

### The reducer is essential

All workers write the same key (`done`). With no reducer you'd get `InvalidUpdateError`; with `operator.add` you get the combined list. **Order**: results appear in the order the tasks complete or are scheduled, so don't depend on it, and carry an id with each result (`{"id": i, "summary": ...}`) if you need to match results to inputs.

### Reduce step: combine the results

After fan-out, add an ordinary node that waits for all the workers and combines their output:

```python
def combine(s: Work):
    return {"done": [f"TOTAL:{len(s['done'])}"]}

g = StateGraph(Work)
g.add_node("shout", lambda s: {"done": [s["item"].upper()]})
g.add_node("combine", combine)
g.add_conditional_edges(START, fan, ["shout"])
g.add_edge("shout", "combine")            # a join: runs once, after ALL shout tasks have finished
g.add_edge("combine", END)

print(g.compile().invoke({"items": ["a", "b", "c"], "done": []}))
# {'items': ['a', 'b', 'c'], 'done': ['A', 'B', 'C', 'TOTAL:3']}
```

The edge from `shout` to `combine` is a **join**: `combine` runs once, when every dispatched task has completed. (With an empty `items` list, nothing is dispatched; the run finishes with the state unchanged: `{'items': [], 'done': []}`; design for the empty case.)

### Realistic uses

| Task | Fan-out over | Worker | Combine |
|---|---|---|---|
| Summarise a long report | Sections | Model summarises one section | Merge summaries into a final one |
| Check claims | Claims in a draft | Search and judge one claim | Collect verdicts |
| Research | Sub-questions | A mini-agent per question | Synthesise findings |
| Extract from many files | Files | Extract one file | Concatenate rows |
| Evaluate | Test cases | Run and grade one case | Aggregate scores |

### Static parallel branches (when you know the tasks)

If the parallel jobs are fixed and known, no `Send` is needed: draw several normal edges out of one node and into another. Three edges from START to `w1`, `w2`, `w3`, each also leading to `join`, produced `{'out': ['w1', 'w2', 'w3', 'joined']}`: all three workers ran in the same step and `join` waited for them. Use `Send` when the *count or inputs* depend on the data.

### Limits and cost

Fan-out multiplies cost and load: 200 items means 200 model calls at once.

| Concern | Control |
|---|---|
| Provider rate limits | `max_concurrency` in the run config (`{"max_concurrency": 5}`), or a semaphore inside async nodes (the asyncio lesson) |
| Runaway fan-out | Cap the number of items (`items[:50]`), summarise first, or process in batches |
| One task failing | Catch errors inside the worker and return an error entry so one failure doesn't discard the other 199 results |
| Memory | Each task's payload and result lives in state; keep results compact |
| Budget | Count tokens per task and stop early |

### Putting routing, loops and fan-out together

A real research graph combines all three ideas: **plan** (a node produces sub-questions) → **fan out** (`Send` one worker per question) → **combine** (merge findings) → **check** (does this answer the question?) → **conditional edge**: if gaps remain and the round cap isn't reached, loop back to plan with the gaps; else END. Every concept in this lesson is one box of that diagram, and each is individually testable.

### Reading the diagram

Four boxes: `START`, `draft`, `check` and `END`, in a line. **Read the line as the skeleton of a larger flow: a draft and its check can each be expanded into many parallel workers with `Send`, with the results gathered by a reducer before the flow moves on to its end.** Say what `Send("work", {"item": i})` creates, and what collects the results.

### What an interviewer will push on

*"How do you run a variable number of parallel tasks in LangGraph?"* "A conditional edge returns a list of `Send(node, payload)` objects, one per item; LangGraph runs the node once per Send in parallel with that payload as its input, each returns updates, and a reducer on the shared key merges them before the next join node runs; it's map-reduce."

*"What do you watch out for with fan-out?"* "Cost and rate limits multiply with the number of tasks, so I cap concurrency and items; result order isn't guaranteed so I carry ids; a failing worker should return an error entry instead of sinking the run; and I handle the empty-list case."

> **New words**
> - **`Send(node, payload)`:** dispatches one task to a node with its own input.
> - **Fan-out / fan-in:** spread work out / gather results.
> - **Map-reduce:** apply a function to items, then combine.
> - **Join:** a node that waits for all parallel branches.
> - **Payload:** the small dict a `Send` task receives.
> - **`max_concurrency`:** cap on simultaneous tasks.
> - **Static branches:** parallel edges known in advance.
> - **Orchestrator–worker:** a planner node spawning worker tasks.

### Check yourself

**1. Why must the key the workers write have a reducer?**
Several tasks write it in the same step, and a reducer defines how to combine their results.

**2. What does the graph do for `items: []`?**
Dispatches no tasks and finishes with the state unchanged.
