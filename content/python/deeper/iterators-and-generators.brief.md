### What this is about
A **generator** produces values one at a time, only when asked. That lets you process endless or huge streams in little memory.

### What you need to know
- A function with `yield` is a generator; `yield from` passes on another sequence.
- Nothing runs until a value is requested.
- `deque(maxlen=k)` keeps a sliding window.
- Paged APIs return a **cursor** pointing at the next page; a buggy one can repeat for ever.

### What you'll do
Run the first cells and watch when "producing" is printed. Then do both tasks.

## Task 1
Write `moving_average(values, k)`: once `k` values have arrived, yield the average of the latest `k` after each new one. It must work on an endless input.

**Example:** `[1, 2, 3, 4]`, `k=2` gives 1.5, 2.5, 3.5.

## Task 2
Write `items(fetch, max_pages=100)`, where `fetch(cursor)` returns `(rows, next_cursor)`; start with `None` and stop when the next cursor is `None`.
- Fetch a page only when its items are needed.
- Raise `RuntimeError` if a cursor repeats or more than `max_pages` would be needed.
