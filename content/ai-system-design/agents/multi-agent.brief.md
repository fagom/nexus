### What this is about
For a big task, one model can plan, several workers can each handle a part at the same time, and a writer combines the notes. The hard part is that one worker failing must not lose the rest.

### What you need to know
- `await model.ainvoke(text)` calls a model without blocking; `.content` is the text.
- `asyncio.gather(..., return_exceptions=True)` runs calls together and hands back errors instead of raising.
- `asyncio.Semaphore(limit)` caps how many run at once.
- `asyncio.wait_for(call, timeout)` abandons a slow one.

### What you'll do
Run the first cell to try an async call. Then do both tasks (top-level `await` works here).

## Task 1
Write `async orchestrate(planner, worker, writer, goal)`.
1. The planner's reply has one subtask per line (skip blank lines).
2. Run the worker on all subtasks **concurrently**.
3. Give the writer the goal and all notes, in subtask order.

A failed subtask contributes `"(failed: <subtask>)"`. Return the writer's text.

## Task 2
A new version: `async orchestrate(tasks, worker, limit, timeout)`, where `worker(task)` is an async function.

**Return** `(results, failed)`: a dictionary of successful results by task, and a sorted list of tasks that raised or took longer than `timeout` seconds. Never run more than `limit` at once.
