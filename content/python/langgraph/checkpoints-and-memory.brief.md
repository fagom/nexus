### What this is about
A **checkpointer** saves a graph's state after each step under a **thread id**, which gives conversations memory. Whoever knows the id can read it, unless you check.

### What you need to know
- Pass `{"configurable": {"thread_id": "..."}}` to `invoke`.
- `app.get_state(config).values` returns what is saved.
- Different threads never share messages.
- A thread needs an **owner**.

### What you'll do
Run the first cell: the second reply shows it remembered. Then do both tasks.

## Task 1
Write `say(app, thread, text)`, returning the reply to one user message on that thread, and `turns(app, thread)`, the number of human messages saved (0 for a new thread).

## Task 2
Write the class `Store` with `append(user, thread, message)` and `history(user, thread)`.
- The first user to write a thread owns it.
- Anyone else reading or writing it gets `PermissionError`.
- `history` returns a **copy** of at most the last 50 messages (empty for a new thread).
