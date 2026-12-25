---
title: Sharing out decisions
level: intermediate
minutes: 14
summary: "Strategy, state, observer, command and chain. Five ways out of a method full of ifs, and why a simple function is often enough."
outcomes:
  - Swap rules without touching the code around them
  - Make forbidden transitions impossible with states
  - Announce events without knowing the listeners
  - Turn an action into an object that can be undone
key_points:
  - "Strategy: the caller chooses the rule. State: the object changes its own behaviour."
  - An observer gets told. The announcer doesn't know who's listening.
  - A command is an action you can hold, store and reverse.
  - In a chain, each decides whether it answers or passes on.
  - In languages with functions as values, a strategy is often one line.
references:
  - {kind: article, title: "State", url: "https://gameprogrammingpatterns.com/state.html", source: Robert Nystrom, minutes: 25, why: "The best explanation of the state pattern, with a game character that jumps and ducks."}
  - {kind: article, title: "Command", url: "https://gameprogrammingpatterns.com/command.html", source: Robert Nystrom, minutes: 20, why: "Undo and replay from the world of games."}
  - {kind: article, title: "Observer", url: "https://gameprogrammingpatterns.com/observer.html", source: Robert Nystrom, minutes: 20, why: "Also honest about the problems, such as forgotten listeners."}
  - {kind: article, title: "Strategy", url: "https://refactoring.guru/design-patterns/strategy", source: Refactoring.Guru, minutes: 8, why: "The pattern with drawings and code."}
interview:
  - q: What's the difference between strategy and state?
    level: intermediate
    a: "In code they look nearly the same, an object holds another and passes work on to it. With strategy, somebody outside chooses the rule, and it usually stays, for example the festival discount. The strategies know nothing about each other. With state, the behaviour changes from the inside, because something has happened. From paid it goes to shipped, and the states know which one comes next."
  - q: What can go wrong with observers?
    level: advanced
    a: "Several things. A listener throws an error, and the ones after it get nothing, or the triggering action fails. A slow listener delays everyone. Listeners that nobody removes keep objects alive. And reading the code, you no longer see what happens on an event. So I isolate errors per listener, put slow work in a queue, and for things that have to happen together, such as payment and stock, I use a direct call and no event."
---
At a railway counter in Lucknow. "Please cancel this ticket." The person behind the counter checks: confirmed? On the waiting list? Already used? "Please change the date." The same three questions again. "Status?" And again.

In code, this looks like one `if status == …` in **every** method. A new status is added, and you have to find all the places. Forget one, and somebody cancels a ticket that has already been used.

The five patterns here have one thing in common: they take a decision **out** of the middle of a method and give it a place of its own.

## Strategy: exchange the rule

Regular customers pay the list price, at Diwali there's 20% off, large orders have tiers.

```python
def list_price(cart):   return sum(i.price * i.qty for i in cart)
def diwali(cart):       return list_price(cart) * 80 // 100

class Order:
    def __init__(self, cart, pricing):
        self._cart, self._pricing = cart, pricing
    def total(self):
        return self._pricing(self._cart)

Order(cart, diwali)
```

`Order` doesn't know which rule it's calculating with. In Python the "pattern" is simply **a function you pass in**. You need a class only when the rule remembers something, for example the tiers from a table.

## State: the situation decides

An order moves: new → paid → shipped. In each situation, something different is allowed.

:::slides
title: Each state knows what comes next
nodes:
  n: panel 0,1 NEW
  p: panel 5,1 PAID
  s: panel 10,1 SHIPPED
  c: panel 5,3.6 CANCELLED
frames:
  - title: "New"
    text: "Can be paid or cancelled. **Shipping isn't possible**, because the state doesn't offer it."
    links: ["n ~> p: pay", "n ~> c: cancel"]
    hot: [n]
  - title: "Paid"
    text: "Can be shipped. Cancelling still works, but **now with a refund**. Same call, different behaviour."
    links: ["n -> p", "p ~> s: ship", "p ~> c: cancel + refund"]
    hot: [p]
  - title: "Shipped"
    text: "No way back. `cancel()` replies \"not possible any more, please send it back\"."
    links: ["n -> p", "p -> s", "p -> c"]
    hot: [s]
:::

```python
class State:
    def pay(self, order):    raise NotAllowed(type(self).__name__, "pay")
    def ship(self, order):   raise NotAllowed(type(self).__name__, "ship")
    def cancel(self, order): raise NotAllowed(type(self).__name__, "cancel")

class New(State):
    def pay(self, order):    order.state = Paid()
    def cancel(self, order): order.state = Cancelled()

class Paid(State):
    def ship(self, order):   order.state = Shipped()
    def cancel(self, order): order.refund(); order.state = Cancelled()

class Shipped(State): pass
class Cancelled(State): pass
```

The base class says: **everything is forbidden unless a state allows it.** A new state that forgets something is therefore strict and not careless.

:::quiz
questions:
  - q: "Who changes the active object in a state, and who in a strategy?"
    options: ["With state, the states themselves as a result of actions, and with strategy, whoever puts the object together", "Both times the caller", "Both times chance", "With state the caller, with strategy the object itself"]
    answer: 1
    why: "That's the surest way to tell them apart, because the code looks almost the same."
  - q: "An order has two statuses and one method that differs. Do you need the state pattern?"
    options: ["Yes, always when there's a status", "No, one if is easier to read there", "Yes, because of the interview", "Only in Java"]
    answer: 2
    why: "It pays off when several methods branch on the same status, and when there are more than about three states."
:::

## Observer: call it out, don't ring round

An order is paid. After that: send a receipt, reduce the stock, update the statistics. If `Order.pay()` calls all three, the order knows about mail, warehouse and statistics. The fourth one is already on its way.

The other way round: the order calls out "I've been paid", and whoever's interested listens.

```python
class Events:
    def __init__(self): self._listeners = {}
    def on(self, name, fn): self._listeners.setdefault(name, []).append(fn)
    def emit(self, name, data):
        for fn in self._listeners.get(name, []):
            try:
                fn(data)
            except Exception:
                log.exception("listener for %s failed", name)

events.on("order_paid", send_receipt)
events.on("order_paid", update_stats)
```

The `try` isn't decoration. Without it, a broken mail server prevents the statistics, or even the payment.

:::note
kind: warning
title: Not everything is an announcement
text: "**\"It'd be nice if\"** fits an event (receipt, statistics). **\"It must happen, otherwise it's wrong\"** (reduce stock) belongs in a direct call in the same transaction. Whoever makes everything into events can no longer read from the code what paying does."
:::

## Command: an action to hold on to

A method call is over when it's over. But what if you'd like to **undo** it? Then you have to remember what was done, and how to reverse it.

```python
class InsertText:
    def __init__(self, doc, pos, text): self.doc, self.pos, self.text = doc, pos, text
    def do(self):   self.doc.insert(self.pos, self.text)
    def undo(self): self.doc.delete(self.pos, len(self.text))

class History:
    def __init__(self): self._done, self._undone = [], []
    def run(self, cmd):
        cmd.do(); self._done.append(cmd); self._undone.clear()
    def undo(self):
        cmd = self._done.pop(); cmd.undo(); self._undone.append(cmd)
    def redo(self):
        cmd = self._undone.pop(); cmd.do(); self._done.append(cmd)
```

As soon as an action is an object, other things fall into your lap: put it in a queue, log it, run it again tomorrow.

:::order
prompt: "You type A, then B, press Undo, and then type C. What happens?"
items:
  - "A lands on the 'done' stack"
  - "B lands on top of it"
  - "Undo takes B off, reverses it and puts it on the 'undone' stack"
  - "C is executed and lands on 'done'"
  - "'Undone' is emptied, and B can't be brought back any more"
why: "The last step surprises many people, and every editor does it like this. After C, the past in which B existed no longer fits."
:::

## Chain: one after another

A request to your server has to pass several checks: logged in? Not too many requests? Valid data? Each one can reject it or pass it on.

```python
def handle(request, checks, action):
    for check in checks:
        rejection = check(request)
        if rejection:
            return rejection
    return action(request)

handle(req, [authenticate, rate_limit, validate], create_order)
```

A list and a loop. **The order is now visible in one line**, and can be changed there. First the cheap checks, and those that keep strangers out.

:::sort
prompt: Name the change you expect. Which pattern fits?
buckets: [Strategy, State, Observer, Command, Chain]
items:
  - {text: "Shipping costs are calculated differently for each provider", into: Strategy, why: "The same question, exchangeable answers."}
  - {text: "A drawing program needs Undo", into: Command, why: "Every action has to be able to reverse itself."}
  - {text: "A document is a draft, in review or published, and that decides who may do what", into: State, why: "Many methods depend on the same situation."}
  - {text: "When someone signs up, more and more teams want to do something", into: Observer, why: "New listeners, without touching the sign-up."}
  - {text: "Expenses up to ₹5,000 are approved by the team lead, up to ₹50,000 by the department, and the rest by management", into: Chain, why: "Each one decides or passes it on."}
:::

:::compare
title: The pattern, or something smaller?
tabs:
  - label: A function
    text: |
      A strategy without memory. `sorted(people, key=by_age)` is the strategy pattern, and nobody calls it that.
  - label: A dictionary
    text: |
      `RATES = {"std": 0, "diwali": 20, "bulk": 15}`

      If the rules differ only in **numbers**, you don't need several classes, just a table.
  - label: A table of transitions
    text: |
      ```python
      ALLOWED = {"new": {"paid", "cancelled"},
                 "paid": {"shipped", "cancelled"}}
      ```
      Enough if the states only allow or forbid something. Once they really **behave** differently, make classes out of them.
:::

:::video
youtube_id: -oLDJ2dbadA
title: "The Observer Pattern Explained and Implemented in Java"
channel: Geekific
minutes: 6
why: "Rebuilds a direct call into an announcement, with clear drawings."
:::

:::think
prompt: |
  A food delivery app: the status goes from "ordered" to "being cooked", "on the way" and "delivered". The customer may cancel, but the fee depends on the status. For every change, the customer gets a message, and the restaurant and the rider's app are updated. Which patterns do you use where, and where do you deliberately do without?
answer: |
  **State, but small.** There are four situations, and only `cancel` really behaves differently. I'd begin with a table of allowed transitions, plus a second one with the fee: `{"ordered": 0, "being cooked": 50, "on the way": 100}` percent. No classes. If more behaviour is added (rider can't find the address, partial refund), I turn it into state objects.

  **Observer for the messages.** Customer, restaurant and rider are listeners. If the message to the customer fails, the order still goes on. The kitchen display is more important, so I'd send this one via a queue with retries.

  **Not as an event: the money.** The refund when cancelling is a direct step together with the change of status. Either both or neither.

  **Strategy:** not yet. If tomorrow the fee depends on city and time, the table becomes a function that's passed in.
:::
