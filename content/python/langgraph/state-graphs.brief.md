### What this is about
**LangGraph** describes a program as a graph: nodes are steps, edges say what follows, and a shared **state** carries the data. You build one, then see how parallel nodes' results merge.

### What you need to know
- A node gets the state and returns **only the keys it changes**.
- `Annotated[list, operator.add]` is a **reducer**: new values are appended, not replaced.
- `add_node`, `add_edge(START, ...)`, `compile()`, `invoke()`.
- Two parallel writes to a key without a reducer are an error.

### What you'll do
Run the first cell: a two-node graph. Then do both tasks.

## Task 1
Build `app` over `State` with nodes `redact` then `count`. `redact` replaces every word containing `@` with `[email]` and adds `"redact"` to the log.

## Task 2
Write `merge(state, updates, reducers)`, imitating the framework.
- Return a new state; don't change `state`.
- A key in `reducers` combines old and new with that function.
- Any other key may be written by only one update, else raise `ValueError`.
