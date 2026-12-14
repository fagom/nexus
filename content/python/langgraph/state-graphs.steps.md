## 1
`class State(TypedDict): question: str; notes: list[str]; answer: str` declares what flows through the graph. Every node reads from it and writes to it, which makes the data visible instead of hidden in local variables. Keep it small, since it is saved at every step when checkpointing.

## 2
A node is a function taking the state and returning a partial update, such as `{"answer": text}`. Returning only changed keys avoids overwriting others. Edges from `START` to nodes and on to `END` give the order, and `compile()` checks the structure before running.

## 3
By default a new value replaces the old one. Annotating `notes` with `operator.add` makes updates append, which is essential when two nodes run in parallel and both write. Without a reducer that case raises an error. For chat history use `add_messages`, which also handles edits by ID.
