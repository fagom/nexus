## 1
### Names: assignment binds a name

Think of a **school locker room**. Each locker holds some belongings, and each locker has a *label* stuck on the door: "Asha", "Ravi". The label is not the locker's contents; it is just a way to find the locker. You can stick a second label on the same locker, move a label to a different locker, or peel it off. Python works this way. Writing `x = [1, 2]` does not put a list *inside* `x`. It creates a list object somewhere in memory and sticks the **name** `x` on it.

The caption: *"`x = [1, 2]` creates a list object and points the name `x` at it."* The picture shows one box: `name (x)`.

### Two different things: names and objects

| Thing | What it is | Where it lives |
|---|---|---|
| **Object** | A value in memory with a **type** (an `int`, a `str`, a `list`) and some content | The heap; created when the code runs |
| **Name** (variable) | A label in a namespace that refers to an object | A dictionary of names for the current function or module |

When Python runs `x = [1, 2]`:

1. It evaluates the right side: builds a new list object containing the integers 1 and 2
2. It binds the name `x` to that object (adds or updates the entry `"x"` in the current namespace)

The arrow always goes from the name **to** the object. Objects know nothing about which names point at them (except an internal count, used for memory clean-up).

```python
x = [1, 2]
print(type(x))     # <class 'list'>   the TYPE belongs to the OBJECT
print(id(x))       # e.g. 140234866534400   a number identifying this object while it lives
```

`id()` gives a number that identifies the object; `type()` tells you what kind it is. Notice that Python has no declared types for names: `x` can point at a list now and at a string a moment later. **Names have no type; objects do.** That is what "dynamically typed" means.

```python
x = 5          # x → an int object
x = "five"     # x now → a str object. The int 5 is untouched; it simply has one fewer label
```

### Rebinding is not changing

A beginner's confusion: `x = 5` followed by `x = x + 1`. Does the 5 change into 6? No. Integers are objects that never change. The expression `x + 1` builds a **new** int object (6) and the name `x` is moved to point at it. The old object 5 is now unlabelled (and, if nobody else points at it, Python's memory manager reclaims it).

```
before:   x ──▶ 5
x + 1     builds a new object 6
after:    x ──▶ 6          (5 is released if nothing else refers to it)
```

### Everything is an object

Numbers, strings, functions, classes, modules: all objects, all can be assigned to names, passed around and inspected:

```python
n = 42
print(n.bit_length())      # 6        (an int has methods)
greet = print              # a second name for the function object print
greet("namaste")           # works: prints namaste
```

### A running example: a tea stall's order list

A chai stall keeps orders for table 3. We'll follow this example through the lesson:

```python
order = ["masala chai", "samosa"]
```

Memory now holds one list object with two string objects inside it (more precisely, the list holds references to those two strings), and one name, `order`, pointing at the list.

```
order ──▶ [ •──▶"masala chai",  •──▶"samosa" ]
```

A list stores **references**, arrows to other objects, not copies of them. That detail matters in step 2.

### Names live in scopes

A name is looked up in a **namespace**. Inside a function the local names are checked first, then enclosing functions, then the module's global names, then Python's built-ins (`len`, `print`). This is called the **LEGB** rule (Local, Enclosing, Global, Built-in). Assigning to a name inside a function creates a *local* name unless you declare `global` or `nonlocal`:

```python
count = 0
def bump():
    count = count + 1      # UnboundLocalError: assignment makes `count` local, but it has no value yet
```

Because the function assigns to `count`, Python treats it as local for the whole function body, so reading it before the assignment fails. Pass values in and return results instead of reaching for globals.

### Naming habits that help

- `snake_case` for variables and functions, `CapWords` for classes, `UPPER_CASE` for constants (a convention only: Python does not enforce constants)
- Descriptive names: `order_items`, not `lst`
- Don't reuse built-in names such as `list`, `dict`, `id`, `sum` as variable names: `list = [1, 2]` hides the built-in `list` for the rest of the scope, and later `list("abc")` fails mysteriously

### Reading the diagram

One box: `name (x)`. **At this point the picture contains only a label: a name that is ready to point at something, and the next box shows the object it points to.** Say what `x = [1, 2]` creates, and which of the two (the name or the object) has a type.

### What an interviewer will push on

*"Does Python pass by value or by reference?"* "Neither exactly: it passes object references by value. A function receives a new name bound to the same object, so mutating a mutable object is visible to the caller, while rebinding the parameter inside the function is not."

*"What does 'dynamically typed' mean?"* "Types belong to objects, not names; a name can be rebound to objects of different types, and type errors surface at run time when an operation is attempted, though type hints and checkers can catch many earlier."

> **New words**
> - **Object:** a value in memory with a type and content.
> - **Name (variable):** a label bound to an object.
> - **Binding:** attaching a name to an object.
> - **Namespace / scope:** where names are looked up (LEGB).
> - **`id()` / `type()`:** an object's identity / its kind.
> - **Dynamically typed:** types are checked at run time, on objects.
> - **Reference:** an arrow from a name or container to an object.
> - **Garbage collection:** reclaiming objects nothing refers to.

### Check yourself

**1. After `x = 5` then `x = x + 1`, what happened to the object 5?**
Nothing changed it; a new object 6 was created and `x` was rebound; 5 is released if nothing else refers to it.

**2. Why does `count = count + 1` inside a function raise `UnboundLocalError`?**
Assigning to `count` makes it a local name, which has no value when the right side reads it.

## 2
### Sharing: two names, one object

The caption: *"`y = x` copies nothing. Changing the list through `y` is visible through `x`."* The picture adds `object ([1, 2])`: `name (x) → object`.

### Two labels on one locker

Back to the locker room. If you stick a second label "Table 3" on the same locker that already has "Order", both labels open *the same locker*. Put a cup in through one label, and it is there when you open through the other. In code:

```python
order = ["masala chai", "samosa"]
kitchen = order                      # no copy! a second name for the SAME list
kitchen.append("jalebi")
print(order)                         # ['masala chai', 'samosa', 'jalebi']
```

The waiter's `order` changed even though only `kitchen` was used. There is one list; it has two names:

```
order   ──┐
          ├──▶ [ "masala chai", "samosa", "jalebi" ]
kitchen ──┘
```

Assignment **never copies** an object in Python. It copies the arrow.

### Same object or equal objects? `is` versus `==`

Two different questions:

| Operator | Asks | Typical use |
|---|---|---|
| `==` | Do these two objects have **equal values**? | Almost everywhere |
| `is` | Are these **the very same object** (same `id`)? | `x is None`, `x is True`, identity checks |

```python
a = [1, 2]
b = [1, 2]
c = a
print(a == b)    # True   equal contents
print(a is b)    # False  two separate list objects
print(a is c)    # True   one object, two names
```

Use `is None` (not `== None`) to test for `None`, because there is exactly one `None` object. Do not use `is` to compare numbers or strings: CPython caches some small integers and short strings, so `is` can appear to work and then fail on other values, a famous source of confusing bugs.

### Why sharing bites: functions and defaults

Passing an argument is just assignment to a parameter name, so the function shares the caller's object:

```python
def add_dessert(order):
    order.append("gulab jamun")      # mutates the caller's list

table3 = ["masala chai"]
add_dessert(table3)
print(table3)                        # ['masala chai', 'gulab jamun']
```

Sometimes that is what you want; sometimes it is a surprise. A function that mutates its arguments should say so in its name or documentation (`add_dessert`, `sort_in_place`), or it should build and return a new object instead.

```python
def with_dessert(order):
    return order + ["gulab jamun"]   # + builds a NEW list; the caller's is untouched
```

The most famous trap is a mutable **default argument**:

```python
def new_order(item, order=[]):       # the default list is created ONCE, when `def` runs
    order.append(item)
    return order

print(new_order("chai"))             # ['chai']
print(new_order("samosa"))           # ['chai', 'samosa']   ← the SAME list reused!
```

The default `[]` is built once and shared by every call that omits the argument. The fix is `None` as a sentinel:

```python
def new_order(item, order=None):
    if order is None:
        order = []                   # a fresh list on each call
    order.append(item)
    return order
```

### Copies: shallow and deep

To get an independent list you must copy explicitly:

```python
backup = order.copy()          # or list(order), or order[:]    → a SHALLOW copy
```

A **shallow copy** makes a new outer list but its *elements are the same objects* (arrows are copied, not what they point to). For a list of strings (immutable) that is fine. For nested mutable data, it is not:

```python
tables = [["chai"], ["coffee"]]
shallow = tables.copy()
shallow[0].append("biscuit")
print(tables)       # [['chai', 'biscuit'], ['coffee']]  the inner list is shared!

import copy
deep = copy.deepcopy(tables)    # copies the inner lists too
deep[1].append("toast")
print(tables)       # unchanged by the deep copy's change
```

```
shallow copy:  tables ──▶ [ •, • ]        shallow ──▶ [ •, • ]      the inner lists are shared
                          │  │                         │  │
                          ▼  ▼                         │  │
                        ["chai"] ["coffee"] ◀──────────┘  ┘
```

Rule of thumb: copy only when you need independence; a shallow copy is enough for flat data; use `copy.deepcopy` for nested mutable structures, remembering it can be slow and can copy more than you want.

### Aliasing in everyday code

```python
grid = [[0] * 3] * 3             # intended: 3 rows of 3 zeros
grid[0][0] = 1
print(grid)                      # [[1, 0, 0], [1, 0, 0], [1, 0, 0]]  all three rows are ONE list!
```

`[[0] * 3] * 3` repeats the *same* inner list three times. Build independent rows with a comprehension: `[[0] * 3 for _ in range(3)]`.

### Reading the diagram

Two boxes: `name (x)` and `object ([1, 2])`, joined by an arrow. **The arrow is the whole story of sharing: a second name, `y = x`, adds another arrow into the same object box rather than a second box.** Say what `y.append(3)` does to what `x` shows.

### What an interviewer will push on

*"What's the output of this code, and why?"* (`a = [1,2]; b = a; b.append(3); print(a)`) "`[1, 2, 3]`: assignment copies the reference, so `a` and `b` name the same list, and `append` mutates it in place."

*"Why is a mutable default argument dangerous?"* "The default is evaluated once at function definition, so all calls without that argument share one object and mutations persist between calls; use `None` and create the object inside."

> **New words**
> - **Aliasing:** several names referring to one object.
> - **`is` / `==`:** same object / equal value.
> - **Shallow copy:** a new container holding the same element objects.
> - **Deep copy:** a recursive copy of container and contents.
> - **Mutate in place:** change an object without making a new one.
> - **Default argument:** a value evaluated once at definition time.
> - **Sentinel:** a special value (like `None`) meaning "not given".
> - **Reference counting:** tracking how many arrows point at an object.

### Check yourself

**1. After `a = [1, 2]; b = a; b.append(3)`, what is `a`?**
`[1, 2, 3]`, because both names refer to the same list.

**2. Why does `[[0] * 3] * 3` produce rows that change together?**
It repeats one inner list three times, so all rows are the same object.

## 3
### Mutability: what can change

The caption: *"Strings and numbers never change in place: operations build new objects. Lists, dicts and sets do change."* The picture's last box: `type (list)`.

### Two families of objects

Every object is either:

- **Immutable:** its contents can never change after creation. Any "change" produces a new object
- **Mutable:** its contents can be modified in place; the object keeps its identity

| Immutable | Mutable |
|---|---|
| `int`, `float`, `bool`, `complex` | `list` |
| `str` | `dict` |
| `tuple` (the tuple itself; its elements may be mutable!) | `set` |
| `frozenset`, `bytes`, `None` | `bytearray`, most user-defined class instances |

Strings are the clearest example:

```python
name = "chai"
upper = name.upper()
print(name, upper)         # chai CHAI   `upper()` built a new string; `name` is unchanged

name[0] = "C"              # TypeError: 'str' object does not support item assignment
```

A list, by contrast:

```python
order = ["chai", "samosa"]
order[0] = "coffee"        # fine: the same list object, now with a different first element
print(id(order))           # same id before and after
```

### Why the distinction exists

| Benefit of immutability | Explanation |
|---|---|
| **Safe to share** | If nobody can change it, any number of names can point at it without surprises (step 2's trouble disappears) |
| **Hashable** | Immutable objects have a stable value, so they can be **dictionary keys** and **set members** |
| **Thread-safe reads** | No one can change it under your feet |
| **Cacheable and reusable** | Python can reuse small ints and interned strings |

| Benefit of mutability | Explanation |
|---|---|
| **Efficient updates** | Appending to a list changes it in place instead of copying everything each time |
| **Natural for collections that grow** | Queues, accumulators, caches |

### Hashing: why keys must be immutable

A dictionary finds a key by computing its **hash**, a number derived from its value, and using it to jump to a storage slot (the collections lesson covers this in depth). If a key's value could change after insertion, its hash would change and the dictionary could never find it again. So:

```python
prices = {"chai": 15}              # str key: fine
prices[("chai", "large")] = 25     # tuple of immutables: fine
prices[["chai", "small"]] = 10     # TypeError: unhashable type: 'list'
```

A tuple is hashable only if everything inside it is hashable: `([1], 2)` cannot be a key.

### `+=` and the confusion it causes

For immutable objects `x += 1` is the same as `x = x + 1` (rebinding to a new object). For a list, `+=` calls `extend`, **mutating in place**:

```python
a = [1, 2]
b = a
a += [3]            # in place: mutates the shared list → b sees it
print(b)            # [1, 2, 3]

a = [1, 2]
b = a
a = a + [3]         # builds a NEW list and rebinds a; b still has the old one
print(b)            # [1, 2]
```

Two operations that look equivalent behave differently because of mutability.

### Immutable containing mutable

```python
t = ([1, 2], "x")
t[0].append(3)      # allowed! the tuple still holds the SAME list; only the list changed
print(t)            # ([1, 2, 3], 'x')
t[0] = [9]          # TypeError: the tuple's slots cannot be rebound
```

"Immutable" means the tuple's *arrows* can't change; it says nothing about the objects they point to.

### Numbers: what types really are

| Type | Notes |
|---|---|
| `int` | Arbitrary size: `2 ** 200` works (no overflow, unlike Java's `int`) |
| `float` | 64-bit binary floating point: `0.1 + 0.2 == 0.30000000000000004` |
| `Decimal` (module `decimal`) | Exact decimal arithmetic: use for **money** |
| `Fraction` | Exact rational numbers |
| `bool` | Subclass of `int`: `True + True == 2` |
| `None` | The single "no value" object |

```python
from decimal import Decimal
print(Decimal("0.1") + Decimal("0.2"))   # 0.3
price_paise = 1850                        # or integers in the smallest currency unit
```

Never use `float` for rupees; prefer integer paise or `Decimal` (the Java track made the same point about `BigDecimal`).

### Truthiness

Every object has a truth value, used by `if` and `while`:

- **Falsy:** `None`, `False`, `0`, `0.0`, `""`, `[]`, `()`, `{}`, `set()`, `range(0)`
- **Truthy:** everything else

```python
if order:                 # idiomatic: "is the list non-empty?"
    print("serve")
```

Beware `if x:` when `0` or `""` is a legitimate value: write `if x is not None:`.

### Type hints and checking types

```python
isinstance(5, int)               # True: prefer isinstance to type(x) == int
isinstance(True, int)            # True (bool is a subclass)
n: int = 5                       # hints document intent; Python itself ignores them at run time
```

Tools such as **mypy** and **pyright** use hints to find bugs before running (the modules-typing lesson).

### The model in one picture

```
 names        objects (each has an identity, a type, and a value)
 ─────        ────────────────────────────────────────────────
 x ─────────▶ [1, 2]      type list     mutable   → can change; sharing is visible
 y ─────────▶ "chai"      type str      immutable → "changes" make new objects
 z ─────────▶ 42          type int      immutable
```

### The whole answer, in one minute

> "In Python a variable is a name bound to an object; objects carry the type, names don't, so assignment never copies, it just adds another arrow, and `y = x` makes two names for one object. That is harmless for immutable objects such as ints, strings and tuples, where any change builds a new object, but visible for mutable ones such as lists, dicts and sets, which change in place. So I use `==` for equal values and `is` only for identity such as `is None`, copy with `.copy()` or `copy.deepcopy` when I need independence, never use a mutable default argument, and remember that only immutable, hashable objects can be dictionary keys. For money I use integers or `Decimal`, not floats."

### Reading the diagram

Three boxes: `name (x)`, `object ([1, 2])` and `type (list)`. **The type box hangs off the object, not the name, and the fact that it is a list tells you at once that the object can change in place, so everyone holding an arrow to it will see the change.** Say which of `int`, `str`, `list` and `tuple` can be changed in place.

### What an interviewer will push on

*"Mutable versus immutable?"* "Immutable objects can't change after creation, so any modification produces a new object and they can be shared safely and used as dict keys; mutable ones change in place, which is efficient for growing collections but means every holder of a reference sees changes."

*"Why can't a list be a dictionary key?"* "Dict keys must be hashable, meaning their hash is stable for their lifetime; a list's contents can change, which would change its hash and strand the entry, so Python refuses."

> **New words**
> - **Immutable / mutable:** cannot change / can change in place.
> - **Hashable:** has a stable hash, usable as a key or set member.
> - **Truthiness:** how an object behaves in a condition.
> - **`Decimal`:** exact decimal arithmetic for money.
> - **`isinstance`:** checks an object's type including subclasses.
> - **Type hint:** an annotation describing expected types.
> - **In-place operator (`+=`):** may mutate rather than rebind.
> - **`None`:** the single object meaning no value.

### Check yourself

**1. Is `t = ([1, 2], "x")` fully immutable?**
No: the tuple's slots can't be rebound, but the list inside is mutable.

**2. What is the difference between `a += [3]` and `a = a + [3]` for a list?**
`+=` extends the same list in place; `a + [3]` builds a new list and rebinds `a`.
