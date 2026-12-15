### What this is about
On long tasks an agent keeps a **to-do list**, which keeps it on track and shows you where it is. A list is only useful if it stays honest.

### What you need to know
- `TodoListMiddleware` adds a `write_todos` tool; the list ends up in `state["todos"]`.
- Each item is `{"content", "status"}`: `pending`, `in_progress` or `completed`.
- A final "done!" with open items is not done.
- A model can quietly delete work it did not do, or un-complete it.

### What you'll do
Run the first cell: a scripted agent that stops with an item unfinished. Then do both tasks.

## Task 1
Write `open_items(state)`: contents of todos not completed (empty if there are none).

Write `answer(state)`: the last message's content, or `"unfinished: a, b"` if items are open.

## Task 2
Write `update(plan, new)`: return `new` if all these hold, otherwise raise `ValueError`:
- every status is valid
- at most one item is `"in_progress"`
- every completed item of `plan` is still there and completed
