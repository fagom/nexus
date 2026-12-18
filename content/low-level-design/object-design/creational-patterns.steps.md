## 1
### "new" scattered everywhere

Think of a tea stall in Kolkata that serves tea in clay cups. Every customer, the regular who wants it sweet, the office boy who wants it strong, the tourist who wants it with less milk, walks behind the counter and **makes their own tea**. It sounds friendly, until the stall changes its recipe or switches from clay cups to paper cups. Now every customer has to be told, and anyone who isn't will do it the old way.

Code does this when it writes `new` (in Python, a constructor call like `CardGateway(...)`) in many places. Suppose a payments module has this scattered across the app:

```python
# in checkout.py
gateway = CardGateway(api_key=KEY, timeout=5)
gateway.charge(order.total)

# in refunds.py
gateway = CardGateway(api_key=KEY, timeout=5)
gateway.refund(order.id)

# in subscriptions.py
gateway = CardGateway(api_key=KEY, timeout=5)
gateway.charge(plan.price)
```

Each caller **decides which concrete class to build and how to configure it**. The caption names the cost: *"Every caller that writes new CardGateway must change when you add bank transfers or a test double."*

### What breaks when requirements move

- **A new payment type** (bank transfer via UPI): every place that builds `CardGateway` must now decide *which* gateway to build. You edit three files, or thirty
- **A test double:** to test `checkout.py` without charging real cards, you need a fake gateway. But `checkout.py` hard-codes `CardGateway(...)`, so there's no way to swap it. You'd have to patch the class globally, a fragile workaround
- **Changing the constructor:** if `CardGateway` gains a required `region` argument, all callers break together
- **Configuration drift:** three copies of `api_key=KEY, timeout=5`; one gets updated, two don't

### Coupling in one line

The problem is **who decides which object gets built.** When the *user* of an object also *creates* it, it is married to a concrete class. This lesson is about moving that decision to the right place. The four tools:

| Pattern | Question it answers |
|---|---|
| **Factory** | Which concrete class do I need *right now*, given this input? |
| **Builder** | How do I assemble an object with many optional parts, correctly? |
| **Singleton** | Can there really be only one, and how do I get it? |
| **Dependency injection** | Who hands the object to those that need it? |

The last step is a rule for choosing among them. The big warning, up front: patterns are **tools for specific pains**, not goals. Use none of them until you feel the pain.

### A tiny experiment to feel the pain

Count how many lines you'd have to change to add `BankGateway` in the scattered version. Three files, three constructors, three `if` statements to choose between card and bank. Now imagine that in a codebase with fifty call sites. That count is the "coupling" being described.

### Reading the diagram

Two boxes: `caller` with an arrow into `CardGateway`. **The caller points straight at the concrete class.** That is the problem drawn. In the next step a box appears between them. Before then, say which part of `caller`'s code would change if the shop needed a second gateway.

### What an interviewer will push on

*"What is wrong with calling `new` directly?"* "It ties the caller to one concrete class and its configuration. Adding a variant, swapping in a test double or changing the constructor means editing every call site. Creation decisions belong in one place."

*"Which problem do creational patterns solve?"* "Deciding which object to build and how to assemble it, so callers depend on a capability rather than a specific class."

> **New words**
> - **Creational pattern:** a design that controls how and where objects are created.
> - **Concrete class:** a real implementation, as opposed to an interface.
> - **Call site:** a place in code where something is called.
> - **Test double:** a stand-in object for tests (a fake, stub or mock).
> - **Coupling:** how much one piece of code depends on another.

### Check yourself

**1. Name two things that become hard when callers write `CardGateway(...)` themselves.**
Adding another payment type, and testing without the real gateway.

**2. What question do creational patterns answer?**
Who decides which object gets built, and how.

## 2
### Factory: ask for a capability

The fix for the scattered `new` is to move the decision into **one** place. The caption: *"The factory reads the payment type and returns something with charge(). Callers never name a concrete class."*

```python
from abc import ABC, abstractmethod

class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, amount: int) -> str: ...

class CardGateway(PaymentGateway):
    def __init__(self, api_key, timeout=5):
        self._key, self._timeout = api_key, timeout
    def charge(self, amount):
        return f"card charged {amount}"

class BankGateway(PaymentGateway):
    def __init__(self, account):
        self._account = account
    def charge(self, amount):
        return f"bank debit {amount}"

def gateway_for(kind: str, config) -> PaymentGateway:      # the factory
    if kind == "card":
        return CardGateway(config.card_key, config.timeout)
    if kind == "bank":
        return BankGateway(config.bank_account)
    raise ValueError(f"unknown payment type: {kind}")
```

Callers now say what they *need*, not what to *build*:

```python
gateway = gateway_for(order.payment_type, config)
gateway.charge(order.total)
```

A caller doesn't know whether it got a card or bank gateway, and doesn't care. It only knows the thing has `charge()`. That's the "capability": *"something that can charge"*.

### What changed

```
before:   caller → CardGateway                    (caller picks the class)
after:    caller → factory → CardGateway | BankGateway   (factory picks)
```

The picture adds a `factory` box with arrows to both gateways: `caller>factory`, `factory>card`, `factory>bank`. The `changes` line: `+ one place that chooses`.

### Why this helps

- **New payment type:** add a class and one `if` in the factory. Callers don't change
- **Configuration is in one place:** `api_key`, `timeout` live in the factory, not copied across files
- **Test doubles:** a test can call a factory that returns a `FakeGateway`, or inject one directly (see injection later)

### The factory can be a function, a method, or a class

In Python, a plain function (as above) is usually all you need. Other shapes:

```python
# A registry-based factory: new types register themselves, so the factory never grows an if-chain.
_REGISTRY: dict[str, type[PaymentGateway]] = {}

def register(kind):
    def deco(cls):
        _REGISTRY[kind] = cls
        return cls
    return deco

@register("card")
class CardGateway(PaymentGateway): ...

def gateway_for(kind, **kwargs):
    return _REGISTRY[kind](**kwargs)
```

The registry version honours **open/closed**: adding `UpiGateway` means writing the class and tagging it, with **no edit** to `gateway_for`.

A **factory method** is a variant where a base class defines `create()` and subclasses override it to choose what to create, handy when creation depends on a class hierarchy. An **abstract factory** builds a *family* of related objects (a dark-theme button and a dark-theme dialog together). Know the names; in practice the simple function covers most cases.

### When a factory is justified

The type is decided **at run time** (from user input, config, a message type). If the class is fixed, a plain constructor is clearer. A factory with one `if` and one class is a ceremony.

### Where it often shows up

| Domain | The factory chooses |
|---|---|
| Payments | Card, bank, wallet gateway by payment type |
| Parsers | CSV, JSON or XML parser by file extension |
| Notifications | Email, SMS or push sender by user preference |
| Databases | Real DB or in-memory by environment |
| Shapes/pieces in games | A chess piece from a letter code |

### Reading the diagram

Three boxes sit between the caller and the gateways: the caller points to the new `factory`, and the factory points to both `CardGateway` and `BankGateway`. **The caller no longer touches either gateway directly.** Say which arrow you would add if a UPI gateway were introduced.

### What an interviewer will push on

*"Implement a factory for payment gateways."* "I define a PaymentGateway interface with charge, implement it for card and bank, and write a function that takes the payment type and returns the right one, building it from configuration. Callers depend only on the interface. For open/closed I'd use a registry so new types don't need an edit to the function."

*"Factory method versus abstract factory?"* "A factory method lets a subclass decide which single product to create. An abstract factory creates a whole family of related products that must be used together. In most code a simple function suffices."

> **New words**
> - **Factory:** a function or class whose job is to create objects and decide which concrete class to use.
> - **Registry:** a lookup table from a key to a class or function.
> - **Factory method:** a method that subclasses override to choose what to create.
> - **Abstract factory:** a factory that creates a family of related objects.
> - **Capability:** what an object can do, expressed as an interface.

### Check yourself

**1. What does a caller know about the object a factory returns?**
Only its capability (the interface), such as `charge()`, not the concrete class.

**2. How does a registry keep the factory open to extension?**
New classes register themselves under a key, so the lookup function never needs editing.

## 3
### Builder: many optional fields

A different problem: an object with **many parts**, most optional. Consider an HTTP request with a URL, method, headers, query parameters, a body, a timeout, retry count, authentication and a proxy. A constructor for that:

```python
req = Request("https://api.shop.in/orders", "POST", None, {"a": 1}, body, 30, 3, None, None)
```

What is the `3`? What is the second `None`? The caption: *"A constructor with nine arguments is unreadable and easy to mis-order."* Swap two arguments of the same type and the code still runs, and does the wrong thing quietly.

### The builder

A **builder** assembles the object step by step, naming each part, and checks that the whole is valid **once**, at the end:

```python
class RequestBuilder:
    def __init__(self, url: str):
        self._url = url
        self._method = "GET"
        self._headers = {}
        self._params = {}
        self._body = None
        self._timeout = 30
        self._retries = 0

    def method(self, m):        self._method = m; return self
    def header(self, k, v):     self._headers[k] = v; return self
    def param(self, k, v):      self._params[k] = v; return self
    def json(self, body):       self._body = body; self._headers["Content-Type"] = "application/json"; return self
    def timeout(self, s):       self._timeout = s; return self
    def retries(self, n):       self._retries = n; return self

    def build(self) -> "Request":
        if self._method in ("POST", "PUT") and self._body is None:
            raise ValueError(f"{self._method} needs a body")
        if self._timeout <= 0:
            raise ValueError("timeout must be positive")
        return Request(self._url, self._method, dict(self._headers),
                       dict(self._params), self._body, self._timeout, self._retries)

req = (RequestBuilder("https://api.shop.in/orders")
       .method("POST")
       .json({"item": 7})
       .timeout(10)
       .retries(3)
       .build())
```

Each step reads like a sentence. Returning `self` from each setter lets you **chain** calls. And `build()` is the single place that checks **combinations**: "a POST needs a body", "timeout must be positive". Without a builder, those checks are scattered or forgotten.

### The product is immutable

The finished `Request` is **immutable**: once built, its fields can't change. That's why the picture labels it `Request(immutable)`. Immutability means no one can later put the object into an invalid state; the *only* time it can be wrong is during building, and `build()` guards that door.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Request:
    url: str
    method: str
    headers: dict
    params: dict
    body: object
    timeout: int
    retries: int
```

### The callout: Python and Go have lighter ways

*"In Python use keyword arguments and a dataclass; in Go use an options struct or functional options."* In Python, **keyword arguments with defaults** often replace a whole builder:

```python
@dataclass(frozen=True)
class Request:
    url: str
    method: str = "GET"
    headers: dict = field(default_factory=dict)
    body: object = None
    timeout: int = 30
    retries: int = 0

    def __post_init__(self):
        if self.method in ("POST", "PUT") and self.body is None:
            raise ValueError(f"{self.method} needs a body")

req = Request("https://api.shop.in/orders", method="POST", body={"item": 7}, timeout=10, retries=3)
```

The names make it readable, the defaults handle the optional parts, and `__post_init__` validates the combination. It's a builder in everything but name, with no extra class. **Use a real builder class when** construction involves **steps in an order**, accumulating parts (like building a SQL query or a document), or when you want a **fluent** style for readability.

In Go, the idiom is **functional options**: `NewServer(addr, WithTimeout(10), WithTLS(cfg))`, each option a function that modifies the config.

### The costs and when to use it

| Situation | Choose |
|---|---|
| 1-3 required fields | Plain constructor |
| Several optional fields | Keyword arguments + dataclass, with validation |
| Complex assembly, validation across parts, or step-by-step building | Builder |
| Many variants of one assembly (e.g. test fixtures) | Builder with presets |

### Test data builders

A very practical use of builders is in **tests**: a builder with sensible defaults lets each test override only what it cares about:

```python
def an_order(**overrides):
    base = dict(customer="c1", items=[Item("tea", 20)], status="NEW")
    return Order(**{**base, **overrides})

cancelled = an_order(status="CANCELLED")
```

### Reading the diagram

Two new boxes join the picture: a `builder` that the caller reaches with `caller>build`, and an immutable `Request(immutable)` box that the builder produces (`build>req`). **The caller assembles through the builder, and the product is complete and fixed when it arrives.** Say which of the two arrows is the "validation happens here" moment.

### What an interviewer will push on

*"When would you use a builder?"* "When an object has many parts, especially optional ones, or when valid combinations need checking. The builder names each part, accumulates them, and validates once in build(), returning an immutable object. In Python, keyword arguments with defaults and a validating dataclass often do the same job with less code."

*"What's the advantage of an immutable product?"* "Once built it can't be put into an invalid state or changed by another part of the program, so I only need to guard the one moment of construction."

> **New words**
> - **Builder:** an object that assembles a complex object step by step and validates it at the end.
> - **Fluent interface:** a style where each method returns the object so calls can be chained.
> - **Immutable:** unchangeable after creation.
> - **Functional options:** passing configuration as a list of small functions (a Go idiom).
> - **Test data builder:** a helper that makes test objects with defaults.

### Check yourself

**1. What does `build()` check that scattered setters couldn't?**
Combinations of fields, for example that a POST has a body, in one place.

**2. In Python, what often replaces a builder?**
A frozen dataclass with keyword arguments, defaults and `__post_init__` validation.

## 4
### Singleton: one instance, hidden dependency

Some things should exist only **once** in a program. A pool of database connections: if every part of the code opened its own, the database would be flooded. A configuration object loaded from a file: reading it again and again is wasteful. A logger: all messages should go to one place. The **singleton** pattern says: *make sure a class has exactly one instance and give everyone a way to reach it.*

### The classic form

```python
class Config:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.values = load_from_file("config.toml")
        return cls._instance

a = Config()
b = Config()
assert a is b           # the same object
```

Python offers an even simpler form: **a module is already a singleton.** Importing `config.py` runs it once, and every importer sees the same module object:

```python
# config.py
values = load_from_file("config.toml")

# elsewhere:
import config
config.values["timeout"]
```

### The two problems

The caption: *"A connection pool or config object may truly be one per process. Reaching for it globally hides who depends on it."* And the callout: *"Tests share the instance and leak state into each other."*

**1. A hidden dependency.** Look at this function:

```python
def charge(order):
    pool = ConnectionPool.get_instance()          # reaches out to a global
    ...
```

Nothing in the signature `charge(order)` tells you it needs a database pool. The dependency is invisible. A reader must read the body to find out. A new developer may call it where no pool exists. It's like a house with a hidden pipe: you only discover it when something floods.

**2. Shared state across tests.** Because the instance lives for the whole process, Test A sets `Config().debug = True`, and Test B, run afterwards, sees `debug = True` and behaves differently. Tests pass alone but fail together, or pass in one order and fail in another. These **order-dependent** failures are among the most frustrating bugs to chase.

```python
def test_a():
    Config().timeout = 1
def test_b():
    assert Config().timeout == 30       # fails if test_a ran first
```

There's also a **concurrency** risk: if two threads call `Config()` for the first time at once, both may see `_instance is None` and each create one, so you get two "singletons". Real implementations add a lock.

### Singleton is often a global in disguise

A singleton accessed through `Class.get_instance()` everywhere is, in effect, a **global variable** with a polite name. It has the drawbacks of globals: any code can reach it and change it, and it is hard to know who changes what.

### What is still right about it

The *need* is real: there should be one pool, one config. What's questionable is the **mechanism**: the class **enforcing its own uniqueness** and everyone **reaching for it globally**. Separate the two ideas:

- **"There is only one of these in the program"**: a *lifecycle* fact, often true
- **"Anyone can grab it from anywhere"**: an access pattern that causes the trouble

The next step shows how to keep the first and drop the second.

### Reading the diagram

A box labelled `single instance` joins the picture with an arrow `caller>once` from the caller. **The caller reaches it directly, with no parameter passing, as the arrow shows.** Say what the caller's function signature would give away about this dependency, and what it hides.

### What an interviewer will push on

*"What are the problems with the singleton pattern?"* "It hides dependencies because callers reach for a global instead of declaring what they need, and it shares state between tests, causing order-dependent failures. It also needs care with threads on first creation. The 'only one' requirement is real, but there are better ways to meet it."

*"How do you implement a singleton in Python?"* "A module-level object is already a singleton, since a module is imported once. A class can also override `__new__` to return a cached instance, with a lock for thread safety, but I'd usually prefer to create the object once and pass it in."

> **New words**
> - **Singleton:** a class with exactly one instance, accessible globally.
> - **Global state:** data any part of the program can read or change.
> - **Hidden dependency:** a need that isn't visible in a function's signature.
> - **Order-dependent test:** a test whose result depends on which tests ran before.
> - **Thread safety:** correct behaviour when several threads use the code at once.

### Check yourself

**1. Name two problems with reaching for a singleton globally.**
It hides dependencies, and tests share its state and affect each other.

**2. Which Python feature already behaves like a singleton?**
A module: it runs once on first import and everyone shares it.

## 5
### Injection: hand it in

The cure for the singleton's problems is to keep **one instance** but stop reaching for it globally. The caption: *"Construct the pool once at start-up and pass it to the objects that need it. You keep one instance without any global."* This is **dependency injection**: instead of an object *fetching* what it needs, it is *given* it.

### Before and after

```python
# reaching out (hidden dependency)
class OrderRepository:
    def save(self, order):
        pool = ConnectionPool.get_instance()
        pool.execute("INSERT ...")

# handed in (visible dependency)
class OrderRepository:
    def __init__(self, pool: ConnectionPool):
        self._pool = pool
    def save(self, order):
        self._pool.execute("INSERT ...")
```

Now the constructor **says** what the class needs. Anyone creating an `OrderRepository` must supply a pool, so it can't be forgotten. Reading the class tells you its dependencies at a glance.

### Where the single instance is created

At **start-up**, in one place (the *composition root*), build each shared object once and pass it to those that need it:

```python
def main():
    config = Config.load("config.toml")                 # created once
    pool = ConnectionPool(config.db_url, size=10)       # created once
    orders = OrderRepository(pool)
    payments = PaymentService(pool, gateway_for("card", config))
    app = App(orders, payments)
    app.run()
```

There is exactly **one** pool, since `main` created one and handed the same object to both repositories. The *program* guarantees "only one", not the *class*. No global, no `get_instance()`.

### What it does for tests

A test builds its own tiny world and discards it:

```python
def test_save_writes_a_row():
    fake_pool = FakePool()
    OrderRepository(fake_pool).save(Order(id=1))
    assert fake_pool.executed == ["INSERT ..."]
```

No shared state, no cleanup, no order dependence. The same test could pass an in-memory SQLite pool. This is the practical payoff that makes DI the favourite of teams that write many tests.

### Three ways to inject

| Style | How | Use |
|---|---|---|
| **Constructor injection** | Pass in `__init__` | The default: dependencies fixed for the object's life |
| **Method injection** | Pass as a parameter to the method | A dependency that varies per call (e.g. a clock for one operation) |
| **Setter injection** | Assign after construction | Rare; allows half-built objects, so avoid |

Constructor injection is the best default because the object is **never in a half-ready state**.

### Do you need a framework?

No. Plain Python and a `main()` function are enough for most programs. Frameworks (Spring in Java; `Depends` in FastAPI; `injector` or `dependency-injector` in Python) automate the wiring when there are hundreds of classes. They solve a **scale** problem. Start by hand; add a framework only when the wiring code itself becomes painful.

### The trade-off

- **Cost:** you now pass objects around, and constructors grow ("a class with eight dependencies" is a sign it does too much, which is a useful smell in its own right)
- **Gain:** visible dependencies, easy tests, easy swaps (real vs fake vs in-memory)

DI also works nicely with the earlier tools: a **factory** can be one of the things you inject (`gateway_factory`), and a **builder** can be used inside the composition root to assemble a complicated object.

### Reading the diagram

The picture still shows the `single instance` box, and the arrow from the caller `caller>once`. In the lesson's story, **this is now the object that `main` creates once and passes down**, and the arrow becomes an ordinary argument rather than a global reach. Say what the caller's constructor would look like if it received the instance, and what it would reveal.

### What an interviewer will push on

*"How do you have only one instance without a singleton?"* "Create it once at start-up and pass it to the objects that need it through their constructors. The program guarantees there is one, there's no global access, and tests can supply their own."

*"What is dependency injection and why use it?"* "Giving an object its collaborators from outside instead of letting it create or find them. It makes dependencies visible in the constructor, lets me swap in fakes or alternatives, and avoids shared global state."

*"When would you use a DI framework?"* "When the number of classes makes hand wiring in `main` tedious or error-prone. Before that, plain constructor injection is simpler and clearer."

> **New words**
> - **Dependency injection (DI):** supplying an object's dependencies from outside.
> - **Constructor injection:** passing dependencies through `__init__`.
> - **Composition root:** the start-up code that creates and connects the objects.
> - **DI container / framework:** a tool that does the wiring automatically.
> - **Half-ready object:** one that exists but can't work until more setup is done.

### Check yourself

**1. How does DI keep exactly one pool?**
`main` creates it once and passes the same object to everything that needs it.

**2. Why is constructor injection preferred to setter injection?**
The object is always fully ready after construction, with no half-built state.

## 6
### Choosing: the smallest thing that works

You now have four tools. The danger is using them because they exist. The caption gives the order: *"Plain constructor first. Factory when the type is decided at run time. Builder when construction has rules. Injection for anything shared."*

### A decision flow

Ask these in order, and stop at the first yes:

1. **Is it a simple object with a few fields?**  → a **plain constructor**. `Point(3, 4)`. Done
2. **Do I need to choose between several classes at run time (from input or config)?** → a **factory**
3. **Does the object have many optional parts or rules about valid combinations?** → a **builder** (or a validating dataclass with keyword arguments)
4. **Is it shared, or is it something I'd want to fake in tests (a pool, a clock, a gateway)?** → **dependency injection**: create it once at the top and pass it down
5. **Is there truly exactly one, forever, and global access is genuinely fine?** → perhaps a **module-level object**; resist a full singleton class

### The same example, grown stage by stage

Start with a script:

```python
gateway = CardGateway(KEY)                    # Stage 1: plain constructor
```

The business adds bank transfers selected per order:

```python
gateway = gateway_for(order.payment_type, config)      # Stage 2: factory
```

The gateway needs many options with rules (retries, proxies, auth modes):

```python
gateway = GatewayConfig(...).build()                   # Stage 3: builder / validated config
```

Several services use the same gateway and tests need a fake:

```python
payments = PaymentService(gateway)                     # Stage 4: injection
```

Each stage was **forced by a real pain**, not added in advance. A common beginner error is to start at Stage 4 on day one.

### Summary table

| Tool | Solves | Use when | Don't use when |
|---|---|---|---|
| **Plain constructor** | Nothing, it's the default | Few fields, one class | Never wrong as a start |
| **Factory** | Run-time choice of class | Type comes from input/config | The class is fixed |
| **Builder** | Many optional parts, rules | Assembly needs validation or steps | 2-3 fields |
| **Singleton** | "Only one" | Almost never as a class | You can inject instead |
| **Injection** | Hidden/shared dependencies, testing | Anything shared, I/O, time, randomness | A pure helper with no I/O |

### Smells that point to a pattern

- A long `if kind == ...` building objects in several places → **factory**
- A constructor call with many positional arguments, or a class with `None` everywhere → **builder**
- A function that reaches into a global (`get_instance()`, `settings`) → **injection**
- `Class.get_instance()` showing up in tests as a patch target → **injection**
- The same three lines of setup copied around → a **factory function** or helper

### Python-flavoured shortcuts

| Pain | Python-style answer |
|---|---|
| Choose a class by name | A dictionary from key to class |
| Many optional fields | `@dataclass(frozen=True)` with defaults and `__post_init__` |
| One shared thing | A module-level object, or create once in `main` and pass |
| Varying behaviour | Pass a function, not a class |

### The whole answer, in one minute

> "Creational patterns decide who builds an object. I start with a plain constructor. When the concrete class depends on run-time input, I use a factory, a function that returns something with the needed capability, so callers don't name a concrete class, and a registry keeps it open to new types. When an object has many optional parts and rules about combinations, I use a builder, or in Python a frozen dataclass with keyword arguments and validation, producing an immutable result. For things that must exist once, like a connection pool, I avoid a singleton, which hides dependencies and leaks state between tests. Instead I create it once at start-up and inject it through constructors, which also makes fakes easy. And I only reach for each pattern when I feel the specific pain it removes."

### Reading the diagram

All the boxes are on the page together: `caller`, `factory`, `CardGateway`, `BankGateway`, `builder`, `Request(immutable)` and `single instance`. **Each box was added to relieve one pain, and the arrows show which part of the caller's job it took over.** Pick the pain you feel most in your own codebase and say which one box would relieve it.

### What an interviewer will push on

*"How do you decide which creational pattern to use?"* "Start with a plain constructor. If the class must be chosen at run time, a factory. If construction has many options and rules, a builder or a validated dataclass. If something is shared or needs faking, create it once at the top and inject it. I add each only when its pain appears."

*"Why avoid singletons?"* "They hide dependencies and share state between tests. Creating the object once and injecting it keeps one instance without a global."

*"Where would you put object creation in a real application?"* "In a composition root at start-up: one place that builds the shared objects, wires them together, and hands them to the code that uses them."

> **New words**
> - **Pain-driven design:** adding a pattern in response to a real problem, not in advance.
> - **Capability-based:** relying on what an object can do, not its class.
> - **Validated config:** an immutable settings object whose constructor rejects invalid combinations.

### Check yourself

**1. Which pattern fits "choose between card and bank at run time"?**
A factory.

**2. Which pattern fits "share one connection pool and swap in a fake for tests"?**
Dependency injection: create the pool once at start-up and pass it in.

**3. What is the first thing to try before any pattern?**
A plain constructor.
