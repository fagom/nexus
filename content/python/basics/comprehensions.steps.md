## 1
### Map: one output per input

Imagine a **photocopy shop with a stack of price tags**. The owner says: "For every tag in this pile, write a new tag with 20% added, and put the new tags in a fresh pile." The job has a clear shape: *take each item, transform it, collect the results*. You could do it in a loop:

```python
prices = [100, 250, 40]
with_gst = []
for price in prices:
    with_gst.append(price * 1.18)
```

That is three lines to say one idea. A **list comprehension** says it in one:

```python
with_gst = [price * 1.18 for price in prices]
print(with_gst)            # [118.0, 295.0, 47.2]
```

The caption: *"`[price * 1.2 for price in prices]`"*. The picture shows one box: `input`.

### Reading the syntax

```
[  expression   for   name   in   iterable  ]
   ───────────        ────        ────────
   what to build      each item   where from
```

Read it aloud: "a list of *expression* for each *name* in *iterable*." The brackets create a **new list**; the original is untouched. The loop variable (`price`) exists only inside the comprehension; it doesn't leak into the surrounding scope (a difference from a plain `for` loop).

The expression can be any computation: arithmetic, a method call, a function call, a conditional expression, a tuple:

```python
names = ["asha", "ravi", "meena"]
print([n.title() for n in names])               # ['Asha', 'Ravi', 'Meena']
print([len(n) for n in names])                  # [4, 4, 5]
print([(n, len(n)) for n in names])             # [('asha', 4), ('ravi', 4), ('meena', 5)]
print([n.upper() if len(n) > 4 else n for n in names])    # ['asha', 'ravi', 'MEENA']
```

Note the **conditional expression** (`a if cond else b`) sits in the *expression* part, because it chooses the value for every item.

### Why prefer comprehensions

| Benefit | Detail |
|---|---|
| **One idea, one line** | The shape "transform each item" is visible at once |
| **No half-built state** | No empty list and `append` ceremony; fewer places for mistakes |
| **Slightly faster** | The list is built in optimised internal code; typically 10–40% quicker than the equivalent `for` + `append` |
| **Declarative** | Says *what* the new list is, not *how* to build it |

It's a Python idiom: reviewers expect to see it for simple map/filter jobs.

### Comprehension versus `map`

`map(f, items)` does the same with a function, returning a lazy iterator:

```python
list(map(float, ["1.5", "2.5"]))               # [1.5, 2.5]
[float(s) for s in ["1.5", "2.5"]]             # same
```

Python style generally prefers the comprehension unless you already have a named function to apply (`map(str.strip, lines)` is fine).

### Working through a running example

A canteen records the weight of rice served each day in grams as text from a form:

```python
raw = ["250", "300", "275", "310"]
grams = [int(w) for w in raw]                   # [250, 300, 275, 310]
kilos = [g / 1000 for g in grams]               # [0.25, 0.3, 0.275, 0.31]
labels = [f"{k:.2f} kg" for k in kilos]         # ['0.25 kg', '0.30 kg', '0.28 kg', '0.31 kg']
```

Each line is one transformation step, and each is easy to check in isolation.

### Nested loops in a comprehension

A comprehension may contain more than one `for`, written in the same order as nested loops:

```python
tables = [["chai", "samosa"], ["tea"], ["coffee", "biscuit"]]
flat = [item for table in tables for item in table]
print(flat)             # ['chai', 'samosa', 'tea', 'coffee', 'biscuit']
```

Equivalent loop:

```python
flat = []
for table in tables:
    for item in table:
        flat.append(item)
```

Read left to right: the outer loop first, the inner loop second. A grid of pairs:

```python
pairs = [(row, col) for row in range(2) for col in range(3)]
# [(0,0), (0,1), (0,2), (1,0), (1,1), (1,2)]
```

When you need *independent* rows (remember the first lesson's trap), a comprehension builds a fresh inner list each time: `grid = [[0] * 3 for _ in range(3)]`.

### Reading the diagram

One box: `input`. **Everything starts from one input collection; a comprehension is a recipe applied to each item of it, and nothing happens to the input itself.** Say what `[n * n for n in [1, 2, 3]]` produces.

### What an interviewer will push on

*"What is a list comprehension and why use it?"* "A compact expression that builds a new list by applying an expression to each item of an iterable, optionally filtered. It states the transformation declaratively, avoids the init-and-append boilerplate and is a little faster than the equivalent loop."

*"What's the order of loops in a nested comprehension?"* "Left to right, same as the nested loops written out: the first `for` is the outer loop."

> **New words**
> - **Comprehension:** an expression building a collection from an iterable.
> - **Map:** transform each item.
> - **Iterable:** anything you can loop over.
> - **Expression part:** the part computing each output item.
> - **Loop variable:** the name bound to each item in turn.
> - **Conditional expression:** `a if cond else b`.
> - **Flatten:** turn nested lists into one list.
> - **Idiom:** a customary way to write something.

### Check yourself

**1. Does a list comprehension modify the original list?**
No: it builds a new list.

**2. In `[x for row in grid for x in row]`, which loop is the outer one?**
`for row in grid`.

## 2
### Filter: keep some

The caption: *"`[p for p in prices if p > 10]`"*. The picture adds `transform + filter`: `input → transform + filter`.

### Add an `if` to keep only some items

A **filter** keeps the items that pass a test. Back to the rice-weights example, keeping only unusually large servings:

```python
grams = [250, 300, 275, 310, 180]
large = [g for g in grams if g >= 300]
print(large)                          # [300, 310]
```

Shape:

```
[  expression   for   name   in   iterable   if   condition  ]
```

The `if` goes **after** the iterable and decides *whether an item is included at all*. Items failing the test are skipped; they aren't replaced by anything.

Combine transform and filter:

```python
names = ["asha", "", "ravi", "  ", "meena"]
clean = [n.strip().title() for n in names if n.strip()]
print(clean)                          # ['Asha', 'Ravi', 'Meena']
```

Read: "the stripped, title-cased name, for each name, if its stripped form is non-empty."

### Two different `if`s: filter versus choose

A source of confusion: `if` can appear in two places with different meanings.

```python
nums = [1, 2, 3, 4, 5, 6]

evens = [n for n in nums if n % 2 == 0]               # FILTER: [2, 4, 6]  (fewer items)
labels = ["even" if n % 2 == 0 else "odd" for n in nums]   # CHOOSE: 6 items, each labelled
```

| Where | Form | Effect |
|---|---|---|
| After the `for` | `[... for x in xs if cond]` | Drops items; output may be shorter |
| Before the `for` | `[a if cond else b for x in xs]` | Always one output per input; picks a value (needs `else`) |

A rule of thumb: a bare `if` with no `else` goes at the end; an `if ... else` goes at the front.

### Multiple conditions

```python
orders = [("chai", 15, True), ("jalebi", 30, False), ("samosa", 20, True)]
cheap_in_stock = [name for name, price, in_stock in orders if price <= 20 and in_stock]
print(cheap_in_stock)                 # ['chai', 'samosa']
```

Use `and` / `or` / `not` inside one `if`; or several `if` clauses (equivalent to `and`):

```python
[n for n in nums if n > 1 if n < 5]   # [2, 3, 4]
```

### Filtering with `in` and a set

```python
valid = {"chai", "tea", "coffee"}
requested = ["chai", "pizza", "tea", "burger"]
accepted = [r for r in requested if r in valid]       # fast: set membership is O(1)
rejected = [r for r in requested if r not in valid]
```

Remember the collections lesson: build the `valid` set once outside the comprehension, so the test is fast.

### Avoiding double work: the walrus operator

If the filter needs a computed value that you also want in the output, avoid computing it twice:

```python
# computes slow_score(x) twice per item:
[slow_score(x) for x in items if slow_score(x) > 0.5]

# once, with the walrus operator:
[score for x in items if (score := slow_score(x)) > 0.5]
```

### When a comprehension is NOT the right tool

Comprehensions are for *building a collection*. Prefer a plain loop when:

| Situation | Why a loop is better |
|---|---|
| You are doing it for **side effects** (printing, writing to a database, appending to another list) | `[print(x) for x in xs]` creates a useless list of `None`s: a loop says what you mean |
| The logic needs **several statements**, try/except, or multiple `elif` branches | A comprehension holds only an expression |
| It would need **more than two clauses** or nested loops with conditions | Readability collapses |
| You need to **stop early** (`break`) | Comprehensions can't break |
| It spans more than about **two lines** | Name the intermediate steps |

```python
# Hard to read:
result = [transform(a, b) for a in first if cond1(a) for b in second if cond2(a, b) and not skip(b)]

# Clearer:
result = []
for a in first:
    if not cond1(a):
        continue
    for b in second:
        if cond2(a, b) and not skip(b):
            result.append(transform(a, b))
```

Another rule: if a comprehension is hard to read aloud, split it or use a loop. Code is read far more often than written.

### Performance notes

- A comprehension is fast, but **it builds the entire list in memory**: for a million items you hold a million results. If you only need to loop once or feed `sum()`/`max()`/`any()`, use a **generator expression** (step 3) to avoid the list
- A comprehension creates the list once; calling `.append` in a loop has per-call overhead, hence the speed-up
- Don't concatenate in a loop with `+` (`result = result + [x]` copies the list every time: O(n²))

### A worked example: cleaning a messy column

```python
raw = [" 250 ", "300", "n/a", "275", "", "310 g", "-5"]

def to_grams(text):
    digits = text.strip().removesuffix(" g")
    return int(digits) if digits.lstrip("-").isdigit() else None

parsed = [to_grams(t) for t in raw]
print(parsed)                                  # [250, 300, None, 275, None, 310, -5]

valid = [g for g in parsed if g is not None and g > 0]
print(valid)                                   # [250, 300, 275, 310]
print(sum(valid) / len(valid))                 # 283.75
```

The messy logic lives in a named function (testable on its own), and the comprehensions just apply and filter. Two small comprehensions plus one function read better than one tangled expression.

### Reading the diagram

Two boxes: `input` and `transform + filter`. **The second box does two jobs on the stream of items: it decides which to keep and what each kept item turns into; items that fail the test never reach the output.** Say how many items `[g for g in [250, 300, 275, 310, 180] if g >= 300]` returns and why.

### What an interviewer will push on

*"Where does the `if` go: before or after the `for`?"* "A filter `if` without `else` goes after the iterable and drops items; a conditional expression `a if cond else b` goes before the `for` and chooses a value for every item."

*"When would you avoid a comprehension?"* "When the work is for side effects, needs several statements or early exit, or becomes hard to read; a plain loop or a named helper is clearer then."

> **New words**
> - **Filter:** keep only items that pass a test.
> - **Condition (`if` clause):** the test after the iterable.
> - **Walrus operator `:=`:** assign inside an expression.
> - **Side effect:** an action beyond producing a value.
> - **Generator expression:** a lazy comprehension.
> - **Helper function:** a named function holding the messy logic.
> - **Set membership:** fast `in` test using a set.
> - **Readability:** how easily others understand the code.

### Check yourself

**1. What's the difference between `[x for x in xs if x > 0]` and `[x if x > 0 else 0 for x in xs]`?**
The first drops non-positive items; the second keeps every item and replaces non-positive ones with 0.

**2. Why is `[print(x) for x in xs]` poor style?**
It builds a list of `None`s just for the side effect; a loop states the intent.

## 3
### Shapes: dicts, sets, generators

The caption: *"The same syntax builds `{k: v for …}`, `{x for …}` and lazy `(x for …)`."* The picture's last box: `output`.

### Same recipe, different containers

Only the brackets (and one detail) change:

| Brackets | Result | Example |
|---|---|---|
| `[ ... ]` | **list** | `[n * n for n in nums]` |
| `{ k: v ... }` | **dict** | `{n: n * n for n in nums}` |
| `{ x ... }` | **set** | `{len(w) for w in words}` |
| `( ... )` | **generator** (lazy) | `(n * n for n in nums)` |

### Dict comprehensions

```python
menu = ["chai", "samosa", "jalebi"]
name_length = {item: len(item) for item in menu}
print(name_length)                   # {'chai': 4, 'samosa': 6, 'jalebi': 6}

prices = {"chai": 15, "samosa": 20, "jalebi": 30}
with_gst = {name: round(p * 1.05, 2) for name, p in prices.items()}
cheap = {name: p for name, p in prices.items() if p <= 20}
by_price = {p: name for name, p in prices.items()}         # invert: values must be unique & hashable
```

Typical jobs: re-key a list by id (`{s.id: s for s in students}`), filter a dict, transform values, build lookup tables, and combine two lists (`dict(zip(keys, values))` or `{k: v for k, v in zip(keys, values)}`). If two items produce the same key, the **later one wins** silently.

### Set comprehensions

```python
words = ["tea", "chai", "tea", "coffee", "chai"]
lengths = {len(w) for w in words}          # {3, 4, 6}
unique_upper = {w.upper() for w in words}
```

Result is unordered and unique, perfect for "which distinct values appear?".

### Generator expressions: lazy

Square brackets build **everything now**. Round brackets build a **generator**: an object that produces values **one at a time, only when asked**. Think of a **tap versus a water tank**: the list is a full tank (all the water exists already, taking space); the generator is a tap (water appears as you open it).

```python
squares = (n * n for n in range(1_000_000))   # nothing computed yet; almost no memory used
print(next(squares))                           # 0
print(next(squares))                           # 1
print(sum(squares))                            # consumes the rest (still lazily, one at a time)
```

Memory comparison:

```python
import sys
big_list = [n for n in range(1_000_000)]
big_gen = (n for n in range(1_000_000))
print(sys.getsizeof(big_list))     # about 8,000,000 bytes (just the references; the ints cost more)
print(sys.getsizeof(big_gen))      # about 200 bytes
```

Generators are the right choice when you:

- Feed the result straight into a function that **consumes one item at a time**: `sum`, `min`, `max`, `any`, `all`, `sorted` (which needs all anyway), `"".join`, `set(...)`
- Process **big or infinite** data (lines of a huge file, a stream of events)
- May **stop early**: `any(x > 100 for x in values)` stops at the first match

```python
total = sum(price * qty for price, qty in lines)          # no intermediate list
has_bad = any(len(name) == 0 for name in names)           # stops at the first empty name
longest = max((len(l) for l in open("log.txt")), default=0)
first_big = next((x for x in values if x > 100), None)    # first match or None
```

When a generator expression is the only argument of a call, you can drop the extra parentheses: `sum(x*x for x in nums)`.

**Limits of generators:** you can consume them **only once**; you can't index them or take `len`; they can't be restarted. If you need to loop twice, make a list. They also hide errors until consumed (the expression runs lazily), which can make exceptions appear far from where the generator was created.

```python
gen = (n for n in [1, 2, 3])
print(list(gen))      # [1, 2, 3]
print(list(gen))      # []   already used up!
```

(The deeper module's iterators and generators lesson explains the machinery, including generator functions with `yield`.)

### Choosing the output container

| You want | Use |
|---|---|
| Ordered results you'll index, reuse or loop several times | list comprehension |
| Lookup by key | dict comprehension |
| Unique items, fast membership | set comprehension |
| One pass, large data, or feeding `sum/any/max/join` | generator expression |
| Fixed, immutable result | `tuple(x for x in ...)` |

### Scope and gotchas

```python
x = "outer"
squares = [x * x for x in range(3)]
print(x)               # outer — the comprehension's x is local to it (unlike a for loop)
```

```python
# Late binding with lambdas inside comprehensions (the functions lesson)
fns = [lambda: i for i in range(3)]
print([f() for f in fns])           # [2, 2, 2]  — all see the final i
fns = [lambda i=i: i for i in range(3)]      # fix: bind now → [0, 1, 2]
```

```python
# Don't build giant lists you only iterate once
for line in [l.strip() for l in huge_file]:     # builds the entire list first
    ...
for line in (l.strip() for l in huge_file):     # one line at a time
    ...
```

### A worked example: from raw lines to a report

```python
lines = ["chai,15,3", "samosa,20,2", "bad line", "chai,15,1", "jalebi,30,0"]

rows = (l.split(",") for l in lines)                          # lazy: split each line
good = [(n, int(p), int(q)) for n, p, q in (r for r in rows if len(r) == 3)]
# [('chai', 15, 3), ('samosa', 20, 2), ('chai', 15, 1), ('jalebi', 30, 0)]

revenue_by_item = {}
for name, price, qty in good:
    revenue_by_item[name] = revenue_by_item.get(name, 0) + price * qty
print(revenue_by_item)                 # {'chai': 60, 'samosa': 40, 'jalebi': 0}

sold = {n for n, _, q in good if q > 0}                       # set: items actually sold
print(sorted(sold))                    # ['chai', 'samosa']
total = sum(p * q for _, p, q in good)                        # generator into sum
print(total)                           # 100
```

Trace: "bad line" splits into one field, so it fails `len(r) == 3` and is dropped. Chai revenue: 15×3 + 15×1 = 60; samosa 20×2 = 40; jalebi 30×0 = 0. Total = 60 + 40 + 0 = 100.

### The whole answer, in one minute

> "A comprehension builds a collection from an iterable in one expression: `[expr for x in xs if cond]` maps and filters, with a bare `if` after the loop to drop items and an `a if cond else b` before it to choose a value. The same syntax gives dicts with `{k: v for ...}`, sets with `{x for ...}`, and lazy generators with round brackets, which compute one item at a time, use almost no memory, can stop early with `any` or `next`, and can be consumed only once. I use comprehensions for simple transformations and filters, move complicated logic into named helper functions, and fall back to a loop when there are side effects, several statements, early exits or more than about two clauses, and I reach for a generator expression whenever the result is only going into `sum`, `max`, `any` or a `join`."

### Reading the diagram

Three boxes: `input`, `transform + filter` and `output`. **The output box is where you choose the container: a list when you need everything, a dict for lookups, a set for uniqueness, a generator when you want values only as they are needed.** Say which of these four results can be iterated only once.

### What an interviewer will push on

*"List comprehension versus generator expression?"* "The list builds every result immediately in memory and can be reused and indexed; the generator produces values lazily one at a time, uses almost no memory and can stop early, but is single-use. I use generators when feeding `sum`, `any` or `join` or processing large streams."

*"How do you build a dict from two lists?"* "`dict(zip(keys, values))`, or `{k: v for k, v in zip(keys, values)}` when I need to transform or filter; later duplicate keys overwrite earlier ones."

> **New words**
> - **Dict / set comprehension:** builds a dict / set in one expression.
> - **Generator expression:** a lazy, one-pass sequence of values.
> - **Lazy evaluation:** computing values only when requested.
> - **`next()`:** gets the next value from an iterator.
> - **Single-use:** can be consumed only once.
> - **Inverting a dict:** swapping keys and values.
> - **Late binding:** a closure seeing a variable's final value.
> - **Streaming:** processing data item by item.

### Check yourself

**1. Why is `sum(x * x for x in nums)` better than `sum([x * x for x in nums])` for huge input?**
The generator avoids building a big intermediate list, so memory stays small.

**2. What happens if you iterate a generator twice?**
The second pass yields nothing, because it was exhausted.
