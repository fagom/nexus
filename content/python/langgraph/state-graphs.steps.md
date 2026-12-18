## 1
### State: a typed dict

Picture a **government office file** that travels from desk to desk: the clerk logs the application, the inspector checks the documents, the officer signs. The file is one shared object: a cover sheet with labelled boxes ("applicant", "documents checked", "decision", "remarks"). Each desk reads the sheet, writes in only *its own* boxes, and sends the file on. Nobody keeps a private copy, and the order in which desks see it is drawn on a chart on the wall. **LangGraph** is a library for building exactly this: a **graph** where the file is the **state**, each desk is a **node**, and the chart is the set of **edges**. It exists because LLM applications outgrow straight pipelines: they need to loop, branch, remember, pause for a person and recover from failure, and LangGraph gives all of that a clear structure.

The caption: *"Everything the graph knows."* The picture shows one box: `START`, where a run begins.

### Why not just write functions?

You could chain Python functions yourself. A graph earns its keep when:

| Need | What the graph provides |
|---|---|
| Steps depend on earlier results | Conditional edges (next lesson) |
| Repeat until good enough | Cycles with stop rules |
| The conversation must survive a restart | **Checkpoints**: state saved after each step |
| A person must approve | **Interrupts** that pause and resume |
| Show progress as it runs | **Streaming** of node updates |
| Test and trace each step | Named nodes, each visible in traces |

The LangChain agent from the previous module is itself a LangGraph graph with a model node and a tools node.

### State is the shared notebook

The state is a typed Python dictionary. You declare its shape once, using `TypedDict` (from the typing lesson):

```python
import operator
from typing import Annotated, TypedDict

class State(TypedDict):
    text: str
    log: Annotated[list[str], operator.add]
```

Two keys: `text` (the thing being processed) and `log` (a running list of what happened). Every node receives the **whole current state** as its input and every node's result is merged back into it. Think of the state as the **only way nodes communicate**: a node never calls another node, it writes into the shared state and the next node reads it. That discipline is what makes graphs easy to trace, save and resume: *to save a run you just save the state.*

What belongs in state:

| Put in state | Keep out of state |
|---|---|
| Inputs, intermediate results, the answer, counters (`tries`), the message history | Database connections, API clients, big binary files (pass ids), secrets |
| Anything a later node or a human reviewer needs to see | Things that can't be saved (open sockets, locks) |

Because checkpoints store the state, **it must be serialisable** (strings, numbers, lists, dicts, messages) and should stay reasonably small.

### Other ways to declare state

| Style | Use |
|---|---|
| `TypedDict` | The common default: light, with type hints |
| `dataclass` | Attribute access (`s.text`) with defaults |
| **Pydantic `BaseModel`** | Validation of values on entry (a bad type raises) |
| `MessagesState` | A ready-made state with one key, `messages`, a list of chat messages that **appends** new ones |

```python
from langgraph.graph import MessagesState   # equivalent to a State with: messages: Annotated[list[AnyMessage], add_messages]
```

For chat agents, `MessagesState` (or a subclass adding more keys) is the usual choice.

### Input, output and private state

A graph can have a wider internal state than its public interface (`input_schema`, `output_schema` arguments of `StateGraph`), so callers supply and receive only what they should, while internal scratch keys stay hidden. Start simple with one state class; split later if the interface needs to be narrower.

### Reading the diagram

One box: `START`. **Every run begins at the special START marker with the initial state you pass to `invoke`; nothing exists in the graph except that state and the structure around it.** Say why nodes never call each other directly, and what you must be able to do with every value you put in state.

### What an interviewer will push on

*"What is state in LangGraph?"* "A typed, shared data structure, a TypedDict, dataclass or Pydantic model, that every node reads and writes; nodes communicate only through it, which makes runs traceable and lets checkpointers persist and resume a run by saving the state."

*"What should and shouldn't go in state?"* "Inputs, intermediate results, counters and messages that later steps or reviewers need go in; clients, connections and secrets stay out, and values must be serialisable and reasonably small because checkpoints store them."

> **New words**
> - **LangGraph:** a library for stateful, multi-step LLM workflows as graphs.
> - **State:** the shared data every node reads and writes.
> - **Node:** a function that does one step.
> - **Edge:** a connection saying what runs next.
> - **`START` / `END`:** the entry and exit markers.
> - **`TypedDict`:** a dict with declared key types.
> - **`MessagesState`:** a ready-made chat-message state.
> - **Serialisable:** can be saved as data.

### Check yourself

**1. How do nodes in a LangGraph communicate?**
Only through the shared state: each reads it and writes updates into it.

**2. Why keep database connections out of the state?**
State is saved by checkpoints and must be serialisable; connections can't be.

## 2
### Nodes: functions

The caption: *"Each returns only the keys it changes."* The picture adds `node A` and `node B`: `START → node A → node B`.

### A node is a function from state to updates

```python
def clean(s: State):
    return {"text": s["text"].strip().lower(), "log": ["clean"]}

def count(s: State):
    return {"log": [f"words={len(s['text'].split())}"]}
```

A node:

1. **Receives** the current state (`s`)
2. **Does its work** (any Python: call a model, a tool, a database)
3. **Returns a dictionary of only the keys it wants to change**

It does **not** return the whole state and does not modify `s` in place. Returning only changes keeps nodes small, makes it obvious what each step does, and lets LangGraph merge results from several nodes safely.

### Wiring the graph

```python
from langgraph.graph import StateGraph, START, END

g = StateGraph(State)                 # tell it the shape of the state
g.add_node("clean", clean)            # name -> function
g.add_node("count", count)
g.add_edge(START, "clean")            # run clean first
g.add_edge("clean", "count")          # then count
g.add_edge("count", END)              # then finish

app = g.compile()                     # check the structure and freeze it into a runnable
print(app.invoke({"text": "  Hello Graph World ", "log": []}))
# {'text': 'hello graph world', 'log': ['clean', 'words=3']}
```

The sequence of events, with the state after each step:

| Step | Node | Returned | State afterwards |
|---|---|---|---|
| 0 | (input) | | `text="  Hello Graph World "`, `log=[]` |
| 1 | `clean` | `{"text": "hello graph world", "log": ["clean"]}` | `text="hello graph world"`, `log=["clean"]` |
| 2 | `count` | `{"log": ["words=3"]}` | `text="hello graph world"` (**unchanged**), `log=["clean", "words=3"]` |

Notice what step 2 shows: `count` returned only `log`, so `text` carried over untouched. And notice `log` *grew* rather than being replaced: that is the work of a **reducer**, the subject of step 3. `compile()` is where mistakes show up early: an edge to a node that doesn't exist raises `ValueError: Found edge ending at unknown node 'nope'` before any run.

### Rules of thumb for writing nodes

1. **One job per node**: "retrieve", "grade", "write", "send". Small nodes are easy to test, trace, retry and reuse
2. **Return only changes.** Unchanged keys are preserved automatically
3. **Keep nodes mostly pure**: result depends on the state, not hidden globals. Side effects (sending mail) belong in nodes designed for it, ideally after an approval
4. **Be careful with side effects that can repeat.** Nodes can be re-run after a failure or after a resume (the human-in-the-loop lesson); make them **idempotent** where you can
5. **Name nodes clearly**: the names appear in traces, streams, errors and diagrams
6. **Test each node as a plain function** (`clean({"text": " A ", "log": []})`), no graph needed

Nodes can be `async def` too, and can take extra parameters such as a `config` or a `store` (runtime services) in addition to the state.

### Nodes that call models

```python
def answer(s: MessagesState):
    reply = model.invoke(s["messages"])
    return {"messages": [reply]}
```

Returns a list with the one new message; the `messages` reducer **appends** it (step 3). The node never needs to know the history was stored, trimmed or resumed.

### Edges: what runs next

| Kind | Code | Meaning |
|---|---|---|
| **Normal edge** | `g.add_edge("a", "b")` | After `a`, always run `b` |
| **Entry** | `g.add_edge(START, "a")` | Begin at `a` |
| **Exit** | `g.add_edge("b", END)` | Finish after `b` |
| **Conditional edge** | `g.add_conditional_edges("a", route)` | A function decides the next node (next lesson) |
| **Command / Send** | A node returns `Command(goto=...)` or `Send(...)` | Dynamic routing and fan-out (next lesson) |

Several normal edges *out of* one node, or several edges *into* one, create **parallel branches** and **joins**: a node with two incoming edges waits for both branches to finish. Each "superstep" runs all the nodes that are ready at the same time; their updates are merged together, which is why you need reducers when two parallel nodes write the same key.

### Seeing the graph

```python
print(app.get_graph().draw_mermaid())
# graph TD;
#   __start__ --> clean;
#   clean --> count;
#   count --> __end__;
```

`draw_mermaid()` prints a text diagram you can paste into any Mermaid viewer (and PNG rendering is available with extra packages). Looking at the drawn graph is the quickest way to spot a wrong edge. The LangGraph Studio tool visualises runs live.

### Running it

| Method | Does |
|---|---|
| `app.invoke(input)` | Run to the end, return the final state |
| `app.stream(input, stream_mode=...)` | Yield progress as the run proceeds (the streaming lesson) |
| `app.ainvoke`, `app.astream` | Async versions |
| `app.batch([...])` | Many inputs |
| `app.get_state(config)` | The saved state, with a checkpointer (the checkpoints lesson) |

`app` is a **Runnable**, so everything from the LangChain module (batch, retries, tracing, use as a tool) applies; it can even be used as a node inside another graph (the subgraphs lesson).

### Reading the diagram

Three boxes: `START`, `node A` and `node B`, in a line. **The state enters at the start, node A reads it and returns a few changed keys, and node B receives the merged result; the arrows are the only ordering there is.** Say what `count` returned in our run, and why `text` was still available afterwards.

### What an interviewer will push on

*"What does a node return?"* "A dictionary containing only the state keys it wants to update; LangGraph merges that into the shared state, applying each key's reducer, and unchanged keys are left as they are, so nodes stay small and independent."

*"What does `compile()` do?"* "It validates the graph structure, for example edges to unknown nodes or missing entry points, and produces an executable Runnable that can also take a checkpointer, store and interrupt settings."

> **New words**
> - **Node function:** takes state, returns updates.
> - **`add_node` / `add_edge`:** register a step / connect steps.
> - **`compile()`:** validate and build the runnable graph.
> - **Superstep:** a round in which all ready nodes run.
> - **Join:** a node waiting for several incoming branches.
> - **Idempotent:** safe to run twice.
> - **Mermaid:** a text format for diagrams.
> - **`invoke`:** run the graph to completion.

### Check yourself

**1. What happens to a state key a node does not return?**
It keeps its current value.

**2. When does an edge to a missing node name fail?**
At `compile()`, before any run.

## 3
### Reducers: merging

The caption: *"`Annotated[list, operator.add]` appends instead of replacing."* The picture's last box: `END`.

### What happens when two writes meet?

By default, when a node returns a value for a key, **the new value replaces the old one**. For a single number or string that's what you want. But two situations make replacement wrong:

1. **A growing record** (a log, a list of messages, accumulated results): each node wants to *add*, not wipe out what came before
2. **Parallel nodes writing the same key** in the same step: two replacements at once are ambiguous

Compare, using a list:

```python
class S2(TypedDict):
    n: int
    items: list[str]          # no reducer: replace

# node a returns {"items": ["a"]}, then node b returns {"items": ["b"]}
# final state: items == ["b"]      "a" was overwritten
```

A **reducer** is the merge rule for a key: a function `(old, new) → merged`. You attach it with `Annotated`:

```python
import operator
from typing import Annotated, TypedDict

class State(TypedDict):
    text: str                                # replace (default)
    log: Annotated[list[str], operator.add]  # append: old + new
```

`operator.add` on two lists concatenates them, so each node returns a *small list of just its entries* and LangGraph appends it to the log: `["clean"]` then `["words=3"]` gives `["clean", "words=3"]`. That is exactly the log we saw in step 2.

### Replace versus append, side by side

| Key declaration | Node A returns | Node B returns | Final value |
|---|---|---|---|
| `items: list[str]` | `{"items": ["a"]}` | `{"items": ["b"]}` | `["b"]` |
| `items: Annotated[list[str], operator.add]` | `{"items": ["a"]}` | `{"items": ["b"]}` | `["a", "b"]` |
| `best: Annotated[int, max_reducer]` | `{"best": 5}` | `{"best": 3}` | `5` |

### Parallel branches need reducers

Run three nodes at the same time from START, all joining into one:

```python
class S3(TypedDict):
    log: Annotated[list[str], operator.add]

# START → a, b (in parallel) → c
```

With the reducer, the result is `{'log': ['a', 'b', 'c']}`: both branch entries are merged, then `c` appends its own. Without a reducer on a key that two parallel nodes both write, LangGraph refuses:

```python
class S4(TypedDict):
    x: int
# nodes a and b both return {"x": ...} in the same step
# InvalidUpdateError: At key 'x': Can receive only one value per step. Use an Annotated key to handle multiple values.
```

The error is deliberate: silently picking a winner would give a different answer on different runs. The remedy is a reducer that says how to combine them.

### Writing your own reducer

Any function of two arguments works:

```python
def keep_max(old: int, new: int) -> int:
    return max(old, new)

class S5(TypedDict):
    best: Annotated[int, keep_max]
```

With one node returning 5 and another 3 in parallel, starting from 1, the final `best` is 5. Useful reducers: keep the maximum score, merge dictionaries (`{**old, **new}`), union of sets, deduplicate by id, keep the latest non-empty value, or sum a counter.

Two rules for reducers: they must be **deterministic and order-insensitive** where parallel branches write (the same inputs in any order should give the same result), and they should be **cheap**, since they run on every update.

### `add_messages`: the chat reducer

For conversation history the right merge is neither "replace" nor plain list addition: new messages should be appended, but a message **with an existing id should replace** the old one (to edit or correct it), and plain tuples or dicts should be converted to message objects. That is `add_messages`, and it's what `MessagesState` uses:

```python
from langgraph.graph.message import add_messages

print(add_messages([("user", "hi")], [("ai", "yo")]))
# [HumanMessage(content='hi', ...), AIMessage(content='yo', ...)]    ids are added automatically

merged = add_messages([{"role": "user", "content": "hi", "id": "1"}],
                      [{"role": "user", "content": "edited", "id": "1"}])
print([m.content for m in merged])         # ['edited']   same id: replaced, not appended
```

This id-based replace is what lets a node *edit or delete* a message (for trimming, or a human correcting the draft) with `RemoveMessage`, while ordinary nodes just return `{"messages": [new_message]}`.

### Reducer or overwrite: how to decide

| The key holds | Choose |
|---|---|
| A single current value (status, current draft, route decision) | Replace (no reducer) |
| An append-only record (log, messages, collected results) | `operator.add` or `add_messages` |
| Results from parallel branches or fan-out workers | A reducer that merges, usually list-append |
| A counter or score combined from branches | A custom reducer (sum, max) |

### A complete run, traced

```python
class State(TypedDict):
    text: str
    log: Annotated[list[str], operator.add]

g = StateGraph(State)
g.add_node("clean", clean)
g.add_node("count", count)
g.add_edge(START, "clean"); g.add_edge("clean", "count"); g.add_edge("count", END)
app = g.compile()

print(app.invoke({"text": "  Hello Graph World ", "log": []}))
# {'text': 'hello graph world', 'log': ['clean', 'words=3']}

for update in app.stream({"text": "A B", "log": []}, stream_mode="updates"):
    print(update)
# {'clean': {'text': 'a b', 'log': ['clean']}}
# {'count': {'log': ['words=2']}}
```

The `updates` stream shows **exactly what each node returned** (not the merged state), which makes the reducer visible: `count` returned just `['words=2']`, and the final state's `log` had `['clean', 'words=2']`.

A tip on **initial values**: a key with a reducer needs a starting value in your input (here `"log": []`), or the reducer has nothing to add to; defaults can be handled by writing `s.get("log", [])` in nodes or by structuring inputs carefully.

### Pitfalls

| Pitfall | Effect |
|---|---|
| Returning the *whole* list from a node when the key has an append reducer | Duplicates: the old items are added again |
| No reducer on a key written by parallel nodes | `InvalidUpdateError` |
| Mutating `s["log"].append(...)` inside a node | Changes not tracked or saved; always return updates |
| Huge lists that grow forever | State and checkpoints bloat; trim or summarise messages (the memory lesson) |
| Reducers with side effects | Non-deterministic behaviour on replay |

### The whole answer, in one minute

> "A LangGraph graph is a set of nodes, functions that take the shared typed state and return a dict of only the keys they change, connected by edges from START to END, and `compile()` validates it into a runnable with `invoke`, `stream` and async versions. The state is the only channel between nodes, so it must be serialisable, which is what lets checkpoints save and resume runs. By default a returned key replaces the old value, so for growing records or parallel branches I attach a reducer with `Annotated`, such as `operator.add` for lists, a custom function like max, or `add_messages` for chats, which appends and replaces by message id; without one, two parallel writes to a key raise `InvalidUpdateError`. I keep nodes small, return only changes, never mutate state in place, and test nodes as plain functions."

### Reading the diagram

Four boxes: `START`, `node A`, `node B` and `END`. **Each arrow carries the state forward, and at each node the returned keys are merged by their reducers, so the final box holds the replaced values and the accumulated lists together.** Say what the `log` key looks like after a node returning `["a"]` followed by one returning `["b"]`, with and without `operator.add`.

### What an interviewer will push on

*"What is a reducer in LangGraph?"* "A function that defines how a node's update is merged into a state key, given the old and new values; by default a key is overwritten, and `Annotated[list, operator.add]` makes it append, which is essential for logs, message history and results written by parallel branches."

*"Why does LangGraph raise an error when two parallel nodes write the same key?"* "Because without a merge rule the outcome would depend on arbitrary ordering; it forces me to attach a reducer that states how to combine the values, which keeps runs deterministic."

> **New words**
> - **Reducer:** the merge rule for a state key.
> - **`Annotated`:** attaches metadata, here a reducer, to a type.
> - **`operator.add`:** concatenates lists (or adds numbers).
> - **`add_messages`:** appends chat messages, replacing same-id ones.
> - **`InvalidUpdateError`:** raised on unmergeable parallel writes.
> - **`RemoveMessage`:** deletes a message by id.
> - **Update stream:** each node's returned dict.
> - **Deterministic:** the same inputs give the same output.

### Check yourself

**1. With no reducer, what is `items` after nodes return `["a"]` then `["b"]`?**
`["b"]`; the later value replaces the earlier one.

**2. Which state keys most need a reducer?**
Appended records such as logs and messages, and any key two parallel nodes write.
