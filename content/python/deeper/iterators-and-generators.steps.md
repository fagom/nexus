## 1
### Protocol: next until StopIteration

Think of a **ticket dispenser at a government office**: you press the button and out comes the next token, 41, then 42, then 43. The machine never shows you "all the tokens"; it only knows how to give you the *next* one, and when it runs out it shows "no more tokens". Python's iteration works exactly like that. An **iterator** is an object that hands out one value at a time when asked, and says "finished" when there are no more.

The caption: *"A `for` loop calls `iter` once and `next` until the iterator is exhausted."* The picture shows one box: `source`.

### What `for` really does

You write:

```python
for item in orders:
    print(item)
```

Python does this behind the scenes:

```python
it = iter(orders)             # 1. ask the collection for an iterator
while True:
    try:
        item = next(it)       # 2. ask for the next value
    except StopIteration:     # 3. the iterator says "no more"
        break
    print(item)
```

Two functions and one exception form the **iteration protocol**:

| Piece | Role |
|---|---|
| `iter(x)` | Returns an **iterator** for x (calls `x.__iter__()`) |
| `next(it)` | Returns the next value (calls `it.__next__()`), or raises `StopIteration` when exhausted |
| `StopIteration` | The "I'm done" signal; the `for` loop catches it and ends quietly |

### Iterable versus iterator

Two related words that beginners mix up:

| | Iterable | Iterator |
|---|---|---|
| Meaning | Something you can loop over | A one-way cursor producing values |
| Has | `__iter__()` returning an iterator | `__iter__()` (returns itself) **and** `__next__()` |
| Examples | list, tuple, str, dict, set, range, file | `iter(a_list)`, generator objects, `enumerate(...)`, `zip(...)`, `map(...)`, open files |
| Reusable? | **Yes**: each `iter()` call gives a fresh cursor | **No**: once exhausted, it stays exhausted |

```python
orders = ["chai", "samosa"]          # an iterable (a list)
it = iter(orders)                    # an iterator over it
print(next(it))                      # chai
print(next(it))                      # samosa
print(next(it))                      # raises StopIteration

for x in orders: ...                 # works as many times as you like
for x in orders: ...

it2 = iter(orders)
list(it2)                            # ['chai', 'samosa']
list(it2)                            # []  — already used up
```

A list is like a **book** (you can read it again from the start); an iterator is like a **bookmark moving through the book** (it only moves forward).

### Why have the protocol at all?

Because it lets **one `for` loop work with anything**: lists, files, database result sets, network streams, generated sequences, infinite sequences. And because values are produced *on demand*, the data never has to exist all at once.

```python
with open("huge.log") as f:
    for line in f:                   # the file is its own iterator: one line in memory at a time
        process(line)
```

A 50 GB log can be processed with a few kilobytes of memory.

### Writing your own iterator class

```python
class Countdown:
    def __init__(self, start):
        self.current = start

    def __iter__(self):              # an iterator returns itself
        return self

    def __next__(self):
        if self.current <= 0:
            raise StopIteration      # signal: no more
        value = self.current
        self.current -= 1
        return value

for n in Countdown(3):
    print(n)                         # 3, 2, 1
print(list(Countdown(3)))            # [3, 2, 1]
```

Notice how much ceremony that took: a class, two special methods and manual state. Step 2 shows the shortcut.

### Everything that consumes iterables

`list()`, `tuple()`, `set()`, `dict()`, `sum()`, `min()`, `max()`, `sorted()`, `any()`, `all()`, `"".join()`, `enumerate()`, `zip()`, `in`, unpacking (`a, b = iterable`) and `*` unpacking all use the protocol. Therefore anything that follows it plugs into all of them.

### Infinite and lazy iterators

An iterator needn't end:

```python
import itertools
ids = itertools.count(1000)          # 1000, 1001, 1002, ... forever
print(next(ids), next(ids))          # 1000 1001

first_five = list(itertools.islice(ids, 5))      # take just five: [1002, 1003, 1004, 1005, 1006]
```

`itertools.cycle`, `repeat`, `count` are infinite; always pair them with `islice`, `zip` with a finite iterator, or a `break`.

### Gotchas

| Gotcha | Why / fix |
|---|---|
| Iterating an iterator twice gives nothing the second time | Convert to a list if you need two passes, or recreate the iterator |
| `len(iterator)` and indexing don't work | They are one-way cursors; use `list(it)` or count as you go |
| Modifying a list while iterating over it | Skips elements (the control-flow lesson); iterate a copy |
| `next(it)` on an empty iterator raises `StopIteration` | Use `next(it, default)` to supply a fallback |
| Dict iteration yields **keys** | Use `.items()` for pairs |
| `zip(a, b)` returns an iterator | Wrap in `list` if you want to look at it |
| `map` and `filter` are lazy in Python 3 | Nothing happens until consumed |

### Reading the diagram

One box: `source`. **Everything begins with a source of values, a list, a file or a generator, and the protocol is the agreement that lets any consumer ask it for one value at a time without knowing what it is.** Say what happens on the call to `next()` after the last item.

### What an interviewer will push on

*"What is the difference between an iterable and an iterator?"* "An iterable can produce an iterator through `__iter__`, and can usually be looped repeatedly; an iterator has `__next__`, yields values one at a time and is exhausted after one pass. A list is iterable, `iter(list)` is an iterator."

*"What does a `for` loop do under the hood?"* "It calls `iter()` on the object once, then repeatedly calls `next()` on the resulting iterator, assigning each value to the loop variable, until `StopIteration` is raised, which it catches to end the loop."

> **New words**
> - **Iterator:** an object producing values one at a time.
> - **Iterable:** an object that can give an iterator.
> - **Iteration protocol:** `__iter__`, `__next__` and `StopIteration`.
> - **`StopIteration`:** signals the end of iteration.
> - **Exhausted:** an iterator that has no more values.
> - **Lazy:** producing values only when requested.
> - **`itertools`:** a module of building blocks for iterators.
> - **`islice`:** takes a slice from any iterator.

### Check yourself

**1. Can you loop over the same iterator twice?**
No: after one pass it is exhausted and yields nothing.

**2. What does `next(it, None)` do on an exhausted iterator?**
Returns `None` instead of raising `StopIteration`.

## 2
### Yield: pause and resume

The caption: *"A function with `yield` returns a generator that runs only as values are pulled."* The picture adds two `generator` boxes: `source → generator → generator`.

### The shortcut: generator functions

Writing the iterator class took a class, `__iter__`, `__next__` and manual state. Python has a far easier way. Put the keyword **`yield`** in a function and it becomes a **generator function**:

```python
def countdown(start):
    while start > 0:
        yield start
        start -= 1

for n in countdown(3):
    print(n)                 # 3, 2, 1
```

Calling `countdown(3)` does **not** run the body. It returns a **generator object** (an iterator) immediately. The body runs only when something asks for a value, and it runs **until the next `yield`**, then *pauses*, remembering exactly where it was and the values of all its local variables. The next request *resumes* from that point.

Think of a **film on a streaming app**: you press play and it runs until you press pause; resume and it continues from the same frame, not from the beginning. A generator is a function you can pause and resume.

### Tracing it

```python
def gen():
    print("start")
    yield 1
    print("middle")
    yield 2
    print("end")

g = gen()          # nothing printed: the body hasn't started
print(next(g))     # prints "start", then 1
print(next(g))     # prints "middle", then 2
print(next(g))     # prints "end", then raises StopIteration (the function returned)
```

| Call | What runs | Value produced |
|---|---|---|
| `gen()` | Nothing (creates the generator) | |
| 1st `next` | From the top to the first `yield` | 1 |
| 2nd `next` | Resumes after the first `yield` to the second | 2 |
| 3rd `next` | Resumes, runs to the end of the function | `StopIteration` |

When the function body finishes (or hits `return`), the generator raises `StopIteration` automatically.

### Why it matters: memory and laziness

```python
def squares(n):
    for i in range(n):
        yield i * i

total = sum(squares(10_000_000))     # never holds ten million numbers; one at a time
```

A list version would need hundreds of megabytes; the generator needs essentially none. Generators also allow **infinite** sequences and **early termination**:

```python
def fibonacci():
    a, b = 0, 1
    while True:
        yield a
        a, b = b, a + b

from itertools import islice
print(list(islice(fibonacci(), 10)))    # [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
```

### A real example: reading a file in records

```python
def read_orders(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue                         # skip blanks
            name, price = line.split(",")
            yield name, int(price)

for name, price in read_orders("orders.txt"):    # file is opened on the first next(), closed when the loop ends
    ...
```

The file stays open while the generator is paused: use `with` inside, and make sure the generator is fully consumed or explicitly closed (`gen.close()`), otherwise the file closes only when the generator object is garbage-collected.

### Two-way communication: `send` and `close`

`yield` is also an expression, so a caller can push values *in*:

```python
def running_total():
    total = 0
    while True:
        value = yield total          # pause, handing back `total`; resume with what was sent
        total += value

acc = running_total()
next(acc)                            # prime: runs to the first yield → 0
print(acc.send(10))                  # 10
print(acc.send(5))                   # 15
acc.close()                          # raises GeneratorExit inside at the paused yield, then stops
```

This is how generator-based coroutines worked before `async`/`await`; today you rarely need `send`, but it explains how `asyncio` was built (the next lesson).

### `yield from`: delegate to another iterable

```python
def flatten(nested):
    for item in nested:
        if isinstance(item, list):
            yield from flatten(item)     # yield everything the sub-generator yields
        else:
            yield item

print(list(flatten([1, [2, [3, 4]], 5])))     # [1, 2, 3, 4, 5]
```

`yield from other` replaces `for x in other: yield x`, and passes `send`/`close` through properly.

### Generator expressions revisited

`(x * x for x in nums)` is shorthand for a generator function with one loop (comprehensions lesson). Use it when the logic fits in an expression; use `def` + `yield` when you need several statements, state or multiple `yield`s.

### Generators versus lists: choosing

| You need | Choose |
|---|---|
| Loop once over a big or unknown-length source | Generator |
| Stop early (first match) | Generator |
| An infinite or streaming sequence | Generator |
| Index, `len`, slice, or iterate several times | List (`list(gen)` to materialise) |
| Sort or random access | List |

### Pitfalls

- Generators are **single-use**; a second loop sees nothing
- Errors inside a generator appear when it is *consumed*, not when it is created, which can move the traceback far from the cause
- An unfinished generator holds its local state (and any open file) until closed or collected
- Do not `return value` expecting the loop to see it: in generators `return x` only sets the `StopIteration.value` (used by `yield from`)
- Type hint with `Iterator[int]` or `Generator[int, None, None]`

### Reading the diagram

Three boxes: `source`, `generator` and `generator`. **Each generator box sits between a source and whatever pulls from it, and each is a paused function: when the next stage asks for a value, the one before wakes up, does just enough work to produce it, and pauses again.** Say what a call such as `countdown(3)` runs on its own, before any `next`.

### What an interviewer will push on

*"What does `yield` do?"* "It turns a function into a generator function: calling it returns a generator object, and each `next` runs the body until the next `yield`, hands back that value and pauses, preserving local state, until the function ends and `StopIteration` is raised."

*"Why use generators?"* "They produce values lazily one at a time, using almost no memory, support infinite or streaming sequences and early exit, and make pipelines of stages that process one item at a time."

> **New words**
> - **Generator function:** a function containing `yield`.
> - **Generator object:** the iterator it returns.
> - **`yield`:** hand back a value and pause.
> - **`yield from`:** delegate to a sub-iterator.
> - **`send()` / `close()`:** push a value in / stop the generator.
> - **Single-use:** can be consumed only once.
> - **`Iterator` / `Generator`:** typing names for these objects.
> - **Materialise:** build the full list with `list(gen)`.

### Check yourself

**1. What does calling a generator function execute?**
Nothing of the body: it returns a generator object; the body runs on `next`.

**2. What is `yield from` for?**
Delegating to another iterable, replacing a `for x in other: yield x` loop.

## 3
### Pipeline: nothing runs until asked

The caption: *"Chain generators and each item flows through all stages before the next is read."* The picture's last box: `consumer`.

### Assembly lines, not warehouses

A car factory with an **assembly line** moves one car through welding, painting and inspection while the next car is being welded; there is no warehouse where all 10,000 chassis are welded first, then all painted. A **generator pipeline** works the same way: each stage takes one item from the previous stage, processes it and passes it on, so only one item (or a few) is in flight at a time.

```python
def read_lines(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            yield line.rstrip("\n")

def parse(lines):
    for line in lines:
        name, price, qty = line.split(",")
        yield name, int(price), int(qty)

def only_valid(rows):
    for name, price, qty in rows:
        if price > 0 and qty > 0:
            yield name, price, qty

def revenue(rows):
    for name, price, qty in rows:
        yield name, price * qty

pipeline = revenue(only_valid(parse(read_lines("sales.csv"))))     # NOTHING has run yet!
total = sum(amount for _, amount in pipeline)                      # now it all runs, item by item
```

Building the pipeline does no work: each call just returns a generator object. Work happens only when the **consumer** (`sum`) asks for values. Each request pulls through the chain:

```
sum asks revenue → asks only_valid → asks parse → asks read_lines → reads ONE line from the file
and the line flows back down: parsed, validated, priced, added to the sum;
then the sum asks for the next one.
```

A file of 10 GB is processed in constant memory. If the consumer stops early, the earlier stages never do the rest of the work.

### Tracing the flow

With three lines `a,10,2`, `b,0,5`, `c,7,1`:

| Step | Event |
|---|---|
| 1 | `sum` pulls from `revenue` → pulls `only_valid` → pulls `parse` → pulls `read_lines`, which reads `a,10,2` |
| 2 | `parse` yields `("a", 10, 2)`; `only_valid` passes it (10 > 0, 2 > 0); `revenue` yields `("a", 20)`; sum = 20 |
| 3 | `sum` pulls again: `read_lines` reads `b,0,5`; parse yields `("b", 0, 5)`; `only_valid` **rejects** it (price 0) and pulls the next line itself |
| 4 | `read_lines` reads `c,7,1`; passes validation; `revenue` yields `("c", 7)`; sum = 27 |
| 5 | The file ends; each stage's loop finishes; `StopIteration` propagates; `sum` returns 27 |

Each item goes **all the way through** every stage before the next item is read. That means low latency to the first result and memory proportional to one row.

### Why pipelines are a good design

| Benefit | Detail |
|---|---|
| **Constant memory** | Only the current items exist |
| **Composable** | Each stage is a small function with one job; reorder, add or remove stages |
| **Testable** | Feed `parse` a list of strings, check what it yields; no files needed |
| **Early exit** | `next(...)`, `any`, `islice` stop the whole chain |
| **Same shape for files, sockets, database cursors, API pages** | Anything that yields items |

Generator expressions make short stages one-liners:

```python
lines   = (l.rstrip("\n") for l in open("sales.csv"))
rows    = (l.split(",") for l in lines)
valid   = ((n, int(p), int(q)) for n, p, q in rows if int(p) > 0)
```

### `itertools`: ready-made stages

The standard library provides efficient building blocks, all lazy:

| Function | Does | Example |
|---|---|---|
| `islice(it, n)` / `islice(it, a, b)` | Take a slice from any iterator | First 5 lines |
| `chain(a, b)` / `chain.from_iterable(xs)` | Concatenate iterables | Read several files as one stream |
| `groupby(it, key)` | Group **consecutive** items sharing a key (input must be sorted by that key) | Runs of the same table |
| `batched(it, n)` (3.12) | Fixed-size chunks | Insert 500 rows at a time |
| `tee(it, n)` | Several independent iterators over one (buffers data) | Two passes over a stream |
| `accumulate(it)` | Running totals | Cumulative revenue |
| `takewhile` / `dropwhile` | Take / skip while a condition holds | Skip a header block |
| `zip_longest`, `product`, `permutations`, `combinations` | Pairing and combinatorics | Test cases |
| `count`, `cycle`, `repeat` | Infinite sources | IDs, round-robin |

```python
from itertools import chain, groupby, islice, accumulate

all_lines = chain(read_lines("jan.csv"), read_lines("feb.csv"))
first_ten = list(islice(all_lines, 10))

rows = sorted([("t1", 15), ("t2", 20), ("t1", 30)])         # groupby needs sorted input
for table, group in groupby(rows, key=lambda r: r[0]):
    print(table, sum(p for _, p in group))                  # t1 45, t2 20

print(list(accumulate([100, 50, 25])))                      # [100, 150, 175]
```

### Batching for efficiency

Per-item processing is clear but sometimes slow when each step has overhead (a database insert, an API call). Batch inside the pipeline:

```python
from itertools import batched          # Python 3.12; otherwise write a small helper

for batch in batched(valid_rows, 500):
    db.insert_many(batch)              # 500 rows per round trip, still constant memory
```

### Pitfalls of pipelines

- **Debugging is harder:** errors surface in the consumer; add logging in stages, or materialise a few items with `list(islice(stage, 5))` while developing
- **Single-use:** each stage can be iterated once; recreate the pipeline for a second pass
- **Hidden shared state:** a stage that holds a file open until it's exhausted; close early with `contextlib.closing` or a `with` in the consumer
- **Accidental materialisation:** `sorted`, `list`, `set`, `len(list(...))`, `reversed`, or `groupby` over unsorted data pull everything in; know which steps break laziness
- **Order of side effects:** because stages interleave, a print in stage 1 and one in stage 3 appear alternately, not as "all of stage 1 then all of stage 3"

### Async and generators

The same idea extends to **asynchronous generators** (`async def` with `yield`, consumed with `async for`) for streams such as paginated APIs or LLM token streaming: the next lesson and the LangGraph streaming lesson build on it.

### The whole answer, in one minute

> "A `for` loop calls `iter()` once and then `next()` until `StopIteration`; an iterable can produce iterators and be reused, whereas an iterator is a one-way cursor that is exhausted after one pass, and any object with `__iter__` and `__next__` follows the protocol. Rather than writing that by hand I use generator functions: a function containing `yield` returns a generator that runs only when asked, pausing at each `yield` with its local state intact and ending with `StopIteration`, which gives lazy, constant-memory, even infinite sequences, with `yield from` to delegate. Chaining generators makes a pipeline in which nothing runs until the consumer pulls, and each item flows through all stages before the next is read, so a huge file is processed in constant memory, with `itertools` supplying islice, chain, groupby, batched and accumulate, remembering that generators are single-use and that sorting or listing materialises everything."

### Reading the diagram

Four boxes: `source`, `generator`, `generator` and `consumer`. **The arrows show the direction the data moves, but the requests flow the opposite way: the consumer at the right pulls, each generator wakes only to supply one item, and so no stage runs ahead of the consumer.** Say what happens to the file if the consumer stops after the first result.

### What an interviewer will push on

*"Why is a generator pipeline memory-efficient?"* "Each stage handles one item at a time and passes it on lazily, so memory stays proportional to a single record instead of the whole dataset; and the work stops as soon as the consumer stops."

*"Where might laziness bite you?"* "Errors appear only on consumption, generators can be used once, resources like open files stay held until exhausted or closed, and functions such as `sorted`, `list` or `groupby` on unsorted data pull everything and defeat the laziness."

> **New words**
> - **Pipeline:** stages of generators chained together.
> - **Consumer:** the code that pulls values from a pipeline.
> - **Lazy evaluation:** doing work only when a value is demanded.
> - **`itertools`:** standard-library iterator building blocks.
> - **`groupby`:** groups consecutive items by key.
> - **`batched`:** splits an iterator into fixed-size chunks.
> - **Materialise:** collect all items into a list.
> - **Async generator:** a generator using `async` and `yield`.

### Check yourself

**1. When does a generator pipeline start doing work?**
Only when a consumer asks for the first value.

**2. Why must input to `itertools.groupby` be sorted by the key?**
It groups only consecutive items with equal keys, so unsorted data produces fragmented groups.
