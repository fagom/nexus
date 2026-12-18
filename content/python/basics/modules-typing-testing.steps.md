## 1
### Modules: files are namespaces

Think of a **government office building with many rooms**. Each department has its own room and its own filing cabinets. If two departments both have a file named "Annual Report", nobody gets confused, because you ask for it by room: "Finance's Annual Report". A Python **module** is a room: a file whose names (functions, classes, variables) live in their own space, so two modules can each define `parse` without clashing.

The caption: *"Import names explicitly and keep import time side-effect free."* The picture shows one box: `module`.

### What a module is

Any `.py` file is a module. If `pricing.py` contains:

```python
# pricing.py
GST_RATE = 0.05

def with_gst(amount):
    return amount * (1 + GST_RATE)

def _round_paise(x):          # leading underscore: internal helper
    return round(x, 2)
```

then another file can use it:

```python
import pricing
print(pricing.with_gst(100))                  # 105.0

from pricing import with_gst, GST_RATE        # bring specific names in
print(with_gst(200))

import pricing as pr                          # shorter alias
from pricing import with_gst as gst           # rename on import
```

The module name is the file name without `.py`. After `import pricing`, the name `pricing` refers to a **module object**, and its contents are attributes: `pricing.with_gst`.

### Packages

A **package** is a directory of modules, imported with dots:

```
shop/
    __init__.py            # makes it a package (can be empty; can expose a public API)
    pricing.py
    orders/
        __init__.py
        models.py
        service.py
```

```python
from shop.pricing import with_gst
from shop.orders.models import Order
from . import pricing                  # relative import: "from this package"
from .models import Order              # relative: sibling module in the same package
```

Prefer **absolute imports** (`from shop.orders.models import Order`) in application code; use relative ones inside a package for neighbours.

### How `import` works

When Python meets `import pricing`:

1. Checks `sys.modules` (a cache): if already imported, reuse that module object
2. Otherwise searches the directories in `sys.path` (the script's directory, installed packages in site-packages, the standard library)
3. **Executes the module's file from top to bottom once**, creating its namespace
4. Stores it in `sys.modules`, binds the name

Consequence: a module's top-level code runs **once, at first import**. That's why:

```python
# bad: side effects at import time
connection = open_database("prod")        # runs just because someone imported this module!
print("loading...")
```

Keep import time **side-effect free**: at the top level only define functions, classes and constants; do real work inside functions, called explicitly. Import-time work slows start-up, breaks tests (importing the module connects to a real database), and causes surprising ordering problems.

### The `__main__` guard

A file can be both a module (imported) and a script (run):

```python
# report.py
def build_report(rows): ...

def main():
    rows = load_rows()
    print(build_report(rows))

if __name__ == "__main__":
    main()
```

When you run `python report.py`, Python sets `__name__` to `"__main__"` for that file, so `main()` runs. When another file does `import report`, `__name__` is `"report"`, so nothing runs automatically and the functions can be imported and tested. Always use this guard for scripts that have functions you might reuse.

### Import good practice

| Do | Don't |
|---|---|
| Import at the **top** of the file, grouped: standard library, third party, local | Scatter imports in the middle (except to avoid a circular import or defer a heavy one) |
| `import json` / `from pathlib import Path` | `from module import *` (floods your namespace; hides where names come from) |
| One import per line, sorted (use `ruff`/`isort`) | Reuse built-in names (`list.py`, `json.py`, `random.py`) as your own module names: they **shadow** the standard library |
| Import what you use | Leave unused imports (linters flag them) |

**Circular imports** (module A imports B, which imports A) cause `ImportError` or half-initialised modules. Fix by moving shared code into a third module, importing inside the function that needs it, or reorganising dependencies so they point one way.

### Virtual environments and dependencies

Third-party libraries come from **PyPI** via `pip` (or faster tools such as `uv`):

```
python -m venv .venv                     # an isolated environment for this project
source .venv/bin/activate                # Windows: .venv\Scripts\activate
pip install requests==2.32.*             # or: uv add requests
pip freeze > requirements.txt            # record exact versions
```

Each project gets its own **virtual environment** so versions don't clash (project A needs `numpy 1.x`, project B needs `2.x`). Declare dependencies in `pyproject.toml` (the modern standard) and pin versions with a lock file for reproducible builds. Never `pip install` into the system Python.

### Reading the diagram

One box: `module`. **A module is the unit everything else sits inside: the typed function and its tests in the next boxes both live in or import from modules, so keeping each module's job small and its import-time behaviour quiet is the foundation.** Say what `if __name__ == "__main__":` prevents when another file imports your script.

### What an interviewer will push on

*"What happens when you import a module?"* "Python checks `sys.modules`, otherwise finds the file via `sys.path`, executes it once top to bottom in a new namespace, caches the module object and binds the name; so top-level code runs only on first import and should be free of side effects."

*"Why use `if __name__ == "__main__":`?"* "It runs the script's entry point only when the file is executed directly, not when it's imported, so the same file can be a reusable module and a program."

> **New words**
> - **Module:** a Python file, a namespace of names.
> - **Package:** a directory of modules.
> - **`sys.path` / `sys.modules`:** where Python looks / its cache of loaded modules.
> - **Import-time side effect:** work done merely by importing.
> - **`__name__ == "__main__"`:** true when the file is run directly.
> - **Virtual environment:** an isolated set of installed packages.
> - **PyPI / pip / uv:** package index / installer / fast installer.
> - **Circular import:** modules importing each other.

### Check yourself

**1. How many times does a module's top-level code run when it is imported from five different files?**
Once; later imports reuse the cached module.

**2. Why avoid `from module import *`?**
It pollutes the namespace and hides where names come from, risking clashes.

## 2
### Types: say what goes in and out

The caption: *"`def pick(xs: list[str], k: int = 1) -> list[str]:`"*. The picture adds `function (typed)`: `module → function (typed)`.

### Hints are a written contract

Python is dynamically typed: nothing stops you passing a string where a number is expected until the line that uses it fails, perhaps in production. **Type hints** let you write down what each function expects and returns:

```python
def pick(xs: list[str], k: int = 1) -> list[str]:
    return xs[:k]

def average(prices: list[float]) -> float:
    return sum(prices) / len(prices)
```

Hints do **nothing at run time**: Python stores them and carries on. Their value comes from three consumers:

1. **Type checkers** (mypy, pyright; built into VS Code via Pylance) find mistakes before you run: calling `average("abc")`, forgetting to handle `None`, returning the wrong type
2. **Editors** autocomplete better and show signatures
3. **Readers** understand the contract without reading the body

```python
average("abc")
# checker: Argument 1 to "average" has incompatible type "str"; expected "list[float]"
```

### The common hints

| Hint | Meaning |
|---|---|
| `int`, `float`, `str`, `bool`, `bytes` | Basic types |
| `list[int]`, `set[str]`, `dict[str, float]`, `tuple[int, str]`, `tuple[int, ...]` | Containers and element types (3.9+ syntax) |
| `str \| None` (3.10+) or `Optional[str]` | A value that may be `None` |
| `int \| str` or `Union[int, str]` | Either type |
| `Any` | Opt out of checking for this value |
| `Callable[[int, str], bool]` | A function taking int and str, returning bool |
| `Iterable[T]`, `Sequence[T]`, `Mapping[K, V]` | Capabilities (from `collections.abc`): accept more kinds of input |
| `Literal["r", "w"]` | Only these exact values |
| `Final`, `ClassVar` | Constants and class-level attributes |
| `TypedDict`, `dataclass`, `NamedTuple`, `Protocol` | Structured shapes |
| `-> None` | Returns nothing |

### `None` is the billion-dollar mistake: make it visible

```python
def find_order(order_id: int) -> Order | None:       # callers are warned it may be None
    return orders.get(order_id)

order = find_order(7)
print(order.total)           # checker error: "None" has no attribute "total"

if order is not None:
    print(order.total)       # OK: checker narrows the type after the check
```

Optional types force callers to handle the absent case. This single feature prevents a large share of `AttributeError: 'NoneType' ...` crashes.

### Generics

```python
from typing import TypeVar
T = TypeVar("T")

def first(items: list[T]) -> T:               # returns the same type as the list holds
    return items[0]

# Python 3.12 syntax:
def first[T](items: list[T]) -> T: ...
```

`first(["a", "b"])` is known to return `str`; `first([1, 2])` returns `int`. Generics let reusable helpers keep precise types.

### Running a checker

```
pip install mypy
mypy shop/                  # or: pyright
```

Add it to CI so type errors fail the build. Adopt types **gradually**: start with function signatures at module boundaries and public APIs, then widen. `mypy --strict` is the goal for new code. Use `# type: ignore[code]` sparingly with a comment saying why.

### Types as documentation of design

Good types express **valid states**:

```python
from enum import Enum

class Status(Enum):
    PENDING = "pending"
    PAID = "paid"
    SHIPPED = "shipped"

def ship(order_id: int, status: Status) -> None: ...
ship(7, "paid")                    # checker error: expected Status, got str — a typo like "piad" can't slip through
```

Enums and dataclasses make invalid states harder to represent than strings and dicts do. The Java track's records-and-sealed-types lessons made the same argument.

### Validation at the edges: runtime types

Because hints aren't enforced, data from **outside** (JSON, forms, files, LLM output) still needs runtime validation. Libraries such as **pydantic** use your annotations to validate and convert real data:

```python
from pydantic import BaseModel, Field

class OrderIn(BaseModel):
    item: str
    qty: int = Field(gt=0, le=100)

OrderIn(item="chai", qty="2")      # converts "2" → 2
OrderIn(item="chai", qty=0)        # ValidationError: qty must be greater than 0
```

The LangChain module uses this to force structured output from a model. Rule of thumb: **static hints inside your code, runtime validation at its boundary.**

### Don't over-annotate

- Local variables rarely need hints (inference works): `total = 0` is understood
- Don't write `Any` everywhere: it switches checking off and defeats the point
- Keep hints readable; introduce aliases for complex ones: `Matrix = list[list[float]]`
- Use the most general type for inputs, specific for outputs (`Iterable[str]` in, `list[str]` out)

### Reading the diagram

Two boxes: `module` and `function (typed)`. **The typed function is where the contract lives: the signature says what may enter and what leaves, so a checker can verify every caller in the module against it before any code runs.** Say what the hint `-> Order | None` tells a caller to do.

### What an interviewer will push on

*"Does Python enforce type hints?"* "No; they're metadata ignored at run time. Tools like mypy and pyright check them statically, editors use them, and libraries like pydantic can enforce them on external data at run time."

*"Why use `Optional` types?"* "Marking a value as possibly `None` makes the type checker force callers to handle the missing case, preventing `NoneType` attribute errors that otherwise surface at run time."

> **New words**
> - **Type hint / annotation:** a written expected type.
> - **Static type checker:** mypy or pyright, checking without running.
> - **`Optional` / `X | None`:** a value that may be absent.
> - **Generic / `TypeVar`:** a type parameter.
> - **`Literal`:** restricts to exact values.
> - **`TypedDict`:** a dict with typed keys.
> - **pydantic:** a library validating data using type hints.
> - **Type narrowing:** the checker refining a type after a test.

### Check yourself

**1. What does Python do with a type hint at run time?**
Nothing: it stores the annotation but doesn't enforce it.

**2. Why does `-> Order | None` help callers?**
The checker makes them handle the `None` case before using the result.

## 3
### Tests: examples that run

The caption: *"`assert` statements in test functions; in projects, a runner such as pytest collects them."* The picture's last box: `tests`.

### Why tests

A test is an **executable example** of how code should behave. Think of a **cricket team's net practice**: before the match you check that each skill still works, so you don't discover a problem in front of a full stadium. Tests give you:

1. **Confidence to change code:** refactor, upgrade a library or fix a bug, then run the tests: red means you broke something
2. **A specification:** "an order of 2 chai costs ₹30" documented in code that can't go out of date without failing
3. **Fast feedback:** seconds, not a manual click-through
4. **Regression protection:** every bug you fix gets a test so it can't return

### The simplest test: `assert`

```python
# pricing.py
def with_gst(amount, rate=0.05):
    return round(amount * (1 + rate), 2)

# test_pricing.py
from pricing import with_gst

def test_default_rate():
    assert with_gst(100) == 105.0

def test_custom_rate():
    assert with_gst(200, rate=0.18) == 236.0

def test_zero_amount():
    assert with_gst(0) == 0
```

An `assert` statement raises `AssertionError` if its condition is false. A **test function** is just a function whose name starts with `test_` that makes assertions about the code.

### pytest: the runner

```
pip install pytest
pytest                      # discovers test_*.py files and test_* functions; runs them; reports
pytest -q -x                # quiet; stop at the first failure
pytest -k gst               # only tests whose name matches
pytest tests/test_pricing.py::test_zero_amount
```

pytest prints rich failure messages by **rewriting** your `assert`s:

```
    def test_custom_rate():
>       assert with_gst(200, rate=0.18) == 237.0
E       assert 236.0 == 237.0
```

No need for `self.assertEqual`; plain `assert` gives the values on both sides.

### Testing exceptions

```python
import pytest

def test_negative_discount_rejected():
    with pytest.raises(ValueError, match="between 0 and 100"):
        set_discount(150)
```

This passes only if the block raises `ValueError` with a matching message (the earlier error lessons paying off).

### Fixtures: shared setup

```python
import pytest

@pytest.fixture
def menu():
    return {"chai": 15, "samosa": 20}

def test_total(menu):                         # pytest passes the fixture by matching the parameter name
    assert total(["chai", "samosa"], menu) == 35

def test_unknown_item(menu):
    with pytest.raises(KeyError):
        total(["pizza"], menu)
```

Each test gets a fresh `menu`. Built-in fixtures include `tmp_path` (a temporary directory), `monkeypatch` (temporarily change environment variables or attributes), `capsys` (capture printed output).

```python
def test_save_report(tmp_path):
    out = tmp_path / "report.txt"
    save_report(out, "hello")
    assert out.read_text() == "hello"
```

### Parametrised tests: many cases, one function

```python
@pytest.mark.parametrize("amount, rate, expected", [
    (100, 0.05, 105.0),
    (200, 0.18, 236.0),
    (0, 0.05, 0.0),
    (99.99, 0.05, 104.99),
])
def test_with_gst(amount, rate, expected):
    assert with_gst(amount, rate) == expected
```

Each row runs as its own test with its own pass/fail line. Perfect for edge cases: zero, negative, empty, huge, unicode.

### Floating-point comparisons

```python
assert 0.1 + 0.2 == 0.3                      # False! floating point
assert 0.1 + 0.2 == pytest.approx(0.3)       # True
```

### What to test

| Kind | Examples |
|---|---|
| **Typical cases** | The main behaviour |
| **Boundaries** | 0, 1, max, empty list, single item, exactly at a limit |
| **Errors** | Invalid input raises the right exception |
| **Regression** | The exact input that once crashed |
| **Properties** | "Sorting twice equals sorting once" (the `hypothesis` library generates inputs) |

Test **behaviour** (inputs → outputs), not implementation details; otherwise every refactor breaks tests.

### Testing code with dependencies: fakes and mocks

Code that touches files, networks, clocks or randomness is hard to test reliably. Make dependencies **arguments** (the protocols lesson) and pass fakes:

```python
def send_receipt(order, mailer):
    mailer.send(order.email, f"Total: {order.total}")

class FakeMailer:
    def __init__(self): self.sent = []
    def send(self, to, body): self.sent.append((to, body))

def test_receipt_sent():
    mailer = FakeMailer()
    send_receipt(Order(email="a@x.com", total=35), mailer)
    assert mailer.sent == [("a@x.com", "Total: 35")]
```

`unittest.mock` and `pytest-mock` can replace objects on the fly (`mocker.patch("shop.mailer.send")`); useful, but overused mocks create tests that merely mirror the code. Prefer simple fakes.

### Test structure

```
project/
    shop/
        pricing.py
    tests/
        test_pricing.py
        conftest.py            # shared fixtures
    pyproject.toml
```

Keep tests **fast** (milliseconds), **independent** (any order, any one alone), **deterministic** (no hidden dependence on time, randomness or network), and **readable** (arrange, act, assert):

```python
def test_discount_applied():
    order = Order(items=["chai", "chai"], coupon="DIWALI")      # arrange
    total = order.total()                                        # act
    assert total == 27                                           # assert
```

### Coverage and CI

`pytest --cov=shop` reports which lines the tests executed. Coverage tells you what is **untested**, not that covered code is *correct*; chase meaningful tests, not 100%. Run tests, the type checker and a linter (`ruff`) on every commit in CI so the main branch stays green.

### The pyramid

Many fast **unit tests** (functions and classes), fewer **integration tests** (several parts plus a real database or HTTP), few **end-to-end tests** (whole system). Testing LLM-powered code adds **evals**, covered in the observability module.

### The whole answer, in one minute

> "A module is a file with its own namespace; packages are directories of modules. Importing executes the file once and caches it in `sys.modules`, so top-level code must be free of side effects, with a `__main__` guard around script entry points, explicit absolute imports, no star imports, and a virtual environment per project with pinned dependencies. Type hints state each function's inputs and outputs; Python ignores them at run time but mypy or pyright, editors and readers use them, so I mark absent values with `X | None`, prefer general input types like `Iterable`, use enums and dataclasses to rule out invalid states, and validate untrusted data at the boundary with pydantic. Tests are executable examples: plain `assert` functions run by pytest, with `pytest.raises` for errors, fixtures for setup, `parametrize` for many cases, `approx` for floats and fakes passed in as arguments, covering typical cases, boundaries, errors and regressions, run in CI with the type checker."

### Reading the diagram

Three boxes: `module`, `function (typed)` and `tests`. **Each box protects the one before it: the typed signature catches wrong calls before the code runs, and the tests catch wrong behaviour after it does; together they let you change the module with confidence.** Say which of the two, type hints or tests, would catch a function that returns the wrong total for a valid call.

### What an interviewer will push on

*"How do you test code that calls an external service?"* "I pass the dependency in as an argument or protocol and use a fake in unit tests, such as a recording mailer, keeping a few integration tests against the real thing; mocks are fine for a quick boundary but fakes make tests less brittle."

*"What is a pytest fixture and why use parametrize?"* "A fixture is reusable setup injected by parameter name, giving each test fresh state with automatic clean-up; `parametrize` runs one test body over many input rows, reporting each separately, which is ideal for boundary cases."

> **New words**
> - **Test:** a function asserting expected behaviour.
> - **`assert`:** raises `AssertionError` when false.
> - **pytest:** the standard Python test runner.
> - **Fixture:** shared, injected test setup.
> - **Parametrise:** run one test for many inputs.
> - **Fake / mock:** a stand-in for a real dependency.
> - **Coverage:** the share of code executed by tests.
> - **Regression test:** a test preventing an old bug returning.

### Check yourself

**1. Why use `pytest.approx` for floats?**
Floating-point results can differ in the last digits, so exact `==` comparison is unreliable.

**2. What is one benefit of passing dependencies as arguments?**
Tests can supply fakes instead of using real files, networks or clocks.
