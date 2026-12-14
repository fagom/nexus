## Parameters in full

A signature can separate positional-only parameters (before `/`), ordinary ones, and keyword-only ones (after `*`). Positional-only lets you rename a parameter later without breaking callers. Keyword-only makes call sites self-describing, which matters for booleans and numbers: `send(msg, retry=False)` reads, `send(msg, False)` does not. `*args` and `**kwargs` collect the rest, which is useful for wrappers and a poor substitute for a clear signature elsewhere.

## Defaults are evaluated once

A default value is computed when the function is defined, not on each call. A mutable default such as `items=[]` is therefore one list shared by every call that omits the argument. Use `None` and create the object inside. The same rule means `when=datetime.now()` freezes the time of import.

## Scope

Names are looked up in local, enclosing, global and built-in scope. Assigning to a name anywhere in a function makes it local for the whole function, which is why reading it before the assignment raises `UnboundLocalError`. A closure keeps the variable alive, not a snapshot of its value, so functions created in a loop all see the final value unless you bind it through a default argument or a factory function.

## Designing a function

A good function does one thing at one level of detail, takes what it needs as arguments and returns its result. A function that computes and also writes to a database is harder to test than a pure computation called by a thin layer that does the writing. Return one kind of value: a function that returns a list, or `None`, or `False` forces every caller to check all three.

Type hints document intent and let a checker find mistakes before running: `def total(prices: Sequence[Decimal]) -> Decimal`. Accept general types (`Iterable`, `Mapping`) and return concrete ones.

## Worked example: a retry decorator

A function that takes a function and returns one is how Python adds behaviour without editing the original.

```python
import functools, time

def retry(attempts=3, delay=0.2, on=(ConnectionError, TimeoutError), sleep=time.sleep):
    def decorate(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for attempt in range(1, attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except on:
                    if attempt == attempts:
                        raise
                    sleep(delay * 2 ** (attempt - 1))
        return wrapper
    return decorate

@retry(attempts=4)
def fetch_profile(user_id: int) -> dict: ...
```

There are three levels. `retry` receives the settings, `decorate` receives the function, and `wrapper` runs on each call. The inner functions are closures: they keep `attempts`, `delay` and `fn` alive after the outer calls have returned. `functools.wraps` copies the name and docstring, so logs and debuggers still say `fetch_profile`. Only listed exceptions are retried; a `ValueError` from bad input passes straight through, since trying again cannot help. The final failure is re-raised with its original traceback instead of being turned into `None`. Because retried calls can run more than once, this belongs only on operations that are safe to repeat.

## Decisions and trade-offs

- **Function or class?** If there is state that lives across calls, or several functions share the same arguments, a class may be clearer. One method and a constructor is usually a function in disguise.
- **Closure or object?** A closure is compact for a single behaviour. An object exposes its state, which helps debugging and testing.
- **Flags or two functions?** A boolean that changes what the function does is often two functions.
- **Passing dependencies** as arguments (a clock, a client) costs a parameter and buys easy testing.

## How it fails

- The shared mutable default: results accumulate across unrelated requests.
- A function mutates the list it was given, and the caller is surprised much later.
- `except: return None` inside a helper hides real bugs as "no result".
- A recursive function on user-controlled depth raises `RecursionError`.
- A module-level cache with no limit grows for as long as the process lives.

## In production

Validate at the edges and trust inside. A public function, an API handler or a queue consumer should check its inputs and fail with a message that says what was wrong. Internal helpers can then assume well-formed data.

`functools.lru_cache` is a quick win for pure, expensive functions, with three cautions. Arguments must be hashable. The cache is per process, so ten workers have ten caches. On a method it keeps `self` alive, which can leak memory. For data that changes, a cache needs an expiry, which `lru_cache` does not provide.

For anything that calls the network, make the timeout a parameter with a sensible default rather than leaving the library's default, which may be to wait for ever. Make functions that change the outside world safe to call twice where you can, since retries are inevitable.

Keep signatures stable for code other teams import. Add new options as keyword-only with defaults, and warn with `warnings.warn` before removing one, so callers have a release to adapt.

## Interview follow-ups

**How are arguments passed?** By object reference: the function receives the same object. Mutating it is visible to the caller; rebinding the parameter name is not.

A useful habit in review is to ask what a caller must know that the signature does not say: whether the argument is mutated, what is raised, whether it is safe to call twice and whether it blocks.
