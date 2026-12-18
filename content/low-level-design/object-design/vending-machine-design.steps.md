## 1
### Coins in, snack out

Think of the snack machine in an office pantry in Hyderabad. You walk up with a ₹20 note in hand, press a code for a packet of chips that costs ₹15, feed the note in, and the machine drops the chips and returns ₹5. If you change your mind, you press cancel and your money comes back. It's a tiny machine with a surprising number of ways to go wrong: a jammed spiral, a coin that doesn't fit, a snack that sticks, a power cut in the middle.

That's why a vending machine is the clearest case for a **state machine**: its behaviour depends heavily on *where it is in a sale*. The caption frames the scope: *"Select an item, pay, receive the item and change, or cancel and get a refund. An operator restocks."*

### Requirements, written down

```
Actors: customer; operator (refills stock, collects cash)
Customer flow:
  1. select an item (a slot code like "B3")
  2. insert money (coins and notes), until enough is inserted
  3. machine dispenses the item and returns change
  4. OR the customer cancels at any time before dispensing → full refund
Operator flow: restock items, set prices, collect cash, see a sales record
Rules:
  - never take money for something we cannot deliver
  - never give out an item that wasn't paid for
  - never lose a coin: every coin is accounted for
Out of scope for now: card payments (step 6 adds them), remote monitoring
```

The three "never" lines are the heart of it. They aren't features; they're **invariants** (things that must always be true), and good design makes them hard to violate.

### Questions to ask the interviewer

- Which payment types: coins only, notes, cards, UPI QR?
- Does the machine give change, and from what? (A coin float that can run out.)
- One item per sale, or a multi-select cart?
- What happens on a jam or power failure? (We will design for it.)
- Is it one machine or a fleet reporting to a server?

### First sketch of the objects

```
Customer ──▶ Machine ──▶ State (what's allowed now)
                │
                ├── Inventory   (slots, items, counts)
                ├── CashBox     (coins and notes held)
                ├── Dispenser   (the motor and the drop sensor)
                └── Payment     (cards: step 6)
```

The `Machine` is the coordinator the customer talks to. It owns the inventory, the cash box and the dispenser, and it holds a **state** object that decides what each button press means right now.

### Why start with the state machine

Consider the button **"insert coin"**. In which situations is it valid?

- Before selecting: perhaps (some machines let you pre-load money)
- After selecting an item, still short of the price: yes
- While the item is being dispensed: **no**, the motor is running
- When the machine is out of service: **no**

If you write the logic as nested `if`s inside one big `insert_coin` method, you scatter the rules. Step 2 shows the cleaner structure.

### Reading the diagram

Two boxes: `customer` and `Machine`, with an arrow `user>m`. **Everything in this lesson will hang off that one coordinating box.** Before continuing, write the three "never" rules in your own words and say which one a power cut during dispensing threatens most.

### What an interviewer will push on

*"Design a vending machine."* "I'd scope it first: select, pay, dispense, change, cancel with refund, and an operator who restocks, with card payments as an extension. I'd state the invariants: never take money for something we can't deliver, never dispense unpaid goods, and never lose a coin. Then I'd model the machine as a state machine, because what each button does depends on where we are in the sale."

*"What's an invariant?"* "A condition that must hold at all times. Here it's that the money in, the money out and the goods dispensed always balance."

> **New words**
> - **Invariant:** something that must always be true.
> - **Cash box:** where the machine keeps coins and notes.
> - **Slot (coil):** one position holding a type of item.
> - **Operator:** the person who restocks and collects cash.
> - **Float:** the coins kept to give change.

### Check yourself

**1. What are the three "never" rules?**
Never take money for something undeliverable, never give out an unpaid item, never lose a coin.

**2. Why does the vending machine suit a state machine?**
Each action's meaning depends on the stage of the sale.

## 2
### States: what is allowed now

Back to the problem of "insert coin" meaning different things at different times. The caption: *"Selecting with no money, or inserting coins while dispensing, are answered by the current state instead of scattered checks."*

### The states and transitions

```
        select item
IDLE ───────────────▶ HAS_SELECTION
  ▲                        │ insert coins until total ≥ price
  │ cancel/refund          ▼
  │◀────────────────── HAS_MONEY ── enough money ──▶ DISPENSING
  │                                                        │ drop confirmed
  │◀───────────────── (change returned) ◀──────────────────┘
  └── fault ─────────▶ OUT_OF_SERVICE
```

In words:

| State | Meaning | Allowed | Everything else |
|---|---|---|---|
| **Idle** | Waiting for a customer | select | "Please select an item" |
| **HasSelection** | Item chosen, money pending | insert money, cancel, change selection | dispense refused |
| **HasMoney** | Paid enough | confirm → dispense, cancel (refund) | |
| **Dispensing** | Motor running | nothing from the customer | coins refused, select refused, cancel *deferred* |
| **OutOfService** | Fault or empty | nothing | all refused with a message |

### The code

```python
class State(ABC):
    def select(self, m, code):  raise IllegalAction("select not allowed now")
    def insert(self, m, coin):  raise IllegalAction("insert not allowed now")
    def cancel(self, m):        raise IllegalAction("cancel not allowed now")
    def dispense(self, m):      raise IllegalAction("dispense not allowed now")

class Idle(State):
    def select(self, m, code):
        slot = m.inventory.slot(code)
        if slot.count == 0:
            raise SoldOut(code)
        m.selection = slot
        m.state = HasSelection()

class HasSelection(State):
    def insert(self, m, coin):
        m.credit += coin.value
        if m.credit >= m.selection.price:
            m.state = HasMoney()
            m.state.dispense(m)           # proceed automatically
    def cancel(self, m):
        m.refund_all()
        m.state = Idle()

class Dispensing(State):
    pass                                  # refuses everything: base class does it

class Machine:
    def __init__(self, inventory, cash_box, dispenser):
        self.inventory, self.cash_box, self.dispenser = inventory, cash_box, dispenser
        self.state: State = Idle()
        self.selection = None
        self.credit = 0                  # in paise
    # the public buttons just forward to the current state:
    def select(self, code): self.state.select(self, code)
    def insert(self, coin): self.state.insert(self, coin)
    def cancel(self):       self.state.cancel(self)
```

The machine's buttons contain **no conditionals**. The decision is wherever it belongs: in the state. Illegal presses fail at *one obvious place*, the base `State` class, with a clear message.

### Trace of a normal sale

Chips cost ₹15 (1,500 paise); customer has a ₹20 note.

```
state=Idle         press select("B3")     → HasSelection (selection = B3, price 1500)
state=HasSelection insert(2000)           → credit 2000 ≥ 1500 → HasMoney → dispense...
state=Dispensing   motor runs, sensor sees drop → commit (step 4)
                   change = 2000 − 1500 = 500 returned → state=Idle
```

### Trace of an illegal press

```
state=Dispensing   insert(1000)  → Dispensing.insert is the base method → raises IllegalAction
```

The coin is returned by the coin mechanism, not swallowed, because the exception tells the hardware layer "reject". No `if self.dispensing:` appears anywhere.

### State versus table, again

States here have real behaviour (`HasSelection.insert` does arithmetic, `Dispensing` talks to hardware), so classes read well. For tiny machines with no behaviour, a transition table is shorter, as the behavioural-patterns lesson says.

### What lives where

- **Machine:** the coordinator, holding `credit`, `selection` and the current `state`
- **State classes:** the rules for each stage
- **Inventory, CashBox, Dispenser:** collaborators (steps 3 and 4)

The `changes` line says `+ state machine`: this is the structural addition of this step.

### Reading the diagram

A third box, `State`, is attached to the machine (`m>st`). **The machine hands every button press to its current state.** Say which state refuses the "insert coin" press, and where the refusal code lives.

### What an interviewer will push on

*"How do you handle actions that aren't valid in the current stage?"* "The machine holds a state object and forwards each button to it. A base state refuses every action by default, and each concrete state overrides only what it allows. So an illegal press fails in one obvious place, and I can test the whole matrix."

*"Why state classes and not a status enum with ifs?"* "With an enum, every method repeats a ladder, and adding a state means finding them all. Classes put each state's rules in one place."

> **New words**
> - **State pattern:** delegating behaviour to an object that represents the current stage.
> - **Credit:** money inserted but not yet spent.
> - **Transition:** moving from one state to another.
> - **Sold out:** a slot with zero items.
> - **Illegal action:** a request not allowed in the current state.

### Check yourself

**1. Where does "insert coin while dispensing" get refused?**
In the base `State` method that `Dispensing` inherits unchanged.

**2. What does `Machine.select` contain?**
Just a forward to `self.state.select(self, code)`, with no conditionals.

## 3
### Money: integers, and change

Money looks trivial until it isn't. The caption: *"Count in cents. Before selling, confirm the cash box can actually produce the change; otherwise ask for exact money."* And the callout: *"Floating point turns 0.10 + 0.20 into something that is not 0.30."*

### Never use floating point for money

Try it in Python:

```python
>>> 0.10 + 0.20
0.30000000000000004
>>> 0.10 + 0.20 == 0.30
False
```

Computers store decimals like 0.1 in binary, where it can't be exact (like 1/3 in decimal: 0.3333…). Tiny errors accumulate. Compare "credit ≥ price" after adding coins as floats and a sale might fail by a hair, or a customer might be returned ₹4.999999. **Store money as integers in the smallest unit** (paise or cents): ₹15 is `1500`. All arithmetic is exact; convert to rupees only to display. (Python's `decimal.Decimal` is an alternative, but integers are simplest.)

### Accepted denominations

The machine accepts a fixed set of coins and notes:

```python
DENOMINATIONS = [1000, 500, 200, 100]        # in paise-like units: ₹10, ₹5, ₹2, ₹1 coins (example)
```

The `CashBox` tracks how many of each it holds:

```python
class CashBox:
    def __init__(self, counts: dict[int, int]):
        self.counts = dict(counts)           # denomination → number held, e.g. {500: 4, 200: 6, 100: 10}

    def add(self, denom):
        self.counts[denom] = self.counts.get(denom, 0) + 1
```

### Making change

Given an amount to return, can the box produce it from the coins it has? This is the **coin change** problem. With the usual denominations, a greedy approach works: take the largest coin that fits, repeatedly.

```python
def make_change(self, amount: int) -> dict[int, int] | None:
    result = {}
    left = amount
    for denom in sorted(self.counts, reverse=True):
        n = min(left // denom, self.counts[denom])      # use as many as we can
        if n:
            result[denom] = n
            left -= n * denom
    return result if left == 0 else None                # None = cannot make exact change
```

Walk-through: return ₹7 (700) with `{500: 1, 200: 2, 100: 0}`. Largest first: 500 → 1 coin, left 200; 200 → 1 coin, left 0 → `{500: 1, 200: 1}`. ✓. If the box has `{500: 1, 200: 0, 100: 0}` and we owe 700: 500 → left 200, no 200s or 100s → `left != 0` → `None`. We cannot pay.

(Greedy is exact for "canonical" coin systems such as 1-2-5-10; for odd denominations, a dynamic-programming coin-change solution is needed. Mention that if asked.)

### The rule: check before you sell

The failure to avoid: the customer inserts ₹20 for a ₹15 item, we dispense the snack, and only then discover we can't give ₹5 back. We took money for goods *and* kept the change. So **before dispensing**, verify change is possible:

```python
def can_complete_sale(self, price, credit) -> bool:
    return self.cash_box.make_change(credit - price) is not None
```

If not, the machine must **refuse before dispensing**: refund everything, or show "Exact change only" and ask for exact money. Many machines display "EXACT CHANGE ONLY" whenever their coin float is low.

Notice a subtle point: the change check must use the cash box **as it will be after** the customer's own coins go in. A customer paying with five ₹5 coins adds to the float. Be precise in the interview: *"I add the inserted coins to the box tentatively, compute change, and roll back if it fails."*

### The tentative-add idea

```python
def settle(self, inserted: dict[int, int], price) -> dict[int, int] | None:
    snapshot = dict(self.cash_box.counts)
    for d, n in inserted.items():
        self.cash_box.counts[d] = self.cash_box.counts.get(d, 0) + n
    change = self.cash_box.make_change(sum(d * n for d, n in inserted.items()) - price)
    if change is None:
        self.cash_box.counts = snapshot                  # roll back
        return None
    for d, n in change.items():
        self.cash_box.counts[d] -= n                     # commit: pay out change
    return change
```

This is a tiny **transaction**: all-or-nothing. Either the sale is settled (coins in, change out) or the box is exactly as before.

### Inventory sits beside it

```python
class Inventory:
    def __init__(self, slots: dict[str, "Slot"]): ...
    def slot(self, code) -> "Slot": ...

@dataclass
class Slot:
    code: str
    name: str
    price: int          # paise
    count: int
```

Decrement the count only **after** the drop is confirmed (step 4), not on selection, or a cancelled sale would hide stock.

### Worked mini-example

```
Cash box: {500: 1, 200: 1, 100: 3}. Item costs 1500 (₹15).
Customer inserts one 2000 note (the note goes to a separate box; assume change coins only).
Change owed: 500. make_change(500) → {500: 1}. OK → proceed.
Box after: {500: 0, 200: 1, 100: 3}.
Next customer buys a 1500 item with a 2000 note: change owed 500, and no 500 coins are left.
 The box falls back to one 200 (left 300) and three 100s (left 0) → {200: 1, 100: 3}. It works, but it drains the small coins.
```

### Reading the diagram

Two boxes, `inventory` and `cash box`, join the machine (`m>inv`, `m>cash`). **The machine consults the cash box before committing to a sale.** Say which of the two boxes the "exact change only" light depends on.

### What an interviewer will push on

*"How do you represent money?"* "As integers in the smallest unit, paise or cents. Floating point can't represent most decimal fractions exactly, so sums drift; integers are exact and I format at the display edge."

*"What if the machine can't give change?"* "I check before dispensing by computing the change with the cash box as it would be after the customer's coins go in. If it can't be made, I refuse the sale and either refund or ask for exact money, and I show 'exact change only' when the float is low."

> **New words**
> - **Smallest unit:** paise or cents.
> - **Denomination:** the face value of a coin or note.
> - **Greedy change:** taking the largest coin that fits, repeatedly.
> - **Canonical coin system:** one where greedy is always optimal.
> - **Transaction (all-or-nothing):** either every step happens or none does.
> - **Roll back:** undo tentative changes.

### Check yourself

**1. Why not store ₹0.10 as 0.1?**
Floating point can't represent 0.1 exactly, so sums such as 0.1 + 0.2 aren't exactly 0.3.

**2. When must the change check happen?**
Before dispensing, so we never take money and goods we can't settle.

## 4
### Dispense: hardware lies

So far, software only. Now the machine meets the physical world: a motor turns a spiral, and a snack should drop. The caption: *"The command to the motor is not proof. Wait for the drop sensor, then commit stock and money."*

### Why "I told the motor to run" isn't "the item dropped"

Real hardware fails in ordinary ways:

- The spiral turns but the packet **hangs** on the edge
- Two packets stick together, and **two drop**
- The motor **jams**, the command times out
- The sensor **fails**, or the packet drops but the sensor didn't register it
- Power dips during the turn

If software assumes `motor.run()` means "dispensed", it would charge the customer for a snack stuck in the machine. So we separate **intent** from **confirmation**.

### The dispense sequence

```python
class Dispenser:
    def drop(self, slot_code, timeout_s=5) -> bool:
        """Run the motor; return True only if the drop sensor fired within the timeout."""
        self._motor.run(slot_code)
        return self._sensor.wait_for_drop(timeout_s)

class Dispensing(State):
    def enter(self, m):
        ok = m.dispenser.drop(m.selection.code)
        if ok:
            self._commit(m)
        else:
            self._fail(m)

    def _commit(self, m):
        m.inventory.decrement(m.selection.code)        # stock changes now
        change = m.settle_payment()                    # money moves now
        m.pay_out(change)
        m.log_sale(m.selection, change)
        m.reset()                                      # → Idle
```

The key order: **drop confirmed → then** commit stock and money. The state before the sensor fires is *tentative*: the credit is still the customer's.

### What "commit" means here

```
Before confirmation:  credit is held; stock unchanged; customer can still be refunded
After confirmation:   stock −1; coins moved into the box; change paid out; sale logged
```

Done in this order, a failure at any earlier point leaves the machine consistent: the customer has all their money, and the item count is still right. It's the **two-phase** idea: *prepare* (try to deliver), then *commit* (record the sale).

### Edge: the item drops but the sensor didn't see it

The customer gets a snack and a refund (we think it failed). That's a loss of one snack: acceptable and rare. The reverse failure (charging for an item that didn't arrive) is worse for trust, so **when in doubt, refund**. Step 5 builds on this.

### Edge: two items dropped

A sensor that counts drops can notice 2 and log an anomaly. We still only charge for one. Again the operator reconciles stock later.

### The callout structure in the diagram

The picture adds a `dispenser` box, with the arrow `inv>motor` from inventory: **the slot being dispensed from is chosen by the inventory, and the motor is told which spiral to turn.** The machine never talks to the motor directly; the dispenser wraps the hardware, making it an **adapter** (structural patterns lesson) that can be **faked in tests**:

```python
class FakeDispenser:
    def __init__(self, succeeds=True): self.succeeds = succeeds
    def drop(self, code, timeout_s=5): return self.succeeds

def test_failed_drop_refunds():
    m = Machine(inventory, cash_box, FakeDispenser(succeeds=False))
    ...
    assert m.credit_returned == 2000 and inventory.count("B3") == 5   # stock untouched
```

A fake dispenser lets you test the failure path without a real machine, and the failure path is the one that matters.

### Timeouts

`wait_for_drop(timeout_s)` must have a **bounded wait**. A missing timeout means a stuck spiral could hang the machine forever. Choose it from the physical motion (say, 1.5× the normal drop time). On timeout, the machine does not retry silently; it treats it as a failure (step 5).

### Idempotency of the hardware call

If the software restarts and re-sends `run(slot)`, a second item could drop. Record "dispensing started for sale 4711" **before** sending the command (see step 7), so that on recovery you know whether to retry or to refund and flag the slot.

### Reading the diagram

A sixth box, `dispenser`, joins, reached from `inventory` (`inv>motor`). **The state machine, the inventory and the cash box all sit between the customer and the motor.** Say which of the boxes is allowed to say "the sale is complete".

### What an interviewer will push on

*"How do you know the item was dispensed?"* "I don't trust the motor command. I wait for a drop sensor with a bounded timeout, and only then decrement stock and settle the money. Before that, the credit is still the customer's."

*"How would you test the failure path?"* "Hide the hardware behind a Dispenser interface and use a fake that fails. Then assert that the customer is refunded and the stock is unchanged."

> **New words**
> - **Actuator:** hardware that does something, such as a motor.
> - **Sensor:** hardware that reports a fact, such as an item dropping.
> - **Two-phase (prepare, commit):** try the risky step first, record the result after.
> - **Timeout:** a limit on how long to wait.
> - **Fake:** a stand-in object for tests.
> - **Anomaly:** an unexpected outcome worth logging.

### Check yourself

**1. Why is the stock decremented only after the sensor fires?**
A failed drop would otherwise lose a count and charge for an undelivered item.

**2. What does a missing timeout risk?**
The machine could wait forever on a jammed spiral.

## 5
### Failure: refund on doubt

The caption: *"No confirmation within the timeout means refund, mark the slot, and keep a record an operator can reconcile."* This step is the discipline of **designing for the unhappy path**: decide, in advance, what the machine does when things go wrong, and make the safe choice the default.

### The policy: when in doubt, refund

The customer's trust is the product. If the drop sensor doesn't fire in time:

1. **Refund the full credit**, using the exact coins in the cash box
2. **Mark the slot suspect**: `slot.status = "SUSPECT"`, so the next customer isn't sold from a possibly jammed spiral
3. **Log an incident** with sale id, slot, timestamp, amount, and what happened
4. **Return to Idle** (or `OutOfService` if the failure repeats)

```python
def _fail(self, m):
    refund = m.credit                                  # everything the customer put in
    m.pay_out_exact(refund)
    m.inventory.mark_suspect(m.selection.code)
    m.incident_log.record(
        kind="DROP_TIMEOUT", slot=m.selection.code, credit=refund, at=m.clock())
    m.reset()
    # after N failures in a row, go out of service and alert the operator
    if m.consecutive_failures >= 3:
        m.state = OutOfService()
```

### What if the refund itself fails?

What if the machine doesn't have the coins to return the full amount (the box was nearly empty)? Options, in order of preference:

- **Return the exact notes/coins inserted** (the machine keeps the customer's own money separate until the sale commits, as a *escrow*)
- If notes can't be returned (some machines have no note return), **record a credit** against a refund code or the customer's phone number, and show a message "Refund pending: code 482913"
- **Never silently keep the money.** If a refund cannot be done, create a record an operator can honour

That's why the machine keeps *inserted money* separate from *float* until commit: inserted coins sit in a temporary tube (escrow), not mixed with the box.

### The incident record

Every unusual outcome writes a durable record:

```python
@dataclass(frozen=True)
class Incident:
    id: int
    kind: str            # DROP_TIMEOUT, REFUND_FAILED, JAM, CASH_MISMATCH ...
    slot: str | None
    amount: int
    at: datetime
    note: str
```

Why: an **operator reconciles** the cash and the stock at the end of the day. Cash in the box should equal `sales total + float`; stock removed should equal `sales count + incidents where the item was lost`. Incidents explain the difference. Without records the operator sees only "₹40 missing" and can't tell theft from a jam.

### A reconciliation example

```
Morning: stock of B3 = 10, cash float = ₹500.
Day: 6 successful sales of B3 at ₹15 → cash +₹90, stock 4.
     1 DROP_TIMEOUT incident (refunded ₹15, slot flagged).
Evening: operator counts: stock 3, cash ₹590.
Expected: stock 4 (6 sold) but 3 found → one item physically removed or lost.
          The incident explains it: the item probably dropped without the sensor noticing.
          Cash correct: 500 + 90 = 590. ✓
```

The record turns an unexplained loss into an explained one.

### Retry or not?

Should the machine **retry** the motor once before refunding? Sometimes: a second turn of the spiral may free a stuck packet. Be careful: a retry can release **two** items if the first did drop unseen. A compromise: one retry only if the sensor registered *nothing*, a second drop is then more likely right than wrong, and always log it.

### Failure states beyond the motor

| Failure | Response |
|---|---|
| Note validator jams | Refuse notes (coins only), alert operator |
| Coin mechanism jammed | Refund what's recoverable, go out of service |
| Cash box full | Stop accepting that denomination |
| Display or network down | Machine keeps selling; logs locally; syncs later |
| Item expired / wrong item in slot | Operator marks slot closed |

### Making it testable

Inject `clock`, `dispenser`, `incident_log` and the cash box. A test then walks the failure: set `FakeDispenser(succeeds=False)`, run a sale, assert (a) the customer got all their money, (b) the stock is unchanged, (c) the slot is suspect, (d) one incident was logged.

### Reading the diagram

The diagram is the same as the previous step: customer, machine, state, inventory, cash box and dispenser. **The failure path goes from the dispenser back through the cash box to the customer.** Say which box records the incident that the operator will later read.

### What an interviewer will push on

*"What happens if the item doesn't drop?"* "After the timeout I refund the full credit, mark the slot suspect, log an incident, and return to idle, going out of service after repeated failures. When in doubt, I refund, because charging for an undelivered item destroys trust."

*"How does the operator find out what went wrong?"* "Every anomaly writes a durable incident record. At reconciliation the expected cash and stock are compared to the actual, and incidents explain the differences."

> **New words**
> - **Escrow:** money held separately until a condition is met.
> - **Incident record:** a durable log of an unusual event.
> - **Reconciliation:** comparing expected and actual totals to find differences.
> - **Suspect slot:** a slot excluded from sales until checked.
> - **Consecutive failures:** failures with no success in between.

### Check yourself

**1. What are the first three actions after a drop timeout?**
Refund the full credit, mark the slot suspect, and log an incident.

**2. Why keep inserted money apart from the float until commit?**
So the exact money can always be returned if the sale fails.

## 6
### Cards: two-step payment

Cash is physical: once coins are in, they are in. Cards are different: the money is somewhere else (the bank), and the machine only gets a **promise**. The caption: *"Hold the amount first and capture it after the drop. A cancelled hold costs the customer nothing."*

### Why you can't just charge the card first

If the machine **charges ₹15 immediately** when the card is tapped, then the drop fails, you've taken the customer's money and now must **refund** through the bank: days of waiting, a support call, a customer who will never use the machine again. Better: don't take the money until the item is delivered.

### Authorize now, capture later

Card networks give two operations that mirror our "prepare, commit":

1. **Authorize (hold):** the bank checks the card and **reserves** ₹15 of the customer's available balance. No money has moved
2. **Capture:** after the item drops, tell the bank to actually take the reserved amount
3. **Void (release):** if the sale fails or is cancelled, release the hold. The reserved amount becomes available again, immediately; the customer sees at most a pending line that vanishes

```
tap card → authorize(1500) → hold id H1
        → motor runs → drop confirmed?
             yes → capture(H1)    → money moves
             no  → void(H1)       → nothing moved
```

A cancelled hold **costs the customer nothing**, which is the whole benefit.

### The Payment interface

Cash and cards behave differently, so hide both behind one interface:

```python
class Payment(ABC):
    @abstractmethod
    def reserve(self, amount: int) -> "Hold": ...
    @abstractmethod
    def capture(self, hold: "Hold") -> None: ...
    @abstractmethod
    def release(self, hold: "Hold") -> None: ...

class CashPayment(Payment):
    def reserve(self, amount):      # credit already inserted; just check it covers amount
        ...
    def capture(self, hold):        # move inserted coins into the cash box, pay out change
        ...
    def release(self, hold):        # return the exact coins inserted
        ...

class CardPayment(Payment):
    def __init__(self, gateway): self._gateway = gateway
    def reserve(self, amount):  return self._gateway.authorize(amount)
    def capture(self, hold):    self._gateway.capture(hold.id)
    def release(self, hold):    self._gateway.void(hold.id)
```

Now the `Dispensing` state doesn't care about the method of payment:

```python
hold = m.payment.reserve(m.selection.price)
if m.dispenser.drop(m.selection.code):
    m.payment.capture(hold)
    m.inventory.decrement(m.selection.code)
else:
    m.payment.release(hold)
```

For cash, "reserve" means "the inserted coins are held in escrow" (step 5); for cards, an authorisation. **Same shape, two implementations**: the strategy pattern again. The new box `Payment` joins the diagram with an arrow `m>pay`.

### The adapter in front of the gateway

The `gateway` is the card processor's SDK. As the structural lesson taught, wrap it in an **adapter** with your own method names and errors. Then a different processor, or a test fake, plugs in without touching the machine.

### What can go wrong with cards

| Failure | Handling |
|---|---|
| Authorization declined | Show "Card declined"; stay in `HasSelection` or go Idle |
| Network down | Offer cash only; or queue the capture for later (store-and-forward) with a limit |
| **Capture fails after a successful drop** | The customer has the item; retry the capture with the same hold id (idempotent); if it keeps failing, log for the operator and write off |
| **Void fails** | Holds expire on their own (typically within days); log it |
| Customer taps twice | Idempotency key per sale prevents two holds |
| Hold expired before capture | Authorize again, or re-run |

The capture-failure row is worth saying out loud: it is the one place we may lose money rather than the customer. That's acceptable and rare.

### Idempotency

Network calls can time out *after* succeeding. If the machine retries `authorize` blindly, the customer might hold ₹30. Send an **idempotency key** (the sale id) with every call, so the gateway recognises a retry and returns the original result.

### UPI and wallets

A QR payment is the same two-step in spirit: show a QR for ₹15, wait for the callback "payment received" (the hold), drop the item, and if the drop fails, issue a refund via the gateway's refund API (less ideal than a hold, since UPI moves the money at once). Say so: *"Where the rail has no hold, I'd treat the payment as already captured and refund on failure, which is why I prefer rails with authorisation."*

### Reading the diagram

A seventh box, `Payment`, joins the machine through `m>pay`. **The machine asks the payment object to reserve, capture or release; it doesn't know whether that's coins or a card.** Say which method is called when the drop times out.

### What an interviewer will push on

*"How would you add card payments?"* "Behind a Payment interface with reserve, capture and release. For cards, reserve is an authorisation hold, capture happens only after the drop sensor confirms, and release voids the hold, so a failed sale costs the customer nothing. Cash implements the same interface with escrow."

*"What if capture fails after the item dropped?"* "I retry with the same idempotency key, and if it still fails I log it for the operator. It's the rare case where we absorb the loss."

> **New words**
> - **Authorization (hold):** reserving funds without moving them.
> - **Capture:** completing the charge on an authorised amount.
> - **Void (release):** cancelling a hold.
> - **Store-and-forward:** saving a transaction locally and sending it later.
> - **Idempotency key:** a token that makes a repeated request safe.
> - **Payment rail:** the network that carries a payment, such as cards or UPI.

### Check yourself

**1. What does the customer lose if the drop fails and we void the hold?**
Nothing: the reserved amount is released.

**2. Why does the state code call `reserve`, `capture` and `release` rather than something card-specific?**
So cash, cards and QR payments share one interface, and the machine doesn't change when a method is added.

## 7
### Recap: extending it

Now the design is whole. The caption: *"New payment types, promotions and remote stock reports plug into interfaces; the state machine stays small."* This step collects the extension points and finishes with the failure that tests the whole design: **power loss in the middle of a sale.**

### The final structure

```
Machine (coordinator)
 ├─ State           (Idle, HasSelection, HasMoney, Dispensing, OutOfService)
 ├─ Inventory       (slots, prices, counts, suspect flags)
 ├─ Payment         (Cash, Card, UPI)         ← interface
 ├─ Dispenser       (motor + drop sensor)     ← interface, fakeable
 ├─ CashBox         (float, make_change)
 ├─ IncidentLog     (durable record)
 └─ Pricing/Promo   (optional rule)           ← interface
```

### Extension examples

| Request | Where it goes |
|---|---|
| **New payment type** (wallet, QR) | A new `Payment` class |
| **Promotions** (buy two, get 10% off) | A `PricingRule` interface that adjusts the price before payment |
| **Different currencies** | A `Currency` value type; denominations per currency |
| **Remote stock reports** | An `EventPublisher` called at commit time; the machine doesn't know who listens (observer pattern) |
| **Multi-item cart** | `selection` becomes a list; reserve the total; dispense items in sequence with partial-failure rules |
| **Dynamic pricing** (hot drinks cheaper at night) | A pricing strategy keyed by time |
| **Age-restricted items** | A check state before payment |
| **Loyalty / app-linked purchases** | A `Payment` variant that debits an account |

Each is a **new class behind an existing interface**, or one new state. The state machine itself rarely grows: adding promotions changes the price, not the states.

### The big failure: power loss mid-sale

The callout: *"Power can fail mid-sale. Persist the state transition before actuating, and recover by refunding."* Walk through the danger.

Without protection: the customer inserted ₹20, the machine chose to dispense and told the motor to run, and the power died. When it restarts, memory is wiped. The machine boots into `Idle`, with no knowledge that ₹20 was inserted or that a spiral half-turned. The customer lost ₹20 and perhaps got a snack, perhaps not.

With protection, apply a **write-ahead** rule: *record the intent in durable storage, then act.*

```python
def begin_dispense(self, m):
    m.journal.write(sale_id=m.sale_id, state="DISPENSING",
                    slot=m.selection.code, credit=m.credit, payment=m.payment.describe())
    m.journal.flush()                                   # on disk before the motor moves
    ok = m.dispenser.drop(m.selection.code)
    ...
    m.journal.write(sale_id=m.sale_id, state="COMMITTED" if ok else "REFUNDED")
```

### Recovery on start-up

On boot, read the journal. For any sale whose last state is `DISPENSING` (started, never finished):

1. We **do not know** if the item dropped
2. Apply the "when in doubt, refund" policy: **refund** the recorded credit (or void the card hold)
3. Mark the slot **suspect** so an operator checks it
4. Write an incident: `POWER_LOSS_MID_SALE`

```python
def recover(self):
    for sale in self.journal.unfinished():
        self.payment_for(sale).release(sale)          # coins from escrow, or void the hold
        self.inventory.mark_suspect(sale.slot)
        self.incidents.record("POWER_LOSS_MID_SALE", sale=sale)
        self.journal.write(sale_id=sale.id, state="REFUNDED_ON_RECOVERY")
```

For cash, the escrow tube must still physically hold the coins (they don't vanish with the power), and the journal says how much to return. A small battery or capacitor for a few seconds lets the machine finish writing the journal on power loss.

### The rule behind it

> **Persist the transition before you actuate.** Whatever hardware does is irreversible; the record of intent is cheap. If the record says "started" and nothing says "finished", recovery knows to clean up.

It's the same idea as a database's write-ahead log, or a bank writing "transfer initiated" before moving money. It's also why the state machine stays *small*: durable state is just (sale id, state name, a few numbers).

### Observability for a fleet

If many machines report to a server: send each committed sale and incident as an **event** (with the sale id as a key for dedupe) to the server, buffering locally when offline. The server shows stock levels, dispenses per slot, and alerts for repeated incidents, so restocking is planned rather than discovered on a complaint.

### Testing strategy

- **State-matrix test:** every (state, action) pair, allowed or raising
- **Money tests:** `make_change` with many float contents, including impossible amounts
- **Failure injection:** fake dispenser that fails, fake payment that declines, crash simulated between journal write and motor command
- **Property test:** "total cash in the box + refunds + float = starting cash + sales total" after any random sequence of actions

### The whole answer, in one minute

> "I scope select, pay, dispense, change, cancel and restock, and state the invariants: never take money for something undeliverable, never dispense unpaid, never lose a coin. The machine is a state machine, with idle, selection, money, dispensing and out-of-service, so each button's meaning comes from the current state and illegal presses fail in one place. Money is integer paise, and before selling I confirm the cash box can give change, using a greedy change maker on a canonical coin system. The motor command isn't proof, so I wait for the drop sensor with a timeout and only then commit stock and payment; on doubt I refund, flag the slot and log an incident an operator can reconcile. Cards go behind a Payment interface with reserve, capture and release, so a failed sale voids the hold and costs the customer nothing. For power loss I write the transition to a journal before moving the motor and refund on recovery. New payment types, promotions and reports plug into interfaces while the state machine stays small."

### Reading the diagram

The final diagram: `customer`, `Machine`, `State`, `inventory`, `cash box`, `dispenser` and `Payment`, with arrows from the machine to each. **Every extension in the table attaches to an existing box**, and none adds a new state. Pick one request from the table and name the box it plugs into.

### What an interviewer will push on

*"What if the power fails mid-sale?"* "I write the sale's state to durable storage before I move the motor. On restart, any sale that was dispensing but not finished is refunded, the slot is flagged for checking, and an incident is logged. That's a write-ahead record applied to a machine."

*"How would you add promotions?"* "A pricing rule interface that adjusts the price before payment. The state machine isn't affected, since only the amount changes."

*"How do you test the design?"* "A state-by-action matrix, money tests for change-making, fake hardware and payments to inject failures, a simulated crash between the journal write and the motor, and a property test that cash and stock always reconcile."

> **New words**
> - **Write-ahead (journal):** recording intent durably before acting.
> - **Recovery:** the start-up procedure that repairs unfinished work.
> - **Failure injection:** deliberately triggering faults in tests.
> - **Property test:** a test that checks a rule over many random inputs.
> - **Event publisher:** a component that announces facts to subscribers.
> - **Fleet:** many deployed machines managed together.

### Check yourself

**1. What is written to the journal before the motor runs?**
The sale id, state "DISPENSING", the slot, the credit and the payment details.

**2. What does recovery do for a sale that was dispensing at power loss?**
Refunds or voids it, flags the slot as suspect, and logs a power-loss incident.

**3. Why do extensions rarely change the state machine?**
They plug into interfaces (payment, pricing, events), which change amounts or reports rather than the stages of a sale.
