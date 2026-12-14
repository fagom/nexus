## Iteration protocol

A `for` loop asks the object for an iterator and calls `next` until `StopIteration`. That is why the same syntax works for a list in memory and for a file of many gigabytes read line by line. Some iterables, such as a list, can be traversed repeatedly. Others, such as a generator, a file object or the result of `zip` and `map`, are used up after one pass.

## Conditions

`and` and `or` stop as soon as the answer is known and return one of their operands, not necessarily a boolean. `user and user.name` is safe when `user` is `None`. Chained comparisons such as `0 <= x < 10` mean what they look like. `any` and `all` over a generator also stop early, so they are both clear and efficient.

The walrus operator `:=` assigns inside an expression. It earns its place when it removes a repeated call, as in reading chunks until empty, and hurts when it hides an assignment in a long condition.

## Structuring branches

Guard clauses handle the exceptional cases first and return, leaving the main path unindented. A long `if`/`elif` chain that maps a value to an action is often clearer as a dictionary of functions. `match` is for taking data apart by shape: a command tuple, a parsed JSON message, or a set of classes. It is not merely a switch: a bare name in a pattern captures anything, so comparing against a constant requires a dotted name such as `Color.RED` or a guard.

## Cost

Loops in Python are interpreted and each step has overhead. The important matter is usually the number of steps, not the syntax. Testing membership in a list inside a loop over another list is quadratic; building a set first makes it linear. Move work that does not change out of the loop, and prefer built-ins such as `sum`, `min` and `collections.Counter`, which run in C.

## Worked example: retrying within a deadline

Polling a job until it finishes needs three exits: success, failure and running out of time.

```python
import random, time

def wait_for(job_id, fetch, *, timeout=60.0, clock=time.monotonic, sleep=time.sleep):
    deadline = clock() + timeout
    delay = 0.5
    while True:
        match fetch(job_id):
            case {"status": "done", "result": result}:
                return result
            case {"status": "failed", "error": reason}:
                raise RuntimeError(reason)
        remaining = deadline - clock()
        if remaining <= 0:
            raise TimeoutError(f"job {job_id} still running after {timeout}s")
        sleep(min(remaining, delay * random.uniform(0.5, 1.5)))
        delay = min(delay * 2, 10)
```

The loop is `while True` because the decision to leave is in the middle, yet it is clearly bounded by the deadline. `time.monotonic` never jumps backwards when the machine's clock is corrected, unlike `time.time`. The delay doubles so a long job is not polled hundreds of times, is capped so a finished job is noticed within seconds, and is randomised so many callers do not poll in step. `match` checks the shape of the reply and extracts the value in one place; a reply in any other shape counts as still running. Passing `clock` and `sleep` as arguments lets a test run the whole timeout path instantly, with a fake clock that the fake sleep advances.

## Decisions and trade-offs

- **Loop, comprehension or built-in?** A built-in states intent, a comprehension builds a collection, and a loop is right when there are side effects or several things to do.
- **`while True` with `break`** is honest when the exit condition is in the middle of the work, such as polling. Always be able to say what bounds it.
- **Early return or single exit?** Early returns reduce nesting. Where cleanup is needed, use `with` or `finally` rather than forcing one exit.
- **Recursion or a stack?** Recursion mirrors tree-shaped data well, but Python has a limited recursion depth and no tail-call elimination. Deep or untrusted input needs an explicit stack.

## How it fails

- Removing items from a list while iterating over it skips elements. Build a new list instead.
- Changing the size of a dictionary during iteration raises `RuntimeError`.
- A generator is consumed once, so a second loop over it silently does nothing.
- A retry loop with no limit and no delay spins a CPU and hammers a failing service.
- `zip` stops at the shortest input and hides a length mismatch; `zip(a, b, strict=True)` raises instead.
- An `if value:` check treats `0`, `""` and empty containers as missing.

## In production

Every loop that waits on something outside the program needs a bound: a maximum number of attempts, a deadline or both, plus a delay that grows. Long-running workers need a way to stop cleanly, so check for a shutdown signal between units of work rather than only at the top of an endless loop.

Batch work against databases and APIs. One query per loop iteration is the most common performance problem in ordinary services, and it is invisible with ten test rows. `itertools.batched`, or slicing into chunks, turns thousands of round trips into a few.

Make long jobs observable and resumable. Report progress at intervals, record where you got to, and make each step safe to repeat, because a job that runs for hours will eventually be interrupted. Handle one bad record by recording it and continuing when that is acceptable, and by stopping when it is not; decide which before it happens.
