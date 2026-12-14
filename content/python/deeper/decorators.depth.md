## What `@` does

`@deco` above `def f` means `f = deco(f)`, executed once when the module is imported. A decorator with arguments is a function returning a decorator, so there are three layers. Stacked decorators apply from the bottom up and run from the top down, so the order of `@retry` and `@timed` decides whether you time one attempt or all of them.

## Preserving identity

Without `functools.wraps`, the wrapped function reports the wrapper's name and docstring, which confuses logs, debuggers and documentation. `ParamSpec` keeps the original signature visible to type checkers.

## Sync and async

A plain wrapper around an `async def` function returns the coroutine before it has run, so timing or catching exceptions measures nothing. Write an `async def` wrapper that awaits it, or check with `inspect.iscoroutinefunction`.

## Writing context managers

A context manager is the block-shaped version of the same idea: setup, guaranteed teardown. With `@contextmanager`, put the `yield` inside `try`/`finally`, or an exception in the block skips the teardown.

## Worked example: timing that cannot lie

```python
import functools, logging, time

log = logging.getLogger(__name__)

def timed(fn):
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        ok = False
        try:
            result = fn(*args, **kwargs)
            ok = True
            return result
        finally:
            log.info("%s ok=%s ms=%.1f", fn.__qualname__, ok, (time.perf_counter() - start) * 1000)
    return wrapper
```

The `finally` records failed calls too, which are often the slow ones. The arguments are deliberately not logged, since they may hold passwords or personal data. `perf_counter` is the clock meant for durations.

## Decisions and trade-offs

- **Decorator or explicit call?** Decorators keep business code clean and hide behaviour from the reader. Anything surprising, such as changing the return value, is better explicit.
- **Where to configure?** Arguments fixed at import time cannot vary per request.
- **Registration decorators** are convenient and make behaviour depend on which modules were imported.

## How it fails

- A cache decorator on a function with side effects or time-dependent results.
- A retry decorator on a non-repeatable operation, charging twice.
- A decorator that catches every exception and returns `None`.
- Retries stacked at several layers, multiplying attempts.

## In production

Cross-cutting concerns such as authorisation, metrics and retries belong in one well-tested place, which decorators provide. Test the decorator separately with a trivial function, and test that one protected function really is protected, because a missing `@requires_login` fails silently. Keep overhead in mind on hot paths, and use `__wrapped__`, set by `wraps`, to reach the original in tests.

## Debugging it

A traceback that shows `wrapper` everywhere, or documentation that lost its name, means `functools.wraps` is missing. A function that suddenly returns `None` has a wrapper that forgot to return the result. If a decorator's effect happens at import time rather than on each call, the work is in the outer function instead of the inner one. With stacked decorators, remember they apply from the bottom up and run from the top down, so the order of caching and permission checks changes meaning.

## Testing it

Test the decorator on a tiny function written for the test: that arguments and return values pass through, that exceptions propagate unchanged, and that the added behaviour happens the expected number of times. For retries, use a fake that fails twice and then succeeds, and patch the sleep so the test is instant.

## When not to decorate

A decorator hides control flow. Logging, timing, caching and retrying fit well because they do not depend on what the function means. Business rules that change behaviour according to arguments are easier to follow as explicit calls. If you find yourself adding many options, a plain helper or class is probably clearer. Caching decorators deserve extra care: arguments must be hashable, results are shared between callers, and a cache keyed without the user can serve one person's data to another.

## Interview follow-ups

**How does a decorator with arguments work?** It is a function that returns a decorator: three layers, configuration, function, call.

**Does the same wrapper work on `async def`?** No. It must be `async` and await the call, or it times and catches nothing.

## Under load

Wrappers add a function call each time, which is irrelevant around network work and measurable around tiny functions in tight loops. Stateful decorators need more thought. A cache, counter or rate limiter lives inside one process, so ten workers have ten of them, and several threads may update the same one at once. Use a lock for shared counters, give caches a maximum size and a lifetime, and move limits that must hold across machines into a shared store. Retries multiply: three layers that each try three times can turn one request into twenty-seven calls.

## Check yourself

Write, without looking, a decorator that logs how long a call took even when it raises. You need `functools.wraps`, a `try` with `finally`, a monotonic clock and a `return` of the wrapped result. Then say what changes for a coroutine, and what happens if the same function is decorated twice. Finally, decide whether a reader of the decorated function would be surprised by anything it does. If so, make it an explicit call.

A second exercise: add a `max_size` to a caching decorator and describe which entry is removed first, and why that choice suits your callers.
