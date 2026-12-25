---
title: Gift wrapping for functions
level: intermediate
minutes: 11
summary: "Measure time, retry, check rights. The same thing before and after many functions, without touching a single one of them. The @ looks like magic and is a function with an ordinary function inside."
outcomes:
  - Explain what the @ line really does
  - Write a decorator that doesn't break anything
  - Write one with arguments
  - Do the same for a block, with a context manager
key_points:
  - "@d above f means f = d(f). Nothing more."
  - Pass on *args and **kwargs, return the result, use functools.wraps.
  - With arguments there are three levels. The outermost takes the settings.
  - With contextmanager, before and after are separated by a yield in a try/finally.
references:
  - {kind: docs, title: "functools", url: "https://docs.python.org/3/library/functools.html", source: Python, minutes: 12, why: "wraps, cache, lru_cache, partial. The ones you use most often."}
  - {kind: docs, title: "contextlib", url: "https://docs.python.org/3/library/contextlib.html", source: Python, minutes: 10, why: "contextmanager, suppress, and how to build with blocks."}
  - {kind: docs, title: "PEP 318: Decorators for Functions and Methods", url: "https://peps.python.org/pep-0318/", source: Python, minutes: 15, why: "Why the @ exists. Short examples at the end."}
interview:
  - q: Write a retry decorator. What do you watch out for?
    level: intermediate
    a: "Three levels, the outer one takes number and waiting time, the middle one the function, the inner one does the work. I only catch the errors for which a retry makes sense, such as timeouts, not everything. Between attempts a growing pause with some randomness, so that not all clients come back at the same moment. On the last attempt I let the original error through. And I think about whether the function may be repeated at all, since a payment without an idempotency key may not."
  - q: What does functools.wraps do?
    level: intermediate
    a: "It copies the name, docstring and annotations of the original function onto the wrapper, and stores the original in __wrapped__. Without it, all decorated functions are called wrapper in tracebacks and logs, help shows nothing, and frameworks that read the signature, such as FastAPI or the tool decorators for LLMs, see the wrong parameters."
---
You wrap a present. The present stays exactly what it was. Something's just been put around it.

You want to know how long some functions take. You could write the stopwatch into each one. Or you wrap them:

```python
import functools, time

def timed(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        print(f"{func.__name__}: {time.perf_counter() - start:.3f} s")
        return result
    return wrapper

@timed
def slow_sum(n):
    return sum(range(n))

slow_sum(1_000_000)
```

## What the @ does

It's only an abbreviation. These two are the same:

:::compare
title: No magic
tabs:
  - label: With @
    text: |
      ```python
      @timed
      def slow_sum(n): ...
      ```
  - label: Written out
    text: |
      ```python
      def slow_sum(n): ...
      slow_sum = timed(slow_sum)
      ```
      A function goes in, a function comes out. The name `slow_sum` now hangs on the **wrapped** one.
:::

Everything you need for that you know already from "Functions": functions are values, and the inner one remembers `func`.

:::slides
title: A call goes through the wrapping
nodes:
  you: user 0,1.4 Caller
  w: gateway 4,1.4 wrapper | before and after
  f: worker 8,1.4 slow_sum
frames:
  - title: "In"
    text: "You call slow_sum, and land in the wrapper. It starts the clock."
    links: ["you ~> w: slow_sum(…)"]
    hot: [w]
  - title: "On to the original"
    text: "With exactly the same arguments."
    links: ["you -> w", "w ~> f: *args, **kwargs"]
    hot: [f]
  - title: "Back"
    text: "It stops the clock and **returns the result**. If you forget the return, everyone gets None."
    links: ["f ~> w: result", "w ~> you: result"]
:::

:::quiz
questions:
  - q: "When does the line `slow_sum = timed(slow_sum)` run?"
    options: ["At every call", "Never", "At the first call", "Once, when Python reads the def, so on import"]
    answer: 4
    why: "What's directly in the decorator runs on import. What's in the wrapper runs on every call. That's how `@app.get(\"/\")` registers a route: on import."
  - q: "Without `functools.wraps`: what does `slow_sum.__name__` say?"
    options: ["slow_sum", "timed", "wrapper", "Error"]
    answer: 3
    why: "And that's what's in every log and error report too. If you have twenty decorated functions, all are called wrapper."
:::

## With settings

`@retry(times=3)` has brackets. So first `retry(times=3)` is **called**, and that has to return a decorator. One more level:

```python
def retry(times=3, on=(TimeoutError,), wait=0.1):
    def decorate(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except on:
                    if attempt == times:
                        raise
                    time.sleep(wait * 2 ** (attempt - 1))
        return wrapper
    return decorate

@retry(times=4, on=(TimeoutError, ConnectionError))
def fetch(url): ...
```

:::order
prompt: "Three levels, from the outside in. Who gets what?"
items:
  - "`retry` gets the settings"
  - "`decorate` gets the function"
  - "`wrapper` gets the arguments of the call"
why: "Each level knows everything about the ones further out. That's what the closure does."
:::

:::note
kind: warning
title: Not everything may be repeated
text: "Reading an address twice does no harm. \"Transfer ₹500\" twice does. Before you write `@retry` above something, ask what happens if the first attempt **did** arrive and only the answer was lost."
:::

## Ones you don't have to write

```python
@functools.cache                       # remembers results
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)

fib(200)                               # at once
```

You've also seen `@property`, `@dataclass`, `@pytest.mark.parametrize`. Later `@tool` comes, which turns a function into a tool for a language model.

If there are several, the one closest to the function goes first: with `@a` above `@b`, it's `a(b(f))`.

## The same for a block

A decorator wraps a whole function. What if you only want to time **these three lines**? Then `with`:

```python
from contextlib import contextmanager

@contextmanager
def timer(label):
    start = time.perf_counter()
    try:
        yield                                  # here the block runs
    finally:
        print(f"{label}: {time.perf_counter() - start:.3f} s")

with timer("loading"):
    data = list(range(1_000_000))
```

Before the `yield`: setting up. After it: tidying up. And `finally`, so that it's tidied up **even if the block fails**. What you hand out with `yield something` arrives at `as`.

:::cards
title: Practical with blocks
items:
  - {front: "Database transaction", back: "Before: begin. After: commit. On an error: rollback, and let the error through."}
  - {front: "Temporary folder", back: "`tempfile.TemporaryDirectory()`: created, and gone afterwards."}
  - {front: "Swallow a certain error", back: "`contextlib.suppress(FileNotFoundError)`: say clearly what you want to ignore."}
  - {front: "Change a setting briefly", back: "Remember the old one, set the new one, restore the old one in finally."}
:::

:::sort
prompt: Decorator, with block or neither?
buckets: [Decorator, with block, Simple call]
items:
  - {text: "All API functions need a login", into: Decorator, why: "The same before many whole functions."}
  - {text: "Hold a lock while two variables are changed", into: with block, why: "A few lines, and it has to be released."}
  - {text: "Convert a price into euros in one place", into: Simple call, why: "One place. Wrapping would only hide it."}
  - {text: "Remember the result of an expensive pure function", into: Decorator, why: "`functools.cache`"}
:::

Decorators hide things. With one that's understandable, that's a relief. With four on top of each other, nobody knows any more what a call does.

:::video
youtube_id: FsAPt_9Bf3U
title: "Python Tutorial: Decorators - Dynamically Alter The Functionality Of Your Functions"
channel: Corey Schafer
minutes: 30
why: "Begins with closures and leads to the decorator in small steps."
:::

:::think
prompt: |
  `@functools.cache` sits above `get_price(product_id)`, which reads from the database. In the test everything's great and very fast. What goes wrong after a week in production? Name at least three things.
answer: |
  1. **Outdated.** The price changes in the database, but the cache never forgets. Until the restart, customers see the old one.
  2. **It grows.** `cache` has no limit. Every product ID ever asked for stays in memory. `lru_cache(maxsize=10_000)` would have one.
  3. **Several processes.** Each worker has its own cache. After a restart of only one, two customers see different prices, depending on where they land.
  4. **The returned object is shared.** If `get_price` returns a dict and a caller changes it, they change it for everyone. (Labels and lockers again.)
  5. With methods, `self` is part of the key. The cache holds on to every object, and it's never freed.

  `cache` is right for **pure** functions: same input, forever the same output. Fibonacci, yes. A price, no.

  For prices you'd take one with an expiry time, for instance Redis with 60 seconds, and delete the entry when the price changes.

  The moral: the simplicity of `@cache` hides a decision ("how old may that be?"). One line, and nobody notices that it was a decision at all.
:::
