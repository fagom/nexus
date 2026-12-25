---
title: Who builds the objects?
level: beginner
minutes: 12
summary: "Factory, builder, singleton and handing things in. Four answers to one question, from a tea stall where customers no longer brew their own tea."
outcomes:
  - Gather the choice of a class in one place
  - Assemble complicated objects step by step and validate them once
  - Explain why a singleton is a global variable
  - Choose the smallest tool that does the job
key_points:
  - A factory hides which class it is. The caller only knows what it can do.
  - A builder collects, checks once, and gives you something finished and unchangeable.
  - "\"Only one\" is a good wish. \"Reachable from everywhere\" is the problem."
  - Passing things in is the simplest of all patterns and usually the best.
references:
  - {kind: article, title: "Factory Method", url: "https://refactoring.guru/design-patterns/factory-method", source: Refactoring.Guru, minutes: 10, why: "The pattern with drawings and code in many languages."}
  - {kind: article, title: "Builder", url: "https://refactoring.guru/design-patterns/builder", source: Refactoring.Guru, minutes: 10, why: "Shows when a builder is worth it and when it's just additional writing."}
  - {kind: article, title: "The Singleton Pattern", url: "https://python-patterns.guide/gang-of-four/singleton/", source: Brandon Rhodes, minutes: 12, why: "Why the pattern is hardly ever needed in Python, and what's used instead."}
  - {kind: article, title: "Inversion of Control Containers and the Dependency Injection pattern", url: "https://martinfowler.com/articles/injection.html", source: Martin Fowler, minutes: 35, why: "The text that gave the idea its name."}
interview:
  - q: What's wrong with a singleton?
    level: intermediate
    a: "Two things are mixed in it. That there's only one is often sensible, for example with a connection pool. That everyone can reach it from anywhere is a global variable. You can't see from a class's constructor that it uses the database, tests influence each other through the shared state, and a second instance, say for a second tenant, is a big rebuild. I create one at startup and hand it in. That keeps the one and loses the global."
  - q: When do you use a builder rather than named parameters?
    level: intermediate
    a: "In Python rarely, because named parameters with defaults and a frozen dataclass cover most of it. A builder is worth it when the object comes about over several steps, for example conditions are added in a loop, or when the parts have to fit together and I'd like to check that once at the end. In Java, which has no named parameters, I'd use it more often."
---
A tea stall in Kolkata. It sounds friendly: every customer goes behind the counter and **brews their own**.

Then the stall switches from clay cups to paper cups. Now all the customers have to be told. Whoever wasn't there looks for the clay cups.

In code, it looks like this. In eleven places it says:

```python
if order.method == "card":
    gateway = CardGateway(api_key=KEY, timeout=5)
elif order.method == "upi":
    gateway = UpiGateway(vpa=VPA)
```

The provider changes, a new parameter is added. **Find all eleven.**

## Factory: order, don't brew

At a proper stall you say "a ginger tea, please", and somebody who knows how does it.

```python
class PaymentGateway(Protocol):
    def charge(self, amount: int) -> str: ...

def gateway_for(method: str, config) -> PaymentGateway:
    if method == "card":
        return CardGateway(config.card_key, timeout=5)
    if method == "upi":
        return UpiGateway(config.vpa)
    raise ValueError(f"unknown payment method: {method}")
```

:::diagram
title: One place knows, the others ask
nodes:
  a: service 0,0 Checkout
  b: service 0,1.6 Refund
  c: service 0,3.2 Subscription
  f: gateway 5.4,1.6 gateway_for
  x: tool 11,0.5 CardGateway
  y: tool 11,2.7 UpiGateway
links: ["a -> f", "b -> f", "c -> f", "f -> x", "f -> y"]
hot: [f]
caption: "On the left, nobody knows a class on the right any more. They only know that they get something with charge()."
:::

The `if` hasn't disappeared. **It's in one place now.** That's the whole trick. In Python, a function is enough. The large version from the textbook with a class hierarchy of factories is needed very rarely.

:::quiz
questions:
  - q: "What does the calling code gain from a factory?"
    options: ["It only knows what the object can do, not which class it is or how it's built", "It gets faster", "It needs less memory", "It can create several at the same time"]
    answer: 1
    why: "A new payment method changes the factory and adds a class. The eleven callers don't notice."
  - q: "There's exactly one kind of email sender. Do you need a factory?"
    options: ["Yes, for later", "Yes, it's good style", "Only in large projects", "No, call the constructor"]
    answer: 4
    why: "A factory answers the question \"which one?\". Without a choice there's no question."
:::

## Builder: one after another, checked at the end

Another problem: an object with many parts, most of them optional.

```python
Request("https://api.shop.in/orders", "POST", None, {"a": 1}, body, 30, 3, None, None)
```

What's the `3`? What's the second `None`? In Python, named parameters solve most of it. A **builder** helps when the object comes about **over several steps**, and at the end everything has to fit together:

```python
q = QueryBuilder("orders").where("status = 'open'")
if customer:
    q = q.where(f"customer_id = {int(customer)}")
if page:
    q = q.limit(50).offset(50 * page)
query = q.build()          # checks: offset only with limit
```

:::order
prompt: What happens in what order?
items:
  - "Create a builder with what's always needed"
  - "Add parts, in whatever order and depending on conditions"
  - "Call build()"
  - "The builder checks once whether everything fits together"
  - "A finished object comes out that can no longer be changed"
why: "**Before build() there's nothing you could use by mistake.** After it, there's nothing half-finished. The boundary is the actual benefit."
:::

## Singleton: only one, but reachable from everywhere

Some things there should only be once: the pool of database connections, for example. The well-known pattern makes sure of that and offers a way in from everywhere:

```python
def save_order(order):
    Database.instance().execute(...)     # where does this come from?
```

:::compare
title: Two wishes in one pattern
tabs:
  - label: "Only one"
    text: |
      A **sensible** wish. Two pools with 50 connections each would be too much for the database.
  - label: "Reachable from everywhere"
    text: |
      That's a **global variable** with a nicer name:

      - `save_order(order)` looks harmless, and nobody sees that it needs a database.
      - Two tests share the same state. One passes only if the other ran before it.
      - Tomorrow there's a second database for reading. `instance()` can only be one.
  - label: Keep one, leave the other
    text: |
      Create **one** pool when the program starts, and hand it to whoever needs it. "Only one" is then a decision in one line of `main`, and no property of the class.
:::

## Handing in: the simplest pattern

```python
def main():
    config = load_config()
    pool   = ConnectionPool(config.db, size=20)        # exactly one
    orders = OrderStore(pool)
    app    = App(Checkout(orders, gateway_for("card", config)))
    app.run()
```

All decisions stand in one place, readable from top to bottom. And each class says in its constructor honestly what it needs. For this, you need no framework. In very large programs there are some that do the wiring automatically, and even then the idea is the same.

:::sort
prompt: Which tool?
buckets: [Plain constructor, Factory, Builder, Hand it in]
items:
  - {text: "A point with x and y", into: Plain constructor, why: "Two fields, both required. Don't look for a pattern."}
  - {text: "Read a file, depending on the ending as PNG, JPG or WebP", into: Factory, why: "Which class it'll be is only decided while running."}
  - {text: "A search query from filters that the user clicks together", into: Builder, why: "Comes about step by step, and has to fit together in the end."}
  - {text: "The logger that 30 classes use", into: Hand it in, why: "Shared and unique. One is created, everyone gets it."}
  - {text: "An invoice, with a number, date and line items", into: Plain constructor, why: "A dataclass with named fields. Check in the constructor whether the items are empty."}
:::

:::note
kind: tip
title: Ask in this order
text: "Is a plain constructor enough? **Then stop.** Is the kind only decided while running? Factory. Does it come about in steps with rules? Builder. Is it shared? Create it once and hand it in."
:::

:::video
youtube_id: J1f5b4vcxCQ
title: "Dependency Injection, The Best Pattern"
channel: CodeAesthetic
minutes: 13
why: "Shows with one example that grows how handing in solves several problems at once."
:::

:::think
prompt: |
  In your code there's `Clock.instance().now()` in 60 places. A test should check what happens at midnight on 31 December. What makes that difficult, and how do you get out of it without changing 60 places on one day?
answer: |
  **Difficult** because the clock is fetched and not handed in. The test would have to exchange the global clock, and put it back afterwards. If it forgets, or if two tests run at the same time, others fail for no apparent reason.

  **Getting out, step by step:**

  1. Give the function I want to test a parameter with a default: `def close_year(books, now=None)`, and inside `now = now or Clock.instance().now()`. Nobody else has to change anything, and my test passes in the time.
  2. For classes the same in the constructor: `clock=None`.
  3. Work outwards from there. Whenever I touch one of the 60 places anyway, I hand the time in and remove the default at some point.

  Often it isn't even the **clock** you want to hand in, but simply **the time**. A function that gets `now` as a value is the easiest of all to test.
:::
