### What this is about
Agent runs are long, and the machine running one can die part way. Restarting must continue where it stopped, and must never charge a customer twice.

### What you need to know
- An **event log** records each completed step's result under a **key**.
- On restart, **replay**: use recorded results instead of calling again.
- A step marked started but not finished is **unknown**: the action may or may not have happened, so don't repeat it blindly.
- Tools that are safe to repeat are **idempotent**.

### What you'll do
Run the first cell for a `charge` tool with a visible side effect. Then do both tasks.

## Task 1
Write `run(steps, log, crash_after=None)`, steps being `(key, function, argument)`.
- Use `log[key]` if present; otherwise call the function and record the result.
- After executing `crash_after` **new** steps, raise `RuntimeError` before the next new one.
- Return all results in order.

## Task 2
Write `run(steps, journal, effects=None)`, steps being `(id, fn)`.
- `"done"`: reuse its `"result"`.
- `"started"`: raise `RuntimeError` with the id in the message.
- New: set `{"state": "started"}`, call `fn()`, then set `{"state": "done", "result": ...}`.

**Return** `{id: result}`.
