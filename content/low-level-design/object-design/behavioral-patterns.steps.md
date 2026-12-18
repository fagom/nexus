## 1
### The same if, everywhere

Think of a railway ticket counter in Lucknow. A passenger hands over a ticket and asks for something: "cancel it", "change the date", "check the status". The clerk's behaviour depends on the ticket's *situation*: is it confirmed, on the waiting list, or already used? Every single operation starts by looking at that status and branching. Now imagine the clerk has to remember a different rulebook page for each combination, and a new status (say, "partially confirmed") means rewriting every page.

Code gets there easily. An `Order` has a status, and each action begins with the same ladder:

```python
class Order:
    def __init__(self):
        self.status = "NEW"

    def pay(self):
        if self.status == "NEW":
            self.status = "PAID"
        elif self.status == "PAID":
            raise ValueError("already paid")
        elif self.status == "SHIPPED":
            raise ValueError("already shipped")
        elif self.status == "CANCELLED":
            raise ValueError("cancelled")

    def cancel(self):
        if self.status == "NEW":
            self.status = "CANCELLED"
        elif self.status == "PAID":
            self.refund(); self.status = "CANCELLED"
        elif self.status == "SHIPPED":
            raise ValueError("too late to cancel")
        # ...

    def ship(self):   # another ladder
    def refund(self): # another ladder
```

The caption: *"pay, cancel, ship and refund each begin with a ladder on the order's status. Adding a status means finding them all."*

### What goes wrong

- **Add a status** (`RETURNED`) and you must visit *every* method and add a branch. Miss one and the order silently does something wrong in that state
- **The rules are scattered:** to answer "what can I do to a shipped order?" you must read every method and collect the branches
- **Pricing rules** (discounts, taxes) are likely tangled into the same methods, so it's unclear what changes for which reason
- **Notifications** ("send an email when paid") are called from inside these branches, so each new reaction adds another line to the middle of `pay`

The picture shows a single `order` box: all of this inside one class. Behavioural patterns are about **how objects divide the work and react to change**. This lesson covers five:

| Pattern | The question it answers |
|---|---|
| **Strategy** | How do I swap one rule (pricing, sorting, routing) for another? |
| **State** | How do I make behaviour depend on the object's current situation without ladders? |
| **Observer** | How do I let others react when something happens, without the source knowing them? |
| **Command** | How do I turn an action into an object, to queue it, log it or undo it? |
| **Chain of responsibility** | How do I pass a request along a line of handlers? |

### A first diagnosis: two different kinds of branching

The ladders mix two reasons for `if`:

1. **"Which rule applies?"** (pricing: regular, holiday, bulk). The choice is made from outside and rarely changes during the object's life. → **Strategy**
2. **"What situation am I in?"** (NEW, PAID, SHIPPED). The object itself moves from one situation to another. → **State**

Telling these two apart is the first skill. They look alike in code (both replace an `if` with objects) but model different things.

### Reading the diagram

A single box, `order`, with nothing connected. **All the rules, the status checks and the reactions live inside it.** In the following steps, boxes appear around it, one per pattern. Before then, count how many methods of `Order` would need a new branch if a `RETURNED` status were added.

### What an interviewer will push on

*"What's wrong with repeated `if status == ...` ladders?"* "Adding a state means finding and editing every one, a missed branch is a silent bug, and the rules for a given state are scattered. I'd separate the 'which rule' decisions, using strategy, from the 'what situation' decisions, using state."

*"What are behavioural patterns?"* "Patterns for how objects share responsibility and communicate: swapping rules, changing behaviour with state, publishing events, packaging requests, and handing requests along a line."

> **New words**
> - **Behavioural pattern:** a design for how objects interact and divide work.
> - **Status ladder:** a chain of `if/elif` branches on a status value.
> - **State (of an object):** its current situation, which determines what it may do.
> - **Silent bug:** wrong behaviour that raises no error.

### Check yourself

**1. What two different reasons for branching are mixed in the ladders?**
Choosing which rule applies (strategy), and behaving according to the object's current situation (state).

**2. Name one risk of adding a new status to the ladder version.**
Missing one of the methods, so that state silently does the wrong thing.

## 2
### Strategy: swap the rule

First the "which rule applies?" branching. Pricing is the classic: regular customers pay list price, a festival sale gives 20% off, bulk buyers get tiered discounts. In the ladder version this is an `if customer.type == ...` inside `total()`. The caption: *"Pricing is an object passed in. A holiday discount is a new strategy, chosen by whoever builds the order."*

### The pattern

A **strategy** is an interchangeable rule behind a small interface. The order holds one and calls it, without knowing which:

```python
from abc import ABC, abstractmethod

class Pricing(ABC):
    @abstractmethod
    def total(self, items) -> int: ...

class ListPrice(Pricing):
    def total(self, items):
        return sum(i.price * i.qty for i in items)

class FestivalSale(Pricing):
    def __init__(self, percent_off=20):
        self._off = percent_off
    def total(self, items):
        return ListPrice().total(items) * (100 - self._off) // 100

class BulkTiers(Pricing):
    def total(self, items):
        base = ListPrice().total(items)
        return base * 90 // 100 if base >= 10_000 else base

class Order:
    def __init__(self, items, pricing: Pricing):
        self.items = items
        self._pricing = pricing
    def total(self):
        return self._pricing.total(self.items)

Order(items, FestivalSale()).total()
```

`Order.total` has no `if`. The **caller** (whoever builds the order, perhaps a factory) picks the strategy. A new rule such as `DiwaliCombo` is a new class, with no edit to `Order`. This is open/closed from the SOLID lesson again.

### Strategies can just be functions

In Python, a function is often the whole strategy:

```python
def festival(items): return sum(i.price * i.qty for i in items) * 80 // 100

class Order:
    def __init__(self, items, pricing=list_price):
        self._pricing = pricing        # any callable taking items
    def total(self):
        return self._pricing(self.items)
```

Or a dictionary: `PRICING = {"regular": list_price, "festival": festival}`. The callout in the last step says it: *"If a function and a dictionary solve it, that is a strategy already."* Use a class when the strategy has configuration or several methods; a function when it's one calculation.

### Where strategies appear

| Domain | The swappable rule |
|---|---|
| Pricing | List, sale, tiered, per-customer |
| Sorting | Compare by price, rating or distance |
| Routing | Fastest, shortest, avoid tolls |
| Compression | gzip, zstd, none |
| Retry policy | Fixed, exponential, none |
| Spot allocation in a parking lot | Nearest, smallest fit, fill-one-level-first |
| Payment method | Card, UPI, wallet |

### Strategy versus factory versus state

- A **factory** decides *which strategy object to build*
- The **strategy** is the rule being used
- A **state** changes *by itself* as the object lives; a strategy is **chosen from outside** and usually stays

### Pitfalls

- Strategies that need lots of data from the context end up taking the whole `Order` as an argument, which couples them tightly. Pass only what they need
- Don't create a strategy hierarchy for a rule that will never have a second variant

### Reading the diagram

A new box, `Pricing`, joins `order`, with an arrow `ctx>strat` from the order to it. **The order (the "context") holds a strategy and delegates to it.** Say which line of `Order.total` would change if the festival discount became 25%, and which class would you edit.

### What an interviewer will push on

*"How do you support multiple pricing rules without if statements?"* "A Pricing interface with a total method, one class (or function) per rule, and the order holds one and delegates. The caller or a factory picks which. A new rule is a new class."

*"Strategy versus state?"* "Both replace conditionals with objects. A strategy is a rule chosen from outside, typically fixed for the object's use. A state is the object's own situation, and it changes as the object moves through its life."

> **New words**
> - **Strategy:** an interchangeable rule behind a small interface.
> - **Context:** the object that holds and uses a strategy.
> - **Callable:** anything you can call like a function.
> - **Delegate:** hand the work to another object.

### Check yourself

**1. Who chooses the pricing strategy?**
Whoever builds the order, such as a factory or the calling code, not the order itself.

**2. When is a plain function enough for a strategy?**
When the rule is a single calculation with no configuration or extra methods.

## 3
### State: behaviour follows situation

Now the other kind of branching. An order *moves*: `NEW → PAID → SHIPPED`, or `NEW → CANCELLED`, or `PAID → CANCELLED` with a refund. In each state, different actions are allowed. The caption: *"Each status is a class that knows what is allowed from it and what comes next. Illegal moves fail in one obvious place."* This is the **state** pattern.

### Each state is an object

```python
class OrderState(ABC):
    def pay(self, order):    raise IllegalMove(f"cannot pay when {self.name}")
    def ship(self, order):   raise IllegalMove(f"cannot ship when {self.name}")
    def cancel(self, order): raise IllegalMove(f"cannot cancel when {self.name}")
    name = "?"

class New(OrderState):
    name = "NEW"
    def pay(self, order):    order.state = Paid()
    def cancel(self, order): order.state = Cancelled()

class Paid(OrderState):
    name = "PAID"
    def ship(self, order):   order.state = Shipped()
    def cancel(self, order):
        order.refund()
        order.state = Cancelled()

class Shipped(OrderState):
    name = "SHIPPED"          # no moves allowed: everything raises IllegalMove

class Cancelled(OrderState):
    name = "CANCELLED"

class Order:
    def __init__(self):
        self.state = New()
    def pay(self):    self.state.pay(self)
    def ship(self):   self.state.ship(self)
    def cancel(self): self.state.cancel(self)
```

The order's methods have **no `if`**. They hand the call to the current state object. The base class `OrderState` makes every move illegal by default; each concrete state **overrides only what it allows**. So *"what can you do to a shipped order?"* is answered by reading **one small class**. And the `IllegalMove` for unsupported moves is raised in **one obvious place**: the base class.

### Adding a status

To add `RETURNED`: write a `Returned(OrderState)` class, and make `Shipped.return_item` switch to it (adding one method to the base and one override). You edit the states that *connect* to it, not every method on `Order`. The change is local to the part of the diagram where the new state fits.

### Draw it as a diagram

A **state machine** is just boxes and labelled arrows:

```
NEW ──pay──▶ PAID ──ship──▶ SHIPPED
 │             │
 └──cancel──▶ CANCELLED ◀──cancel (refund)──┘
```

If you can draw this on a whiteboard, you can implement it. Interviewers like it when you draw first.

### The callout: sometimes a table is clearer

*"A transition table is often clearer than classes when states have little behaviour."* If the states differ only in **which moves are allowed and where they lead** (no real per-state logic), a table is shorter:

```python
TRANSITIONS = {
    ("NEW", "pay"):       "PAID",
    ("NEW", "cancel"):    "CANCELLED",
    ("PAID", "ship"):     "SHIPPED",
    ("PAID", "cancel"):   "CANCELLED",
}

class Order:
    def __init__(self): self.status = "NEW"
    def handle(self, event):
        try:
            self.status = TRANSITIONS[(self.status, event)]
        except KeyError:
            raise IllegalMove(f"{event} not allowed when {self.status}")
```

Twelve lines, all the rules visible together. Use **state classes** when each state has **real, different behaviour** (a vending machine whose "has money" state dispenses and whose "idle" state refuses, each with its own logic). Use a **table** when states differ only in the graph.

### What the "changes" line says

The picture's `changes` line reads `- status conditionals`: the ladders have gone from `Order`, replaced by a link `ctx>state` to an `OrderState` box. **The order now holds both a strategy and a state.** They coexist: one is its pricing rule, the other its situation.

### Pitfalls

- **State objects that share data:** keep data on the order (the context) and only behaviour in the states, so a state can be stateless and shared (a single `Paid()` instance reused)
- **Transitions scattered:** states switching to each other everywhere can become tangled; keep the graph small and drawn
- **Persistence:** store the **name** of the state in the database and rebuild the object on load; don't try to pickle behaviour
- **Concurrency:** two threads pushing the same order through `pay` and `cancel` can race; protect transitions with a lock or a conditional update (`UPDATE ... WHERE status = 'NEW'`)

### Reading the diagram

A third box, `OrderState`, is linked from the order by `ctx>state`. **Both the pricing strategy and the state hang off the same order.** Draw the four-state diagram yourself and mark which transition triggers the refund.

### What an interviewer will push on

*"Implement an order lifecycle where actions depend on status."* "A state interface with the actions, each concrete state overriding only the actions it allows and switching the order's state; everything else raises an illegal-move error. The order delegates to its current state, so there are no status conditionals."

*"When would you use a transition table instead?"* "When states differ only in which events are allowed and where they lead, with no real per-state behaviour. A table keeps all the rules visible in one place."

> **New words**
> - **State pattern:** an object delegates behaviour to a state object that changes as it moves between situations.
> - **State machine:** a set of states and the allowed transitions between them.
> - **Transition:** a move from one state to another.
> - **Transition table:** a lookup from (state, event) to the next state.
> - **Conditional update:** a database write that only succeeds if the row is still in the expected state.

### Check yourself

**1. Where is the "illegal move" error raised in the state-class version?**
In the base `OrderState` class, as the default for every move.

**2. When is a transition table better than state classes?**
When states have little behaviour of their own and differ only in allowed transitions.

## 4
### Observer: announce, don't call

When an order is paid, several things should happen: send an email, reduce stock in inventory, update analytics. The naive way:

```python
def pay(self):
    self.state.pay(self)
    mailer.send_receipt(self)            # Order knows about email
    inventory.decrement(self.items)      # ...and inventory
    analytics.record("paid", self)       # ...and analytics
```

`Order` now **knows** about every listener, and each new reaction means editing `pay`. The caption: *"The order publishes 'paid'. Email and inventory subscribe. A third listener needs no change to the order."* This is the **observer** (publish/subscribe) pattern.

### A tiny event bus

```python
from collections import defaultdict

class EventBus:
    def __init__(self):
        self._subscribers = defaultdict(list)

    def subscribe(self, event_name, handler):
        self._subscribers[event_name].append(handler)

    def publish(self, event_name, payload):
        for handler in list(self._subscribers[event_name]):
            handler(payload)

bus = EventBus()
bus.subscribe("order.paid", send_receipt)
bus.subscribe("order.paid", decrement_stock)

class Order:
    def __init__(self, bus):
        self._bus = bus
    def pay(self):
        self.state.pay(self)
        self._bus.publish("order.paid", self)       # announce, don't call
```

`Order` says "I was paid" to a bus and doesn't know who's listening. Adding analytics is `bus.subscribe("order.paid", record)`: **no change to `Order`.** The picture adds `events` (the bus), with `email` and `inventory` boxes hanging from it: arrows `ctx>bus`, `bus>mail`, `bus>stock`.

### Why the decoupling matters

```
before:  Order ──▶ Mailer, Inventory, Analytics     (knows all three)
after:   Order ──▶ Bus ──▶ whoever subscribed       (knows only the bus)
```

The order and its listeners can be developed, tested and replaced independently. A listener can be turned off by unsubscribing. This is dependency inversion in action.

### The callout: it's synchronous unless you say otherwise

*"In one process this is synchronous unless you make it otherwise; across services it needs a durable log."* In the bus above, `publish` **calls each handler in turn, on the same thread, before returning**. That has consequences:

- **A slow handler slows the order's `pay`.** If sending email takes two seconds, `pay` takes two seconds
- **A failing handler can break `pay`.** An exception in `send_receipt` propagates up unless you catch it, so inventory never decrements. Decide: catch and log, or let the whole thing fail?
- **Order of handlers** is the order of subscription: don't depend on it
- **Re-entrancy:** a handler that publishes another event, or subscribes during a publish, can surprise you (hence the `list(...)` copy above)

To make handlers **asynchronous** in one process, hand them to a thread pool or an `asyncio` queue. The order then returns at once, and handlers run later; but now failures are silent unless handled, and ordering is lost.

### Across services: durable events

Between separate services, an in-memory bus doesn't survive a crash. If the process dies after paying but before the email handler runs, the email is lost forever. For that you need a **durable log** or message broker (Kafka, RabbitMQ, SQS): the event is **written down first**, and subscribers read it at their own pace, retrying until done. The usual pattern is the **transactional outbox**: write the event in the same database transaction as the order change, and a separate process publishes it. The same idea, with a very different cost.

### Observer in the wild

| Place | Publisher | Subscribers |
|---|---|---|
| UI frameworks | A button | Click handlers |
| Spreadsheet | A cell | Cells whose formulas use it |
| Stock ticker | A price feed | Dashboards, alerts |
| Version control hooks | A commit | Linters, CI |
| Python `signals` / Django signals | A model save | Cache invalidation, audit |

### Pitfalls

- **Memory leaks:** a subscriber that is never removed stays alive; unsubscribe, or use weak references
- **Hidden control flow:** "what happens when an order is paid?" is no longer in one place. Keep a list of events and subscribers in docs or a registry
- **Event storms:** handlers publishing events that trigger other handlers can loop

### Reading the diagram

New boxes: `events` connected from the order (`ctx>bus`), and `email` and `inventory` connected from `events` (`bus>mail`, `bus>stock`). **The order has one arrow out, to the bus; the bus fans out.** Say where you'd add a third listener, and which existing arrow would stay unchanged.

### What an interviewer will push on

*"Notify several components when an order is paid, without the order knowing them."* "Observer: the order publishes an `order.paid` event to a bus, and email and inventory subscribe. Adding a listener needs no change to the order."

*"Is the observer synchronous?"* "In a single process a plain implementation calls handlers one after another on the caller's thread, so a slow or failing handler affects the publisher. I can hand them to a queue or thread pool for async behaviour. Between services I'd write the event to a durable log, using an outbox so it isn't lost on a crash."

> **New words**
> - **Observer / publish-subscribe:** publishers announce events and subscribers react, without knowing each other.
> - **Event bus:** a hub that routes published events to subscribers.
> - **Handler:** a function that reacts to an event.
> - **Transactional outbox:** saving an event in the same transaction as the data change so it can be published reliably.
> - **Durable log (message broker):** storage that keeps events until consumers have processed them.

### Check yourself

**1. What does `Order` know about after the observer change?**
Only the event bus, not the listeners.

**2. Why is a plain in-process event bus risky for slow handlers?**
Handlers run synchronously on the publisher's thread, so a slow or failing handler delays or breaks `pay`.

## 5
### Command: actions as objects

So far, actions were **method calls**: `order.pay()`, and they vanish once done. What if you want to **undo** an action, **queue** it for later, **log** it for audit, or **replay** it? Then the action itself needs to be a thing you can hold. The caption: *"Wrap each edit with what is needed to reverse it, and keep a stack. Undo and redo fall out; so do queues and audit logs."* This is the **command** pattern.

### A text-editor example

A tiny editor with undo:

```python
class Command(ABC):
    @abstractmethod
    def do(self): ...
    @abstractmethod
    def undo(self): ...

class Insert(Command):
    def __init__(self, doc, pos, text):
        self._doc, self._pos, self._text = doc, pos, text
    def do(self):
        self._doc.insert(self._pos, self._text)
    def undo(self):
        self._doc.delete(self._pos, len(self._text))

class Delete(Command):
    def __init__(self, doc, pos, length):
        self._doc, self._pos, self._len = doc, pos, length
        self._removed = None
    def do(self):
        self._removed = self._doc.read(self._pos, self._len)    # remember what we remove
        self._doc.delete(self._pos, self._len)
    def undo(self):
        self._doc.insert(self._pos, self._removed)

class History:
    def __init__(self):
        self._done, self._undone = [], []

    def run(self, cmd: Command):
        cmd.do()
        self._done.append(cmd)
        self._undone.clear()              # a new action invalidates "redo"

    def undo(self):
        if self._done:
            cmd = self._done.pop()
            cmd.undo()
            self._undone.append(cmd)

    def redo(self):
        if self._undone:
            cmd = self._undone.pop()
            cmd.do()
            self._done.append(cmd)
```

Each `Command` holds **what it needs to do the action and to reverse it**: `Delete` remembers the removed text. `History` keeps two stacks. **Undo** pops from `done`, reverses, and pushes onto `undone`; **redo** does the reverse. The picture shows `Command` and `history` boxes: arrows `ctx>cmd` and `cmd>hist`.

### Why an object?

Once an action is an object, you can do things you can't do with a bare call:

| Capability | How |
|---|---|
| **Undo / redo** | Each command knows how to reverse itself; a stack of them |
| **Queue / schedule** | Put commands in a queue and run them later or on another thread |
| **Log / audit** | Write each command (as data) to a log: who did what and when |
| **Replay / recover** | Re-run the log to rebuild state after a crash (event sourcing) |
| **Macro** | A command that holds a list of commands |
| **Retry** | Run the same command object again |
| **Transactions** | Run several, undo them all if one fails |

### Commands as data

A command is often just **data describing an intent**: `{"type": "ship", "order_id": 42, "by": "alice"}`. A worker reads it and does it. That is exactly a **job queue** (Celery, Sidekiq) and a **message in a broker**: the sender and the doer are decoupled, separated in time and place. Python's `functools.partial(order.ship)` is a quick way to bundle a call without a class.

### Undo needs care

Not everything can be undone. `Insert` is easy to reverse; **sending an email** or **charging a card** is not (you can only issue a compensating action such as a refund). When commands have **external effects**, `undo` becomes a *compensation* and may itself fail. Say so in an interview: *"Undo works for in-memory edits; for external effects, I'd use compensating commands and an audit log."*

Memory also matters: unlimited history uses unlimited memory. Editors cap it (say 100 steps) or store diffs instead of full snapshots.

### Command versus strategy

Both turn behaviour into an object. A **strategy** is *how* to do one thing (swap the algorithm); a **command** is *a request to do something*, with its arguments, that you can store and run later. A strategy is chosen once and called many times; a command is typically created per action.

### Reading the diagram

Two more boxes: `Command` and `history`, with `ctx>cmd` into `Command` and `cmd>hist` into the history. **Each edit becomes a command object and is pushed onto the history.** Say what the history would hold after you insert "hi", delete one letter and press undo once.

### What an interviewer will push on

*"Implement undo and redo."* "Make each action a command with do and undo, remembering whatever it needs to reverse itself. Keep an undo stack and a redo stack: running a command pushes onto undo and clears redo; undo pops, reverses and pushes onto redo; redo does the opposite."

*"Where else does the command pattern appear?"* "Job queues and message brokers, where the action is data to run later; audit logs and event sourcing, where replaying commands rebuilds state; and macros and transactions that group commands."

*"What about actions that can't be undone?"* "Then 'undo' is a compensating action, like a refund, which can itself fail, so I'd record it in a log and design for retries."

> **New words**
> - **Command:** an object that represents an action, with what's needed to run (and maybe reverse) it.
> - **Undo / redo stacks:** two stacks of commands for stepping backwards and forwards.
> - **Compensating action:** a new action that offsets an earlier one that can't be literally undone.
> - **Event sourcing:** storing the sequence of commands/events and rebuilding state by replaying them.
> - **Macro:** a command made of other commands.

### Check yourself

**1. What must a `Delete` command remember to support undo?**
The text it removed, so `undo` can put it back.

**2. Why does running a new command clear the redo stack?**
The old "future" no longer follows from the new history, so redo would be invalid.

## 6
### Chain of responsibility: handlers in a line

Imagine a request to a web server. It must be **authenticated** (who are you?), **rate-limited** (are you calling too often?), **validated** (is the data well-formed?), and finally **handled**. Each check either **rejects** the request or **lets it continue** to the next. The caption: *"Authentication, rate limit and validation each either answer or pass on. Order is configuration, not code."* This is the **chain of responsibility** pattern.

### The code

```python
class Handler(ABC):
    def __init__(self):
        self._next = None
    def then(self, nxt: "Handler") -> "Handler":
        self._next = nxt
        return nxt                                # lets you chain: a.then(b).then(c)
    def handle(self, request):
        if self._next:
            return self._next.handle(request)
        return None

class Auth(Handler):
    def handle(self, request):
        if not request.user:
            return Response(401, "login required")        # answer: stop the chain
        return super().handle(request)                    # pass on

class RateLimit(Handler):
    def __init__(self, limiter):
        super().__init__()
        self._limiter = limiter
    def handle(self, request):
        if not self._limiter.allow(request.user):
            return Response(429, "slow down")
        return super().handle(request)

class Validate(Handler):
    def handle(self, request):
        if "item" not in request.body:
            return Response(400, "item missing")
        return super().handle(request)

class PlaceOrder(Handler):
    def handle(self, request):
        return Response(201, "ordered")

chain = Auth()
chain.then(RateLimit(limiter)).then(Validate()).then(PlaceOrder())
chain.handle(request)
```

Each handler has **one decision**: *answer, or pass on*. The first to answer ends the chain. The sender (`chain.handle`) doesn't know which handler will respond. If you wanted to put rate-limiting *before* authentication (to protect the login endpoint from floods), you'd **reorder the wiring**, not edit the classes. That's the caption: order is configuration.

### Chain versus decorator

They look similar, since both nest objects. The difference:

| | Chain of responsibility | Decorator |
|---|---|---|
| Purpose | Decide **who handles** the request, may stop early | **Add behaviour** around a call that always goes through |
| Each link | Answers *or* forwards | Always forwards (and adds) |
| Outcome | Exactly one handler (or none) produces the answer | The innermost object produces it |

Middleware in web frameworks (Django, Express, ASGI) is a chain where each layer may short-circuit.

### Variations

- **Everyone handles it** (a pipeline): every handler processes the request and passes it on, as in logging filters or request enrichment. This is called a **pipeline**, and each stage transforms the request
- **A list instead of linked objects:** simpler in Python:

```python
def run_chain(handlers, request):
    for h in handlers:
        response = h(request)
        if response is not None:
            return response                 # someone answered

run_chain([auth, rate_limit, validate, place_order], request)
```

A list of functions is the same idea with less machinery. It is usually the better Python form.

### Where chains appear

| Domain | Handlers |
|---|---|
| Web middleware | Auth, CORS, rate limit, logging, routing |
| Support tickets | Level 1 support → level 2 → manager |
| Expense approval | Manager (up to ₹10,000) → director (up to ₹1,00,000) → CFO |
| Exception handling | `try/except` blocks passing exceptions outward |
| UI events | Child widget → parent → window |
| Validation | A series of rules, each may reject |

The approval chain is a nice interview example: each handler checks "is this within my limit? if not, pass up".

### Pitfalls

- **Nobody handles it:** decide what happens at the end of the chain (a default 404, an error?)
- **Hard to debug:** with many links, it's unclear which one answered; log each link's decision or name them well
- **Order bugs:** a validator placed before authentication leaks information about field requirements to anonymous users. Document the intended order and test it

### Reading the diagram

The picture redraws a smaller part of the earlier diagram: `order`, `events`, `email` and `inventory`, with the arrows from the bus out to the two listeners. **A chain looks like this fan-out but in a line instead:** one hands to the next, rather than one handing to many. Say how an approval chain differs in shape from the fan-out shown here.

### What an interviewer will push on

*"Design request handling with authentication, rate limiting and validation."* "A chain of handlers where each either responds, for example 401 or 429, or passes the request to the next. The order is set in the wiring, so I can move rate limiting ahead of authentication without editing the handlers. In Python, a list of functions and a loop is the simplest form."

*"Chain of responsibility versus decorator?"* "Both nest objects. In a chain, each link decides whether to answer or pass on, and one handler produces the response; a decorator always forwards and adds behaviour around the call."

> **New words**
> - **Chain of responsibility:** a line of handlers, each of which answers or passes the request on.
> - **Middleware:** handlers that wrap request processing in a web framework.
> - **Short-circuit:** stopping the chain early because a handler answered.
> - **Pipeline:** stages that each transform the input and pass it on.

### Check yourself

**1. How do you move rate limiting before authentication?**
Change the order of the handlers in the wiring, without editing either class.

**2. What must you decide for a request that no handler answers?**
What the chain returns at the end, such as a default error.

## 7
### Name the pattern after the problem

You have met five behavioural patterns. The last step is the habit that makes them useful rather than decorative. The caption: *"Start with the change you expect. If a function and a dictionary solve it, that is a strategy already."* And the callout: *"Interviewers reward the reason, not the pattern name."*

### Start from the change, not the catalogue

Ask: **what do I expect to change?** Then choose:

| If the expected change is... | Reach for |
|---|---|
| "New ways to compute the same thing" (pricing, sorting, routing) | **Strategy** |
| "New statuses or situations, each allowing different actions" | **State** (or a transition table) |
| "More things reacting to one event" | **Observer** |
| "Need undo, queueing, logging or replay of actions" | **Command** |
| "More checks or handlers in a line, in changeable order" | **Chain of responsibility** |
| "Just one rule, one place, never changing" | **No pattern**: a plain `if` |

### The same order, all five working

Our `Order` now combines them. Each box in the final picture answers one expected change:

```
order ──▶ Pricing         (strategy: swap the pricing rule)
      ──▶ OrderState      (state: which moves are legal now)
      ──▶ events ──▶ email, inventory     (observer: announce "paid")
      ──▶ Command ──▶ history             (command: undo/redo, audit)
```

The diagram on the last two steps shows these boxes together: `order`, `Pricing`, `OrderState`, `events`, `email`, `inventory`, `Command` and `history`.

### Patterns are vocabulary

Their biggest value is **shared language**. "It's a chain of handlers, and rate limiting goes before auth" communicates a whole design in a sentence. But **using the name without the reason** is worthless, or worse: an interviewer who hears "I'll use the strategy pattern" will ask "why? what changes?" A strong answer:

> "Pricing rules change often, and I want to add a holiday discount without touching `Order`, so I'll put pricing behind a small interface and pass it in. That's the strategy pattern, but a dictionary of functions would do the same if the rules stay simple."

### Signs you've over-patterned

- Every class has an interface and one implementation
- A simple `if` has become three classes
- You can't explain what change a pattern makes cheaper
- New teammates need a diagram to read a 50-line feature
- Patterns nest ("a command that is a state that publishes an event") and nobody can trace a request

### Signs you under-patterned

- The same `if status == ...` ladder appears in four places
- Adding a notification means editing the core method
- Undo was bolted on by copying state everywhere
- Tests need the whole system running to check one rule

### A balanced procedure

1. **Write the simple version first** and let it work
2. **Notice the pain** (a repeated ladder, a tangled method, a hard test)
3. **Name the change** you keep making
4. **Apply the smallest pattern** that removes that pain, preferring functions and dictionaries in Python
5. **Say why** in plain words

### How to talk about them in an LLD round

- Don't open with patterns; open with **requirements and use cases** (see the interview lesson)
- When a design decision appears, say the **force**: "the discount rules will change, so..."
- Name the pattern *after* describing the solution, as a label
- Mention **what you chose not to build**: "I'm using a table for the transitions instead of state classes, because the states don't differ in behaviour"
- If asked "which pattern is this?" and it's none, say so. Not every good design is a named pattern

### The whole answer, in one minute

> "Behavioural patterns divide work and react to change. When pricing rules vary, I use a strategy, an interface the order holds and delegates to, chosen from outside; in Python it can be a function or a dictionary. When an order moves through statuses and legal actions depend on the status, I use state, with each state allowing only its moves and raising an illegal-move error elsewhere, or a transition table if states have little behaviour. When other parts must react to 'paid', I use an observer: the order publishes an event and email and inventory subscribe; in one process that's synchronous, and across services I'd need a durable log. For undo, queues and audit I make actions commands with do and undo and keep a history. For authentication, rate limiting and validation I use a chain of handlers whose order is configuration. I choose each from the change I expect, not from the catalogue."

### Reading the diagram

The full diagram: `order` at the centre with `Pricing`, `OrderState`, `events` (leading to `email` and `inventory`) and `Command` (leading to `history`). **Each box was added to absorb one kind of change, and the order class itself has shrunk to coordination.** Pick one box and say which expected change it makes cheaper.

### What an interviewer will push on

*"Which design pattern would you use here?"* "I'd start from what's likely to change. If it's the pricing rule, strategy; if it's the order's status rules, state. But for a single stable rule I'd write a plain conditional, since a pattern should make some specific change cheaper."

*"When is a pattern the wrong choice?"* "When nobody can name the change it makes cheaper, when a function or dictionary does the same job, or when it adds more files than the problem has variants."

*"How would you explain your design without name-dropping?"* "I describe the problem, the change I expect and the structure that handles it, and only then give the pattern's name as shorthand."

> **New words**
> - **Force (in design):** a pressure that shapes the solution, such as an expected change.
> - **Over-patterning:** using patterns where a simple construct would do.
> - **Shared vocabulary:** common names that let designers communicate quickly.

### Check yourself

**1. What should you ask before choosing a pattern?**
What change do I expect, and which pattern makes that change cheaper?

**2. Name two signs of over-patterning.**
Interfaces with one implementation each, and simple conditionals turned into several classes.

**3. For "add undo to every edit", which pattern fits and what does each object hold?**
Command: each edit object holds its action and what is needed to reverse it, kept in a history stack.
