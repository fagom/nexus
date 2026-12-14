### What this is about
Graphs can branch, fan out and loop. A loop that revises until good enough is common, and it must always have a way to stop.

### What you need to know
- `add_conditional_edges(node, function, targets)`: the function returns the next node or `END`.
- `Send(node, input)` starts one copy of a node per item.
- Stop on success, on a try limit, and when nothing changes.

### What you'll do
Run the first cell to see a fan-out. Then do both tasks.

## Task 1
State has `text` and `tries`. Build `app` with a node `revise` that adds `"!"` to the text and 1 to `tries`. Run it at least once, and again while the text has fewer than 3 `"!"` **and** `tries < 5`.

## Task 2
Write `refine(write, check, max_attempts=4)` in plain Python. `write(problems)` returns a draft (first with `[]`), `check(draft)` returns problems.

Stop when there are none, after `max_attempts`, or when a draft has been seen before. **Return** `(draft, problems, attempts)`.
