## 1
Calling `interrupt({"action": "refund", "amount": 900})` inside a node pauses the run and surfaces that value to your application. It requires a checkpointer and a thread ID. Use it before anything irreversible: payments, messages, deletions.

## 2
Nothing stays running while waiting, because the state is in the checkpoint store. The process can restart and the person can answer tomorrow. Show them exactly what will happen, with the real arguments, and record who approved it and when.

## 3
Invoke the graph again with `Command(resume="approve")` and the same thread ID. The node runs again from its start, and this time `interrupt` returns the value. So code before the interrupt runs twice; keep side effects after it or make them idempotent.
