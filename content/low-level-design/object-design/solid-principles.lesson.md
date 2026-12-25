---
title: SOLID, and when to leave it
level: beginner
minutes: 14
summary: "Five principles that all pursue one goal: a change should touch only one place. With a class that does everything, step by step into something calm, and with an honest look at the price."
outcomes:
  - Recognise a class with several reasons to change
  - Add behaviour without touching existing code
  - Check whether a subclass keeps its promises
  - Hand dependencies in from outside, and say when that's too much
key_points:
  - One class, one reason to change.
  - New behaviour should be a new class and not another branch.
  - Whoever takes the place of another must keep the same promises.
  - Ask only for what you need, and define the interface where it's used.
  - Every abstraction costs reading time. Wait for the second case.
references:
  - {kind: article, title: "Solid Relevance", url: "https://blog.cleancoder.com/uncle-bob/2020/10/18/Solid-Relevance.html", source: Robert C. Martin, minutes: 8, why: "The author of the principles on what they mean today."}
  - {kind: article, title: "The Composition Over Inheritance Principle", url: "https://python-patterns.guide/gang-of-four/composition-over-inheritance/", source: Brandon Rhodes, minutes: 20, why: "Shows with one example how subclasses explode, and several ways out."}
  - {kind: article, title: "The Wrong Abstraction", url: "https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction", source: Sandi Metz, minutes: 6, why: "Why duplicated code is cheaper than the wrong common part."}
  - {kind: article, title: "Anemic Domain Model", url: "https://martinfowler.com/bliki/AnemicDomainModel.html", source: Martin Fowler, minutes: 7, why: "The opposite mistake, objects that only hold data while the logic lives elsewhere."}
interview:
  - q: Explain the Liskov substitution principle with an example that isn't squares and rectangles.
    level: intermediate
    a: "I have a Notifier with the promise that send delivers the message or raises an error. Someone writes one for SMS that silently cuts everything after 160 characters. The method signature fits, but the promise is broken, and the caller doesn't find out. So it can't be used wherever a Notifier is expected. The solution is to split long messages, or to make the limit part of the promise so that callers know about it."
  - q: When would you deliberately violate SOLID?
    level: advanced
    a: "Often, in small programs. If there's one storage and no second in sight, I use it directly and don't build an interface. A 60-line script may do three things. I also accept a switch if the cases are fixed, like the days of the week. The principles are answers to pain from change. If there's no change, there's only the price, so more files and more jumping around. I split when the second case arrives."
---
A small shop in Ahmedabad. One person does everything: buys, keeps the accounts, answers the phone, sweeps. That works while the shop is tiny.

Then the tax rules change. A new telephone system arrives. **Every** change lands on the same person, and with each one, something else stays undone.

In code, this person looks like this:

```python
class Checkout:
    def confirm(self, cart, customer):
        rate = 0.18 if customer.state == "KA" else 0.12
        total = sum(i.price * i.qty for i in cart) * (1 + rate)

        conn = psycopg.connect("host=db ...")
        conn.execute("INSERT INTO orders ...", (customer.id, total))

        smtp = smtplib.SMTP("mail.shop.in")
        smtp.sendmail("shop@shop.in", customer.email, f"Total: {total}")
```

It works. But who would like to change it? **Accounting** (tax), **IT** (database), **marketing** (text of the mail). Three groups who know nothing about each other, in one method. And to test the tax, you need a database and a mail server.

## S: one reason to change

*Single responsibility.* It doesn't mean "does only one thing" but: **only one group of people should have a reason to change this class.**

:::slides
title: The same thing, split up
nodes:
  c: service 5,0 Checkout | only coordinates
  p: tool 0,3 PriceRules | accounting
  r: db 5,3 OrderStore | IT
  n: tool 10,3 Notifier | marketing
frames:
  - title: "Everyone gets their own"
    text: "Price, storage and message become separate objects. Each has a group of people that it belongs to."
    links: ["c -> p", "c -> r", "c -> n"]
  - title: "The tax changes"
    text: "Only `PriceRules` is touched. A test needs neither a database nor a mail server, just numbers."
    links: ["c ~> p: total(cart)", "c -> r", "c -> n"]
    hot: [p]
  - title: "What's left of Checkout"
    text: "Three lines: calculate, store, notify. **You can read the process like a sentence.**"
    links: ["c ~> p", "c ~> r", "c ~> n"]
    hot: [c]
:::

```python
class Checkout:
    def __init__(self, prices, store, notifier):
        self._prices, self._store, self._notifier = prices, store, notifier

    def confirm(self, cart, customer):
        total = self._prices.total(cart, customer)
        self._store.save(customer.id, total)
        self._notifier.send(customer, total)
```

## O: open for new things

*Open/closed.* "Please send an SMS too." Before, you'd have reached into the middle of the long method. Now you write **one new class**, and `Checkout` doesn't notice:

```python
class SmsNotifier:
    def send(self, customer, total): ...

class Both:
    def __init__(self, *notifiers): self._all = notifiers
    def send(self, customer, total):
        for n in self._all:
            n.send(customer, total)

Checkout(prices, store, Both(EmailNotifier(), SmsNotifier()))
```

What already works stays untouched, so it can't break.

## L: keep the promises

*Liskov substitution.* `SmsNotifier` has a method `send` with the right parameters. Is that enough?

No. A method is also a **promise**. Whoever calls `send` relies on the message arriving or on an error being raised.

:::sort
prompt: The promise is "delivers the message or raises SendError". Who keeps it?
buckets: [Keeps it, Breaks it]
items:
  - {text: "Sends an email, and raises SendError if the server isn't reachable", into: Keeps it, why: "Exactly as agreed."}
  - {text: "Cuts the text after 160 characters without saying anything", into: Breaks it, why: "The caller thinks everything has arrived."}
  - {text: "Raises a KeyError if the customer has no phone number", into: Breaks it, why: "Nobody is catching this error. It should be a SendError."}
  - {text: "Puts it in a queue and guarantees delivery with retries", into: Keeps it, why: "Later, but reliable. If \"immediately\" isn't part of the promise, it's fine."}
:::

## I: ask only for what you need

*Interface segregation.* The company has a mail library with twenty methods. If you hand it to `Checkout`, then its test has to imitate twenty methods, and nobody sees which ones are really used.

`Checkout` needs **one**. So the interface has one:

```python
from typing import Protocol

class Notifier(Protocol):
    def send(self, customer, total) -> None: ...
```

In a test, a class with three lines is enough.

## D: the important doesn't depend on the detail

*Dependency inversion.* What's the most valuable thing here? The rules by which your shop works. And what changes with fashion? Databases, mail providers.

So the valuable thing shouldn't know the detail. `Checkout` **defines** what it needs ("something with `save`"), and the Postgres class fulfils that. The arrow points from the detail to the core, not the other way round.

:::compare
title: Who gets hold of the objects?
tabs:
  - label: Fetch it yourself
    text: |
      ```python
      def __init__(self):
          self._store = PostgresStore("host=db")
      ```
      Checkout decides which database. No test without Postgres.
  - label: Get it handed in
    text: |
      ```python
      def __init__(self, store):
          self._store = store
      ```
      In one place, when the program starts, everything's put together. In the test, you pass in a store that's a simple list.

      This is called **dependency injection**. It doesn't need a framework, a parameter is enough.
:::

:::quiz
questions:
  - q: "A method has `if kind == 'pdf': … elif kind == 'csv': …`, and every month a new format is added. Which principle helps?"
    options: ["S, split the class in two", "O, each format a class of its own with the same method", "L, define a base class", "None, that's fine"]
    answer: 2
    why: "It grows **regularly**, so it's worth it. With three formats that have been the same for years, the if would be completely fine."
  - q: "What's the quickest sign that a class knows too much detail?"
    options: ["It has more than 100 lines", "It has private fields", "To test one rule, you have to start a database", "It has no docstring"]
    answer: 3
    why: "Tests are the first other user of your code. If they find it hard, others will too."
:::

## The price

Every split has a cost. In place of one file, you now have five. Whoever wants to understand what happens when confirming jumps around. **With a small script, that's a bad trade.**

:::cards
title: Before you split, ask
items:
  - {front: "Is there a second case?", back: "Not \"could there be one\". Name it. Otherwise wait. Turning it into an interface later takes ten minutes."}
  - {front: "Is it really the same?", back: "Two pieces of code look alike by chance. If you merge them and they develop differently, the common part gets a parameter, then another. Better to leave them double."}
  - {front: "Does it get easier to read?", back: "Show it to somebody who doesn't know it. If they have to open six files to understand one process, take something back."}
:::

:::note
kind: insight
title: One question in place of five letters
text: "**\"If X changes tomorrow, how many files do I touch?\"** If the answer is one for the changes that are really likely, the design is good. Even if somebody finds a letter that's violated."
:::

:::video
youtube_id: pTB30aXS77U
title: "Uncle Bob's SOLID Principles Made Easy, in Python!"
channel: ArjanCodes
minutes: 19
why: "Rebuilds one piece of Python code step by step along the five letters."
:::

:::think
prompt: |
  `class Report` has the methods `load_sales()`, `compute_totals()`, `to_html()` and `email_to(boss)`. The company has five people, the report comes out once a month. What would you change, and what not?
answer: |
  **One thing I'd separate straight away: `compute_totals`** as a plain function that takes a list and returns numbers. That's where mistakes hurt, and like that I can test it without a database or mail.

  I'd **leave the rest**. Loading, HTML and sending for one monthly report may be in one file, as simple functions one after another. An interface `ReportSender` with one implementation would help nobody.

  **When would I go further?** As soon as a second case really arrives: "the tax adviser would like it as a CSV" (then separate the output), or "sales come from the new system too" (then separate the loading).

  So of the five letters I use one and a half. That's not laziness but the right size.
:::
