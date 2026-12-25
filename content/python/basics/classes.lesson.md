---
title: Data and its rules together
level: beginner
minutes: 12
summary: "A bank balance isn't just a number. It has rules. A class keeps both in one place. And often you don't need much of one, because a dataclass with three lines is enough."
outcomes:
  - Write a dataclass, and know when it's enough
  - Protect rules with methods
  - Prefer composition to inheritance
  - Use protocols, so that parts can be exchanged
key_points:
  - Only data? Dataclass. Data with rules? Class with methods.
  - Whoever changes the state goes through a method that checks the rules.
  - A wallet has a history, it isn't one. Prefer has to is.
  - What counts is what something can do, not what it inherits from.
  - A class with only __init__ and one method is a function.
references:
  - {kind: docs, title: "dataclasses", url: "https://docs.python.org/3/library/dataclasses.html", source: Python, minutes: 12, why: "All options, above all frozen, slots and field."}
  - {kind: docs, title: "Classes", url: "https://docs.python.org/3/tutorial/classes.html", source: Python, minutes: 25, why: "The official chapter. Sections 9.3 and 9.4 are the most important ones."}
  - {kind: docs, title: "Protocols", url: "https://typing.python.org/en/latest/spec/protocol.html", source: Python typing, minutes: 15, why: "How to describe an ability without forcing anyone to inherit."}
  - {kind: video, title: "Stop Writing Classes", url: "https://www.youtube.com/watch?v=o9pEzgHorH0", source: Jack Diederich, minutes: 27, why: "The antidote. Shows how whole hierarchies become three functions."}
interview:
  - q: When do you take a dataclass, a dict or a normal class?
    level: beginner
    a: "A dict for data that comes from outside and is passed on straight away, or if the keys aren't known beforehand. A dataclass as soon as I know the fields, since typos are noticed and the editor helps. A normal class if there are rules to protect or resources to manage. If the data comes from outside and has to be checked, I take Pydantic."
  - q: What does Protocol do that an abstract base class doesn't?
    level: intermediate
    a: "With an abstract base class, others have to inherit from mine. With a protocol, it's enough that an object has the right methods. That also fits classes from other people's libraries that don't know mine. The type checker checks it, at run time nothing happens. For tests it's convenient, since a tiny fake object with one method is enough."
---
A library card has fields: name, number, expiry date. All cards look **the same** (that's the class). Yours has **your** values (that's the object).

```python
from dataclasses import dataclass, field

@dataclass
class Card:
    name: str
    number: int
    books: list[str] = field(default_factory=list)

asha = Card("Asha", 17)
asha.books.append("Malgudi Days")
print(asha)      # Card(name='Asha', number=17, books=['Malgudi Days'])
```

`@dataclass` writes the boring part for you: the constructor, a readable output and the comparison with `==`.

(Why `field(default_factory=list)`? Because of the trap from the first lesson: one list as a default would be shared by all cards. Python even refuses it here.)

:::note
kind: tip
title: "frozen=True"
text: "`@dataclass(frozen=True)` makes the objects unchangeable. You can then use them as keys, and nobody changes them behind your back. For values such as money, coordinates or settings, it's a good default."
:::

## When rules come in

A bank account isn't just a number. The bank says: no negative amounts, no overdraft. If everyone may write `account.balance -= 500`, everybody has to think of the rules, everywhere.

So put them **where the data is**:

```python
class Wallet:
    def __init__(self, balance=0):
        self._balance = balance

    @property
    def balance(self):
        return self._balance

    def pay(self, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self._balance:
            raise ValueError("not enough money")
        self._balance -= amount
```

:::slides
title: One door, one guard
nodes:
  shop: service 0,0 Shop
  app: client 0,3.6 App
  door: guardrail 4.5,1.8 pay() | checks the rules
  bal: lock 9,1.8 _balance
frames:
  - title: "Without a method"
    text: "Everyone reaches for the number directly. Every single one has to remember the rules."
    links: ["shop -> bal: -= 500", "app -> bal: -= 9999"]
  - title: "With a method"
    text: "There's only one way in. **The rule is in one place**, and nobody can forget it."
    links: ["shop ~> door", "app ~> door", "door -> bal: checked"]
    hot: [door]
:::

The underscore in `_balance` means: "please don't touch." Python doesn't enforce it. It's an agreement among adults. And `@property` makes a method look like a field: `w.balance` without brackets, readable, but not writable.

:::quiz
questions:
  - q: "What is `self`?"
    options: ["A keyword", "The object on which the method was called. `w.pay(5)` is `Wallet.pay(w, 5)`", "The class", "The parent class"]
    answer: 2
    why: "An ordinary parameter, passed automatically. It could have a different name, but please don't."
  - q: "`class Cart: items = []`. Two carts, one gets tea. What does the other have in it?"
    options: ["Tea too. The list belongs to the class, not to the object", "Nothing", "An error", "None"]
    answer: 1
    why: "The locker trap again. What belongs to each object goes into `__init__` with `self.`, or in a dataclass with `default_factory`."
:::

## Has, not is

Inheritance sounds tempting: a `SavingsAccount` *is* an `Account`. After three levels nobody knows any more where a method comes from.

Usually "**has a**" is better than "is a":

:::compare
title: A wallet with a history
tabs:
  - label: Inherited
    text: |
      ```python
      class LoggedWallet(Wallet): ...
      class LimitedWallet(Wallet): ...
      class LoggedLimitedWallet(...): ...   # hmm
      ```
      Each combination becomes a class.
  - label: Composed
    text: |
      ```python
      class Purchase:
          def __init__(self, wallet, log):
              self.wallet, self.log = wallet, log

          def buy(self, item, price):
              self.wallet.pay(price)
              self.log(f"{item}: {price}")
      ```
      It **has** a wallet and **has** something that writes. Both can be swapped.
:::

## If it can pay, it's fine

A shop takes cash, card or UPI. The cashier doesn't ask about the family tree. They ask: **can you pay ₹200 with it?**

That's how Python works. You can write it down so that a tool checks it:

```python
from typing import Protocol

class Payment(Protocol):
    def pay(self, amount: float) -> None: ...

def checkout(method: Payment, total: float) -> str:
    method.pay(total)
    return "thank you"

class FakePayment:                     # inherits from nothing
    def __init__(self):
        self.paid = []
    def pay(self, amount):
        self.paid.append(amount)

checkout(Wallet(500), 200)             # works
checkout(FakePayment(), 200)           # works, ideal for a test
```

## Methods with double underscores

They connect your object with the language. `len(x)` calls `x.__len__()`, `x == y` calls `x.__eq__(y)`, `for … in x` calls `x.__iter__()`.

```python
class Playlist:
    def __init__(self, songs):
        self._songs = list(songs)
    def __len__(self):
        return len(self._songs)
    def __getitem__(self, i):
        return self._songs[i]

p = Playlist(["a", "b", "c"])
len(p), p[-1], "b" in p, [s for s in p]     # (3, 'c', True, ['a', 'b', 'c'])
```

Two methods, and `in` and `for` work as well.

:::sort
prompt: What do you take?
buckets: [Function, Dataclass, Class with methods]
items:
  - {text: "A point with x and y", into: Dataclass, why: "Only data."}
  - {text: "Greet with a name", into: Function, why: "A class `Greeter` with `greet()` would be a detour."}
  - {text: "A database connection that has to be opened and closed", into: Class with methods, why: "State that has to be managed."}
  - {text: "Shopping basket in which the total must never be wrong", into: Class with methods, why: "A rule about several fields."}
  - {text: "Settings from a file", into: Dataclass, why: "Fields with names and types. Preferably frozen."}
:::

:::video
youtube_id: CvQ7e6yUtnw
title: "This Is Why Python Data Classes Are Awesome"
channel: ArjanCodes
minutes: 22
why: "What a dataclass saves you, and what the options are for."
:::

:::think
prompt: |
  In a project you find `class EmailSender` with `__init__(self, server)` and one method `send(self, to, text)`. A colleague says: "One method, that should be a function." Another: "No, the server shouldn't be passed every time." Who's right?
answer: |
  Both have a point. Three possibilities:

  ```python
  def send(server, to, text): ...                  # 1. function

  from functools import partial
  send_mail = partial(send, "smtp.example.com")    # 2. function with a fixed start
  send_mail("a@x.in", "Hello")

  class EmailSender: ...                           # 3. class
  ```

  With **one** method and values that never change, the second does the same as the class and is shorter.

  The class pays off when something **stays alive** between the calls: an open connection that should be reused, a counter, a rate limit. Then there's real state, and probably soon a `close()`.

  So the question isn't "how many methods?" but "**is there anything to remember that changes?**" If yes, class. If no, function.

  For whoever uses it, it's all the same in the end. If they write `notify(send=send_mail)`, a function fits, and so does `sender.send`.
:::
