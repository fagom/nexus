## 1
### Record: dataclasses

Think of a **library membership card**. It has fields: member name, card number, expiry date, books on loan. Every card has the same *layout* (that's the class), and each member's actual card has different *values* (that's an instance). A **class** is the blank form; an **instance** is a filled-in one.

The caption: *"Annotate fields and the boilerplate is written for you."* The picture shows one box: `class`.

### Writing a class by hand

```python
class Member:
    def __init__(self, name, card_no, books=None):
        self.name = name
        self.card_no = card_no
        self.books = books if books is not None else []

    def __repr__(self):
        return f"Member(name={self.name!r}, card_no={self.card_no!r}, books={self.books!r})"

    def __eq__(self, other):
        if not isinstance(other, Member):
            return NotImplemented
        return (self.name, self.card_no, self.books) == (other.name, other.card_no, other.books)
```

Key pieces:

| Piece | Meaning |
|---|---|
| `class Member:` | Defines a new type |
| `__init__` | The **initialiser**, called when you create an instance: `Member("Asha", 101)` |
| `self` | The instance being worked on; Python passes it automatically as the first argument of every method |
| `self.name = ...` | Stores data on the instance (an **attribute**) |
| `__repr__` | The developer-friendly text shown by `print` in a console and in debuggers |
| `__eq__` | What `==` means for two members |

That is a lot of repetitive code for "an object with three fields". Notice that every field is written three or four times.

### The dataclass: the same, in four lines

```python
from dataclasses import dataclass, field

@dataclass
class Member:
    name: str
    card_no: int
    books: list[str] = field(default_factory=list)

m = Member("Asha", 101)
print(m)                     # Member(name='Asha', card_no=101, books=[])
print(m == Member("Asha", 101))     # True
```

`@dataclass` reads the annotated fields and generates `__init__`, `__repr__` and `__eq__` for you. You state *what the record contains*; Python writes the plumbing.

Details:

- Fields are declared as `name: type`. The annotations document intent (and feed type checkers); `@dataclass` uses them to know the field list and order
- **Defaults** are written `= value`. For a **mutable default** such as a list, use `field(default_factory=list)`, because a plain `= []` would be shared by every instance (the first lesson's default-argument trap; dataclasses refuse it with an error to protect you)
- Fields with defaults must come after fields without

Useful options:

```python
@dataclass(frozen=True)           # immutable: assigning to a field raises FrozenInstanceError; also hashable
class Point:
    x: float
    y: float

@dataclass(order=True)            # generates <, <=, >, >= comparing fields in order
class Version:
    major: int
    minor: int = 0

@dataclass(slots=True)            # Python 3.10+: less memory, faster attribute access, no accidental new attributes
class Reading:
    sensor: str
    value: float

@dataclass(kw_only=True)          # all fields must be passed by keyword (clearer calls)
class Config:
    host: str
    port: int = 8080
```

### Post-initialisation checks

```python
@dataclass
class Order:
    item: str
    qty: int

    def __post_init__(self):                    # runs right after the generated __init__
        if self.qty <= 0:
            raise ValueError(f"qty must be positive, got {self.qty}")
```

`__post_init__` is the place to validate fields or compute derived ones (`field(init=False)`). For heavy validation of untrusted input, libraries like **pydantic** do it for you (the LangChain module uses it).

### Working with dataclass instances

```python
from dataclasses import asdict, replace, fields

m = Member("Asha", 101)
print(asdict(m))                       # {'name': 'Asha', 'card_no': 101, 'books': []}  → handy for JSON
m2 = replace(m, name="Ravi")           # a COPY with one field changed (great with frozen=True)
print([f.name for f in fields(m)])     # ['name', 'card_no', 'books']
```

### When to use a dataclass, and when not

| Use | Reason |
|---|---|
| **Data holders**: records, rows, DTOs, configuration, parsed messages | Generated methods, clear fields |
| **Immutable value objects** (`frozen=True`): money, coordinates, ids | Safe to share and hash (lesson 1 reasoning) |
| Return values with more than two parts | Better than an unnamed tuple |

| Prefer something else | Reason |
|---|---|
| Object with **lots of behaviour and hidden state** | A regular class is fine; dataclass still works but the data-holder story is weaker |
| Fixed small record with tuple unpacking | `NamedTuple` |
| **Dict-shaped JSON** with no behaviour | `TypedDict` (hints only) or pydantic models |
| Validation, parsing, serialisation of untrusted data | pydantic |

### Class attributes versus instance attributes

```python
class Member:
    library = "City Library"          # CLASS attribute: one value shared by all instances

    def __init__(self, name):
        self.name = name              # INSTANCE attribute: separate for each
```

Reading `m.library` finds the class attribute through the instance; assigning `m.library = "X"` creates an *instance* attribute that shadows it, leaving the class one unchanged. Mutable class attributes (a list at class level) are shared by everyone, the same trap in another disguise.

### Reading the diagram

One box: `class`. **The class is the blueprint on its own: it lists the fields and the rules but holds no particular member's data, which the next box (an instance) will.** Say which methods `@dataclass` writes for you.

### What an interviewer will push on

*"What does `@dataclass` do?"* "It inspects the annotated fields and generates `__init__`, `__repr__` and `__eq__`, optionally ordering, hashing, immutability with `frozen=True` and memory-saving `slots`, so data-holding classes need no boilerplate."

*"Why `field(default_factory=list)` instead of `= []`?"* "A plain mutable default would be created once and shared across all instances, so mutations leak between them; the factory creates a fresh list per instance."

> **New words**
> - **Class / instance:** the blueprint / one object made from it.
> - **Attribute:** data stored on an object.
> - **`__init__`:** the initialiser run on creation.
> - **`self`:** the instance a method acts on.
> - **Dataclass:** a class with generated boilerplate methods.
> - **`frozen`:** makes a dataclass immutable.
> - **`default_factory`:** creates a fresh default per instance.
> - **Class attribute:** a value shared by all instances.

### Check yourself

**1. What does `frozen=True` change?**
Fields can't be assigned after creation, and the instance becomes hashable.

**2. What is `self`?**
The instance on which the method was called, passed automatically as the first argument.

## 2
### Behaviour: methods and properties

The caption: *"Keep the rules that protect the state next to the state."* The picture adds `instance`: `class → instance`.

### Data plus the rules that guard it

A bank passbook isn't just numbers; the bank has **rules**: you can't withdraw more than the balance, and the balance changes only through deposits and withdrawals, never by someone scribbling a new total. Good classes bundle the data with the operations that keep it valid. This is **encapsulation**.

```python
class Account:
    def __init__(self, owner: str, balance: int = 0):
        self.owner = owner
        self._balance = balance            # leading underscore: "internal, please don't touch from outside"

    def deposit(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("deposit must be positive")
        self._balance += amount

    def withdraw(self, amount: int) -> None:
        if amount > self._balance:
            raise ValueError("insufficient funds")
        self._balance -= amount

    @property
    def balance(self) -> int:              # read-only view
        return self._balance
```

```python
acct = Account("Asha", 1000)
acct.deposit(500)
print(acct.balance)           # 1500   looks like an attribute, runs a method
acct.balance = 99999          # AttributeError: no setter, so it's read-only
acct.withdraw(5000)           # ValueError: insufficient funds
```

Pieces:

| Concept | Meaning |
|---|---|
| **Method** | A function defined in a class; its first parameter is `self` |
| **`_name`** | A convention for "internal": Python doesn't enforce privacy (it trusts adults), but tools and teammates respect it |
| **`__name`** | Name-mangled (becomes `_Account__name`): prevents accidental clashes in subclasses; not real security |
| **`@property`** | Makes a method look like an attribute: computed on access |
| **setter** | `@balance.setter` lets you run validation when someone assigns |

### Properties with validation

```python
class Thermostat:
    def __init__(self, celsius: float):
        self.celsius = celsius                 # goes through the setter below

    @property
    def celsius(self) -> float:
        return self._celsius

    @celsius.setter
    def celsius(self, value: float) -> None:
        if value < -273.15:
            raise ValueError("below absolute zero")
        self._celsius = value

    @property
    def fahrenheit(self) -> float:             # a computed, read-only attribute
        return self._celsius * 9 / 5 + 32
```

Why properties are valuable: you can start with a plain attribute (`t.celsius = 25`) and *later* add validation or computation **without changing any calling code**, which is why Python programmers don't write `get_x()`/`set_x()` methods up front.

### The three kinds of method

```python
class Member:
    library = "City Library"

    def __init__(self, name):
        self.name = name

    def greet(self):                        # INSTANCE method: has self; works on one object
        return f"{self.name} of {self.library}"

    @classmethod
    def from_card(cls, text):               # CLASS method: gets the class; often an alternative constructor
        name, _ = text.split(":")
        return cls(name)

    @staticmethod
    def is_valid_name(text):                # STATIC method: no self, no cls; a plain function living in the class's namespace
        return text.isalpha()

m = Member.from_card("Asha:101")
```

Use **class methods** for alternative constructors (`from_json`, `from_card`, `today()`), and **static methods** rarely, when a function belongs conceptually with the class but needs neither instance nor class (otherwise just use a module-level function).

### Special ("dunder") methods

Methods with double underscores let your objects join Python's syntax:

| Method | Enables |
|---|---|
| `__repr__` / `__str__` | Debug text / user-friendly text (`print`) |
| `__eq__`, `__lt__` | `==`, `<` and sorting (with `functools.total_ordering`) |
| `__hash__` | Use as dict key / set member (must agree with `__eq__`) |
| `__len__`, `__getitem__`, `__iter__`, `__contains__` | `len(x)`, `x[i]`, `for ... in x`, `in` |
| `__add__`, `__mul__` | `+`, `*` |
| `__call__` | Call the object like a function |
| `__enter__` / `__exit__` | `with` blocks (the errors lesson) |
| `__bool__` | Truthiness |

```python
@dataclass(frozen=True)
class Money:
    paise: int

    def __add__(self, other: "Money") -> "Money":
        return Money(self.paise + other.paise)

    def __str__(self) -> str:
        return f"₹{self.paise // 100}.{self.paise % 100:02d}"

total = Money(1850) + Money(2075)
print(total)                  # ₹39.25
```

`Money(1850) + Money(2075)` reads like arithmetic because `__add__` is defined; `str` gives readable output. (Note the use of integer paise, not floats.)

### Inheritance, briefly, and why composition is usually better

```python
class Animal:
    def speak(self): return "..."

class Dog(Animal):                    # Dog IS-A Animal
    def speak(self): return "woof"
```

Inheritance models **is-a** relationships and lets subclasses reuse or override behaviour (`super().__init__(...)` calls the parent). But deep hierarchies become rigid and confusing. Prefer **composition** ("has-a"): build objects out of other objects.

```python
class Engine:
    def start(self): return "vroom"

class Car:
    def __init__(self, engine: Engine):
        self.engine = engine          # a Car HAS an Engine; swap in an ElectricMotor in tests
    def start(self): return self.engine.start()
```

Guidelines: favour composition; use inheritance for genuine is-a relationships and for abstract base classes or frameworks that require it; keep hierarchies shallow (two levels); don't inherit just to reuse a few methods.

### A running example: a small library

```python
@dataclass
class Book:
    title: str
    copies: int = 1

class Library:
    def __init__(self):
        self._books: dict[str, Book] = {}
        self._loans: dict[str, list[str]] = {}          # member → titles

    def add(self, book: Book) -> None:
        self._books[book.title] = book

    def lend(self, member: str, title: str) -> None:
        book = self._books.get(title)
        if book is None:
            raise KeyError(f"no such book: {title}")
        if book.copies == 0:
            raise ValueError(f"no copy of {title!r} available")
        book.copies -= 1
        self._loans.setdefault(member, []).append(title)

    @property
    def total_on_loan(self) -> int:
        return sum(len(t) for t in self._loans.values())
```

The rules (can't lend what doesn't exist, can't lend the last copy twice) live with the data they protect; callers use `lend`, never fiddle with `_books`. Unit tests can create a `Library`, add books and assert behaviour.

### Reading the diagram

Two boxes: `class` and `instance`, joined by an arrow. **Creating an instance fills the blueprint with actual values, and from then on the methods in the class act on those values while keeping them valid.** Say what `acct.balance = 99999` does in the Account example and why.

### What an interviewer will push on

*"What is `@property` for?"* "It exposes a method as an attribute, so I can compute values or validate assignments behind a plain attribute-style interface and change the implementation later without changing callers."

*"Inheritance versus composition?"* "Inheritance models is-a and couples the subclass to its parent; composition builds an object from collaborators, which is more flexible and testable. I use inheritance sparingly, for real is-a relationships or framework requirements, and keep hierarchies shallow."

> **New words**
> - **Encapsulation:** bundling data with the rules protecting it.
> - **Method:** a function defined in a class.
> - **`@property`:** an attribute computed through a method.
> - **`@classmethod` / `@staticmethod`:** a method receiving the class / receiving neither.
> - **Dunder method:** a special method like `__add__`.
> - **Inheritance:** a subclass reusing a parent class.
> - **Composition:** building objects from other objects.
> - **`super()`:** access to the parent class's methods.

### Check yourself

**1. Why do Python programmers avoid `get_x()`/`set_x()` methods?**
A plain attribute can later become a `@property` without changing callers.

**2. What does a leading underscore on an attribute signal?**
It's internal by convention; Python doesn't enforce it.

## 3
### Protocols: duck typing with types

The caption: *"Code against what an object can do rather than what it inherits."* The picture's last box: `behaviour`.

### "If it quacks like a duck…"

A shop accepts payment by **cash, card or UPI**. The cashier doesn't care what *kind* of payer you are; she cares whether you can *pay*. Python's approach to types is the same: a function should depend on **what an object can do**, not **what class it belongs to**. This is **duck typing**: if it walks like a duck and quacks like a duck, treat it as a duck.

```python
class FileLogger:
    def write(self, message: str) -> None:
        with open("app.log", "a") as f:
            f.write(message + "\n")

class ConsoleLogger:
    def write(self, message: str) -> None:
        print(message)

class ListLogger:                           # handy in tests
    def __init__(self):
        self.messages: list[str] = []
    def write(self, message: str) -> None:
        self.messages.append(message)

def process(order_id: int, logger) -> None:
    logger.write(f"processing {order_id}")      # works with ANY object that has write(message)
```

None of the three classes inherit from a common parent, yet `process` works with each. No interface declaration, no `implements` keyword needed: **the shape of the object is the contract.**

### Protocols: duck typing that type checkers understand

Pure duck typing leaves the contract implicit, so a typo shows up only at run time (`AttributeError: 'Foo' object has no attribute 'write'`). A **`typing.Protocol`** writes the contract down so that *tools* can check it, while objects still don't have to inherit anything:

```python
from typing import Protocol

class Logger(Protocol):
    def write(self, message: str) -> None: ...

def process(order_id: int, logger: Logger) -> None:
    logger.write(f"processing {order_id}")

process(7, ConsoleLogger())        # ✔ mypy/pyright: ConsoleLogger has a matching write()
process(8, 42)                     # ✘ checker error: int has no write()
```

This is **structural typing**: a class satisfies a protocol if it has the right methods and attribute types, whether or not it ever heard of the protocol. (Compare **nominal typing**, as in Java interfaces, where a class must explicitly declare `implements`.)

| Style | Contract is… | Checked… | Example |
|---|---|---|---|
| **Duck typing** | Implicit (documented) | At run time, on use | Plain code |
| **Protocol** | Explicit, structural | By type checkers (and optionally `@runtime_checkable` + `isinstance`) | `class Logger(Protocol)` |
| **Abstract base class (ABC)** | Explicit, nominal | At instantiation time | `class Base(ABC)` with `@abstractmethod`; subclasses must inherit |

Use **Protocols** for "anything with this method" at library and API boundaries; use **ABCs** when you want to share some implementation and force subclasses to implement certain methods; use plain duck typing within small scripts.

```python
from abc import ABC, abstractmethod

class Exporter(ABC):
    @abstractmethod
    def export(self, rows: list[dict]) -> str: ...

    def export_all(self, batches):                    # shared behaviour built on the abstract method
        return "\n".join(self.export(b) for b in batches)

class CsvExporter(Exporter):
    def export(self, rows): ...

Exporter()            # TypeError: can't instantiate abstract class
```

### Python's built-in protocols

You've already been using them. These "protocols" are just special methods:

| Protocol | Methods | What it enables |
|---|---|---|
| **Iterable** | `__iter__` | `for x in obj`, `list(obj)` |
| **Iterator** | `__iter__`, `__next__` | Generators, lazy sequences (the deeper module) |
| **Sized** | `__len__` | `len(obj)` |
| **Container** | `__contains__` | `x in obj` |
| **Context manager** | `__enter__`, `__exit__` | `with obj:` |
| **Callable** | `__call__` | `obj(...)` |
| **Hashable** | `__hash__` | dict keys, sets |
| **Comparable** | `__lt__`, … | `sorted(objs)` |

An object that defines `__iter__` can be used anywhere a list can in a `for` loop. That is the real power of duck typing: **your classes join the language.**

```python
class Playlist:
    def __init__(self, songs): self._songs = list(songs)
    def __len__(self): return len(self._songs)
    def __iter__(self): return iter(self._songs)
    def __contains__(self, s): return s in self._songs

p = Playlist(["a", "b"])
print(len(p), "a" in p, [s.upper() for s in p])      # 2 True ['A', 'B']
```

### Type hints for flexible inputs

Prefer hinting by **capability**, not concrete container:

```python
from collections.abc import Iterable, Sequence, Mapping, Callable

def total(prices: Iterable[float]) -> float: ...           # accepts list, tuple, set, generator
def first(items: Sequence[str]) -> str: ...                # needs indexing and len
def lookup(table: Mapping[str, int], key: str) -> int: ... # any dict-like, read-only
def apply(fn: Callable[[int], int], x: int) -> int: ...
```

Accept the **most general** type that works (`Iterable`), return the **most specific** (`list[str]`). That keeps functions reusable and honest.

### Testing benefits

Because `process` depends only on "something with `write`", tests pass a `ListLogger` instead of touching files:

```python
def test_process_logs_message():
    log = ListLogger()
    process(7, log)
    assert log.messages == ["processing 7"]
```

This is dependency injection by plain arguments, with no framework needed (compare the Java track's Spring DI).

### Behaviour: the last box

The picture's `behaviour` box is the point of the lesson: the diagram goes class → instance → behaviour because what matters to a caller is **what an object can do**. A well-designed system is a set of small objects with clear capabilities, replaceable behind a protocol: swap `ConsoleLogger` for `FileLogger` and nothing else changes.

### Common design guidelines

1. Start with functions and plain data; add classes when you have **state that must stay consistent** with operations on it
2. Use dataclasses for data, regular classes for stateful behaviour
3. Keep classes small and focused (one reason to change)
4. Depend on protocols/abstractions at boundaries (I/O, clocks, databases), concrete classes inside
5. Prefer composition; keep inheritance shallow
6. Make invalid states hard to create (validate in `__post_init__`, use enums, frozen value objects)
7. Don't write Java in Python: no getters/setters, no single-method classes where a function would do, no deep hierarchies

### The whole answer, in one minute

> "A class bundles data with the rules that keep it valid. For plain records I use `@dataclass`, which generates `__init__`, `__repr__` and `__eq__`, with `frozen=True` for immutable value objects, `slots` for memory and `field(default_factory=...)` for mutable defaults, and `__post_init__` for validation. Behaviour goes in methods, with `@property` exposing computed or validated attributes so a plain attribute can later gain logic without breaking callers, class methods as alternative constructors, and dunder methods such as `__add__`, `__iter__` and `__enter__` making my objects work with Python syntax. I prefer composition to deep inheritance, and I code against what objects can do: duck typing, made explicit and checkable with `typing.Protocol` for structural interfaces, or an ABC when I want shared implementation and enforced methods, hinting parameters with general types like `Iterable` so code stays reusable and easy to test with fakes."

### Reading the diagram

Three boxes: `class`, `instance` and `behaviour`. **The picture runs from the blueprint, through a filled-in object, to what that object can do; the caller only needs the last box, so anything offering the same behaviour can stand in for it.** Say which two of ABC and Protocol require the implementer to inherit.

### What an interviewer will push on

*"What is duck typing and how does `Protocol` relate?"* "Duck typing means code relies on an object's methods rather than its class. `typing.Protocol` lets me write that expectation as a structural interface so type checkers verify it, without implementers having to inherit from anything."

*"Protocol versus ABC?"* "An ABC is nominal: classes inherit from it, can share implementation, and abstract methods are enforced at instantiation. A Protocol is structural: any class with the right methods qualifies, which suits boundaries where I don't control the implementations."

> **New words**
> - **Duck typing:** relying on behaviour, not class.
> - **Protocol:** a structural interface checked by type checkers.
> - **Structural / nominal typing:** by shape / by declared inheritance.
> - **ABC (abstract base class):** a class requiring subclasses to implement methods.
> - **`@abstractmethod`:** marks a method subclasses must define.
> - **`Iterable` / `Sequence` / `Mapping`:** capability-based type hints.
> - **Dependency injection:** passing collaborators in as arguments.
> - **Fake:** a simple stand-in object used in tests.

### Check yourself

**1. Does a class need to inherit from a Protocol to satisfy it?**
No: having the right methods and types is enough.

**2. Why hint a parameter as `Iterable[float]` instead of `list[float]`?**
It accepts any iterable (tuples, sets, generators), making the function more reusable.
