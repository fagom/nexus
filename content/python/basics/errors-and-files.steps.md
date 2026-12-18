## 1
### Raise: signal what went wrong

Think of a **fire alarm in a building**. When smoke is detected, the detector doesn't try to put the fire out itself; it rings a bell that travels through the whole building until someone who knows what to do (the fire team) responds. If nobody does, the building is evacuated. A Python **exception** is that alarm: when a function hits a problem it can't solve, it *raises* an exception, which travels **up the chain of callers** until some code *handles* it. If nothing does, the program stops and prints a report called a **traceback**.

The caption: *"An exception travels up until something handles it."* The picture shows one box: `file`.

### What an exception looks like

```python
def read_age(text):
    return int(text)

print(read_age("42"))      # 42
print(read_age("forty"))   # ValueError: invalid literal for int() with base 10: 'forty'
```

When the second call fails, Python prints a **traceback**:

```
Traceback (most recent call last):
  File "demo.py", line 5, in <module>
    print(read_age("forty"))
  File "demo.py", line 2, in read_age
    return int(text)
ValueError: invalid literal for int() with base 10: 'forty'
```

Read it **from the bottom**: the last line is the exception type and message (what went wrong); the lines above show the chain of calls (where), with the deepest call last. This habit (bottom first) solves most bugs quickly.

### Common built-in exceptions

| Exception | Typical cause |
|---|---|
| `ValueError` | Right type, unacceptable value (`int("abc")`) |
| `TypeError` | Wrong type for an operation (`"a" + 1`) |
| `KeyError` | Missing dict key |
| `IndexError` | List index out of range |
| `AttributeError` | Object has no such attribute (often `None.something`) |
| `FileNotFoundError`, `PermissionError` | File problems (both are `OSError`) |
| `ZeroDivisionError` | Dividing by zero |
| `ImportError` / `ModuleNotFoundError` | A module can't be imported |
| `StopIteration` | An iterator is exhausted (used internally by `for`) |
| `KeyboardInterrupt` | The user pressed Ctrl+C |
| `AssertionError` | A failed `assert` |

They form a **hierarchy**: `BaseException` → `Exception` → `ValueError`, `OSError` → `FileNotFoundError`, and so on. Catching a parent class catches its children.

### Raising your own

```python
def set_discount(percent):
    if not 0 <= percent <= 100:
        raise ValueError(f"discount must be between 0 and 100, got {percent}")
    return percent
```

`raise` stops the function at once and sends the exception to the caller. Choose the right type (usually a built-in like `ValueError` or `TypeError`) and write a message that says **what was wrong and what the value was**. Messages are for humans reading logs at 2 a.m.

For failures specific to your domain, define a **custom exception** class:

```python
class InsufficientFunds(Exception):
    """Raised when a withdrawal exceeds the balance."""
    def __init__(self, balance, requested):
        super().__init__(f"balance {balance} is less than requested {requested}")
        self.balance = balance
        self.requested = requested

class OrderError(Exception): ...              # a base for all your errors, so callers can catch them together
class OutOfStock(OrderError): ...
class InvalidCoupon(OrderError): ...
```

A small hierarchy lets callers catch exactly what they can handle: `except OutOfStock` for one, `except OrderError` for any.

### Exceptions versus return codes

Some languages return an error code that callers must remember to check. Python's exceptions are **hard to ignore**: forget to handle one and the program stops loudly rather than continuing with bad data. This leads to the common style **EAFP**: "Easier to Ask Forgiveness than Permission": try the operation and handle failure, instead of checking every precondition first (**LBYL**, "Look Before You Leap").

```python
# LBYL: checks, but races and clutter (the file could vanish between check and open)
if os.path.exists(path) and os.access(path, os.R_OK):
    data = open(path).read()

# EAFP: just try
try:
    data = open(path).read()
except FileNotFoundError:
    data = ""
```

### What happens when nothing catches it: exception propagation

```python
def parse(line):      return int(line)                 # raises ValueError
def load(lines):      return [parse(l) for l in lines] # doesn't handle it: it propagates
def main():           print(sum(load(["1", "x"])))     # doesn't handle it either
main()                                                  # program stops with the traceback
```

Each function on the call stack gets a chance to catch the exception; if none does, it reaches the top and the program ends with a non-zero exit code. Let exceptions **travel up to the level that can actually do something sensible**, usually near the program's boundary (a request handler, a main loop), not swallow them where they happen.

### Reading the diagram

One box: `file`. **We start with a file because it is the classic thing that goes wrong: it may be missing, unreadable or malformed, so every later box in the picture is about what happens when it is.** Say where you'd read a traceback first, and what the last line of it contains.

### What an interviewer will push on

*"How do exceptions work in Python?"* "When code raises an exception, normal execution stops and Python unwinds the call stack looking for a matching `except`; if none is found the program ends with a traceback. Exceptions form a class hierarchy, so catching a parent catches its children, and I raise built-in or custom exception types with clear messages."

*"EAFP versus LBYL?"* "EAFP, try and handle failure, is the Pythonic default because it avoids race conditions between check and use and keeps code shorter; LBYL, checking first, is fine for cheap, race-free validation."

> **New words**
> - **Exception:** an object signalling an error, travelling up the call stack.
> - **Raise:** throw an exception.
> - **Traceback:** the report of the call chain at the failure.
> - **Propagation:** an unhandled exception moving to the caller.
> - **Custom exception:** a class you define for domain errors.
> - **EAFP / LBYL:** try and recover / check first.
> - **Exception hierarchy:** parent and child exception classes.
> - **Call stack:** the chain of active function calls.

### Check yourself

**1. Which line of a traceback tells you what went wrong?**
The last line: the exception type and message.

**2. Why define a base exception for your application's errors?**
Callers can catch all of them with one clause or catch specific subclasses.

## 2
### Handle: narrow and purposeful

The caption: *"Catch the specific type where you can recover or add context."* The picture adds `parse`: `file → parse`.

### `try` and `except`

```python
def read_quantity(text):
    try:
        qty = int(text)
    except ValueError:
        qty = 1                       # recover: a sensible default
    return qty
```

Structure:

```python
try:
    risky()
except KeyError as e:          # handle a specific type; `e` is the exception object
    ...
except (ValueError, TypeError):    # several types, same handling
    ...
else:
    ...                        # runs only if NO exception occurred in `try`
finally:
    ...                        # ALWAYS runs: clean-up, even after return or an unhandled exception
```

| Clause | Runs when |
|---|---|
| `try` | Always first |
| `except X` | `try` raised an exception matching X (first matching clause wins) |
| `else` | `try` finished with no exception |
| `finally` | Always, last (even if an exception is propagating or a `return` was hit) |

### Rule 1: catch specific exceptions

```python
try:
    price = menu[item] * qty
except:                              # ✗ bare except: catches EVERYTHING, even Ctrl+C and typos
    price = 0
```

A bare `except:` or `except Exception:` hides bugs: a misspelt variable name (`NameError`) or a genuine bug becomes "price = 0", silently wrong, and nobody notices. Catch the **narrowest type that you know how to handle**:

```python
try:
    price = menu[item] * qty
except KeyError:
    raise UnknownItem(item) from None       # translate to a domain error with a clear message
```

### Rule 2: keep the `try` body small

Only put the line that can raise the exception you're handling inside `try`:

```python
try:
    value = int(text)                # the one thing that can raise ValueError
except ValueError:
    ...
else:
    process(value)                   # not protected: bugs here aren't mis-attributed as parse errors
```

A large `try` block catches exceptions from unrelated lines and mislabels them.

### Rule 3: handle it or let it go, never swallow it

```python
except ValueError:
    pass                             # ✗ silently ignoring: the program continues in a wrong state
```

If you catch an exception, do something meaningful: recover with a default, retry, add context and re-raise, log and degrade gracefully, or report to the user. If you can do none of these, don't catch it.

### Adding context and chaining

Wrap a low-level exception in a higher-level one that explains the situation, keeping the original as the **cause**:

```python
import json

def load_config(path):
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError as e:
        raise ConfigError(f"config file missing: {path}") from e
    except json.JSONDecodeError as e:
        raise ConfigError(f"config file is not valid JSON: {path} (line {e.lineno})") from e
```

`raise ... from e` records the original exception as `__cause__`, so the traceback shows "The above exception was the direct cause of the following exception". `raise ... from None` suppresses the chain when the original adds only noise. A bare `raise` inside an `except` block **re-raises** the same exception unchanged (use it after logging).

```python
except Exception:
    logger.exception("failed to process order %s", order_id)   # logs the message and the full traceback
    raise                                                       # let the caller decide
```

### Where to catch

| Layer | What to do |
|---|---|
| **Low-level function** | Usually don't catch; let errors propagate (or translate to a domain error) |
| **Business logic** | Catch only what it can recover from (retry, fallback) |
| **Boundary** (web handler, CLI `main`, worker loop) | Catch broadly, log with traceback, return a clean error to the user, never leak internals |

```python
def main():
    try:
        run()
    except OrderError as e:
        print(f"Sorry: {e}")
        return 2
    except Exception:
        logging.exception("unexpected failure")
        return 1
    return 0
```

### Retries and transient errors

```python
import time

def fetch_with_retry(fetch, attempts=3, delay=0.5):
    for attempt in range(1, attempts + 1):
        try:
            return fetch()
        except (TimeoutError, ConnectionError) as e:
            if attempt == attempts:
                raise                             # out of attempts: give up loudly
            time.sleep(delay * 2 ** (attempt - 1))   # exponential backoff: 0.5, 1.0, ...
```

Retry only errors that are *transient* (the Java track's retry lesson: backoff, jitter, budgets). Never retry on validation errors.

### Exception groups (brief)

Python 3.11 added `ExceptionGroup` and `except*` for handling several unrelated exceptions raised together, mainly by `asyncio.TaskGroup` (the asyncio lesson).

### Performance and style notes

- Raising and catching is cheap in Python compared to many languages; `try/except` with no exception costs almost nothing, so EAFP is fine in normal paths
- Don't use exceptions for ordinary control flow in hot loops when a simple `if` or `dict.get` is clearer
- Use `assert` only for *internal invariants* (programmer errors), never to validate user input, because assertions can be disabled with `python -O`
- Write the error message first as if for a stranger: what failed, with which value, what to do

### Reading the diagram

Two boxes: `file` and `parse`, joined by an arrow. **The parse step is where the file's contents turn into values, and it is the step most likely to raise `ValueError`; handling belongs right there, with a narrow `except` and a clear message.** Say why `except ValueError:` is better than a bare `except:` around the same code.

### What an interviewer will push on

*"What's wrong with `except Exception: pass`?"* "It silently swallows every error, including real bugs like typos, leaving the program in an unknown state with no log; I catch specific exceptions I can handle, and otherwise log with the traceback and re-raise or let it propagate."

*"What do `else` and `finally` do in a try statement?"* "`else` runs only when the `try` block raised nothing, keeping the protected code small; `finally` always runs, even on return or an unhandled exception, so it's for clean-up, though `with` is usually better for resources."

> **New words**
> - **`try` / `except`:** run code and handle matching exceptions.
> - **`else` / `finally`:** run if no exception / always.
> - **Bare `except`:** catches everything (avoid).
> - **Exception chaining (`from`):** records the original cause.
> - **Re-raise:** `raise` alone, passing the exception on.
> - **Boundary:** the outermost layer where errors are finally handled.
> - **Transient error:** a temporary failure that may succeed on retry.
> - **`logging.exception`:** logs a message with the current traceback.

### Check yourself

**1. Why keep the `try` block small?**
Otherwise it catches exceptions from unrelated lines and mislabels them as the expected error.

**2. What does `raise ConfigError(...) from e` add?**
It keeps the original exception as the recorded cause in the traceback.

## 3
### Close: with

The caption: *"A context manager pairs acquiring with releasing."* The picture adds `error path`: `file → parse → error path`.

### The problem: things that must be closed

Opening a file borrows a resource from the operating system (a **file handle**; each process may hold only a limited number). If your code opens a file and an exception occurs before `close()` is called, the handle stays open: a **leak**. Leak enough and the program can't open any more files; on Windows, an open file may also be locked against deletion.

The careful old way:

```python
f = open("orders.txt")
try:
    data = f.read()
finally:
    f.close()               # runs even if read() raised
```

It works, but it is verbose, and forgetting the `finally` is easy. The same worry applies to database connections, locks, network sockets, temporary directories and timers.

### The `with` statement

```python
with open("orders.txt") as f:
    data = f.read()
# here the file is closed, even if read() raised an exception
```

`with` guarantees that when the block ends, **by any route**, normal completion, `return`, `break`, or an exception, the resource is released. Think of a **hotel keycard that automatically expires on checkout**: you can't forget to hand it in.

Multiple resources in one `with`:

```python
with open("in.txt") as src, open("out.txt", "w") as dst:
    for line in src:
        dst.write(line.upper())
```

### How it works: the context-manager protocol

An object works in a `with` if it defines two special methods:

```python
class Timer:
    def __enter__(self):                          # runs at the start; its return value is bound by `as`
        import time
        self.start = time.perf_counter()
        return self
    def __exit__(self, exc_type, exc, tb):        # runs at the end, ALWAYS; gets exception info or None
        import time
        self.elapsed = time.perf_counter() - self.start
        return False                              # False/None: don't swallow the exception; True would suppress it

with Timer() as t:
    sum(range(1_000_000))
print(f"{t.elapsed:.3f}s")
```

`__exit__` receives the exception (if any), can log it or clean up, and decides whether to suppress it (rarely do; return `False`). 

### Context managers from generators

Writing a class is heavy for small cases. `contextlib.contextmanager` turns a generator function with one `yield` into a context manager: code before `yield` is the setup, code after is the teardown:

```python
from contextlib import contextmanager
import os

@contextmanager
def working_directory(path):
    previous = os.getcwd()
    os.chdir(path)
    try:
        yield                       # the body of the `with` runs here
    finally:
        os.chdir(previous)          # always restored, even if the body raised

with working_directory("/tmp"):
    ...                             # cwd is /tmp here; restored afterwards
```

Other useful ones in the standard library: `contextlib.suppress(FileNotFoundError)` (ignore a specific exception), `contextlib.redirect_stdout`, `tempfile.TemporaryDirectory()`, `threading.Lock()` (`with lock:`), `unittest.mock.patch(...)`, `decimal.localcontext()`, `sqlite3.connect()` (commits or rolls back a transaction), `zipfile.ZipFile`, `subprocess.Popen`.

```python
from contextlib import suppress
with suppress(FileNotFoundError):
    os.remove("stale.tmp")          # fine if it doesn't exist
```

### The error path

The picture's `error path` box is the other half of the story: when something fails halfway, **clean-up still has to run**. Consider writing a report:

```python
def save_report(path, rows):
    with open(path, "w") as f:
        for row in rows:
            f.write(format_row(row))        # suppose this raises ValueError on a bad row
```

If `format_row` fails, the exception leaves the `with` block, the file is closed, and the half-written file remains on disk (probably corrupt). For **atomic writes**, write to a temporary file and rename it only after success:

```python
import os, tempfile

def save_report(path, text):
    directory = os.path.dirname(path) or "."
    with tempfile.NamedTemporaryFile("w", dir=directory, delete=False) as tmp:
        tmp.write(text)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, path)             # atomic rename: readers see the old file or the complete new one
```

(The Java track's file I/O lesson made the same point: crash-safe replacement.)

### Transactions and locks follow the same pattern

```python
import sqlite3
conn = sqlite3.connect("shop.db")
with conn:                                  # commits if the block succeeds, rolls back if it raises
    conn.execute("INSERT INTO orders VALUES (?, ?)", (812, "chai"))
    conn.execute("UPDATE stock SET qty = qty - 1 WHERE item = ?", ("chai",))

import threading
lock = threading.Lock()
with lock:                                  # acquire; always release
    shared_counter += 1
```

(Note `with conn:` manages the *transaction*, not closing the connection. Use `contextlib.closing(conn)` to close it.)

### Don't forget async

`async with` and `__aenter__`/`__aexit__` do the same for asynchronous resources (HTTP sessions, connection pools): the asyncio lesson uses them.

### Reading the diagram

Three boxes: `file`, `parse` and `error path`. **The third box is where the resource-handling guarantee earns its keep: whether parsing succeeds or raises, control leaves through the `with` statement and the file is closed on the way out.** Say what `with` guarantees if the body raises an exception.

### What an interviewer will push on

*"What does `with` do?"* "It runs the context manager's `__enter__` at the start and `__exit__` at the end however the block exits, normal completion, return, break or exception, so resources like files, locks and connections are always released without a manual try/finally."

*"How would you write your own context manager?"* "Either a class with `__enter__` and `__exit__`, or a generator function decorated with `@contextlib.contextmanager` where code before the `yield` is setup and code after, in a `finally`, is teardown."

> **New words**
> - **Context manager:** an object usable in a `with` statement.
> - **`__enter__` / `__exit__`:** setup and teardown hooks.
> - **`@contextmanager`:** builds a context manager from a generator.
> - **File handle:** the OS's token for an open file.
> - **Resource leak:** failing to release a resource.
> - **Atomic write:** replacing a file so readers never see a partial one.
> - **`suppress`:** a context manager that ignores a given exception.
> - **Teardown:** the clean-up at the end.

### Check yourself

**1. When is the file closed in `with open(p) as f: ...` if the body raises?**
At the moment the exception leaves the block, before it propagates further.

**2. What does `__exit__` returning `True` do?**
It suppresses the exception, which is rarely wanted.

## 4
### Files: text, JSON, CSV

The caption: *"`open`, `json` and `csv` from the standard library cover most needs."* The picture's last box: `clean data`.

### Reading and writing text files

```python
# Write
with open("orders.txt", "w", encoding="utf-8") as f:
    f.write("chai,15\n")
    f.writelines(["samosa,20\n", "jalebi,30\n"])

# Read the whole thing
with open("orders.txt", encoding="utf-8") as f:
    text = f.read()

# Read line by line (memory-friendly for big files)
with open("orders.txt", encoding="utf-8") as f:
    for line in f:                  # the file object is an iterator over lines
        name, price = line.rstrip("\n").split(",")
```

Modes: `"r"` read (default), `"w"` write (**truncates** an existing file!), `"a"` append, `"x"` create exclusively (error if it exists), `"b"` add for binary (`"rb"`, `"wb"`). **Always pass `encoding="utf-8"`** for text: otherwise Python uses the platform default, and a file written on one machine may be garbled on another (the Java track's charset lesson, again).

**`pathlib`** is the modern way to handle paths and small files:

```python
from pathlib import Path

p = Path("data") / "orders.txt"           # `/` joins path parts, correct on every OS
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text("chai,15\n", encoding="utf-8")
print(p.read_text(encoding="utf-8"))
print(p.exists(), p.suffix, p.name, p.stem)      # True .txt orders.txt orders
for f in Path("data").glob("*.txt"):             # list matching files
    print(f)
```

Prefer `Path` over string concatenation with `+ "/" +` or `os.path.join`.

### JSON

JSON is the standard text format for structured data on the web. The `json` module converts between JSON text and Python objects (dict, list, str, int, float, bool, `None`):

```python
import json

order = {"id": 812, "items": ["chai", "samosa"], "paid": True, "coupon": None}

text = json.dumps(order, indent=2)           # Python → JSON string
back = json.loads(text)                      # JSON string → Python
print(back == order)                         # True

with open("order.json", "w", encoding="utf-8") as f:
    json.dump(order, f, indent=2)            # write directly to a file
with open("order.json", encoding="utf-8") as f:
    loaded = json.load(f)                    # read directly from a file
```

Gotchas:

| Issue | Detail |
|---|---|
| Keys become **strings** | `{1: "a"}` round-trips as `{"1": "a"}` |
| Tuples become lists; sets, `datetime`, `Decimal`, custom objects **can't be serialised** | Convert first: `json.dumps(obj, default=str)` or a custom `default` function |
| Invalid JSON raises `json.JSONDecodeError` (a `ValueError`) | Catch it and report the line/column |
| Large files | Don't `load` gigabytes; use JSON Lines (one object per line) and read line by line |
| Untrusted input | `json.loads` is safe (unlike `pickle`, which can run arbitrary code: never unpickle untrusted data) |
| Non-ASCII | `ensure_ascii=False` keeps "₹" readable |

Validate parsed JSON before trusting it: check keys and types explicitly, or use pydantic/dataclasses (the LangChain module uses structured output the same way).

### CSV

```python
import csv

with open("menu.csv", "w", newline="", encoding="utf-8") as f:       # newline="" prevents blank rows on Windows
    writer = csv.writer(f)
    writer.writerow(["item", "price"])
    writer.writerows([["chai", 15], ["samosa", 20]])

with open("menu.csv", newline="", encoding="utf-8") as f:
    for row in csv.reader(f):                    # each row is a list of STRINGS
        print(row)

with open("menu.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):                # each row is a dict keyed by the header
        print(row["item"], int(row["price"]))    # everything is a string until you convert it
```

Never split CSV lines with `line.split(",")`: real CSV has quoted fields containing commas and newlines (`"Sharma, Asha"`), which the `csv` module handles. All values come back as strings, so convert types and handle blanks yourself. For anything big or analytical, pandas (`pd.read_csv`) in the data module is more convenient.

### Binary files and other formats

```python
data = Path("logo.png").read_bytes()          # bytes
Path("copy.png").write_bytes(data)
```

Other standard-library formats: `tomllib` (read TOML config), `configparser` (INI), `pickle` (Python-specific, unsafe for untrusted input), `sqlite3` (a full database in a file), `zipfile`, `gzip`, `shutil` (copy, move, archive).

### Handling file errors, putting the lesson together

```python
import json
from pathlib import Path

class DataError(Exception): ...

def load_menu(path: Path) -> dict[str, int]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise DataError(f"menu file not found: {path}") from e
    except json.JSONDecodeError as e:
        raise DataError(f"{path} is not valid JSON (line {e.lineno}, column {e.colno})") from e

    if not isinstance(raw, dict):
        raise DataError(f"{path}: expected an object of item → price")
    menu = {}
    for name, price in raw.items():
        if not isinstance(price, int) or price < 0:
            raise DataError(f"{path}: bad price for {name!r}: {price!r}")
        menu[name] = price
    return menu
```

Notice the pieces from this lesson: specific exceptions, chaining with `from`, a custom error type, a small `try` body, validation before use. The result, `clean data`, is exactly what the picture's last box promises: a trustworthy dictionary that the rest of the program can use without defensive checks.

### Working with large files

- Iterate lines or chunks instead of `read()`ing everything: `for line in f` or `f.read(1024 * 1024)`
- Write results as you go, not accumulating a giant list
- For tabular data use pandas `chunksize`, or Parquet/Arrow formats
- Use generators to chain stages: `lines → parse → filter → write`

```python
def parse_lines(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield line.rstrip("\n").split(",")

total = sum(int(price) for _, price in parse_lines("orders.txt"))     # constant memory
```

### The whole answer, in one minute

> "Exceptions are objects raised when something goes wrong; they travel up the call stack until a matching `except` handles them, otherwise the program ends with a traceback that I read from the bottom. I raise built-in or custom exception types with messages that say what and which value, catch only specific exceptions I can actually handle, keep the `try` body small, never swallow errors with a bare `except` or `pass`, add context with `raise ... from e`, and log and re-raise at lower layers while handling broadly only at the application boundary. Anything that must be released, files, locks, connections, transactions, goes in a `with` block, which guarantees clean-up on every exit path via `__enter__` and `__exit__` or `@contextmanager`. For files I use `pathlib`, explicit UTF-8, line-by-line reading for big files, the `json` module with validation and the `csv` module rather than manual splitting, and temp-file-plus-rename for atomic writes."

### Reading the diagram

Four boxes: `file`, `parse`, `error path` and `clean data`. **Two routes leave the parse step: one carries a failure to the error path, where we add context and clean up, and the other carries validated values to the last box; the program is correct when no input can reach `clean data` without passing the checks.** Say which two things `json.JSONDecodeError` lets you report to the user.

### What an interviewer will push on

*"How do you read a large file safely?"* "Open it in a `with` block with an explicit encoding and iterate it line by line or in chunks, so memory stays constant, processing with generators and writing results incrementally."

*"JSON versus pickle?"* "JSON is a text, language-neutral format that is safe to parse but supports only basic types; pickle serialises arbitrary Python objects but can execute code on load, so it must never be used on untrusted data."

> **New words**
> - **`pathlib.Path`:** an object-oriented file path.
> - **Encoding (UTF-8):** how text is stored as bytes.
> - **JSON:** a text format for structured data.
> - **CSV:** comma-separated values, a tabular text format.
> - **`DictReader`:** reads CSV rows as dicts.
> - **JSON Lines:** one JSON object per line.
> - **`pickle`:** Python-specific serialisation (unsafe on untrusted input).
> - **Validation:** checking data before relying on it.

### Check yourself

**1. Why always pass `encoding="utf-8"` when opening text files?**
Otherwise the platform default is used, and files can be garbled on another machine.

**2. Why use the `csv` module instead of `line.split(",")`?**
Real CSV has quoted fields containing commas and newlines that simple splitting breaks.
