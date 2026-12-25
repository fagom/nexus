---
title: "Exercise: a vending machine"
level: intermediate
minutes: 12
summary: "₹20 in, crisps for ₹15 out, ₹5 back. Small, and a perfect lesson in states, money without decimals, and hardware that doesn't do what you tell it to."
outcomes:
  - Describe a machine through its states and transitions
  - Calculate with money exactly, and check for change before the sale
  - Treat a sale as finished only when the goods have dropped
  - Decide in advance what happens when in doubt
key_points:
  - The same coin means something different in every state. So the state decides.
  - Money is a whole number in the smallest unit.
  - First check whether change can be given, then sell.
  - A command to the motor isn't proof. The sensor in the slot is.
  - When in doubt, money back, and write it down.
references:
  - {kind: article, title: "State", url: "https://gameprogrammingpatterns.com/state.html", source: Robert Nystrom, minutes: 25, why: "The pattern this exercise is made for."}
  - {kind: docs, title: "decimal: Decimal fixed-point and floating-point arithmetic", url: "https://docs.python.org/3/library/decimal.html", source: Python, minutes: 12, why: "Why 0.1 + 0.2 isn't 0.3, and what Python offers for it."}
  - {kind: docs, title: "Place a hold on a payment method", url: "https://docs.stripe.com/payments/place-a-hold-on-a-payment-method", source: Stripe, minutes: 8, why: "Reserving and collecting separately, as with a card at the machine."}
interview:
  - q: The motor turned, but the drop sensor reports nothing. What does your machine do?
    level: intermediate
    a: "After a few seconds without a signal, it counts as failed. The customer gets their money back or may choose something else, the slot is blocked for further sales, and an entry goes into the log with time, slot and amount. I'm accepting that now and then somebody gets a product for free because only the sensor was broken. That's cheaper than customers who pay and get nothing."
  - q: How do you give change, and what can go wrong?
    level: intermediate
    a: "I take the largest coins first, as long as they fit and are there. With ordinary currencies that's optimal if there's enough of everything. With limited stock it can fail although there's a solution, such as 60 from one 50 and three 20s, where greedy takes the 50 and gets stuck. So for a machine I'd try the combinations, which is quick with few kinds of coin. And I do it before selling, not after."
---
The pantry of an office in Hyderabad. You choose crisps for ₹15, put in ₹20, the bag drops, ₹5 come back.

What can go wrong? The bag hangs. The machine has no ₹5. You press "cancel" at the very last moment. The power fails after the coin and before the bag. **A small machine with an astonishing number of ways to owe someone money.**

## The same button, four meanings

Somebody puts in a coin. What happens? It depends:

:::slides
title: The state decides
nodes:
  i: panel 0,1.5 IDLE
  h: panel 5,1.5 HAS MONEY
  d: panel 10,1.5 DISPENSING
  o: guardrail 5,4 OUT OF SERVICE
frames:
  - title: "Idle"
    text: "A coin: accept it and move on. \"Cancel\": nothing happens, there's nothing to give back."
    links: ["i ~> h: coin"]
    hot: [i]
  - title: "Has money"
    text: "Another coin: add it. Choice: check stock, price and change. \"Cancel\": everything back."
    links: ["i -> h", "h ~> d: choice, all OK", "h ~> i: cancel"]
    hot: [h]
  - title: "Dispensing"
    text: "A coin **falls straight through**. \"Cancel\" does nothing. In the few seconds with the motor, nothing may change."
    links: ["d ~> i: dropped"]
    hot: [d]
  - title: "Out of service"
    text: "No coins, no choice. Only a technician gets out of here."
    links: ["d ~> o: fault", "o ..> i: technician"]
    hot: [o]
:::

In place of an `if` in every method, each state has its answer to each event. What isn't mentioned is refused.

```python
class Idle:
    def coin(self, m, value):   m.credit += value; m.state = HasMoney()
    def choose(self, m, slot):  m.show(f"Price: {m.price(slot)}")
    def cancel(self, m):        pass

class HasMoney:
    def coin(self, m, value):   m.credit += value
    def cancel(self, m):        m.pay_out(m.credit); m.credit = 0; m.state = Idle()
    def choose(self, m, slot):
        if m.stock[slot] == 0:                 return m.show("Sold out")
        if m.credit < m.price(slot):           return m.show("Please add more")
        change = m.cash.change_for(m.credit - m.price(slot))
        if change is None:                     return m.show("Can't give change")
        m.state = Dispensing()
        m.dispense(slot, change)
```

## Money has no decimal point

```python
>>> 0.10 + 0.20
0.30000000000000004
```

That isn't a Python bug. Computers store such numbers in binary, and 0.1 can't be written exactly there, just as 1/3 can't be written exactly in decimal. Added up over a day, the till no longer balances.

**So count in the smallest unit:** ₹15 is `1500` paise. Whole numbers, always exact. You only turn it into "₹15.00" when displaying it.

## Is there any change at all?

The most common mistake: sell first, then notice that there's no ₹5 coin.

Giving change sounds easy: always the largest one that fits. For ₹60 with one 50 and three 20s in the box:

:::compare
title: Greedy isn't always right
tabs:
  - label: Largest first
    text: |
      50 → 10 left → no 10 there → **"can't give change"**.

      That's wrong.
  - label: Try it out
    text: |
      20 + 20 + 20 = 60. **It does work.**

      With four kinds of coin and small amounts, trying all combinations takes less than a millisecond.
  - label: In code
    text: |
      ```python
      def change_for(amount, coins):
          """coins: {value: count}. Returns a list, or None."""
          if amount == 0: return []
          if not coins:   return None
          value = max(coins)
          rest = {v: n for v, n in coins.items() if v != value}
          for n in range(min(coins[value], amount // value), -1, -1):
              tail = change_for(amount - n * value, rest)
              if tail is not None:
                  return [value] * n + tail
          return None
      ```
:::

:::quiz
questions:
  - q: "When does the machine check whether it can give change?"
    options: ["When throwing out the coins", "Once a day", "Only for amounts over ₹50", "Before the motor turns"]
    answer: 4
    why: "Afterwards the bag is out and the promise is broken. Everything that can fail and be checked, check before the step you can't take back."
  - q: "Why does the coin fall straight through while dispensing?"
    options: ["During this step, credit and stock mustn't change, otherwise the calculation done beforehand no longer fits", "The slot is mechanically closed", "So that nobody pays too much", "To annoy people"]
    answer: 1
    why: "The state DISPENSING protects the calculation. It works like a lock, only visible."
:::

## The motor lies

"I gave the command" and "the bag is down there" are two different things. The spiral turns and the bag hangs. The motor jams. Two drop.

:::order
prompt: "The right order for a sale"
items:
  - "Check stock, amount and change"
  - "Write into the log: 'slot 4, started, credit 2000'"
  - "Start the motor"
  - "Wait for the sensor in the drop, at most 5 seconds"
  - "Reduce the stock and book the money"
  - "Pay out the change, log 'finished'"
why: "Only the sensor makes the sale real. And the log has two lines, one before and one after. That gets important in a moment."
:::

If nothing drops: **money back, block the slot, write it down.** Sometimes only the sensor was dirty and someone gets free crisps. That's cheaper than a customer who has paid and stands there empty-handed.

:::note
kind: insight
title: "The power fails: after the motor, before the booking"
text: "On starting, the machine reads its log. There's \"started, credit 2000\" and no \"finished\". It doesn't know whether something dropped. **What it does then has to be decided in advance:** give ₹20 credit, block slot 4, call a technician. It works only because the first line was written *before* the motor. Databases do exactly the same thing."
:::

## Paying by card

With coins, the machine has the money. With a card, it only has the bank's word. If it charged ₹15 straight away and the bag gets stuck, it would have to transfer money back. That takes days and annoys people.

So in two steps: **reserve** ₹15, dispense, then **collect**. If nothing drops, release the reservation, and nothing appears on the statement.

:::sort
prompt: "What does the state machine have to know about this?"
buckets: [Changes the states, Fits behind an interface]
items:
  - {text: "Paying by card or phone", into: Fits behind an interface, why: "Payment with reserve(), collect(), release(). Coins can do that too, their reservation is the credit."}
  - {text: "Two for the price of one", into: Fits behind an interface, why: "A price rule."}
  - {text: "Report the stock to headquarters every evening", into: Fits behind an interface, why: "Someone listens in on the sales."}
  - {text: "Maintenance mode with the door open", into: Changes the states, why: "Another situation in which all buttons mean something different."}
  - {text: "Several products in one purchase", into: Changes the states, why: "After dispensing it's no longer automatically over. A new path from DISPENSING back to HAS MONEY."}
:::

:::video
youtube_id: 8CcB3xAt9p4
title: "Design a Vending Machine | LLD | State Design Patterns"
channel: Riddhi Dutta
minutes: 26
why: "Builds the states in Java one after another. Watch what's missing about faults."
:::

:::think
prompt: |
  A ticket machine at a station: choose a destination, pay, the ticket gets printed. What can you take over? What takes the place of the drop sensor, and what's worse here than with crisps?
answer: |
  **Take over:** states, money as whole numbers, checking change beforehand, reserve and collect, the log with "started" and "finished".

  **In place of the drop sensor:** the printer reports paper, jam and "ejected". And the ticket has a **number**. That's better than any sensor, because afterwards you can check whether ticket 4711 was ever used.

  **Worse:** a bag of crisps exists once. A ticket can be printed **again**. If the power fails after printing and the machine prints once more after starting, there are two valid tickets. So the number is generated **before** printing and written to the log, and a reprint has the same number. Whoever checks them sees it the second time.

  **Also:** the wait is worse. Someone's train leaves in three minutes. So for a fault, don't just say "out of service" but how to go on: "Your receipt number is valid as a ticket", if the operator goes along with that. That's a question for the operator and not for the code, and I'd ask it on the first day.
:::
