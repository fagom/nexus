## 1
### Branch: conditions

Think of a **traffic policeman at a crossing**. He looks at the situation and chooses: if an ambulance is coming, wave it through; otherwise, if the signal is green, let the cars go; otherwise stop them. He checks the possibilities *in order* and acts on the first that applies. A program's `if / elif / else` is that policeman: it tests conditions top to bottom and runs the block under the first one that is true.

The caption: *"`if`, `elif`, `else`, and the expression form `a if cond else b`."* The picture shows one box: `items`.

### The shape of a condition

```python
fare = 40
age = 67

if age < 5:
    ticket = 0
elif age >= 60:
    ticket = fare // 2          # senior concession: half fare
else:
    ticket = fare

print(ticket)                   # 20
```

Four things to notice:

1. **Indentation is the syntax.** The block under `if` is whatever is indented by the same amount (four spaces by convention). There are no braces. Mixing tabs and spaces is an error
2. A **colon** ends each condition line
3. Only **one** branch runs: the first whose condition is true. `elif age >= 60` is only checked if `age < 5` was false
4. `else` is optional and catches everything else

### What counts as a condition

Any expression can be tested; Python uses its **truthiness** (the previous lesson): `False`, `None`, `0`, empty containers and empty strings are false; most else is true.

```python
queue = ["Asha", "Ravi"]
if queue:                        # non-empty list → True
    print("next:", queue[0])
```

Comparison operators: `==`, `!=`, `<`, `<=`, `>`, `>=`, `is`, `is not`, `in`, `not in`. They **chain**: `0 <= age < 120` means `0 <= age and age < 120`, and reads like mathematics.

Boolean operators `and`, `or`, `not` **short-circuit** and return one of their operands, not just `True` or `False`:

```python
name = "" or "guest"              # "guest": `or` returns the first truthy operand (or the last)
count = items and len(items)      # `and` returns the first falsy operand, else the last
```

That is how people write defaults: `port = configured_port or 8080`. Careful: `0` is falsy, so a legitimate port `0` would be replaced. When zero or empty is valid, test `is None` explicitly:

```python
timeout = user_timeout if user_timeout is not None else 30
```

### The conditional expression

For a simple choice between two *values*, use the expression form:

```python
label = "adult" if age >= 18 else "minor"
```

It reads "label is 'adult' if age ≥ 18, otherwise 'minor'". It is an **expression** (produces a value) so it fits inside a `return`, an argument or an f-string. Keep it to one simple condition; nested ones become unreadable.

### Guard clauses: flatter code

Deeply nested `if`s are hard to read:

```python
def charge(account, amount):
    if account is not None:
        if account.active:
            if amount > 0:
                if account.balance >= amount:
                    account.balance -= amount
                    return "ok"
    return "failed"
```

Use **guard clauses**: check the bad cases first and return early, leaving the main path unindented:

```python
def charge(account, amount):
    if account is None or not account.active:
        return "no active account"
    if amount <= 0:
        return "invalid amount"
    if account.balance < amount:
        return "insufficient funds"
    account.balance -= amount
    return "ok"
```

Each failure has its own clear message, and the successful path reads straight down the page.

### Common pitfalls in conditions

| Mistake | Fix |
|---|---|
| `if x == True:` | `if x:` |
| `if x == None:` | `if x is None:` |
| `if a == 1 or 2:` (always true: `2` is truthy) | `if a in (1, 2):` |
| `if len(items) > 0:` | `if items:` (idiomatic) |
| Comparing floats with `==` | `math.isclose(a, b)` |
| Assigning where you meant comparing (`=` vs `==`) | Python refuses `if x = 3` as a syntax error, which protects you |
| Forgetting `elif` ordering, e.g. testing `age >= 18` before `age >= 60` | Put the most specific condition first |

### The walrus operator

`:=` assigns *and* yields the value inside an expression, avoiding a repeated computation:

```python
if (n := len(queue)) > 10:
    print(f"{n} people waiting, open another counter")
```

Use sparingly; it helps in `while` loops and comprehensions but harms readability if overused.

### Reading the diagram

One box: `items`. **The picture begins with the data that the conditions and loops will examine: before any decision is made there is simply a collection of things to look at.** Say which branch runs for age 3, age 67 and age 30 in the fare example.

### What an interviewer will push on

*"What does `if x:` test?"* "The truthiness of `x`: `False`, `None`, zero, and empty strings and containers are false; everything else is true. When zero or empty is a valid value I test `x is None` or compare explicitly."

*"What is short-circuit evaluation?"* "`and` and `or` stop as soon as the result is known and return one of their operands, so `a or b` returns `a` if truthy else `b`, and the right side isn't evaluated unless needed; this is used for defaults and guards, with the caveat about legitimate falsy values."

> **New words**
> - **Condition:** an expression tested for truth.
> - **`elif`:** "else if", the next condition to try.
> - **Truthiness:** whether an object counts as true.
> - **Short-circuit:** stopping evaluation once the outcome is known.
> - **Conditional expression:** `a if cond else b`.
> - **Guard clause:** an early return for a bad case.
> - **Chained comparison:** `0 <= x < 10`.
> - **Walrus operator `:=`:** assign inside an expression.

### Check yourself

**1. What does `if a == 1 or 2:` do?**
It's always true, because `2` is truthy on its own; write `a in (1, 2)`.

**2. Why prefer guard clauses to deep nesting?**
They handle failures first with clear messages and leave the main path flat and readable.

## 2
### Loop: iterate the thing itself

The caption: *"`for name in names` reads better and breaks less than indexing with `range(len(names))`."* The picture adds `loop`: `items → loop`.

### `for` walks over a collection

Imagine a **bank clerk with a stack of cheques**. She doesn't number the cheques and ask for "cheque 0, cheque 1…"; she just takes the next one from the stack until it is empty. Python's `for` loop does that: it takes each item in turn from any **iterable** (a list, a string, a dictionary, a file, a range, a generator).

```python
orders = ["chai", "samosa", "jalebi"]

for item in orders:
    print("serving", item)
```

Compare the style carried over from other languages:

```python
for i in range(len(orders)):          # works, but clumsy and error-prone
    print("serving", orders[i])
```

The direct form has no index to get wrong, no off-by-one, and works for things that can't be indexed at all (files, generators, sets).

### When you need the position: `enumerate`

```python
for number, item in enumerate(orders, start=1):
    print(f"{number}. {item}")
# 1. chai
# 2. samosa
# 3. jalebi
```

`enumerate` yields `(index, item)` pairs; `start=1` begins counting at 1. The pair is **unpacked** into two names in the loop header.

### Two collections together: `zip`

```python
items  = ["chai", "samosa", "jalebi"]
prices = [15, 20, 30]
for item, price in zip(items, prices):
    print(item, price)
```

`zip` pairs elements position by position and stops at the shortest input (use `zip(..., strict=True)` in Python 3.10+ to raise an error if lengths differ, which catches data bugs). To build a dictionary: `dict(zip(items, prices))`.

### Dictionaries

```python
menu = {"chai": 15, "samosa": 20}
for name in menu:                 # iterates KEYS
    ...
for name, price in menu.items():  # key and value together: the usual form
    print(name, price)
for price in menu.values():
    ...
```

### `range`, the counting iterable

`range(5)` gives 0,1,2,3,4; `range(2, 10, 3)` gives 2,5,8. It's lazy: `range(10**9)` takes no memory. Use it when you really need numbers, such as repeating something n times: `for _ in range(3):` (underscore means "I don't use the value").

### `while`: loop until a condition changes

```python
tokens = 5
while tokens > 0:
    print("serving customer", tokens)
    tokens -= 1
```

Use `while` when you *don't know in advance* how many iterations: reading until the user types "quit", retrying until success, processing a queue until empty. The risk is an **infinite loop**: make sure something inside the body moves the condition toward false.

```python
while True:
    line = input("order> ")
    if line == "done":
        break
    print("noted:", line)
```

### `break`, `continue` and the loop `else`

| Statement | Effect |
|---|---|
| `break` | Leave the loop immediately |
| `continue` | Skip the rest of this iteration; go to the next |
| `else` on a loop | Runs **only if the loop finished without `break`** |

The loop-`else` is unusual and perfect for searching:

```python
for seat in seats:
    if seat.free:
        book(seat)
        break
else:
    print("house full")           # runs only if no free seat triggered `break`
```

Without it you would need a flag variable (`found = False`). Many people avoid `else` on loops because it is surprising; a small function with an early `return` is an equally clear alternative.

### Don't change a list while iterating over it

```python
nums = [2, 4, 6, 8]
for n in nums:
    if n % 2 == 0:
        nums.remove(n)            # removing shifts the later items left, so the loop skips some
print(nums)                       # [4, 8]  — every number was even, yet two are left
```

Removing an item moves the rest one place left, but the loop's position still advances, so the next item is jumped over. Build a new list instead: `odds = [n for n in nums if n % 2]` (the comprehensions lesson), or iterate over a copy: `for n in nums[:]`.

### Reading the diagram

Two boxes: `items` and `loop`, joined by an arrow. **Data flows from the collection into the loop: each trip around hands the loop body the next item, and the body never has to know where in the collection it is.** Say which built-in gives you both the position and the item.

### What an interviewer will push on

*"Why is `for item in items` preferred over `range(len(items))`?"* "It iterates the elements directly, avoiding index errors, and works with any iterable, including files and generators; if I need positions, `enumerate` supplies them."

*"What does `else` on a loop do?"* "It runs when the loop completes normally without hitting `break`; it's handy for search loops where reaching the end means 'not found'."

> **New words**
> - **Iterable:** anything you can loop over.
> - **`enumerate`:** yields (index, item) pairs.
> - **`zip`:** pairs items from several iterables.
> - **`range`:** a lazy sequence of integers.
> - **`break` / `continue`:** leave the loop / skip to the next iteration.
> - **Loop `else`:** runs if no `break` occurred.
> - **Unpacking:** assigning parts of a tuple to several names.
> - **Infinite loop:** a loop whose condition never becomes false.

### Check yourself

**1. How do you loop with a counter starting at 1?**
`for n, item in enumerate(items, start=1):`.

**2. What happens when `zip` gets lists of different lengths?**
It stops at the shortest (or raises with `strict=True`).

## 3
### Match: match on shape

The caption: *"`match event: case {"type": "click", "x": x}:` tests structure and binds `x`."* The picture's last box: `result`.

### A long chain of ifs, restated

Suppose a program receives **events** as dictionaries, as a web or game front end might send them:

```python
event = {"type": "click", "x": 120, "y": 45}
```

The old way:

```python
if event["type"] == "click":
    x, y = event["x"], event["y"]
    handle_click(x, y)
elif event["type"] == "key":
    handle_key(event["key"])
elif event["type"] == "scroll" and event["delta"] != 0:
    handle_scroll(event["delta"])
else:
    ignore()
```

It works, but the *structure* of each message is buried in index lookups. **Structural pattern matching** (`match`, Python 3.10+) lets you write the *shape* you expect and extract parts in one go:

```python
match event:
    case {"type": "click", "x": x, "y": y}:
        handle_click(x, y)
    case {"type": "key", "key": key}:
        handle_key(key)
    case {"type": "scroll", "delta": delta} if delta != 0:
        handle_scroll(delta)
    case _:
        ignore()
```

Each `case` is a **pattern**: a template that the value must fit. When it fits, the names inside the pattern (`x`, `y`, `key`, `delta`) are **bound** to the matching parts. Cases are tried in order; the first match wins; `_` is the wildcard that matches anything.

### What patterns can look like

| Pattern | Matches | Example |
|---|---|---|
| **Literal** | An equal value | `case 404:` , `case "quit":` |
| **Capture** | Anything; binds the name | `case other:` |
| **Wildcard** `_` | Anything; binds nothing | `case _:` |
| **Alternatives** `\|` | Any of several | `case "q" \| "quit" \| "exit":` |
| **Sequence** | A list/tuple of given shape | `case [x, y]:`, `case [first, *rest]:` |
| **Mapping** | A dict containing these keys | `case {"type": "click", "x": x}:` (extra keys are ignored) |
| **Class** | An instance with these attributes | `case Point(x=0, y=y):` |
| **Guard** `if` | Extra condition after a match | `case [x, y] if x == y:` |
| **As-pattern** | Bind the whole thing too | `case [_, _] as pair:` |

Sequence patterns shine for command parsing:

```python
command = "go north".split()          # ['go', 'north']

match command:
    case ["go", direction]:
        move(direction)
    case ["pick", "up", *things]:
        take(things)                   # things is a list of the remaining words
    case ["quit"] | ["exit"]:
        stop()
    case []:
        pass                           # empty input
    case _:
        print("unknown command")
```

### Matching classes

With dataclasses (the classes lesson) patterns read like the data itself:

```python
from dataclasses import dataclass

@dataclass
class Circle:  r: float
@dataclass
class Rect:    w: float; h: float

def area(shape):
    match shape:
        case Circle(r=r):    return 3.14159 * r * r
        case Rect(w=w, h=h): return w * h
        case _:              raise TypeError(f"not a shape: {shape!r}")
```

### Careful: capture versus constant

A bare name in a pattern **captures** (binds) rather than compares:

```python
RED = "red"
match colour:
    case RED:            # NOT a comparison: this binds the name RED to colour and always matches!
        ...
```

To compare against a constant, use a **dotted name** (`Colour.RED`) or a literal. This is the most common mistake with `match`.

### When to use it, and when not

| Use `match` when | Use `if`/`elif` when |
|---|---|
| You branch on the **structure** of data: messages, commands, ASTs, API payloads | You compare a **simple condition or a range** (`age >= 60`) |
| You want to destructure and test at once | Two or three simple branches |
| There are many shapes to handle | The decision depends on computed expressions |

For a single value picked from a set of constants, a **dictionary lookup** is often best:

```python
handlers = {"click": handle_click, "key": handle_key}
handlers.get(event["type"], ignore)(event)
```

### Putting loops and conditions together: a worked example

Process a batch of events and total the clicks:

```python
events = [
    {"type": "click", "x": 10, "y": 5},
    {"type": "key", "key": "a"},
    {"type": "click", "x": 99, "y": 12},
    {"type": "scroll", "delta": 0},
]

clicks = 0
unknown = []
for event in events:
    match event:
        case {"type": "click"}:
            clicks += 1
        case {"type": "key" | "scroll"}:
            pass                                   # known but ignored here
        case _:
            unknown.append(event)

print(clicks, len(unknown))                        # 2 0
```

Trace: event 1 matches the click case (clicks = 1); event 2 is a key (pass); event 3 is a click (clicks = 2); event 4 is a scroll (pass). Result `2 0`.

### The result box

The final box in the picture, `result`, is what the loop and the matching *produce*: counts, a new list, a decision. Prefer to **return** a result from a function rather than printing or modifying globals, so the logic is testable (the testing lesson).

### The whole answer, in one minute

> "Python's `if`, `elif` and `else` test conditions in order and run the first true branch, using truthiness, so `if items:` means non-empty, and `is None` when zero or empty is valid; `and` and `or` short-circuit and return operands, and the `a if cond else b` expression picks a value; I use guard clauses to avoid deep nesting. `for` iterates the collection itself, with `enumerate` for positions, `zip` for parallel sequences and `.items()` for dictionaries, `while` for an unknown count, and `break`, `continue` and the loop `else` for control; I never mutate a list while iterating it. For branching on the shape of data, `match` with literal, sequence, mapping and class patterns, guards and wildcards extracts parts as it tests, remembering that a bare name captures rather than compares."

### Reading the diagram

Three boxes: `items`, `loop` and `result`. **Items go through the loop, and the loop body's decisions, conditions or `match` cases, produce the result; that straight line is a good design to aim for, with each stage doing one job.** Say what the `match` in the batch example does with a scroll event whose `delta` is 0.

### What an interviewer will push on

*"What is structural pattern matching and how is it different from switch?"* "`match` compares the shape of a value against patterns, literals, sequences, mappings and class patterns, binds names to the parts it matches, supports guards and alternatives, and tries cases in order; unlike a C switch it destructures data rather than only comparing constants."

*"What's the capture-versus-constant pitfall?"* "A plain name in a `case` binds the value instead of comparing to it, so it always matches; to compare to a constant you must use a literal or a dotted name such as `Colour.RED`."

> **New words**
> - **Pattern matching:** testing a value's structure and binding parts.
> - **Pattern:** the template in a `case`.
> - **Capture:** a name in a pattern that binds a value.
> - **Wildcard `_`:** matches anything without binding.
> - **Guard:** an `if` after a pattern.
> - **Destructuring:** pulling a structure apart into names.
> - **Dotted name:** `Colour.RED`, compared by value in patterns.
> - **Dispatch table:** a dict mapping keys to functions.

### Check yourself

**1. What does `case [first, *rest]:` match?**
A sequence with at least one element, binding the first and the remaining items as a list.

**2. Why does `case RED:` (with `RED = "red"`) always match?**
A bare name is a capture pattern that binds the value; use a literal or `Colour.RED` to compare.
