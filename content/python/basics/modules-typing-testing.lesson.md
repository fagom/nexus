---
title: From script to project
level: intermediate
minutes: 12
summary: "One file becomes several, and other people read along. Three habits keep that bearable. Tidy modules, type hints that a tool checks, and small tests that prove it still works."
outcomes:
  - Split code into modules, without import trouble
  - Set up a project with today's tools
  - Write type hints that find mistakes
  - Write tests at the places where it breaks
key_points:
  - A module runs once, at the first import. So no work at the top level.
  - Type hints do nothing at run time. A checker finds the mistakes before.
  - Test behaviour, not the inside. Empty, one, many, invalid.
  - Whatever talks to the outside world is passed in. Then it can be replaced.
references:
  - {kind: docs, title: "uv", url: "https://docs.astral.sh/uv/", source: Astral, minutes: 10, why: "Projects, dependencies and Python versions with one fast tool."}
  - {kind: docs, title: "pytest: Get Started", url: "https://docs.pytest.org/en/stable/getting-started.html", source: pytest, minutes: 8, why: "Install, write the first test, run it."}
  - {kind: docs, title: "Type hints cheat sheet", url: "https://mypy.readthedocs.io/en/stable/cheat_sheet_py3.html", source: mypy, minutes: 10, why: "How do you write the type for …? The answer's nearly always on this page."}
  - {kind: docs, title: "Modules", url: "https://docs.python.org/3/tutorial/modules.html", source: Python, minutes: 15, why: "How import finds its files, and what a package is."}
  - {kind: docs, title: "Ruff", url: "https://docs.astral.sh/ruff/", source: Astral, minutes: 6, why: "Finds careless mistakes and formats, in milliseconds."}
interview:
  - q: What do type hints bring if Python ignores them?
    level: beginner
    a: "They're checked by tools, mypy, pyright or the editor, before anything runs. They find typos in attributes, a forgotten None, swapped arguments. They're also documentation that can't get out of date unnoticed if the check runs in CI. At run time only libraries such as Pydantic or FastAPI use them. I start with the signatures at the module boundaries, not with every local variable."
  - q: How do you test a function that calls an API?
    level: intermediate
    a: "I separate calculating from calling. The calculating part gets the data and is tested directly. For the rest I pass the client in, and in the test a small fake with prepared answers, including errors and timeouts. I patch only if I can't change the code. In addition, a few real integration tests that run less often, since a fake only knows what I think the API does."
---
Your script has 600 lines. It works. Now a colleague is to help, and you're afraid to change anything.

Three things turn a script into a project. None is difficult.

## 1. Rooms instead of one hall

A government building has a room for each department. Both "Taxes" and "Water" have a file called *Annual report*, and nobody mixes them up, because you say **which room**.

A file is a room. `billing.py` and `shipping.py` may both have a function `total`.

```text
shop/
  pyproject.toml
  src/shop/
    __init__.py
    pricing.py       only calculates
    orders.py        uses pricing
    cli.py           talks to people
  tests/
    test_pricing.py
```

:::diagram
title: Arrows in one direction only
nodes:
  cli: client 0,1.6 cli | in and out
  orders: service 4,1.6 orders
  pricing: worker 8,0 pricing | calculates
  store: db 8,3.2 store | saves
links: ["cli -> orders", "orders -> pricing", "orders -> store"]
caption: "pricing knows nothing about the others. So you can test and reuse it on its own. If two modules import each other, the common part belongs in a third."
:::

**What happens on import?** The file is executed from top to bottom, once. Everything on the outermost level runs. So:

```python
def main():
    print("hello")

if __name__ == "__main__":       # only when started directly
    main()
```

Without this `if`, a mere `import` starts your programme.

:::note
kind: warning
title: Never call your file random.py
text: "Or `json.py`, `email.py`, `test.py`. Python looks in your folder first, and then `import random` finds yours. The error message (\"module 'random' has no attribute 'randint'\") doesn't help."
:::

**Dependencies:** every project gets its own environment, so that two projects can use different versions. Today, `uv` is the most convenient way:

```bash
uv init shop && cd shop
uv add httpx            # writes it into pyproject.toml and the lock file
uv add --dev pytest ruff mypy
uv run pytest
```

## 2. A contract on the front

```python
def discount(price: float, percent: float = 10) -> float:
    return price * (1 - percent / 100)
```

Python itself **ignores** that. `discount("100")` starts anyway, and falls over inside. But a checker such as `mypy` or `pyright` reads your code without running it:

:::compare
title: What a checker finds
tabs:
  - label: The forgotten None
    text: |
      ```python
      def find(users: dict[int, str], id: int) -> str | None:
          return users.get(id)

      find({1: "Asha"}, 2).upper()
      ```
      `error: Item "None" of "str | None" has no attribute "upper"`. That's the most valuable find: it says what you've forgotten to handle.
  - label: Swapped
    text: |
      ```python
      def book(guest: str, nights: int) -> None: ...
      book(3, "Asha")
      ```
      Reported before anyone starts it.
  - label: The typo
    text: |
      `order.totl` where Order is a dataclass. With a dict, `order["totl"]` would only be noticed at run time.
:::

Useful spellings: `list[str]`, `dict[str, int]`, `str | None`, `Callable[[int], str]`, `Literal["asc", "desc"]`. For **accepting**, be generous (`Iterable[str]`), for **returning**, precise (`list[str]`).

You don't have to annotate everything. Begin with the signatures that others use.

## 3. Tests: examples that run

You test anyway, by hand, in your head or in the terminal. A test only writes it down so that it can be repeated.

```python
import pytest

def test_ten_percent_off():
    assert discount(200, 10) == pytest.approx(180)

def test_free_stays_free():
    assert discount(0) == 0

@pytest.mark.parametrize("percent, want", [(0, 100), (50, 50), (100, 0)])
def test_edges(percent, want):
    assert discount(100, percent) == pytest.approx(want)
```

`pytest` finds everything that begins with `test_`. For errors: `with pytest.raises(ValueError):`.

:::order
prompt: "A bug is reported. Your order?"
items:
  - "Write a test that shows the bug. It fails"
  - "Find the cause and fix it"
  - "The test passes now, and all the others still do"
  - "Commit both together"
why: "If the test already passes before the repair, it doesn't test the bug. And afterwards, this bug can never come back unnoticed."
:::

:::quiz
questions:
  - q: "Which cases are most worth testing?"
    options: ["The edges: empty, exactly one, very many, invalid", "The normal one, ten times", "Random ones", "Only what customers report"]
    answer: 1
    why: "The normal case you've tried out anyway. It breaks at the edges."
  - q: "A test checks that `_helper()` was called three times. What's the problem?"
    options: ["None", "It tests the inside. If you tidy up without changing the behaviour, it fails nonetheless", "It's too slow", "It's too short"]
    answer: 2
    why: "Tests should allow you to change the inside without fear. This one prevents it."
:::

## So that it can be tested

```python
from datetime import date

def greeting():                             # hard: depends on today
    return "Happy New Year" if date.today().day == 1 else "Hello"

def greeting_on(day: date) -> str:          # easy: pass it in
    return "Happy New Year" if (day.month, day.day) == (1, 1) else "Hello"
```

Did you notice? The first has a bug (on the first of **every** month), and you'd have found it with the second immediately. Pass in from outside: time, chance, network, database.

:::sort
prompt: Who finds it first?
buckets: [Type checker, Test, Ruff]
items:
  - {text: "A function may return None, and nobody handles it", into: Type checker, why: "It knows all the paths."}
  - {text: "The discount is added instead of subtracted", into: Test, why: "The types are right, the calculation isn't."}
  - {text: "An import that nobody uses", into: Ruff, why: "Harmless, but tidying up helps when reading."}
  - {text: "`except:` without a type", into: Ruff, why: "It knows typical careless mistakes."}
  - {text: "An empty basket crashes when averaging", into: Test, why: "The \"empty\" edge."}
:::

:::video
youtube_id: EgpLj86ZHFQ
title: "Please Learn How To Write Tests in Python… • Pytest Tutorial"
channel: Tech With Tim
minutes: 33
why: "Installs pytest and builds up tests, up to fixtures and mocks."
:::

:::think
prompt: |
  You inherit 3,000 lines without tests and without types. You have one day before you're to change something in it. You can't test everything. What do you do with the day?
answer: |
  1. **Record what it does now**, right or wrong. Take real inputs, let it run, save the outputs. A test compares: is the output still exactly the same? (This is called a *characterisation test* or *golden test*.) In an hour you've got a coarse net over the whole thing.

  2. **Look at where you'll be working.** Only for this area write a few exact tests, above all at the edges.

  3. **Turn on tools that cost nothing:** `ruff check` finds undefined names and unused things at once. `mypy` with loose settings finds the coarsest mistakes even without annotations.

  4. **Pull the calculating out of the talking**, only in the places you touch. A function of 200 lines that reads, calculates and writes: cut out the middle. That's then testable.

  What you **don't** do: annotate everything, rename everything, aim for "80% coverage". That's a day of changes to code that you don't yet understand, without a safety net.

  And note what you've found that's strange, but don't fix it on the side. Perhaps somebody relies on it.
:::
