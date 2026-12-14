## State and nodes

A graph has a typed state, nodes that read it and return updates, and edges that choose what runs next. A node returns only the keys it changes. By default a new value replaces the old; a reducer such as `Annotated[list, operator.add]` says how to combine.

## Execution

The graph runs in steps. Nodes that are ready in the same step run in parallel and their updates are merged at its end. Two parallel nodes writing the same key without a reducer is an error, which is a useful one.

## Compile

`compile()` checks the structure and returns a runnable with `invoke` and `stream`. The graph itself can be drawn, which makes control flow reviewable.

## Worked example: a small pipeline with a check

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    text: str
    words: int
    verdict: str

def count(state: State):
    return {"words": len(state["text"].split())}

def judge(state: State):
    return {"verdict": "long" if state["words"] > 100 else "short"}

builder = StateGraph(State)
builder.add_node("count", count)
builder.add_node("judge", judge)
builder.add_edge(START, "count")
builder.add_edge("count", "judge")
builder.add_edge("judge", END)
graph = builder.compile()
```

Each node is an ordinary function that can be tested with a dictionary. The graph only describes order. Nothing here needs a model, and the same structure holds when a node calls one.

## Decisions and trade-offs

- **A graph or plain functions?** A straight line of calls needs no graph. It pays off with branches, loops, pauses, persistence or streaming of steps.
- **One big state or small ones?** A large shared state couples every node.
- **Fat or thin nodes?** A checkpoint is taken between steps, so a node is the unit that gets repeated after a failure.

## How it fails

- A list key without a reducer, so each node overwrites the history.
- A node mutating the state in place instead of returning an update.
- A node with side effects re-run on resume.
- Large objects in state, copied into every checkpoint.

## In production

Keep the state small and serialisable, storing references to large data. Version the state: a saved run may resume under newer code, so add fields with defaults rather than renaming. Test nodes individually and the graph end to end with a scripted model, so tests are repeatable.

## Debugging it

A graph is easier to debug than a free loop because each step has a name and a state update. Stream the updates, or inspect the state history if a checkpointer is configured, and find the first node whose output is wrong. Frequent causes are a node that returns the whole state instead of the changed keys, which duplicates list entries under an appending reducer; a key with no reducer that two parallel branches both write; and a typo in a key name that silently leaves the real one untouched.

Print the compiled graph's structure when routing surprises you. An edge you assumed existed may not.

## Testing it

Nodes are functions from state to an update, so most of them can be tested with a plain dictionary and no graph at all. Test reducers on their own, including the parallel case where two updates arrive for one key. Then compile the graph with a scripted model and assert on the sequence of nodes visited for a few representative inputs. That catches wiring mistakes, which unit tests of single nodes cannot.

## Designing the state

State is a public contract between nodes. Keep it small and name keys by meaning. Store identifiers and references instead of large documents, because the state may be saved after every step. Separate what the caller supplies, what is returned and what is only scratch space. Once runs are persisted, renaming or removing a key is a data migration: old threads still hold the old shape, so add new keys with defaults and remove old ones later.

## Interview follow-ups

**Why a graph at all?** Explicit control flow, saved progress between steps, the ability to pause for a person, and parallel branches with defined merging.

**When is it too much?** A straight line of three calls with no resume, no branching and no pause is clearer as three function calls.

## Under load

The state is read and written at every step, so its size sets a floor on latency and storage. A list that only appends will grow without bound in a long thread; trim or summarise it in a node, deliberately. Parallel branches finish in any order, so reducers must not depend on which arrived first. Give external calls inside nodes their own timeouts, and remember that a retried node runs from the beginning: anything it did before failing happens again unless it is idempotent. Keep one node to one job so that a retry repeats as little as possible.

## Check yourself

Draw a graph with two parallel nodes that both add findings, then a third that summarises. Name the state keys, say which need a reducer and why, and say what the third node sees if one of the parallel nodes returns nothing. Then say which node you would give a retry, and whether running it twice is safe.
