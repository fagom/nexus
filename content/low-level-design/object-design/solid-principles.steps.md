## 1
### One class, four reasons to change

Picture a small shop in Ahmedabad where one person, Mr. Shah, does everything: he buys stock, keeps the accounts, answers the phone, and sweeps the floor. It works while the shop is tiny. Then the tax rules change, a new phone system arrives, and the floor needs a different cleaner, and every change lands on the same person, who must be disturbed each time and can easily break one job while fixing another.

Code can grow the same way. Here is a class called `OrderService` that does *everything* about an order:

```python
class OrderService:
    def checkout(self, cart, customer):
        # 1. tax and price rules
        subtotal = sum(i.price * i.qty for i in cart)
        tax = subtotal * (0.18 if customer.state == "KA" else 0.12)
        total = subtotal + tax

        # 2. database
        conn = sqlite3.connect("shop.db")
        conn.execute("INSERT INTO orders VALUES (?, ?)", (customer.id, total))
        conn.commit()

        # 3. email wording
        body = f"Dear {customer.name}, your order of Rs {total} is confirmed."
        smtplib.SMTP("mail.shop.in").sendmail("shop@x.in", customer.email, body)

        # 4. invoice layout
        return f"INVOICE\n{customer.name}\nTotal: {total}"
```

It works, and for a weekend project that's fine. But look at what it *knows about*: tax rules, the database, the wording of an email and the layout of an invoice. The caption lists them: *"Tax rules, the database, the email wording and the invoice layout all live in one class."*

### Why that hurts

Four different people want to edit this one file for four different reasons:

- Finance changes the tax rate
- A platform engineer moves from SQLite to PostgreSQL
- Marketing rewrites the email
- Design changes the invoice layout

*"Four teams edit the same file and each change risks the other three."* When finance edits the tax line, they might accidentally disturb the SQL string next to it. Two people editing at once cause merge conflicts. Testing the tax rule means setting up a database and a mail server, because the logic is welded to them.

### The smell, named

Programmers call a class like this a **god class**: it knows too much and does too much. The cure is a set of five habits remembered by the letters **S-O-L-I-D**:

| Letter | Principle | One-line meaning |
|---|---|---|
| **S** | Single responsibility | A class has one reason to change |
| **O** | Open/closed | Add behaviour by adding code, not by editing old code |
| **L** | Liskov substitution | A subtype must keep the promises of its parent |
| **I** | Interface segregation | Depend only on the methods you use |
| **D** | Dependency inversion | High-level code shouldn't import low-level details |

Each of the next steps takes one. The very last step is the most important: *when not to apply them*, since each principle has a price.

### A way to spot "reasons to change"

Ask of any class: *"Who would ask me to change this, and why?"* If the answer lists several different people or topics (finance, platform, marketing, design), the class has several responsibilities. If the answer is one topic, it's focused. You don't need to count methods; count **audiences**.

### Reading the diagram

A single box labelled `OrderService`, with nothing else around it. **Everything is inside one class.** In the next step, three new boxes appear around it. Before then, circle in the code above the four blocks, and say which one you'd edit if the invoice became a PDF.

### What an interviewer will push on

*"What is wrong with a class that does a lot, as long as it works?"* "It has several reasons to change, so unrelated edits collide, bugs spread between the parts, and tests need the whole machinery. Splitting by reason to change keeps each edit local and each part testable alone."

*"What does 'reason to change' mean?"* "A distinct source of requirements: tax rules, storage, message wording and layout each come from different people and change at different times."

> **New words**
> - **SOLID:** five design principles named by their initials.
> - **God class:** a class that knows and does too much.
> - **Responsibility:** one job, or one reason for the class to change.
> - **Coupling:** how much one piece of code depends on another.
> - **Merge conflict:** two people editing the same lines.

### Check yourself

**1. List the four reasons to change in `OrderService`.**
Tax and price rules, the database, the email wording and the invoice layout.

**2. How do you count responsibilities in a class?**
Count the distinct people or topics that would ask for changes to it.

## 2
### Split by reason to change

The fix for the god class is to give each reason to change its own home. The caption: *"Pricing, storage and notification become separate objects. The service that remains only coordinates them."*

```python
class PriceRules:
    def total(self, cart, customer) -> float:
        subtotal = sum(i.price * i.qty for i in cart)
        rate = 0.18 if customer.state == "KA" else 0.12
        return subtotal * (1 + rate)

class OrderStore:
    def save(self, customer, total) -> None:
        conn = sqlite3.connect("shop.db")
        conn.execute("INSERT INTO orders VALUES (?, ?)", (customer.id, total))
        conn.commit()

class Notifier:
    def send(self, customer, total) -> None:
        body = f"Dear {customer.name}, your order of Rs {total} is confirmed."
        smtplib.SMTP("mail.shop.in").sendmail("shop@x.in", customer.email, body)

class Checkout:
    def __init__(self, prices: PriceRules, store: OrderStore, notifier: Notifier):
        self._prices = prices
        self._store = store
        self._notifier = notifier

    def run(self, cart, customer):
        total = self._prices.total(cart, customer)
        self._store.save(customer, total)
        self._notifier.send(customer, total)
        return total
```

The old god class has gone; in its place, **three collaborators and a coordinator**. `Checkout.run` reads like the process in plain English: price it, save it, tell the customer. It contains **no tax rule, no SQL, no email text**.

### What each change now touches

```
 change                         │ edits only
────────────────────────────────┼─────────────
 tax rate goes up               │ PriceRules
 move to PostgreSQL             │ OrderStore
 rewrite the email              │ Notifier
 add a step (e.g. loyalty pts)  │ Checkout (one line)
```

Finance can change the tax rule without opening a file that contains SQL. And **testing** becomes easy: to test `PriceRules.total`, create a cart and a customer. No database, no mail server.

```python
def test_karnataka_tax():
    rules = PriceRules()
    cart = [Item(price=100, qty=2)]
    assert rules.total(cart, Customer(state="KA")) == 236.0     # 200 * 1.18
```

### The coordinator

`Checkout` has a job that is easy to miss: **coordination**. It knows *what order things happen in* and nothing about *how each thing is done*. This is the "service that remains". Notice it still has a reason to change (the *sequence* of steps) but only one.

### The two-names test

A handy check for any class: describe it in one sentence **without using "and"**. `PriceRules` "works out what an order costs": one job. The old `OrderService` "prices orders and saves them and emails customers and formats invoices": four jobs, three "and"s.

### Don't over-slice

Single responsibility doesn't mean "one method per class". A class `PriceRules` may hold `total`, `discount`, `tax` and `shipping`: they all change for the same reason (pricing policy) and are best read together. Splitting **too** finely produces a scatter of tiny classes, each of which has to be found, named and wired up. The test is *reason to change*, not method count.

### The picture

The diagram places `OrderService` (the old god) beside `PriceRules`, `OrderStore` and `Notifier`, with `Checkout(coordinates)` in the middle. The arrows from `god` to the three parts are the code **moved out** (`god>price`, `god>repo`, `god>note`); the arrows from `svc` are the new calls (`svc>price`, and so on). The `changes` line reads `- one class doing everything`, `+ three collaborators`.

### Reading the diagram

Four boxes surround the old one: three collaborators and the `Checkout` coordinator, with arrows both from the old class (code moved out) and from the new coordinator (calls made). **The god class is still drawn so you can see where the code came from.** Say which box you'd open to change the email subject, and which boxes you could leave untouched.

### What an interviewer will push on

*"Refactor this class that does too much."* "I'd identify the reasons to change, here pricing, storage and notification, and move each into its own class with a clear name. The original becomes a thin coordinator that takes them as constructor arguments and calls them in order. Each part can then be tested and changed on its own."

*"Can you take single responsibility too far?"* "Yes. If I split things that always change together into separate classes, I add files and wiring without making any change cheaper. I split by reason to change, not by method count."

> **New words**
> - **Collaborator:** an object a class uses to do part of its work.
> - **Coordinator (orchestrator):** a class that sequences calls to other classes without doing their work.
> - **Constructor injection:** passing collaborators in through `__init__`.
> - **Unit test:** a test of one piece in isolation.

### Check yourself

**1. After the split, which class contains the tax rate?**
`PriceRules`, and only it.

**2. What is the "no 'and'" test?**
Describe the class in one sentence without using "and". If you can't, it likely has more than one responsibility.

## 3
### Open to extension: a new channel, no edits

Now the business asks: *"Also send an SMS when an order is confirmed."* With the god class this meant editing the middle of a long method. With the split, there is a calmer path. The caption: *"Sending a text message means writing one new class that satisfies Notifier. Checkout does not change."*

For that to be true, `Notifier` must be an **interface**: a promise "I can `send`", not a particular email sender. Make it so:

```python
from abc import ABC, abstractmethod

class Notifier(ABC):
    @abstractmethod
    def send(self, customer, total) -> None: ...

class EmailNotifier(Notifier):
    def send(self, customer, total):
        smtplib.SMTP("mail.shop.in").sendmail(
            "shop@x.in", customer.email,
            f"Dear {customer.name}, order of Rs {total} confirmed.")

class SmsNotifier(Notifier):
    def __init__(self, gateway):
        self._gateway = gateway
    def send(self, customer, total):
        self._gateway.text(customer.phone, f"Order of Rs {total} confirmed.")
```

`Checkout` was already written to depend on "a `Notifier`", so:

```python
checkout = Checkout(PriceRules(), OrderStore(), SmsNotifier(sms_gateway))
```

and nothing inside `Checkout` changed. We **extended** the system by *adding* a class, and **closed** the old code to edits. That is the **open/closed principle**: *software should be open for extension but closed for modification.*

### Why "closed" matters

Every edit to working code risks breaking something that worked. If adding SMS means editing `Checkout`, you must retest email, saving, pricing: everything in that method. If it only means adding `SmsNotifier`, the risk is confined to the new class. Old code, already tested and in production, stays untouched.

### Several channels at once

Want email *and* SMS? Add a class that combines them: another new class, still no edits:

```python
class MultiNotifier(Notifier):
    def __init__(self, *notifiers):
        self._all = notifiers
    def send(self, customer, total):
        for n in self._all:
            n.send(customer, total)

Checkout(PriceRules(), OrderStore(), MultiNotifier(EmailNotifier(), SmsNotifier(gw)))
```

`MultiNotifier` *is* a `Notifier`, so `Checkout` accepts it without knowing it contains two. This is the **composite** idea, covered under structural patterns later.

### The callout: it only works if the interface fits

*"This is the open/closed principle. It is cheap only if the interface matched the variation that actually arrived."* Suppose `Notifier.send(customer, total)` was designed for email and the next request is a **push notification with a title, image and deep link**. The old signature has no room for those. You'd have to **change the interface**, and every implementation with it, so we're editing old code after all.

So open/closed is a bet: you guess the *axis of variation* (different ways to send a message) and design the interface to fit it. If you guess right, new cases are cheap. If a requirement arrives along a different axis, you refactor. That's normal. Don't try to predict everything; shape the interface around variation you can already see or are told is coming.

### How to tell if you're violating it

A telltale smell: a growing `if/elif` chain on a type.

```python
def notify(kind, customer, total):
    if kind == "email":   ...
    elif kind == "sms":   ...
    elif kind == "push":  ...      # every new channel edits this function
```

Each new channel edits the function (modification). Replacing the chain with objects that each know how to `send` (polymorphism) turns it into extension.

### Reading the diagram

The picture adds a box `SmsNotifier` with an arrow into `Notifier` labelled `implements`. **Nothing else in the picture moved or changed.** That's the principle drawn: a new box added, old boxes untouched. Say which existing box would have needed editing if we had kept the `if/elif` chain.

### What an interviewer will push on

*"Explain the open/closed principle with an example."* "I design a Notifier interface that Checkout depends on. To add SMS, I write an SmsNotifier that implements it and pass it in. Checkout isn't edited, so existing behaviour isn't at risk. It works as long as the interface fits the kind of variation that arrives."

*"What if a new requirement doesn't fit the interface?"* "Then I refactor the interface, which is a legitimate cost. Open/closed isn't a guarantee; it's a bet on the axis of change, and I place that bet where I can see variation coming."

> **New words**
> - **Open/closed principle:** extend behaviour by adding code, not editing existing code.
> - **Polymorphism:** different classes responding to the same method call in their own way.
> - **Axis of variation:** the dimension along which things differ, like the channel used to send.
> - **Composite:** an object made of others that presents the same interface.

### Check yourself

**1. What is added, and what stays unchanged, when SMS support arrives?**
A new `SmsNotifier` class is added. `Checkout` and the other classes stay unchanged.

**2. What code smell suggests a violation of open/closed?**
An `if/elif` chain on a type that every new case must edit.

## 4
### Substitution: keep the promises

Interfaces carry promises. If a method `send(customer, total)` is documented as *"delivers a confirmation to the customer"*, every class that implements it must **honour that promise**. The caption: *"Any Notifier must be usable wherever one is expected: same meaning, no surprise exceptions, no stricter inputs."* This is the **Liskov substitution principle** (named after Barbara Liskov): *anywhere the code expects a `Notifier`, any subtype of `Notifier` must work without the caller knowing which one it got.*

### A broken promise

Suppose someone writes a `PrintNotifier` for the shop's receipt printer, and it cannot handle customers without a printer nearby:

```python
class PrintNotifier(Notifier):
    def send(self, customer, total):
        raise NotImplementedError("printing is not supported for online orders")
```

It *looks* like a `Notifier` (it has a `send`). But `Checkout.run` calls `send` and now explodes halfway, after saving the order but before the customer is told. The caller trusted the interface and was betrayed. The callout is exact: *"A subclass that throws 'not supported' is a broken promise, not a specialisation."*

### Three ways to break the promise

| Violation | Example | What the caller sees |
|---|---|---|
| **Surprise exception** | `send` raises `NotImplementedError` or a new exception type | A crash the caller didn't plan for |
| **Stricter input** | `SmsNotifier.send` only accepts customers with a phone number, while the interface accepts any customer | Fails on inputs the interface allows |
| **Weaker result / different meaning** | `send` returns without sending (a silent no-op), or sends to the wrong person | The caller believes the customer was notified; they weren't |

The classic textbook case: `Square` as a subclass of `Rectangle`. A rectangle promises you can set width and height independently. A square can't keep that promise (setting width changes height too). Code written for rectangles misbehaves when given a square. Mathematically a square *is a* rectangle, but behaviourally, as a substitute, it isn't.

### How to fix a violation

Choose one:

1. **Don't claim to be one.** If printing can't send to online customers, don't make it a `Notifier`; it's a different thing with a different interface
2. **Narrow the contract honestly.** If some notifiers can fail, make that **part of the promise**: `send` returns a result or raises a documented `NotificationFailed`, which every implementation may raise and `Checkout` handles
3. **Split the interface** (the next principle) so that only classes that can really do the job are asked to

```python
class NotificationFailed(Exception): ...

class Notifier(ABC):
    @abstractmethod
    def send(self, customer, total) -> None:
        """Deliver a confirmation. Raise NotificationFailed if it could not be delivered."""
```

Now *every* implementation shares one failure language, and `Checkout` can decide how to react (retry, log, carry on).

### A quick test: the substitution check

Take any test written for the interface and run it against **each** implementation. If one fails while the others pass, that one breaks the promise:

```python
@pytest.mark.parametrize("notifier", [EmailNotifier(fake_smtp), SmsNotifier(fake_gw)])
def test_send_notifies_customer(notifier):
    notifier.send(Customer(email="a@x.in", phone="9..."), 500)
    # each fake records that exactly one message went to this customer
```

A shared contract test per interface is one of the most useful habits in object design.

### What it means for inheritance

Liskov is the reason experienced designers say **prefer composition to inheritance**. Inheritance makes a subclass *claim* to be a substitute. That claim is easy to break as the subclass grows special cases. Composition (holding a collaborator and delegating) avoids claiming "is-a" when only "uses-a" is true.

### Reading the diagram

The diagram is the same as the previous step: `Notifier` with `SmsNotifier` implementing it. **There is no new box, because this principle is about what the arrows promise.** The arrow labelled `implements` is the claim: "an `SmsNotifier` can stand in anywhere a `Notifier` is expected". Say what would make that arrow a lie.

### What an interviewer will push on

*"State the Liskov substitution principle and give an example of violating it."* "Code that works with a base type must keep working when given any subtype. A subclass violates it by raising errors the base never did, demanding stricter inputs or silently doing nothing, for example a Notifier whose send raises 'not supported'. The classic example is a Square subclassing a Rectangle."

*"How do you fix a violation?"* "Either the class shouldn't claim to be that type, or I make the contract honest, for instance by declaring a documented failure that all implementations share, or I split the interface so it only includes what every implementation can do."

> **New words**
> - **Liskov substitution principle (LSP):** subtypes must be usable wherever their base type is expected.
> - **Contract:** the documented promise of a method: inputs, outputs, failures.
> - **Contract test:** one test run against every implementation of an interface.
> - **Composition:** building behaviour by holding and calling other objects.

### Check yourself

**1. Why is a `send` that raises "not supported" a Liskov violation?**
The caller trusted that any `Notifier` can send, and gets an unexpected failure.

**2. How does a contract test find a violation?**
The same test runs against every implementation, so the one that fails is breaking the shared promise.

## 5
### Small interfaces: ask for what you use

Imagine `Checkout` is given not a tidy `Notifier` but the shop's whole mail library. The library has twenty methods: connect, authenticate, set headers, attach files, send, schedule, track opens. `Checkout` needs exactly **one** of them: send a short message. The caption: *"Checkout needs send, not a mail server's twenty methods. Small interfaces are easy to fake in tests."*

This is the **interface segregation principle**: *no class should be forced to depend on methods it doesn't use.* Keep interfaces **small and specific**, shaped by what the *caller needs*, not by what the *provider offers*.

### The fat interface problem

```python
class MessagingService(ABC):           # a fat interface
    @abstractmethod
    def send_email(self, to, body): ...
    @abstractmethod
    def send_sms(self, to, body): ...
    @abstractmethod
    def send_push(self, device, title, body): ...
    @abstractmethod
    def schedule(self, when, message): ...
    @abstractmethod
    def delivery_report(self, id): ...
```

Now anything that wants to implement it must provide all five. A tiny `LogOnlyMessenger` for development has to write `schedule` and `delivery_report` even though it will never use them, probably as `raise NotImplementedError`, which (as we saw) breaks substitution. And anything that *depends* on it is coupled to methods it doesn't call: if `delivery_report` changes, `Checkout` is recompiled, retested, and possibly broken for no reason.

### The thin alternative

```python
class Notifier(ABC):
    @abstractmethod
    def send(self, customer, total) -> None: ...

class Scheduler(ABC):
    @abstractmethod
    def schedule(self, when, task) -> None: ...

class DeliveryReports(ABC):
    @abstractmethod
    def report(self, message_id) -> "Report": ...
```

Each interface has one purpose. `Checkout` takes a `Notifier` only. A class that does several things can implement several small interfaces. A caller sees only the slice it asked for.

```python
class MailGateway(Notifier, DeliveryReports):    # provides two roles
    ...
```

### Why this makes testing easier

The most practical benefit, as the caption says. To test `Checkout`, you need a stand-in for the notifier. With a small interface, the fake is three lines:

```python
class FakeNotifier(Notifier):
    def __init__(self):
        self.sent = []
    def send(self, customer, total):
        self.sent.append((customer.id, total))

def test_checkout_notifies_once():
    fake = FakeNotifier()
    Checkout(PriceRules(), FakeStore(), fake).run(cart, customer)
    assert fake.sent == [(customer.id, 236.0)]
```

If `Notifier` had twenty methods, the fake would need twenty stubs, or a mocking framework, and the test would be noisier than the code under test.

### In Python, "interface" can be lighter

Python doesn't force you to declare interfaces. You can use **protocols** (structural typing): any object with a matching method qualifies.

```python
from typing import Protocol

class Notifier(Protocol):
    def send(self, customer, total) -> None: ...
```

Now `EmailNotifier` doesn't have to inherit anything; if it has `send(customer, total)`, a type checker accepts it. Even without a type checker, the idea persists: **`Checkout` asks only for `.send`**. Callers in Go do this idiomatically: interfaces are tiny and defined by the *consumer*, often a single method.

### A rule of thumb

> Define the interface where it is **used**, shaped by what the **user** needs.

If a class receives a big object and calls two methods on it, that class should declare an interface with those two methods, and the big object can satisfy it unchanged.

### Reading the diagram

The diagram still shows `Checkout(coordinates)` connected to `PriceRules`, `OrderStore` and `Notifier`. **Notice that each arrow goes to one small box**, rather than one big `MessagingService` box with five arrows leaving it. Say which of Checkout's three dependencies has the narrowest contract, and what the fake for it would look like.

### What an interviewer will push on

*"What is interface segregation?"* "Clients shouldn't depend on methods they don't use. I keep interfaces small and shaped by what the caller needs, so implementers aren't forced to write meaningless methods and callers aren't affected by unrelated changes."

*"How does it help testing?"* "A small interface is easy to fake in a few lines, so a unit test can verify behaviour without a real mail server or a large mocking setup."

> **New words**
> - **Interface segregation principle (ISP):** prefer several small interfaces to one large one.
> - **Fat interface:** an interface with many unrelated methods.
> - **Protocol (structural typing):** matching by shape, whether or not a class declares it implements something.
> - **Fake:** a simple stand-in object used in tests.

### Check yourself

**1. Why is a `LogOnlyMessenger` forced to misbehave under a fat interface?**
It must implement methods like `schedule` that it can't support, usually by raising an error, which breaks substitution.

**2. Who should decide what an interface contains?**
The code that uses it, based on the methods it actually calls.

## 6
### Inversion: the policy does not import the detail

Look at what `Checkout` currently *knows*: it imports nothing concrete, since it only receives objects with `price`, `save` and `send`. That's no accident. The caption: *"Checkout depends on interfaces it defines; the database and mail classes depend on those interfaces. Swapping storage touches wiring code only."* This is the **dependency inversion principle**: *high-level policy shouldn't depend on low-level detail; both should depend on abstractions.*

### What "inversion" means

In the naive design, the arrows of "who knows about whom" point **downwards**:

```
Checkout  ──imports──▶  sqlite3, smtplib      (policy depends on details)
```

If you change from SQLite to PostgreSQL, `Checkout` must change, since it names the thing. Inverted:

```
Checkout  ──▶  OrderStore (interface)  ◀──  SqliteOrderStore
                                       ◀──  PostgresOrderStore
```

Now `Checkout` knows only `OrderStore`, an interface that it **owns** (in the sense that the interface is shaped by Checkout's needs). The database classes, the details, point *up* at the interface and implement it. The direction of the source-code dependency has been **inverted** relative to the direction of the call (Checkout still calls the database at run time, through the interface).

### Where does the concrete class get chosen?

Somewhere must say "use SQLite". That somewhere is the **composition root**: a small piece of start-up code whose only job is to **wire** the objects together:

```python
def build_checkout(config) -> Checkout:
    store = (PostgresOrderStore(config.db_url) if config.db_url
             else SqliteOrderStore("shop.db"))
    notifier = SmsNotifier(SmsGateway(config.sms_key))
    return Checkout(PriceRules(), store, notifier)
```

Everything concrete lives here and nowhere else. The caption's last line: *"Swapping storage touches wiring code only."* One function changes, not the business logic.

### The benefit in a table

```
 change                            │ without inversion        │ with inversion
───────────────────────────────────┼──────────────────────────┼─────────────────
 SQLite → Postgres                 │ edit Checkout            │ edit wiring only
 test Checkout with no database    │ hard (needs sqlite)      │ pass a FakeStore
 reuse Checkout in another service │ drags sqlite along       │ takes any store
```

### The word "injection"

Passing the collaborators in (via constructor) is called **dependency injection** (DI). It is the *technique* that achieves the *principle* (inversion). They're related but different: you can invert dependencies without a framework, as above. Large frameworks (Spring in Java, FastAPI's `Depends` in Python) automate the wiring, but the plain constructor version is clear and enough.

### A common misreading

"Always depend on interfaces" is not the principle. It's about the **direction** between **policy** (the important business rules) and **detail** (databases, frameworks, networks). You don't need an interface for every class: `PriceRules`, a plain class with no I/O, can be used directly. Put the interface at the **boundary** where policy meets a detail you might swap or fake.

### Reading the diagram

The diagram now shows only `PriceRules`, `OrderStore`, `Notifier`, `Checkout(coordinates)` and `SmsNotifier`: the old god class is gone. **Every arrow leaves `Checkout` towards an abstraction; the concrete `SmsNotifier` points into `Notifier`.** Trace the arrows and say which box a database class would attach to.

### What an interviewer will push on

*"Explain dependency inversion."* "High-level business logic shouldn't import low-level details such as a database or mail library. Both depend on an abstraction. The logic defines the interface it needs, the detail implements it, and a composition root wires them, so swapping a detail changes only the wiring."

*"What's the difference between dependency inversion and dependency injection?"* "Inversion is the design principle about the direction of dependencies. Injection is a technique, passing collaborators in from outside, that makes it practical."

> **New words**
> - **Dependency inversion principle (DIP):** both policy and detail depend on abstractions, with detail depending on the policy's interface.
> - **High-level policy:** the business rules that make the system valuable.
> - **Low-level detail:** infrastructure such as databases and network libraries.
> - **Composition root:** the one place where concrete objects are created and wired.
> - **Dependency injection (DI):** supplying an object's collaborators from outside.

### Check yourself

**1. Where is the concrete database class chosen?**
In the composition root (the wiring code), not in `Checkout`.

**2. Does DIP mean every class needs an interface?**
No. Put interfaces at boundaries between policy and swappable or fake-able detail.

## 7
### Restraint: abstraction has a price

SOLID is easy to over-apply. The final step is the one that separates a thoughtful designer from an enthusiastic one. The caption: *"Each indirection is one more file to read. Add it when the second case appears or is certain, not for symmetry."*

### What abstraction costs

Every interface, factory and wrapper you add has a price:

- **Reading cost:** to follow one call, you jump from `Checkout` to the interface, then hunt for the implementation
- **Naming cost:** each new class needs a good name, and a bad name misleads
- **Wiring cost:** someone has to create and pass the objects
- **Wrong-guess cost:** an interface designed before the second case exists often fits the *first* case too tightly and has to be rewritten when the real second arrives

### An over-engineered example

```python
class IPriceCalculator(ABC): ...
class DefaultPriceCalculator(IPriceCalculator): ...
class PriceCalculatorFactory: ...
class PriceCalculatorProvider: ...
price = PriceCalculatorProvider(PriceCalculatorFactory()).get().calculate(cart)
```

For something that could be `price = sum(i.price * i.qty for i in cart)`. Four classes and an interface for one calculation that has never varied. This is often called **enterprise-itis**, and it makes a team slower for no gain.

### Three questions to ask before abstracting

1. **Is there a second implementation now, or certainly soon?** (SMS next quarter: yes. "Maybe a blockchain notifier someday": no)
2. **Which change does this make cheaper?** The callout says it best: *"In review, the useful question is 'which change does this make cheaper?' If nobody can name one, inline it."*
3. **Would a plain function do?** In Python, a function is often a perfectly good "interface". `Checkout(price_fn, save_fn, send_fn)` has no classes to read

```python
def run_checkout(cart, customer, *, price, save, notify):
    total = price(cart, customer)
    save(customer, total)
    notify(customer, total)
    return total
```

For a small system this is arguably *better* than three interfaces.

### Duplication is cheaper than the wrong abstraction

A famous warning: *"Duplication is far cheaper than the wrong abstraction."* If two pieces of code look alike only by accident, merging them into one shared abstraction couples things that change for different reasons. Later, every change needs a new flag or `if` in the shared code. Wait for the **third** occurrence ("rule of three") before you abstract: by then you can see what is truly common.

### Each principle, and when to leave it

| Principle | Apply when | Leave it alone when |
|---|---|---|
| **Single responsibility** | A class mixes audiences (finance + platform) | Methods always change together; splitting adds only files |
| **Open/closed** | You can see a family of variants arriving | A single implementation, and no new variant in sight |
| **Liskov** | You do have a base type with several subtypes | You can avoid inheritance and use composition |
| **Interface segregation** | A caller uses a small slice of a big API | The interface is already two or three methods |
| **Dependency inversion** | At a boundary to I/O or something you'd fake in tests | Between pure, stable, in-process classes |

### A balance for interviews

In an interview, **show the principles by example, not by name-dropping**. Say "I'll put pricing behind an interface because it's the rule most likely to change" and then *don't* put everything else behind one. Name what you chose *not* to abstract. This is the same judgement the LLD interview lesson asks for. Interviewers are testing taste: they've seen candidates who wrap everything in interfaces, and the ones who stand out are those who can explain **why not**.

### The whole answer, in one minute

> "SOLID is five habits that keep code cheap to change. Single responsibility: split a class by reason to change, so tax, storage and notifications live apart and a thin coordinator calls them. Open/closed: put an interface where variation arrives, so a new SMS channel is a new class and the checkout isn't edited, provided the interface fits the variation. Liskov: every implementation must honour the interface's promises, with no surprise errors or stricter inputs. Interface segregation: keep interfaces small and shaped by the caller, which also makes fakes trivial. Dependency inversion: business logic depends on an interface it owns, details implement it, and a composition root wires them. But every abstraction costs reading and wiring, so I add one only when a second case exists or is certain, and I ask which change it makes cheaper."

### Reading the diagram

The final picture shows the full structure again: the god class, the three collaborators, the coordinator and `SmsNotifier`. **It looks busier than the single box we started with, and that's the trade-off in one image.** Say which two boxes you'd merge back together if this shop never changes its tax rules or database, and why.

### What an interviewer will push on

*"When should you not apply SOLID?"* "When the abstraction wouldn't make any foreseeable change cheaper: a single implementation with no second one coming, code that always changes together, or pure in-process logic where a function would do. Over-abstraction costs reading time and often guesses the wrong variation."

*"What is the rule of three?"* "Tolerate duplication until the third occurrence, then abstract, because by then I can see what is truly common and avoid the wrong abstraction."

*"How do you show SOLID in an interview without sounding mechanical?"* "I apply each one where the problem calls for it, say why, and explicitly name what I'm leaving concrete and what would make me change my mind."

> **New words**
> - **Over-engineering:** adding structure that nothing needs yet.
> - **Indirection:** an extra layer between a caller and the code that does the work.
> - **Rule of three:** wait for the third repetition before abstracting.
> - **YAGNI ("you aren't going to need it"):** don't build for needs that haven't appeared.

### Check yourself

**1. What single question tests whether an abstraction is justified?**
"Which change does this make cheaper?" If nobody can name one, inline it.

**2. Why is the wrong abstraction costlier than duplication?**
Merged code couples unrelated things, so every later change needs flags and special cases to untangle it.

**3. Name a case where a plain function replaces an interface.**
Passing `price`, `save` and `notify` functions into `run_checkout` instead of three interface classes.
