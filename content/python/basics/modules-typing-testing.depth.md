## Imports

A module's code runs once, on first import, and the result is cached in `sys.modules`. Keep top-level code to definitions: opening connections or reading configuration at import time makes modules slow, order-dependent and hard to test. `if __name__ == "__main__":` separates running a file from importing it. A circular import usually means two modules share something that belongs in a third.

## Projects and dependencies

`pyproject.toml` describes the project and its dependencies. A virtual environment keeps them separate from other projects, and a lock file records exact versions so that every machine and every build installs the same ones. Tools such as `uv`, Poetry or pip-tools manage this. Libraries should allow version ranges; applications should pin.

## Typing in practice

Hints are not checked at run time. A checker reads them and reports mismatches before the code runs. Start at boundaries and public functions, and turn on stricter settings module by module. `Protocol` describes required behaviour, `TypedDict` the shape of a dictionary, `Literal` a fixed set of values, and generics such as `def first[T](items: list[T]) -> T` (Python 3.12) keep types through containers.

## Testing with pytest

Plain `assert` gives detailed failure messages. Fixtures provide setup and teardown, and `tmp_path` and `monkeypatch` isolate tests from the machine. `pytest.mark.parametrize` runs one test over many inputs, which is the cheapest way to cover edge cases. `pytest.raises` checks that errors happen.

Test behaviour through public interfaces. A test that asserts which internal method was called breaks on every refactor and catches little.

## Worked example: testable by construction

```python
# billing.py
from datetime import date
from typing import Protocol

class Invoices(Protocol):
    def unpaid(self) -> list[tuple[str, date]]: ...

def overdue(invoices: Invoices, today: date, grace_days: int = 14) -> list[str]:
    return sorted(ref for ref, due in invoices.unpaid() if (today - due).days > grace_days)
```

```python
# test_billing.py
import pytest
from datetime import date
from billing import overdue

class FakeInvoices:
    def __init__(self, *rows): self.rows = list(rows)
    def unpaid(self): return self.rows

@pytest.mark.parametrize("due, expected", [
    (date(2026, 1, 1), ["A1"]),
    (date(2026, 1, 17), []),     # exactly at the grace limit
    (date(2026, 1, 16), ["A1"]), # one day past it
])
def test_grace_period(due, expected):
    assert overdue(FakeInvoices(("A1", due)), today=date(2026, 1, 31)) == expected
```

The function receives the current date and the data source instead of reaching for them, so the test needs no database, no patching and gives the same answer every day of the year. The cases sit on the boundary, which is where off-by-one mistakes live. `Invoices` states the one method needed; the real database class satisfies it without inheriting from anything. A separate, slower test should still run the real implementation against a real database, because the fake cannot tell you the query is right.

## Decisions and trade-offs

- **Unit or integration?** Unit tests are fast and point at the fault. Integration tests with a real database catch the mistakes mocks cannot, such as wrong SQL. Use both, with more of the former.
- **Fake or mock?** A small in-memory fake behaves like the real thing. A mock only returns what you told it to, which can confirm your own misunderstanding.
- **Coverage** shows what was never run, not what was verified.
- **How strict to type?** Strictness finds more and costs more in annotations, especially around untyped libraries.

## How it fails

- A file named `random.py` or `json.py` shadows the standard library.
- Tests pass alone and fail together because of shared module state.
- Tests depend on the current time, randomness, network or order, and become flaky until everyone ignores red builds.
- Unpinned dependencies: a build that worked yesterday installs a new release and breaks.
- Type hints lie because data from JSON was cast rather than validated.

## In production

Run formatting, lint, type checks and tests in continuous integration on every change, and keep the run fast enough that people wait for it. Reproduce the production Python version there.

Treat dependencies as code you run with your own permissions. Install from a lock file with hashes where possible, review new packages for popularity and spelling (typosquatting is real), and update regularly so that security fixes are small steps rather than a rewrite.

Read configuration from the environment at start-up, validate it into a typed object and fail immediately with a clear message if something is missing. Build one artifact and promote it through environments unchanged.

When a bug reaches production, first write a test that reproduces it. The fix is then proven, and it cannot return unnoticed.

## Debugging it

`ModuleNotFoundError` is usually a question of which interpreter and environment are running; print `sys.executable` and `sys.path`. A circular import shows up as a name missing from a partly loaded module, and the fix is to move the shared part into a third module. A local file named like a library, such as `random.py`, shadows the real one.

## Interview follow-ups

**Do type hints run?** They are not enforced at run time. A checker reads them before the program runs, and libraries such as pydantic choose to use them for validation.

**What makes a test good?** It fails for one clear reason, does not depend on other tests or on time, and describes a behaviour.
