## 1
### Their shape, not yours

Imagine you have just moved to Germany with an Indian laptop charger. The wall socket has two round holes of a different size, the voltage is different, and the plug simply doesn't fit. You don't rewire your laptop or the house. You buy a small **travel adapter** and plug your charger into it. The adapter deals with the difference at the border, and everything else stays as it was.

Software has the same problem. You are building a shop, and for payments you use a **vendor library**, say `AcmePay`. It was written by someone else, in their own style:

```python
# acmepay SDK (not your code)
client = acmepay.Client(api_token="...")
resp = client.createCharge(amt_in_paise=5000, cur="INR", cust_ref="c42")
if resp.state_code == 0:
    print(resp.txn_ident)
else:
    raise acmepay.AcmeError(resp.state_code, resp.msg)
```

Their method is `createCharge`, they count in *paise*, the status is a numeric `state_code`, the id is `txn_ident`, and failure is their own `AcmeError`. The caption: *"The vendor library has its own method names, errors and types. Calling it directly spreads them across your code."*

### What spreading looks like

If you call the SDK directly from the checkout, the refund screen and the subscription job, then **three places** know about `createCharge`, paise, `state_code` and `AcmeError`. Then:

- The vendor renames a method in version 3: three places break
- You switch from AcmePay to another provider with a completely different API: you rewrite every caller
- You want to test checkout without calling the real service: hard, because the SDK is welded in
- A new developer reading checkout must learn Acme's vocabulary to understand your business logic

The vendor's shape has **leaked** into your code. The picture shows exactly that: two boxes, `caller` and `vendor SDK`, with the caller reaching straight across.

### The structural patterns

*Structural* patterns are about **how objects are composed**: wrapping, combining and presenting them. This lesson covers five, each answering a different "how do I fit these together?" question:

| Pattern | The question it answers |
|---|---|
| **Adapter** | This object has the wrong interface for what I need. How do I translate? |
| **Decorator** | How do I add behaviour (retries, logging) without editing or subclassing? |
| **Proxy** | How do I control access to an object: cache it, delay it, guard it? |
| **Composite** | How do I treat one thing and a group of things the same way? |
| **Facade** | How do I give a messy subsystem one simple front door? |

All five work by **placing an object between** two others. A single recurring idea, with five purposes.

### A common thread: the same interface

Most of these patterns depend on the wrapper and the thing it wraps **sharing an interface** (or you converting one interface to another). That's what lets you stack, swap and test them. If you've read the SOLID lesson, these are the open/closed and dependency inversion principles made concrete.

### Reading the diagram

Two boxes, `caller` and `vendor SDK`, with no box between them. **The caller depends on the vendor's shape directly.** In the next step an adapter appears in the gap. Before then, list three things in the SDK snippet above that your own code would prefer to name differently.

### What an interviewer will push on

*"What's wrong with calling a third-party library directly everywhere?"* "Its names, types and errors spread through my code. A change or a vendor swap then touches every caller, and tests need the real service. I'd put one class at the border to translate."

*"What are structural patterns?"* "Patterns about composing objects: wrapping one object in another to translate, extend, control access, group or simplify it."

> **New words**
> - **Structural pattern:** a design for composing objects into larger structures.
> - **Vendor SDK:** a library supplied by an outside company to use their service.
> - **Boundary:** the edge between your code and someone else's.
> - **Leak:** an outside detail appearing where it shouldn't.
> - **Wrapper:** an object that holds another and forwards calls to it.

### Check yourself

**1. Name two costs of calling the vendor SDK from many places.**
Vendor changes or replacements touch every caller, and tests can't avoid the real service.

**2. What do most structural patterns put between two objects?**
A wrapper or intermediary object.

## 2
### Adapter: translate at the border

The fix is one small class that sits at the boundary. Your code talks to it in **your** vocabulary; it talks to the vendor in **theirs**. The caption: *"One class turns your interface into theirs and maps their errors to yours. Replacing the vendor means replacing one class."* This is the **adapter** pattern, the travel plug.

### Step 1: define the interface you wish you had

Write it in your domain's language, as if the vendor didn't exist:

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass(frozen=True)
class PaymentResult:
    id: str
    amount_rupees: int

class PaymentFailed(Exception):
    pass

class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, customer_id: str, amount_rupees: int) -> PaymentResult: ...
```

Rupees (not paise), a clear result object, one error type of your own.

### Step 2: write the adapter

```python
class AcmePayGateway(PaymentGateway):
    def __init__(self, client: "acmepay.Client"):
        self._client = client

    def charge(self, customer_id, amount_rupees):
        try:
            resp = self._client.createCharge(
                amt_in_paise=amount_rupees * 100,       # translate units
                cur="INR",
                cust_ref=customer_id,                   # translate names
            )
        except acmepay.AcmeError as e:                  # translate errors
            raise PaymentFailed(str(e)) from e
        if resp.state_code != 0:
            raise PaymentFailed(f"declined: {resp.msg}")
        return PaymentResult(id=resp.txn_ident, amount_rupees=amount_rupees)
```

Four translations happen in this one place: **method name** (`charge` ↔ `createCharge`), **units** (rupees ↔ paise), **result shape** (their `txn_ident` ↔ your `id`), and **errors** (`AcmeError` and `state_code` ↔ `PaymentFailed`).

### What callers now look like

```python
class Checkout:
    def __init__(self, gateway: PaymentGateway):
        self._gateway = gateway

    def pay(self, order):
        try:
            return self._gateway.charge(order.customer_id, order.total)
        except PaymentFailed:
            order.mark_failed()
```

`Checkout` never mentions Acme. It handles **your** exception. It can be tested with a `FakeGateway` in three lines.

### Replacing the vendor

If you switch to another provider, `RazorLikeGateway`, you write **one new adapter class** and change one line in the wiring code. Every caller, every test and every piece of business logic stays the same. That's the payoff the caption promises.

### Two flavours: object and class adapters

What we wrote holds the vendor client as a field (**object adapter**, by composition). The other flavour, a **class adapter**, inherits from the vendor class. Prefer the object form: it's flexible, works when the vendor class is final, and doesn't tie you to their inheritance tree.

### Keep the adapter thin

An adapter **translates**, nothing more. It shouldn't contain business rules ("charge a fee for large orders"); those belong in your domain. A fat adapter becomes a second, hidden copy of the business logic. A good test: could you read it aloud as "convert A's names to B's names, and A's errors to B's"?

### Where adapters appear

| You adapt | To |
|---|---|
| Third-party API (payments, SMS, maps) | Your domain interface |
| An old internal service | A clean modern interface |
| A database driver | Your repository interface |
| Different file formats | One common reader interface |
| An SDK with callbacks | An async or iterator interface |

It's also called an **anti-corruption layer** in larger designs: a boundary that stops another system's model corrupting yours.

### Reading the diagram

A new box, `adapter`, sits between `caller` and `vendor SDK`, with one arrow `adp>sdk` from the adapter to the SDK. **Only the adapter touches the vendor.** Say which of the three earlier problems (renamed method, vendor swap, testing) this single box solves, and how.

### What an interviewer will push on

*"How do you integrate a third-party library cleanly?"* "I define the interface my code wants, in my domain's terms, and write one adapter that implements it by calling the library, translating names, units and errors. Callers depend on my interface, so replacing the vendor or faking it in tests touches only the adapter or the wiring."

*"Should the adapter hold business logic?"* "No. It translates and nothing else. Business rules belong in the domain, otherwise they get hidden inside the boundary."

> **New words**
> - **Adapter:** a class that converts one interface into another that callers expect.
> - **Anti-corruption layer:** an adapter-style boundary protecting your model from another system's model.
> - **Object vs. class adapter:** adapting by holding the other object, or by inheriting from it.
> - **Domain interface:** an interface expressed in your business's own terms.

### Check yourself

**1. Name the four things an adapter translates in the AcmePay example.**
Method names, units (rupees to paise), result shape and errors.

**2. What changes when you switch payment vendors?**
One new adapter class and one wiring line.

## 3
### Decorator: add behaviour in layers

Now a new need: payment calls over the network sometimes fail for a moment. You want to **retry** them. And operations teams want every call **logged**. Where does that code go?

Putting retry loops and log lines inside `AcmePayGateway` would clutter it, and you'd repeat them in the next adapter. Subclassing (`RetryingAcmeGateway`, `LoggingRetryingAcmeGateway`) leads to a class for every combination. The **decorator** pattern is the clean answer: *wrap an object in another object with the same interface, adding behaviour before or after forwarding the call.*

The caption: *"Retry wraps logging, which wraps the adapter. All share one interface, so any layer can be added or removed."*

### Two decorators

```python
import logging, time

class LoggingGateway(PaymentGateway):
    def __init__(self, inner: PaymentGateway):
        self._inner = inner
    def charge(self, customer_id, amount_rupees):
        logging.info("charge start %s %s", customer_id, amount_rupees)
        try:
            result = self._inner.charge(customer_id, amount_rupees)
            logging.info("charge ok %s", result.id)
            return result
        except PaymentFailed as e:
            logging.warning("charge failed: %s", e)
            raise

class RetryingGateway(PaymentGateway):
    def __init__(self, inner: PaymentGateway, attempts=3, delay=0.5):
        self._inner, self._attempts, self._delay = inner, attempts, delay
    def charge(self, customer_id, amount_rupees):
        for n in range(1, self._attempts + 1):
            try:
                return self._inner.charge(customer_id, amount_rupees)
            except PaymentFailed:
                if n == self._attempts:
                    raise
                time.sleep(self._delay * n)
```

Each decorator **is a** `PaymentGateway` and **has a** `PaymentGateway` inside. That double nature is the trick: to the caller it looks like a plain gateway; internally it delegates and adds something.

### Stacking them

```python
gateway = RetryingGateway(
              LoggingGateway(
                  AcmePayGateway(client)))
```

Calls travel inward through the layers and results travel back out, like peeling and re-wrapping an onion:

```
caller → Retry → Logging → Adapter → vendor SDK
```

The picture shows precisely this chain: `caller`, `retry`, `logging`, `adapter`, `vendor SDK`, connected by arrows `app>ret`, `ret>log`, `log>adp`, `adp>sdk`. **Any layer can be added, removed or reordered** by changing the wiring, with no change to the others. A test can use the adapter alone, or a fake alone, or the full stack.

### The callout: order matters

*"Order matters. Retry outside logging records every attempt; inside, only the final one."* Look at the two arrangements:

```
Retry( Logging( Adapter ) )     each attempt passes through Logging → every try is logged
Logging( Retry( Adapter ) )     Logging sees one call; retries happen out of its sight → one log line
```

Neither is "right"; they answer different questions. If you want to see each failed attempt (for debugging flaky vendors), put logging **inside** retry. If you only care about the final outcome, put logging **outside**. Always say aloud which you chose and why.

Similar order questions: a **timeout** decorator inside a **retry** gives each attempt its own timeout; outside, one timeout covers all attempts. A **cache** outside **retry** avoids retrying cached hits.

### Python has a built-in flavour

Python's `@decorator` syntax for functions is the same idea applied to functions:

```python
def retrying(attempts=3):
    def wrap(fn):
        def inner(*args, **kwargs):
            for n in range(attempts):
                try:
                    return fn(*args, **kwargs)
                except PaymentFailed:
                    if n == attempts - 1:
                        raise
        return inner
    return wrap

@retrying(attempts=3)
def charge(customer_id, amount): ...
```

The class version in this lesson is the object-oriented form; both add behaviour by wrapping.

### Decorator versus inheritance

| | Decorator | Subclassing |
|---|---|---|
| Combine features | Stack any subset at run time | One class per combination |
| Change after creation | Rewire easily | Fixed at class definition |
| Number of classes for n features | n | up to 2ⁿ |
| Visibility of order | Explicit in the wiring | Hidden in the hierarchy |

### Pitfalls

- Every decorator must **forward all methods** of the interface; one forgotten method silently skips the extra behaviour
- Deep stacks make stack traces long; name the layers well
- Retrying a call that isn't **idempotent** (charging a card twice) is dangerous. Use an idempotency key, or only retry safe calls

### Reading the diagram

A chain of four boxes between the caller and the vendor: `retry` then `logging` then `adapter` then `vendor SDK`, with arrows following the call. **Each box shares the same interface, so the chain can be reshuffled.** Redraw the chain with logging outside retry and say what the log would show for a call that fails twice and then succeeds.

### What an interviewer will push on

*"Add retries and logging to an existing client without modifying it."* "Write decorators: classes that implement the same interface, hold an inner instance, and add their behaviour around the forwarded call. I stack them in the wiring: retry around logging around the real adapter."

*"Does the order of decorators matter?"* "Yes. Retry outside logging logs every attempt; inside, it logs only the final outcome. A timeout inside retry limits each attempt, and outside it limits the total. I choose the order to match what I want to observe or bound."

*"What's dangerous about retrying?"* "Repeating a non-idempotent operation, such as a payment, can do it twice. I'd use an idempotency key or limit retries to safe operations."

> **New words**
> - **Decorator:** a wrapper with the same interface that adds behaviour around a forwarded call.
> - **Delegate:** to pass a call on to another object.
> - **Idempotent:** safe to repeat, with the same effect as doing it once.
> - **Idempotency key:** a unique token that lets a server recognise and ignore a repeated request.
> - **Backoff:** waiting longer between each retry.

### Check yourself

**1. What two relationships does a decorator have to the interface?**
It implements the interface and also holds an instance of it.

**2. With logging inside retry, how many log lines does a call that fails twice then succeeds produce?**
Three, one for each attempt.

## 4
### Proxy: guard the real object

A **proxy** also wraps an object with the same interface, but its purpose is different from a decorator: it **controls access** to the real object. The caption: *"A caching proxy answers from memory and only calls through on a miss. Lazy loading and permission checks take the same shape."*

### A caching proxy

Suppose the vendor offers a slow call to look up the status of a payment, `status(txn_id)`, and callers ask for the same id again and again. Put a proxy in front:

```python
class PaymentLookup(ABC):
    @abstractmethod
    def status(self, txn_id: str) -> str: ...

class AcmeLookup(PaymentLookup):                  # the real one: slow network call
    def __init__(self, client): self._client = client
    def status(self, txn_id):
        return self._client.getCharge(txn_id).state_name

class CachingLookup(PaymentLookup):               # the proxy
    def __init__(self, real: PaymentLookup, ttl_seconds=30):
        self._real, self._ttl = real, ttl_seconds
        self._cache: dict[str, tuple[float, str]] = {}

    def status(self, txn_id):
        hit = self._cache.get(txn_id)
        if hit and time.monotonic() - hit[0] < self._ttl:
            return hit[1]                         # answered from memory
        value = self._real.status(txn_id)         # miss: call through
        self._cache[txn_id] = (time.monotonic(), value)
        return value
```

The caller still sees a `PaymentLookup` and can't tell. On a **hit** the call never reaches the vendor. On a **miss** it passes through and the answer is remembered. The picture adds a `caching proxy` box beside the chain: arrows `app>prx` from the caller and `prx>adp` onward to the adapter.

### Decorator or proxy? Same shape, different intent

Both wrap and forward. The distinction is **why**:

| | Decorator | Proxy |
|---|---|---|
| Intent | **Add** behaviour (logging, retry) | **Control access** to the object |
| Typical decision | Always forwards, plus extra | May **not** forward at all (cache hit, denied) |
| Who creates the real object? | Passed in | Often the proxy creates or locates it |

In practice the boundary is blurry. What matters in an interview is naming the **purpose**: "this is a caching proxy because it may answer without calling the real object".

### Other kinds of proxy

- **Lazy-loading (virtual) proxy:** create the expensive real object only when first needed

```python
class LazyReport:
    def __init__(self, loader):
        self._loader, self._real = loader, None
    def text(self):
        if self._real is None:
            self._real = self._loader()          # the heavy load happens once, on demand
        return self._real.text()
```

Useful for big images, large files, or database rows you may never open.

- **Protection proxy:** check permission before forwarding

```python
class SecuredLookup(PaymentLookup):
    def __init__(self, real, user):
        self._real, self._user = real, user
    def status(self, txn_id):
        if not self._user.can("view_payments"):
            raise PermissionError("not allowed")
        return self._real.status(txn_id)
```

- **Remote proxy:** a local object that stands for one in another process or machine, forwarding calls over the network (this is what RPC client stubs are)
- **Rate-limiting or circuit-breaker proxy:** refuse calls when the target is overloaded

### Caching has its own traps

A caching proxy is easy to write and easy to get wrong:

- **Stale data:** the cached status says "pending" while the real one has become "paid". A time-to-live (TTL) bounds the staleness; choose it deliberately
- **Unbounded memory:** the dictionary grows forever. Use a size limit with eviction (an LRU cache; see the cache library lesson)
- **Thundering herd:** when an entry expires, 100 callers miss at once and all call the vendor. A lock per key or "request coalescing" fixes it
- **Concurrency:** the plain dict above isn't safe with many threads without a lock

### Where the chain goes

In the picture, the proxy points at the *adapter*, not at the vendor: the proxy wraps whichever `PaymentLookup` you give it. That means you can put the proxy at any level of the stack, in front of the retry layer or behind it, again a decision about **what you want to cache** (a final answer, or each raw attempt).

### Reading the diagram

A new box, `caching proxy`, joins the picture, with an arrow from the caller to it (`app>prx`) and one from it to the adapter (`prx>adp`). **There are now two paths from the caller to the adapter**: through retry and logging, or through the cache. Say which path a repeated status query would take after the first call, and what the vendor sees.

### What an interviewer will push on

*"Decorator versus proxy?"* "Both wrap an object behind the same interface. A decorator adds behaviour around a call that is always forwarded; a proxy controls access and may not forward, as with a cache hit, a permission denial or a lazily created object. The shapes overlap, so I name the purpose."

*"What problems come with a caching proxy?"* "Staleness, which I bound with a TTL; unbounded growth, which I bound with eviction; many callers missing at once when an entry expires; and thread safety."

> **New words**
> - **Proxy:** a stand-in with the same interface that controls access to the real object.
> - **Cache hit / miss:** finding the answer in the cache, or not.
> - **TTL (time to live):** how long a cached value stays valid.
> - **Lazy loading:** delaying creation of something until it's needed.
> - **Thundering herd:** many callers hitting the backend together when a cache entry expires.
> - **RPC stub:** a local proxy for a remote procedure.

### Check yourself

**1. What is the key behavioural difference between a proxy and a decorator?**
A proxy may not forward the call at all (cache hit, denial, lazy), whereas a decorator always forwards and adds behaviour.

**2. Name two risks of a caching proxy.**
Stale data and unbounded memory growth (also many callers missing together on expiry).

## 5
### Composite: trees with one interface

A very different problem. A file explorer shows **files** and **folders**. A folder contains files and other folders, nested to any depth. You want a single operation, `size()`, that works on *anything*: a file's size is its own bytes; a folder's size is the sum of everything inside. How do you write that without scattering `if it's a folder ... else ...` checks everywhere?

The caption: *"A folder and a file both answer size(). The folder sums its children, so callers never test which one they hold."* This is the **composite** pattern: *treat individual objects and groups of objects through one interface.*

### The code

```python
from abc import ABC, abstractmethod

class Node(ABC):
    @abstractmethod
    def size(self) -> int: ...

class File(Node):
    def __init__(self, name, bytes_):
        self.name, self._bytes = name, bytes_
    def size(self):
        return self._bytes

class Folder(Node):
    def __init__(self, name, children=()):
        self.name = name
        self._children = list(children)
    def add(self, node: Node):
        self._children.append(node)
    def size(self):
        return sum(child.size() for child in self._children)

root = Folder("docs", [
    File("cv.pdf", 120),
    Folder("photos", [File("a.jpg", 400), File("b.jpg", 350)]),
])
root.size()      # 870
```

`Folder.size` calls `child.size()` without asking whether the child is a file or another folder. Recursion handles any depth. This is the whole pattern: **a container that holds things of its own interface.** The picture draws it: a `composite` box, with `folder` and `file` boxes below and an arrow `folder>file:contains`.

### Why callers love it

Without it, every operation, size, count, search, print, delete, needs:

```python
def size(node):
    if isinstance(node, File):
        return node.bytes
    return sum(size(c) for c in node.children)       # and this repeated for every operation
```

and each new kind of node (a symlink, a zip archive) edits every function. With composite, a new `Archive(Node)` implements `size()` once and everything keeps working. That's open/closed again.

### Other places it appears

| Domain | Leaf | Composite |
|---|---|---|
| File system | File | Folder |
| UI | Button, label | Panel, window (contains widgets) |
| Org chart | Employee | Department (contains employees and departments) |
| Expression trees | Number | Operator node (`+`, `×`) with child expressions |
| Menu | Menu item | Submenu |
| Graphics | Circle, line | Group (move or scale as one) |
| Notification | One notifier | `MultiNotifier` that sends to several |

The last row is the `MultiNotifier` from the SOLID lesson: a composite that **is a** `Notifier` and **contains** notifiers. Whenever you hear "a group that behaves like one", think composite.

### A design choice: where do `add` and `remove` live?

Should `add(child)` be on the shared `Node` interface? If yes, callers can treat everything uniformly (**transparency**), but a `File` must refuse `add`, which is a Liskov problem (see the SOLID lesson). If no, only `Folder` has `add`, which is **safer** but callers must know they hold a folder when adding. Most modern designs choose **safety**: keep `add` on the composite only.

### Pitfalls

- **Cycles:** a folder that (indirectly) contains itself makes `size()` recurse forever. Guard against it when nodes can be shared or moved
- **Deep trees:** Python's recursion limit (~1,000 frames) breaks on very deep nesting. Use an explicit stack for large structures
- **Cost:** `size()` recomputes the sum every time; cache it in the folder if called often, and invalidate when children change
- **Operations needing the whole tree** (like "find the largest file") may be better as a separate **visitor** or helper than as a method on every node

### Reading the diagram

The picture adds `composite`, `folder` and `file` boxes, with a `contains` arrow from `folder` to `file`. **The arrow shows a folder holding files; since a folder also holds folders, the same arrow applies to itself.** Say what `size()` returns for an empty folder, and which line of the code gives that answer.

### What an interviewer will push on

*"Design a file system with files and folders where you can get the size of anything."* "A Node interface with `size()`. A File returns its own bytes. A Folder holds a list of Nodes and returns the sum of their sizes. Callers never check which they have, and a new node type only implements the interface."

*"What risks does a composite have?"* "Cycles if nodes can be shared, recursion depth on very deep trees, and repeated recomputation, which I'd cache and invalidate on change."

> **New words**
> - **Composite:** a design where a group and its members share one interface.
> - **Leaf:** a node with no children, like a file.
> - **Recursion:** a function calling itself on smaller parts.
> - **Transparency vs. safety:** whether the shared interface exposes child-management methods.
> - **Visitor:** a pattern for adding operations to a tree without editing its node classes.

### Check yourself

**1. Why does `Folder.size()` not need to check whether a child is a file?**
Both implement `size()`, so it simply calls it on each child.

**2. What is `size()` of an empty folder?**
0, since the sum over no children is zero.

## 6
### Facade: one front door

The last pattern solves a different problem: not mismatched shapes or missing behaviour, but **too many steps**. Suppose placing an order involves a subsystem of several classes, and doing it correctly takes six calls in a precise order:

```python
inventory.reserve(items)
price = pricing.quote(items, customer)
tax = taxes.compute(price, customer.state)
charge = gateway.charge(customer.id, price + tax)
shipments.schedule(items, customer.address)
mailer.send_confirmation(customer, charge)
```

Every caller (the website, the mobile API, the admin tool) must remember these, in this order, and handle failure halfway (what if the charge succeeds but scheduling fails?). The caption: *"When using a subsystem takes six calls in the right order, expose one method that does it. The pieces stay available for unusual needs."*

### The facade

A **facade** is a class that offers one simple method in front of the subsystem:

```python
class OrderFacade:
    def __init__(self, inventory, pricing, taxes, gateway, shipments, mailer):
        self._inventory, self._pricing, self._taxes = inventory, pricing, taxes
        self._gateway, self._shipments, self._mailer = gateway, shipments, mailer

    def place_order(self, customer, items):
        reservation = self._inventory.reserve(items)
        try:
            price = self._pricing.quote(items, customer)
            total = price + self._taxes.compute(price, customer.state)
            charge = self._gateway.charge(customer.id, total)
        except PaymentFailed:
            self._inventory.release(reservation)       # compensate
            raise
        self._shipments.schedule(items, customer.address)
        self._mailer.send_confirmation(customer, charge)
        return charge
```

Callers now write one line: `facade.place_order(customer, items)`. The order of steps, the compensation when payment fails, and the wiring all live in **one** place. The caption's last sentence matters: **the pieces stay available**. The facade doesn't hide them or forbid direct use; an admin tool that needs only `inventory.release` can still call it. A facade is a **convenience layer**, not a wall.

### What it is not

- Not an **adapter**: an adapter changes *one* object's interface to match another. A facade simplifies *many* objects into a new, simpler interface
- Not a **god class**: a facade holds **no business logic** of its own; it *coordinates* in sequence. If it starts to decide prices and taxes itself, it has become a god class, and the SOLID lesson's advice applies
- Not **mandatory**: forcing every call through a facade makes it a bottleneck for change. Keep it optional

### Where facades are everywhere

| Familiar example | Facade over |
|---|---|
| `requests.get(url)` | Sockets, TLS, HTTP parsing, redirects, connection pools |
| `open(path).read()` | File descriptors, buffering, encodings |
| A "checkout" service | Inventory, pricing, payment, shipping |
| A home-theatre "Watch movie" button | TV, amplifier, player, lights |
| `docker compose up` | Networks, volumes, many containers |

### Benefits and costs

- **Fewer ways to get it wrong:** the correct order and error handling are written once
- **Easier to change inside:** swapping the tax module changes the facade's wiring, not every caller
- **Easier to teach:** newcomers learn `place_order` first
- **Cost:** another class to maintain, and a risk of becoming a dumping ground. Keep it thin and focused on one use case; several small facades beat one that does everything

### Putting the five together

A realistic payments stack uses most of them at once:

```
OrderFacade                 (facade: one front door)
  └─ PaymentGateway
        Retry               (decorator)
          Logging           (decorator)
            AcmePayGateway  (adapter over the vendor SDK)
  └─ CachingLookup          (proxy)
  └─ Cart / Folder-like tree of items  (composite)
```

Each pattern earns its place by answering a specific question. In an interview, name the **problem first** ("the vendor's types are leaking, so I'll adapt them at the boundary"), then the pattern, rather than the other way around.

### The whole answer, in one minute

> "Structural patterns are about composing objects. An adapter translates a vendor's interface and errors into my own at the boundary, so replacing the vendor means replacing one class. A decorator wraps an object with the same interface to add behaviour such as retry or logging, and the wiring order matters, since retry outside logging records every attempt. A proxy controls access, for example a cache that answers from memory and only calls through on a miss, with TTL and eviction to manage staleness. A composite lets a folder and a file share one interface so a folder sums its children and callers never check which they hold. A facade gives a six-step subsystem one front door while leaving the pieces available. I choose each by the problem it removes, and keep wrappers thin."

### Reading the diagram

The full picture is on the page: the retry, logging and adapter chain to the vendor; the caching proxy beside it; and the composite folder and file. **A facade would be one more box in front of the caller's side, hiding how many of these there are.** Say which of the five patterns each of these boxes is, and which box you'd add the facade in front of.

### What an interviewer will push on

*"What's the difference between a facade and an adapter?"* "An adapter converts one object's interface to match what a caller expects. A facade offers a simpler interface over a group of objects, coordinating several calls. A facade usually leaves the underlying pieces usable."

*"How do you stop a facade becoming a god class?"* "It sequences calls to collaborators and handles compensation, but holds no business rules of its own. If it begins making pricing or tax decisions, I move those into their own classes."

*"Which pattern would you use to add caching, and which to add retries?"* "A caching proxy for caching, since it may answer without calling through, and a decorator for retries, since it always forwards and adds behaviour."

> **New words**
> - **Facade:** a simple interface in front of a complex subsystem.
> - **Subsystem:** a group of related classes that work together.
> - **Compensation:** undoing an earlier step (releasing a reservation) when a later step fails.
> - **Convenience layer:** a helper over lower-level parts that remain accessible.

### Check yourself

**1. What does a facade add that the pieces alone don't?**
A single call that performs the steps in the right order, with the error handling written once.

**2. How is a facade different from a god class?**
It only coordinates calls to the real classes and holds no business rules of its own.

**3. Which pattern wraps a call to retry it, and which wraps it to cache it?**
A decorator for retry, and a proxy for caching.
