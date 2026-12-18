## 1
### Define: signature first

Imagine a **vending machine**. Its front panel tells you everything you need: which buttons to press (the inputs), which are optional (a choice of sugar), and what you get out (a cup of tea). You don't need to look inside to use it. A function's **signature**, its name, parameters and defaults, is that front panel. A caller should be able to read it and know how to use the function without reading the body.

The caption: *"Names, defaults and type hints are the contract a caller reads."* The picture shows one box: `caller`.

### The basics

```python
def total_bill(prices, tax_rate=0.05, discount=0):
    """Return the amount payable for a list of prices."""
    subtotal = sum(prices) - discount
    return round(subtotal * (1 + tax_rate), 2)

print(total_bill([15, 20, 30]))                  # 68.25
print(total_bill([15, 20, 30], 0.18))            # 76.7
print(total_bill([15, 20, 30], discount=10))     # 57.75
```

- `def` creates a function object and binds it to the name `total_bill`
- **Parameters** are the names in the signature; **arguments** are the values you pass
- `tax_rate=0.05` is a **default**: used when the caller omits it
- `return` sends a value back; a function with no `return` returns `None`
- The string at the top is a **docstring**, shown by `help(total_bill)` and editors

### How arguments are matched

Three ways to pass arguments:

```python
total_bill([15, 20], 0.18, 5)                 # positional: matched by position
total_bill(prices=[15, 20], discount=5)        # keyword: matched by name; order doesn't matter
total_bill([15, 20], tax_rate=0.18)            # mix: positional first, then keywords
```

Keyword arguments make calls self-documenting: `total_bill(prices, 0.18, 5)` leaves a reader wondering what 5 is; `total_bill(prices, discount=5)` does not.

### Controlling how callers pass arguments

Two special markers in the signature:

```python
def make_order(item, /, quantity=1, *, extra_sugar=False, table):
    ...
```

| Marker | Meaning |
|---|---|
| `/` | Parameters **before** it are **positional-only** (callers can't use their names) |
| `*` | Parameters **after** it are **keyword-only** (callers must name them) |

Here: `item` must be positional; `quantity` can be either; `extra_sugar` and `table` must be passed by keyword. Keyword-only parameters prevent a whole class of mistakes: `make_order("chai", 2, True, 7)` is unreadable, while `make_order("chai", 2, extra_sugar=True, table=7)` is clear. Use `*` before boolean "flags" and options.

### `*args` and `**kwargs`

```python
def log(message, *args, **kwargs):
    print(message, args, kwargs)

log("order", 1, 2, table=7, urgent=True)
# order (1, 2) {'table': 7, 'urgent': True}
```

- `*args` collects extra **positional** arguments into a **tuple**
- `**kwargs` collects extra **keyword** arguments into a **dict**

They also work in the other direction, to **unpack** a sequence or dict into arguments:

```python
prices = [15, 20, 30]
print(max(*prices))                       # same as max(15, 20, 30)
options = {"tax_rate": 0.18, "discount": 5}
print(total_bill(prices, **options))      # same as total_bill(prices, tax_rate=0.18, discount=5)
```

Use `*args/**kwargs` for wrappers and forwarding (a decorator passes everything through), not as a lazy way to avoid naming parameters, because they hide the contract.

### Type hints

```python
def total_bill(prices: list[float], tax_rate: float = 0.05, discount: float = 0) -> float:
    ...
```

Hints say what goes in and comes out. Python ignores them at run time; **editors and checkers (mypy, pyright)** use them to catch mistakes, and readers use them as documentation. Common forms: `list[int]`, `dict[str, float]`, `tuple[int, str]`, `str | None` (or `Optional[str]`), `Callable[[int], str]`, `Iterable[str]`.

### Return values: one thing, clearly

Return a **single value**; if you need several, return a tuple or (better, for more than two) a small dataclass or named tuple:

```python
def stats(prices):
    return min(prices), max(prices), sum(prices) / len(prices)

low, high, mean = stats([15, 20, 30])     # tuple unpacking at the call
```

Avoid returning different types depending on the situation (a list sometimes, `None` other times, `False` on error), because callers must guess. Prefer raising an exception for failure (the errors lesson) or returning `None` only when "nothing found" is a normal outcome and say so in the hint (`-> Order | None`).

### Functions should do one thing

| Smell | Improvement |
|---|---|
| A name containing "and" (`validate_and_save`) | Split in two |
| Many parameters (more than ~5) | Group related ones into a dataclass |
| Boolean flag parameters that switch behaviour | Two functions, or keyword-only |
| Mutates arguments *and* returns a value | Choose one; document it (the values lesson) |
| Reads/writes globals | Pass inputs in, return outputs |
| Does I/O and computation together | Separate the pure calculation (easy to test) from the I/O |

### Docstrings

```python
def total_bill(prices, tax_rate=0.05, discount=0):
    """Return the payable amount.

    prices: item prices in rupees.
    tax_rate: fraction added after the discount (0.05 = 5%).
    discount: rupees subtracted before tax.
    """
```

One-line summary first; then details of parameters, return value and exceptions raised. Keep it true: an outdated docstring is worse than none.

### Reading the diagram

One box: `caller`. **The caller is the only party who sees the signature: it decides what to pass, and everything it needs to know must be visible in names, defaults and hints.** Say what `total_bill(prices, discount=5)` leaves at its default.

### What an interviewer will push on

*"What are `*args` and `**kwargs`?"* "`*args` collects extra positional arguments into a tuple and `**kwargs` collects extra keyword arguments into a dict; with `*` and `**` at a call site they unpack sequences and dicts into arguments. They're useful for forwarding in wrappers but shouldn't replace a clear signature."

*"What are keyword-only parameters for?"* "Parameters after a bare `*` must be named by the caller, which stops positional mix-ups, especially for boolean flags and options, and lets the API evolve safely."

> **New words**
> - **Signature:** a function's name, parameters and defaults.
> - **Parameter / argument:** the name in the definition / the value passed.
> - **Default value:** used when an argument is omitted.
> - **Keyword-only / positional-only:** must be named / must not be named.
> - **`*args` / `**kwargs`:** collect extra positional / keyword arguments.
> - **Docstring:** the string documenting a function.
> - **Type hint:** an annotation of expected types.
> - **Unpacking (`*`, `**`):** spreading a sequence or dict into arguments.

### Check yourself

**1. What does a function without a `return` statement return?**
`None`.

**2. Why make a boolean flag keyword-only?**
So calls name it (`extra_sugar=True`) and can't be mixed up positionally.

## 2
### Pass: functions are values

The caption: *"Give `sorted` a `key` function, store functions in a dict, return one from another."* The picture adds `function`: `caller → function`.

### A function is an object like any other

Recall the first lesson: names point at objects, and a function is an object. So you can put it in a variable, store it in a list or dict, pass it as an argument and return it from another function. Languages that allow this have **first-class functions**.

```python
def tax(amount): return amount * 0.05
def double(amount): return amount * 2

f = tax                       # no parentheses: the function itself, not a call
print(f(200))                 # 10.0
```

`tax` is the function; `tax(200)` is the *result of calling it*. Forgetting the difference (`f = tax()` raises an error; `callback=handler()` passes the result instead of the function) is a classic slip.

### Passing a function to another function

The standard library is full of this. `sorted` takes a **key function** that says how to compute the sort value of each item:

```python
orders = [("chai", 15), ("samosa", 20), ("biscuit", 5)]

print(sorted(orders))                              # by name (tuple order)
print(sorted(orders, key=lambda o: o[1]))          # by price: [('biscuit', 5), ('chai', 15), ('samosa', 20)]
print(max(orders, key=lambda o: o[1]))             # ('samosa', 20)
```

`lambda o: o[1]` is a tiny anonymous function: parameters before the colon, a single expression after, and its value is returned. For anything longer than one expression, write a `def` with a name. Often there's a ready-made helper:

```python
from operator import itemgetter
sorted(orders, key=itemgetter(1))
```

Other functions that take functions: `map(f, items)`, `filter(pred, items)`, `min`/`max(key=...)`, `functools.reduce`, and many frameworks' callbacks (`button.on_click(handler)`).

```python
def apply_all(items, fn):
    return [fn(x) for x in items]

print(apply_all([100, 200], tax))     # [5.0, 10.0]
```

### Storing functions: dispatch tables

A dictionary of functions replaces a long `if/elif` chain:

```python
operations = {
    "tax": tax,
    "double": double,
    "half": lambda a: a / 2,
}

def run(op_name, amount):
    try:
        return operations[op_name](amount)
    except KeyError:
        raise ValueError(f"unknown operation {op_name!r}") from None

print(run("half", 80))                # 40.0
```

Adding an operation is one new dictionary entry; the lookup code never changes. This **dispatch table** is the Pythonic "strategy pattern".

### Returning a function

A function can build and return another function, customised by its arguments:

```python
def make_discount(percent):
    def apply(amount):
        return amount * (1 - percent / 100)
    return apply

festive = make_discount(20)
print(festive(500))                   # 400.0
print(make_discount(10)(500))         # 450.0
```

`make_discount(20)` returns the inner function `apply`, which *remembers* `percent`. That memory is the subject of step 3 (closures).

### `functools.partial`: pre-fill arguments

```python
from functools import partial

round2 = partial(round, ndigits=2)
print(round2(3.14159))                # 3.14
gst18 = partial(total_bill, tax_rate=0.18)
```

`partial` builds a new function with some arguments fixed: lighter than a lambda for simple cases and easier to pickle.

### Higher-order thinking

A function that takes or returns functions is **higher-order**. Seeing them lets you remove duplication:

```python
# Duplicated:
def total_with_tax(prices): return sum(p * 1.05 for p in prices)
def total_with_discount(prices): return sum(p * 0.9 for p in prices)

# Parametrised:
def total_with(prices, rule): return sum(rule(p) for p in prices)
total_with(prices, lambda p: p * 1.05)
```

The varying part (the rule) is a parameter; the shared part (summing) is written once.

### Callables and methods

Anything you can call with `()` is a **callable**: functions, lambdas, classes (calling a class creates an instance), bound methods (`order.append` is a callable already attached to `order`), and objects with a `__call__` method. `callable(obj)` tests it. Type hint: `Callable[[float], float]` means "a function taking a float and returning a float".

### Functions and the values lesson

Parameters are names bound to the caller's objects (lesson 1, step 2). A function that receives a list can mutate it; one that receives an int cannot change the caller's number. When passing callbacks that hold state, ensure shared mutable state is intended.

### Reading the diagram

Two boxes: `caller` and `function`, joined by an arrow. **The arrow now carries something unusual: besides data, the caller can hand over a function as an argument, so the second box can be told how to behave, not only what to work on.** Say what `sorted(orders, key=lambda o: o[1])` passes to `sorted` and what `sorted` does with it.

### What an interviewer will push on

*"What does 'functions are first-class' mean in Python?"* "Functions are objects: they can be assigned to names, stored in containers, passed as arguments and returned from other functions, which enables callbacks, key functions, dispatch tables and decorators."

*"Lambda versus def?"* "A lambda is an anonymous single-expression function, convenient for short keys and callbacks; for anything with statements, a name, a docstring or reuse, I write a normal `def`."

> **New words**
> - **First-class function:** a function treated as a value.
> - **Higher-order function:** one that takes or returns functions.
> - **Key function:** tells `sorted`/`max` what to compare.
> - **Lambda:** an anonymous one-expression function.
> - **Dispatch table:** a dict from names to functions.
> - **`functools.partial`:** a function with some arguments pre-filled.
> - **Callable:** anything that can be called with parentheses.
> - **Callback:** a function passed to be called later.

### Check yourself

**1. What is the difference between `f = tax` and `f = tax(100)`?**
The first binds the function itself; the second calls it and binds the result.

**2. How does a dispatch dict beat a long `if/elif` chain?**
Adding a case is one entry, and the lookup code stays unchanged.

## 3
### Closure: remembered variables

The caption: *"An inner function keeps access to the variables of the function that made it."* The picture's last box: `return value`.

### The puzzle

```python
def make_discount(percent):
    def apply(amount):
        return amount * (1 - percent / 100)
    return apply

festive = make_discount(20)
print(festive(500))          # 400.0
```

When `make_discount(20)` finishes, its local variable `percent` should vanish, since local names live only while the function runs. Yet `festive(500)` still knows `percent` is 20. How?

Because `apply` is a **closure**: a function bundled with the variables from the enclosing scope that it uses. Think of a **tiffin box packed at home**: when it reaches the office, it still contains the food prepared earlier. The inner function carries its packed variables with it.

```
make_discount(20)  ──▶  apply  ┐
                               ├─ closure cell: percent ──▶ 20
make_discount(10)  ──▶  apply' ┘  (a separate cell: percent ──▶ 10)
```

Each call to `make_discount` creates a *new* `apply` with its *own* remembered `percent`. `festive` and `diwali = make_discount(30)` don't interfere.

You can inspect it:

```python
print(festive.__closure__[0].cell_contents)     # 20
print(festive.__code__.co_freevars)              # ('percent',)
```

Variables an inner function uses from an outer scope are called **free variables**.

### A closure holds state without a class

```python
def make_counter():
    count = 0
    def next_number():
        nonlocal count               # we want to REBIND the outer variable, not make a local one
        count += 1
        return count
    return next_number

token = make_counter()
print(token(), token(), token())     # 1 2 3
other = make_counter()
print(other())                       # 1   independent state
```

`nonlocal` is needed because assigning to `count` would otherwise create a new local name (the LEGB rule from the first lesson). Reading a free variable needs no declaration; **rebinding** one does. (Mutating an object, like `items.append(x)`, needs nothing because that isn't rebinding.)

A class with an attribute does the same job more explicitly. Closures are lighter for small cases; classes win when you need several operations on the state or want to inspect it.

### The late-binding trap

Closures capture the **variable**, not its value at that moment. The famous bug:

```python
handlers = []
for rate in [5, 12, 18]:
    handlers.append(lambda amount: amount * (1 + rate / 100))

print([h(100) for h in handlers])    # [118.0, 118.0, 118.0]  — all use rate = 18!
```

All three lambdas share the *same* variable `rate`, which holds 18 by the time they are called. Fix: bind the current value as a **default argument** (evaluated now), or use a factory function or `partial`:

```python
handlers = [lambda amount, rate=rate: amount * (1 + rate / 100) for rate in [5, 12, 18]]
print([h(100) for h in handlers])    # [105.0, 112.0, 118.0]

# or:
def make_tax(rate): return lambda amount: amount * (1 + rate / 100)
handlers = [make_tax(r) for r in [5, 12, 18]]
```

### Why closures matter

| Use | Example |
|---|---|
| **Function factories** | `make_discount(20)`, validators configured by rules |
| **Callbacks that need context** | A button handler remembering which row it belongs to |
| **Decorators** (the deeper lesson) | A wrapper remembers the function it wraps |
| **Memoisation / counters / private state** | A cache dict held in the enclosing scope |
| **Partial application** | Like `functools.partial` |

```python
def memoise(fn):
    cache = {}                             # private to this closure
    def wrapper(n):
        if n not in cache:
            cache[n] = fn(n)
        return cache[n]
    return wrapper

@memoise
def slow_square(n):
    print("computing", n)
    return n * n

slow_square(9); slow_square(9)             # computing 9   (printed once)
```

(The standard library's `functools.cache` does this properly.)

### The return value

The picture ends on `return value`: a function's output is an object like any other, and **a function itself can be that output**. What the caller receives from `make_discount(20)` isn't a number but a ready-to-use tool with settings baked in.

Also remember:

- A function without `return` gives back `None`
- `return` can appear several times (guard clauses, early exit)
- Returning a tuple returns one object; the caller unpacks it
- Generators use `yield` instead of `return` to produce many values lazily (the deeper module)

### Scope recap: LEGB

```
Local        names assigned inside the current function
Enclosing    names in outer functions (where closures get their variables)
Global       names at module level
Built-in     len, print, range ...
```

Python searches in that order. Prefer passing values as parameters over relying on globals; use closures deliberately and sparingly.

### Testing functions

Small, pure functions (same inputs → same output, no side effects) are easy to test:

```python
def test_festive_discount():
    festive = make_discount(20)
    assert festive(500) == 400.0
    assert make_discount(0)(100) == 100
```

(The last lesson of this module covers testing.)

### The whole answer, in one minute

> "A function's signature is its contract: parameter names, defaults and type hints, with keyword-only parameters after `*` for options and positional-only before `/`, `*args` and `**kwargs` collecting extras for forwarding, and a single clear return value. Functions are first-class objects, so I pass them to `sorted` or `max` as key functions, store them in dispatch dictionaries instead of long `if` chains, return them from factories, and pre-fill arguments with `functools.partial`. A function that uses variables from an enclosing function is a closure and keeps them alive, which gives lightweight private state, needing `nonlocal` to rebind, and I watch for late binding, where closures created in a loop all see the loop variable's final value, fixing it with a default argument or a factory."

### Reading the diagram

Three boxes: `caller`, `function` and `return value`. **The return value is the end of the line, and in a closure it is more than data: it is a function that still remembers the variables it was made with, even though the call that created it is long over.** Say what `festive(500)` returns and where `percent` is stored.

### What an interviewer will push on

*"What is a closure?"* "A function together with the variables from its enclosing scope that it uses, kept alive after the outer function returns. Each call of the outer function creates a separate closure with its own captured variables, and `nonlocal` is needed to rebind one."

*"What is the late-binding problem?"* "Closures capture variables, not values, so functions created in a loop all see the variable's final value when called. I fix it by binding the value as a default argument or creating the function through a factory."

> **New words**
> - **Closure:** a function plus the enclosing variables it uses.
> - **Free variable:** one used in a function but defined outside.
> - **`nonlocal`:** lets an inner function rebind an outer variable.
> - **LEGB:** Local, Enclosing, Global, Built-in lookup order.
> - **Function factory:** a function that builds customised functions.
> - **Late binding:** looking up a variable's value at call time.
> - **Memoisation:** caching results by arguments.
> - **Pure function:** output depends only on inputs, with no side effects.

### Check yourself

**1. Why does `make_counter`'s inner function need `nonlocal count`?**
Assigning to `count` would otherwise create a new local variable instead of rebinding the enclosing one.

**2. Why do lambdas created in a loop all use the last loop value?**
They capture the variable itself, which has its final value when they are called later.
