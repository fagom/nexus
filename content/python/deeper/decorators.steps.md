## 1
### Wrap: before and after

Think of **gift-wrapping a present**. The present inside stays exactly as it was; the wrapper adds something around it: paper, a ribbon, a card. You can wrap the same present again for a different occasion, and the person unwrapping still gets the same gift. A **decorator** wraps a function: the original is untouched inside, and the wrapper adds behaviour **before** and **after** each call, such as timing it, logging it, caching its results or checking permissions.

The caption: *"The wrapper runs code around the original call."* The picture shows one box: `caller`.

### The problem decorators solve

You have several functions and want to log how long each takes. Copy-pasting the timing code into each function mixes two concerns and repeats itself:

```python
import time

def load_menu():
    start = time.perf_counter()
    ...                                     # the real work
    print(f"load_menu took {time.perf_counter() - start:.3f}s")

def load_prices():
    start = time.perf_counter()
    ...
    print(f"load_prices took {time.perf_counter() - start:.3f}s")
```

A decorator pulls the repeated part into one place:

```python
import time
from functools import wraps

def timed(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = fn(*args, **kwargs)                 # call the original
        elapsed = time.perf_counter() - start
        print(f"{fn.__name__} took {elapsed:.3f}s")
        return result
    return wrapper

@timed
def load_menu():
    time.sleep(0.2)
    return ["chai", "samosa"]

print(load_menu())
# load_menu took 0.200s
# ['chai', 'samosa']
```

### What `@timed` really means

The `@` line is just shorthand:

```python
@timed
def load_menu(): ...

# is exactly the same as:
def load_menu(): ...
load_menu = timed(load_menu)
```

At definition time Python calls `timed` with the original function; `timed` returns `wrapper`; the name `load_menu` is rebound to `wrapper`. From then on, calling `load_menu()` calls `wrapper`, which calls the original (kept alive by a **closure**, the functions lesson) in the middle.

```
caller ──▶ wrapper ──▶ (before) ──▶ original function ──▶ (after) ──▶ result ──▶ caller
```

This relies on two ideas from earlier lessons: functions are values (they can be passed in and returned), and closures remember variables (`fn`).

### The anatomy of a good wrapper

```python
def decorator(fn):
    @wraps(fn)                          # 1. copy name, docstring and metadata onto the wrapper
    def wrapper(*args, **kwargs):       # 2. accept any arguments
        ...                             # 3. code BEFORE
        result = fn(*args, **kwargs)    # 4. call the original with the same arguments
        ...                             # 5. code AFTER
        return result                   # 6. return what the original returned
    return wrapper
```

- `*args, **kwargs` make the wrapper work for any signature (the functions lesson)
- Forgetting `return result` makes every decorated function return `None`
- **`functools.wraps`** is essential: without it the wrapper hides the original's `__name__`, `__doc__` and signature, so `help()`, debuggers, logging and frameworks (like web routers) see `wrapper` instead:

```python
print(load_menu.__name__)       # 'load_menu' with @wraps;  'wrapper' without it
```

### Useful decorators you write in minutes

**Logging calls:**

```python
import logging
def logged(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        logging.info("calling %s args=%s kwargs=%s", fn.__name__, args, kwargs)
        try:
            return fn(*args, **kwargs)
        except Exception:
            logging.exception("%s failed", fn.__name__)
            raise
    return wrapper
```

**Caching (memoisation):**

```python
def memoise(fn):
    cache = {}
    @wraps(fn)
    def wrapper(*args):
        if args not in cache:
            cache[args] = fn(*args)
        return cache[args]
    return wrapper
```

(The standard library's `functools.cache` and `functools.lru_cache(maxsize=128)` do this robustly: use them.)

**Checking access:**

```python
def require_admin(fn):
    @wraps(fn)
    def wrapper(user, *args, **kwargs):
        if not user.is_admin:
            raise PermissionError(f"{user.name} is not an admin")
        return fn(user, *args, **kwargs)
    return wrapper
```

**Counting calls**, **validating arguments**, **registering functions** (a decorator that adds the function to a list and returns it unchanged is how web frameworks wire routes: `@app.get("/orders")`).

### Standard-library decorators you'll meet

| Decorator | Purpose |
|---|---|
| `@functools.wraps` | Preserve wrapped function metadata |
| `@functools.cache`, `@lru_cache` | Memoise results |
| `@property`, `@classmethod`, `@staticmethod` | Class behaviours (classes lesson) |
| `@dataclass` | Generate class boilerplate |
| `@contextlib.contextmanager` | Build a context manager from a generator |
| `@functools.singledispatch` | Choose an implementation by argument type |
| `@abc.abstractmethod` | Mark required methods |
| `@pytest.fixture`, `@pytest.mark.parametrize` | Test setup and cases |

### Stacking decorators

```python
@logged
@timed
def load_menu(): ...
# equals: load_menu = logged(timed(load_menu))
```

Decorators apply **bottom up** (closest to the function first) but at call time the **outermost** wrapper runs first: `logged` logs, then calls `timed`'s wrapper, which times the original.

### Decorating methods and classes

Decorators work on methods too: `self` simply arrives in `*args`. A decorator can also take a **class** and return a modified class (`@dataclass` does that). To decorate with state, use a class with `__call__`.

### Reading the diagram

One box: `caller`. **The caller never sees the wrapper as anything unusual: it calls the same name as before, and whatever happens around the original is invisible to it.** Say what `@timed` rebinds the name `load_menu` to.

### What an interviewer will push on

*"What is a decorator?"* "A function that takes a function and returns a replacement, usually a wrapper that runs code before and after calling the original; `@dec` above a definition is shorthand for `fn = dec(fn)`. It relies on first-class functions and closures."

*"Why use `functools.wraps`?"* "It copies the original function's name, docstring and other metadata onto the wrapper, so introspection, debugging, documentation and frameworks that look at function names still see the real function."

> **New words**
> - **Decorator:** a function that wraps another function.
> - **Wrapper:** the inner function that adds behaviour.
> - **`@` syntax:** shorthand for `fn = decorator(fn)`.
> - **`functools.wraps`:** preserves wrapped metadata.
> - **Memoisation / `lru_cache`:** caching results by arguments.
> - **Stacking:** applying several decorators to one function.
> - **Closure:** the wrapper's memory of the original function.
> - **Cross-cutting concern:** behaviour needed across many functions.

### Check yourself

**1. What does `@timed` above `def f()` do?**
It rebinds `f` to `timed(f)`, the wrapper.

**2. What happens if the wrapper forgets `return result`?**
Every decorated call returns `None`.

## 2
### Configure: decorators with arguments

The caption: *"`@retry(times=3)` calls `retry` first, then decorates with what it returns."* The picture adds `wrapper`: `caller → wrapper`.

### The need

A simple decorator takes only the function. But often you want to configure it: retry **3 times**, wait **0.5 seconds**, cache up to **100** results, require the **"admin"** role.

```python
@retry(times=3, delay=0.5)
def fetch_prices(): ...
```

### Why it needs one more level

Remember what `@something` means: `fn = something(fn)`. For `@retry(times=3)`, Python first **evaluates the expression after `@`**: it calls `retry(times=3)`, and uses *whatever that returns* as the decorator. So `retry(times=3)` must return a decorator, a function that takes `fn` and returns a wrapper. Three nested layers:

```python
import time
from functools import wraps

def retry(times=3, delay=0.5, exceptions=(Exception,)):    # layer 1: takes the settings
    def decorator(fn):                                      # layer 2: takes the function
        @wraps(fn)
        def wrapper(*args, **kwargs):                       # layer 3: runs on every call
            last_error = None
            for attempt in range(1, times + 1):
                try:
                    return fn(*args, **kwargs)
                except exceptions as e:
                    last_error = e
                    if attempt < times:
                        time.sleep(delay * 2 ** (attempt - 1))     # exponential backoff
            raise last_error
        return wrapper
    return decorator

@retry(times=3, delay=0.1, exceptions=(ConnectionError, TimeoutError))
def fetch_prices():
    ...
```

Unrolled, `@retry(times=3, ...)` is:

```python
decorator = retry(times=3, delay=0.1, exceptions=(...))   # step 1: configure
fetch_prices = decorator(fetch_prices)                     # step 2: decorate
```

```
retry(settings) ──▶ decorator(fn) ──▶ wrapper(*args) ──▶ fn(*args)
 runs once when     runs once when     runs on every call
 the file loads     the file loads
```

The settings are remembered by the closures (they're free variables of `decorator` and `wrapper`), the same mechanism as in the functions lesson.

### Decorators that work with or without parentheses

A frequent annoyance: `@timed` works but `@timed()` doesn't (or vice versa), because one passes the function directly and the other passes settings. A flexible version:

```python
def timed(fn=None, *, label=None):
    def decorate(f):
        @wraps(f)
        def wrapper(*a, **k):
            start = time.perf_counter()
            try:
                return f(*a, **k)
            finally:
                print(f"{label or f.__name__}: {time.perf_counter() - start:.3f}s")
        return wrapper
    return decorate(fn) if fn is not None else decorate

@timed                      # no parentheses
def a(): ...

@timed(label="menu load")   # with arguments
def b(): ...
```

Use this pattern only if you need both forms; being consistent (always `@timed()`) is simpler.

### Decorators as classes

When the decorator needs to keep state (a call counter, a cache) a class with `__call__` can be clearer:

```python
class CountCalls:
    def __init__(self, fn):
        wraps(fn)(self)                  # copy metadata onto the instance
        self.fn = fn
        self.calls = 0
    def __call__(self, *args, **kwargs):
        self.calls += 1
        return self.fn(*args, **kwargs)

@CountCalls
def ping(): return "pong"

ping(); ping()
print(ping.calls)                        # 2
```

### Real-world decorators with arguments

| Decorator | Arguments |
|---|---|
| `@lru_cache(maxsize=256)` | Size of the cache |
| `@app.route("/orders", methods=["POST"])` (Flask) / `@app.get("/orders")` (FastAPI) | URL and methods |
| `@pytest.mark.parametrize("x", [1, 2])` | Names and values |
| `@dataclass(frozen=True, slots=True)` | Options |
| `@retry(stop=stop_after_attempt(3), wait=wait_exponential())` (tenacity) | Policies |
| `@tool` and `@traceable` | LangChain tools and tracing (later modules) |

In the LangChain module, `@tool` turns a function with type hints and a docstring into something an LLM can call: its name, docstring and signature are read from the function, which is why `@wraps`-style metadata preservation matters.

### Typing decorators

Decorators can erase type information: a checker sees `wrapper(*args, **kwargs)` and loses the original's signature. Modern typing (3.10+) fixes it with `ParamSpec`:

```python
from typing import Callable, ParamSpec, TypeVar
P = ParamSpec("P")
R = TypeVar("R")

def timed(fn: Callable[P, R]) -> Callable[P, R]:
    @wraps(fn)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        ...
        return fn(*args, **kwargs)
    return wrapper
```

The decorated function keeps its exact parameter and return types for checkers and editors.

### Async functions

A wrapper around an `async def` must itself be async and `await` the call; otherwise it returns the unawaited coroutine:

```python
def timed_async(fn):
    @wraps(fn)
    async def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return await fn(*args, **kwargs)
        finally:
            print(f"{fn.__name__}: {time.perf_counter() - start:.3f}s")
    return wrapper
```

Mixing sync and async needs care; many libraries check `inspect.iscoroutinefunction(fn)` and return the right kind.

### Design advice

1. A decorator should have **one clear job** and be named for it (`retry`, `timed`, `require_admin`)
2. Keep it **transparent**: same arguments, same return value, same exceptions unless that is its stated purpose
3. Always use `@wraps`
4. Document the parameters and the order of stacking
5. Don't hide significant behaviour in decorators (a decorator that silently swallows exceptions is a trap)
6. Test the decorator on its own with simple functions, and test the decorated function's behaviour

### Reading the diagram

Two boxes: `caller` and `wrapper`, joined by an arrow. **The wrapper takes the original's place for every caller; with arguments, there was one extra step beforehand that built this wrapper according to the settings.** Say how many times each of `retry(...)`, `decorator(fn)` and `wrapper(...)` runs for a function called 100 times.

### What an interviewer will push on

*"How do you write a decorator that takes arguments?"* "Add an outer function that accepts the arguments and returns the actual decorator: `retry(times)` returns `decorator(fn)`, which returns `wrapper`. `@retry(3)` first calls `retry(3)`, then applies the result to the function."

*"What problem does `ParamSpec` solve?"* "A wrapper with `*args, **kwargs` loses the original's signature for type checkers; `ParamSpec` captures the parameter types so the decorated function keeps its exact signature."

> **New words**
> - **Decorator factory:** a function that returns a decorator.
> - **Three-layer decorator:** settings, decorator, wrapper.
> - **Class-based decorator:** one implemented with `__call__`.
> - **`ParamSpec`:** typing support for preserving signatures.
> - **Backoff:** increasing waits between retries.
> - **`inspect.iscoroutinefunction`:** detects `async def` functions.
> - **Registration decorator:** one that records a function and returns it.
> - **Tenacity:** a popular retry library.

### Check yourself

**1. What does Python call first for `@retry(times=3)`?**
`retry(times=3)`, whose return value is then applied to the function as the decorator.

**2. Why must a wrapper for an `async def` function be `async` too?**
It must `await` the coroutine; otherwise it returns an unawaited coroutine object.

## 3
### Scope: context managers

The caption: *"The same before-and-after idea for a block of code."* The picture's last box: `function`.

### From functions to blocks

A decorator wraps a whole **function**. What if you want to wrap just **a few lines**: time this block, hold this lock, change directory temporarily, open and close a transaction? That is the job of a **context manager**, used with `with`. It is the same before-and-after idea at a smaller scope:

| | Wraps | Syntax | Setup / teardown |
|---|---|---|---|
| **Decorator** | A function (every call) | `@timed` above `def` | Code before/after the call |
| **Context manager** | A block of code | `with timer():` | `__enter__` before, `__exit__` after |

The errors lesson introduced `with` for files. Here we learn to *write* them and see how they relate to decorators.

### Writing a context manager as a class

```python
import time

class Timer:
    def __init__(self, label):
        self.label = label

    def __enter__(self):
        self.start = time.perf_counter()
        return self                           # bound to `as` name

    def __exit__(self, exc_type, exc_value, traceback):
        self.elapsed = time.perf_counter() - self.start
        print(f"{self.label}: {self.elapsed:.3f}s" + (" (failed)" if exc_type else ""))
        return False                          # don't suppress exceptions

with Timer("load menu") as t:
    time.sleep(0.2)
print(t.elapsed)
```

`__exit__` receives the exception type, value and traceback if the block raised (otherwise three `None`s). Returning a truthy value **suppresses** the exception; normally return `False`/`None`.

### Writing one with `@contextmanager`

The generator style is shorter. Code before `yield` is the setup, after it is the teardown, in a `try/finally` so it runs on errors:

```python
from contextlib import contextmanager

@contextmanager
def timer(label):
    start = time.perf_counter()
    try:
        yield                               # the with-body runs here
    finally:
        print(f"{label}: {time.perf_counter() - start:.3f}s")

with timer("load menu"):
    time.sleep(0.2)
```

You can `yield` a value for the `as` clause (`yield connection`). This reuses the generator pause-and-resume mechanism from the previous lesson: `with` calls `next` to run the setup, runs the block, then resumes the generator to run the teardown.

### Useful context managers to write

**Temporary change that must be undone:**

```python
import os
@contextmanager
def env_var(name, value):
    old = os.environ.get(name)
    os.environ[name] = value
    try:
        yield
    finally:
        if old is None: os.environ.pop(name, None)
        else:           os.environ[name] = old
```

**A database transaction:**

```python
@contextmanager
def transaction(conn):
    try:
        yield conn
        conn.commit()               # success path
    except Exception:
        conn.rollback()             # failure path
        raise
```

**Acquire/release a resource with a limit** (a semaphore, a rate-limit slot); **change a logging level**; **capture output in tests**; **measure LLM token usage for a block** (the observability module).

### Context manager as a decorator

`contextlib.ContextDecorator` lets one object work both ways: `@timer("x")` above a function or `with timer("x"):` around a block. Classes inheriting `ContextDecorator`, and generator-based `@contextmanager` objects, can be used as decorators directly:

```python
@contextmanager
def announce(name):
    print(f"start {name}"); 
    try: yield
    finally: print(f"end {name}")

@announce("report")          # contextmanager-made objects are usable as decorators
def build_report(): ...
```

### Combining several: `ExitStack`

When the number of resources isn't known in advance:

```python
from contextlib import ExitStack

with ExitStack() as stack:
    files = [stack.enter_context(open(p)) for p in paths]   # opens N files; all closed on exit
    ...
```

### Async context managers

For resources acquired with `await` (HTTP sessions, database pools):

```python
class Client:
    async def __aenter__(self): self.session = await connect(); return self
    async def __aexit__(self, *exc): await self.session.close()

async with Client() as c:
    ...
```

Or `@asynccontextmanager` from `contextlib`. The asyncio lesson uses `async with asyncio.timeout(5):` and `async with asyncio.TaskGroup() as tg:`.

### Choosing the tool

| You want to… | Use |
|---|---|
| Add behaviour around **every call** of a function | Decorator |
| Wrap **one block** or an *inline* section | Context manager (`with`) |
| Guarantee release of a resource | Context manager |
| Reuse the same wrapping both ways | `ContextDecorator` / `@contextmanager` |
| Register or tag a function | Decorator |
| Change *which* function is called or its arguments | Decorator |

### Worked example: observing one function

Combine both ideas into a tool that records how long a function takes and how many times it was called, and also lets a caller time an arbitrary block:

```python
import time
from collections import defaultdict
from contextlib import contextmanager
from functools import wraps

stats = defaultdict(lambda: {"calls": 0, "seconds": 0.0})

@contextmanager
def measure(label):
    start = time.perf_counter()
    try:
        yield
    finally:
        stats[label]["calls"] += 1
        stats[label]["seconds"] += time.perf_counter() - start

def measured(fn):
    @wraps(fn)
    def wrapper(*a, **k):
        with measure(fn.__name__):          # the decorator USES the context manager
            return fn(*a, **k)
    return wrapper

@measured
def price_order(items):
    time.sleep(0.01)
    return sum(items)

for _ in range(3):
    price_order([10, 20])
with measure("export"):
    time.sleep(0.02)

print(stats["price_order"]["calls"])        # 3
print(round(stats["export"]["seconds"], 2)) # about 0.02
```

The decorator is a thin shell around the context manager: the "before and after" logic lives in one place. Production systems do the same with tracing: the observability module's `@observe` decorators and `with span(...)` blocks are two faces of one mechanism.

### The function box

The picture's last box, `function`, shows what the wrapper finally calls. Whether by decorator or `with`, the idea is the original code stays simple and focused, and the cross-cutting concern (timing, retries, transactions, tracing, permissions) lives in one reusable, testable place.

### The whole answer, in one minute

> "A decorator is a function that takes a function and returns a replacement, usually a wrapper that runs code before and after calling the original; `@dec` is shorthand for `fn = dec(fn)`, it relies on closures to remember the original, and `functools.wraps` preserves its metadata. A decorator with arguments, like `@retry(times=3)`, is a factory: the outer function takes the settings and returns the real decorator, giving three layers, settings, function, wrapper, and `ParamSpec` keeps signatures visible to type checkers, with async functions needing async wrappers. A context manager applies the same before-and-after idea to a block with `with`: `__enter__` and `__exit__` or a `@contextmanager` generator whose `finally` guarantees teardown, ideal for locks, transactions, temporary state and timers, and the two combine, since a decorator can simply wrap the call in a context manager."

### Reading the diagram

Three boxes: `caller`, `wrapper` and `function`. **Between the caller and the function sits the wrapper, holding the shared before-and-after logic; both a decorator and a `with` block put the same box on the path, one for a whole function and the other for a block of lines.** Say which tool you would use to time every call of a function and which to time five lines inside one.

### What an interviewer will push on

*"Decorator versus context manager?"* "A decorator wraps a whole function so its behaviour applies to every call; a context manager wraps a block of code with guaranteed setup and teardown through `with`. A `@contextmanager` object can often serve as both."

*"How does `@contextmanager` work?"* "It turns a generator with a single `yield` into a context manager: code before the yield runs on entering, the with-body runs at the yield, and code after, ideally in a `finally`, runs on exit, including when an exception is raised."

> **New words**
> - **Context manager:** an object for use with `with`.
> - **`__enter__` / `__exit__`:** setup and teardown methods.
> - **`@contextmanager`:** builds one from a generator.
> - **`ContextDecorator`:** a context manager usable as a decorator.
> - **`ExitStack`:** manages a dynamic number of context managers.
> - **`@asynccontextmanager`:** the async version.
> - **Suppress an exception:** `__exit__` returning true.
> - **Cross-cutting concern:** logic needed across many places.

### Check yourself

**1. What does `__exit__` receive when the block raises?**
The exception type, value and traceback.

**2. How can one object serve as a decorator and a `with` block?**
By using `ContextDecorator` or `@contextmanager`, which support both forms.
