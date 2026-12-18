## 1
### Ask before you draw

Imagine you walk into a tailor's shop in Chennai and say, "Make me a shirt." A bad tailor starts cutting cloth. A good tailor asks: Who is it for? Formal or casual? Full sleeves or half? What's the budget, and when do you need it? The questions are not a delay. They are the first half of the job, because a perfect shirt in the wrong size is still a wrong shirt.

A **low-level design (LLD) round** is the same. The interviewer says something like *"Design a parking lot"* and stops. That prompt is **deliberately thin**. They want to see whether you will build blindly or first find out what is wanted. Low-level design means deciding the **classes, their responsibilities, the interfaces between them, and the code for the main paths**, as opposed to high-level design, which draws servers and databases.

### What to ask

Three kinds of question cover most prompts. For the parking lot:

- **Who uses it?** A driver entering and leaving. An attendant who closes a level. An admin who sets prices. Each kind of user is a source of actions
- **What are the three or four main actions?** Park a vehicle, issue a ticket, pay and leave. Naming the *main* ones keeps you from designing forty features
- **What is out of scope?** Payments gateway? Reservations in advance? Multiple lots? Security cameras? Saying "I'll leave reservations out unless you want them" is a mature move, and the interviewer can say "fine" or "actually include it"

Also ask the sizing questions that change the design: *one lot or many? Several vehicle sizes? Is it a single-threaded demo or must two cars be able to enter at once?* That last one decides whether you need to talk about locking later.

### Write the answers down

The caption says: *"Write the answers where both of you can see them."* In a shared editor or on the whiteboard, make a small list:

```
Requirements
- Vehicles: motorbike, car, truck. Spots match size.
- Actions: enter (get ticket), exit (pay, free spot), show availability.
- Pricing: per hour, by vehicle type.
- Out of scope: reservations, multiple lots, payment gateway.
- Single process; two entries may arrive at once.
```

This list does three jobs. It **fixes the scope** so the interviewer can't later say "but where's reservations?" without you pointing to the line you agreed. It gives you something to **check your design against** at the end ("does it cover every bullet?"). And it shows your thinking, which is what is being graded.

### Why this is graded

The callout is blunt: *"Scoping is graded. A candidate who starts typing classes at once usually builds the wrong thing."* Interviewers see two typical failures. One person codes for fifteen minutes and then discovers the interviewer expected multiple vehicle sizes. Another builds a magnificent system with queues, plugins and events for a problem that needed three classes. Questions protect you from both by pinning down *how big* the answer should be.

### Time budget

A typical round is about 45 minutes. A rough split that works:

```
 5 min   scope: questions and written requirements
 5 min   use cases (actions as sentences)
 8 min   classes and responsibilities
 5 min   interfaces where change is likely
15 min   code one full path
 5 min   trace an example, then answer the follow-up
```

If you run long on scoping, you starve the code, and *working code on one path* is usually the thing the interviewer most wants to see.

### The shape of the whole round

The picture shows the first box of a growing chain, titled `requirements`. The seven steps of this lesson add one box at a time:

```
requirements → use cases → core classes → seams → code → walk-through
```

Each box feeds the next. Skipping one makes the next weaker: classes invented without use cases are guesses, and code written without a walk-through hides its bugs.

### Reading the diagram

A single box labelled `requirements`, with no arrows yet. **Everything else in the round will hang from it.** Before the next step, write your own three questions for "Design a vending machine" and one thing you would explicitly put out of scope.

### What an interviewer will push on

*"Why ask questions when I gave you the problem?"* "Because the prompt leaves out decisions that change the design, such as vehicle sizes, pricing rules and concurrency. Agreeing them first means I build the right thing at the right size, and it shows how I'd work with a real product owner."

*"What if the interviewer says 'you decide'?"* "Then I state my assumptions aloud and write them down, for example 'one lot, three vehicle sizes, hourly pricing, no reservations', and tell them which ones would change the design if they were different."

> **New words**
> - **Low-level design (LLD):** designing classes, interfaces and code structure for one component, not whole systems.
> - **Scope:** the list of what is included and excluded.
> - **Requirement:** something the system must do.
> - **Out of scope:** deliberately not built.
> - **Assumption:** a choice you state because nobody specified it.

### Check yourself

**1. Name three questions to ask for "Design a parking lot".**
For example: which vehicle sizes exist, how is pricing decided, and must two cars be able to enter at once.

**2. Why write the requirements down?**
It fixes the agreed scope, gives you a checklist for the end, and shows your reasoning to the interviewer.

## 2
### Behaviour first: actions as sentences

With the requirements agreed, resist the urge to name classes. Start with **what happens**. Write each action as a plain sentence with a person doing something:

```
A driver parks a vehicle and receives a ticket.
A driver pays at the exit and the spot is freed.
A driver asks whether there is space for a truck.
An attendant closes a level for maintenance.
An admin changes the hourly price for cars.
```

These are **use cases**. The caption says: *"Verbs become methods; the objects that own the data for a verb become its home."* Look at the verbs: *park*, *pay*, *ask*, *close*, *change*. Each is a candidate method. And for each verb, ask: **whose data does it need?**

### From a verb to a home

Take *"pay at the exit and the spot is freed."* What does it need?

- When the vehicle entered (so we can compute the time parked)
- Which spot it used (so we can free it)
- The price per hour for this vehicle type

The first two belong to the **ticket**: it records *when and where*. The third belongs to **pricing**. So "pay" is not a method of the car (a car does not know its tariff) and not of the spot (a spot doesn't know the time). It's a method on whatever **coordinates** these: the lot. The question "who owns the data this verb needs?" decides where the method lives, and it is a more reliable guide than a gut feeling about "what sounds like an object".

### A table to make it concrete

```
 use case (sentence)           │ verb      │ data it needs                 │ likely home
───────────────────────────────┼───────────┼───────────────────────────────┼─────────────
 A driver parks, gets a ticket │ park      │ free spots, vehicle size      │ ParkingLot
 A driver pays at the exit     │ pay/exit  │ entry time, spot, price rule  │ ParkingLot + Ticket
 A driver asks for space       │ available │ count of free spots by size   │ ParkingLot
 An attendant closes a level   │ close     │ the level's spots             │ Level
 An admin changes a price      │ set_price │ pricing rules                 │ Pricing
```

The last column is a first guess, to be tested in the next step. The value of writing it is that it exposes **gaps**: if a use case has no obvious home, you are missing a class.

### The use cases are your test list

Every sentence you wrote is later a **walk-through**: in step 6 you will run "a driver parks, then pays" through your code. So write them in a way that can be acted out, with a concrete starting state. And note the **failure cases**: *"a driver tries to park when the lot is full"* is a use case too, and the one most candidates forget. Add it now.

### Don't write all of them

Pick the main three or four that you agreed in step 1. A common mistake is to list twenty use cases and run out of time. The interviewer would rather see **four done well** than twenty named.

### Reading the diagram

Two boxes now: `requirements` pointing to `use cases`, with an arrow labelled `ask>case`. The first leads to the second because the answers to your questions are the source of the sentences. **The use cases sit one step closer to the code.** Before the next step, take the five sentences above and underline the **nouns**: they are your first candidates for classes.

### What an interviewer will push on

*"Why not start with classes?"* "Classes are chosen to support behaviour. If I start from nouns I tend to create objects that hold nothing and decide nothing. Listing the actions first shows which objects are needed and what each must know."

*"How do you decide which class a method belongs on?"* "I ask which object owns the data the method needs. If it needs data from two objects, the method usually belongs on whatever coordinates them, passing the rest in."

> **New words**
> - **Use case:** one thing a user wants to do, written as a sentence.
> - **Verb → method:** the idea that actions in the sentences become functions.
> - **Coordinator:** an object whose job is to combine others to carry out an action.
> - **Failure case:** a use case where something goes wrong, such as "the lot is full".

### Check yourself

**1. Write the use case for a failure when parking.**
"A driver tries to park a truck when no truck-size spot is free and is told the lot is full."

**2. Why does "pay" not belong on the Car class?**
A car doesn't know its entry time, its spot or the price rule, so the method would have to reach into other objects.

## 3
### Name things and their one job

Now the classes. The caption gives the method: *"Start from the nouns, then delete any that hold no data and make no decision."* Take the nouns from the requirements and use cases:

```
lot, level, spot, vehicle, driver, ticket, price, attendant, admin
```

Now test each one with two questions: **what does it remember (data)?** and **what does it decide (behaviour)?** If the answer to both is "nothing", it is not a class.

- **driver, attendant, admin:** they are people outside the system, the *actors* of the use cases. They call the code; they don't need a class (at most a user id string)
- **vehicle:** it has a plate and a size. It remembers data, and its size drives which spot fits. Keep it, small
- **spot:** it knows its size and whether it is taken. Keep
- **ticket:** it remembers *when* the vehicle entered and *where* it parked. Keep
- **level:** a group of spots (floor 1, floor 2). Keep only if levels matter (closing a level was a use case, so yes)
- **price:** it decides how much to charge. Behaviour, no data of its own except rates. It becomes a rule object in the next step
- **lot:** the coordinator that owns the levels and handles *park* and *exit*

The caption sums it up: *"A ticket remembers when and where. A spot knows whether it is taken. The lot coordinates."* One sentence per class: its **one job**.

### A first sketch

```python
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

class Size(Enum):
    SMALL = 1      # motorbike
    MEDIUM = 2     # car
    LARGE = 3      # truck

@dataclass(frozen=True)
class Vehicle:
    plate: str
    size: Size

class Spot:
    def __init__(self, spot_id: str, size: Size):
        self.id = spot_id
        self.size = size
        self.taken = False

    def fits(self, vehicle: Vehicle) -> bool:
        return not self.taken and self.size.value >= vehicle.size.value

@dataclass
class Ticket:
    id: int
    vehicle: Vehicle
    spot: Spot
    entered_at: datetime
```

Notice how little each class does. `Spot.fits` is a decision that uses only the spot's own data and the vehicle passed in. `Ticket` is a record. No class reaches into another's internals.

### Why one job per class

Imagine one `ParkingManager` that stores vehicles, finds spots, computes prices, prints tickets and talks to the payment gateway. Any change, from a new price rule to a new ticket layout, edits the same file, and everything is tangled. Giving each class a single reason to change keeps edits local. (The next lesson, SOLID, names this the *single responsibility principle*.)

### Relationships, in one line each

```
ParkingLot  has many  Level;   Level  has many  Spot
ParkingLot  creates   Ticket;  Ticket refers to one Vehicle and one Spot
```

Describe them with "has" and "uses". Avoid inheritance unless there's a true "is-a" with different behaviour. A `Car` that extends `Vehicle` with no new behaviour is just an enum value in disguise.

### Reading the diagram

A third box, `Core classes`, joins the chain with an arrow from `use cases` labelled `case>model`. **Behaviour has produced structure.** Pick one noun from the list that you deleted and say which question (data or decision) it failed.

### What an interviewer will push on

*"How do you choose your classes?"* "I take the nouns from the use cases and keep only those that either remember data or make a decision. People outside the system become callers, not classes. Then I give each class one job in a sentence."

*"Should Car and Truck be subclasses of Vehicle?"* "Only if they behave differently. Here they differ only in size, so a size field is enough. Subclasses with no new behaviour add files without adding clarity."

> **New words**
> - **Actor:** a person or system outside the design who triggers use cases.
> - **Responsibility:** the one job a class is accountable for.
> - **Dataclass:** a Python class declared mostly to hold fields.
> - **Frozen (immutable):** unchangeable after creation.
> - **Is-a / has-a:** inheritance versus holding another object.

### Check yourself

**1. Which two questions filter the candidate nouns?**
Does it remember data, and does it make a decision?

**2. Why is `Car(Vehicle)` usually unnecessary here?**
Cars differ from other vehicles only in size, which a field can express.

## 4
### Interfaces where change is likely

Now think about what the interviewer will do next: *"What if pricing changes? What if we want to allocate the nearest spot to the entrance instead of the first free one?"* Those are the **likely changes**, and you can make them cheap by putting them behind an **interface**: a promise about what an object can do, without saying how.

The caption: *"Pricing and spot choice are the rules a follow-up will change, so they sit behind interfaces. Everything else stays concrete until a second implementation exists."*

### Two seams

A **seam** is a place where one part can be swapped for another without changing the rest. Our design has two:

```python
from abc import ABC, abstractmethod
from datetime import timedelta

class PricingPolicy(ABC):
    @abstractmethod
    def price(self, vehicle: "Vehicle", stayed: timedelta) -> int:
        """Return the fee in rupees."""

class HourlyPricing(PricingPolicy):
    RATE = {Size.SMALL: 10, Size.MEDIUM: 20, Size.LARGE: 40}
    def price(self, vehicle, stayed):
        hours = max(1, -(-int(stayed.total_seconds()) // 3600))   # round up
        return self.RATE[vehicle.size] * hours

class SpotChooser(ABC):
    @abstractmethod
    def choose(self, spots: list["Spot"], vehicle: "Vehicle") -> "Spot | None":
        ...

class FirstFit(SpotChooser):
    def choose(self, spots, vehicle):
        return next((s for s in spots if s.fits(vehicle)), None)
```

`ParkingLot` will hold a `PricingPolicy` and a `SpotChooser`, and **call** them without knowing which concrete class they are. A weekend-pricing rule, or "closest to the lift" chooser, is a **new class**, and the lot doesn't change. That is how the follow-up becomes a two-minute answer.

### Everything else stays concrete

Why not make `Ticket`, `Spot`, `Level` and `Vehicle` interfaces too? Because there is **no second implementation** and no sign of one. An interface with one implementation is ceremony: more files to read, no flexibility gained. The rule in the caption: wait until a second one exists, or is certain.

The skill is judging **which parts are likely to vary**. Rules, policies and strategies (pricing, selection, notification) change often. Plain records (ticket, vehicle) rarely do.

### Say what you are not building

The callout is an interview gem: *"Say out loud which abstractions you are choosing not to build, and what would make you add them."* For example:

> "I'm keeping `Level` concrete. If we needed different kinds, say valet levels with different rules, I'd extract an interface then. I'm not building a plugin system for payments because payment is out of scope."

This turns a *missing* abstraction from a gap into a **decision**. The interviewer sees you weighed it, not forgot it.

### The cost of getting it wrong in either direction

```
too few seams:   the follow-up forces edits across many files
too many seams:  the code has five interfaces for a 100-line problem
```

Two well-chosen seams beat ten speculative ones. A useful test: *"What change would this abstraction make cheaper?"* If you can't name one, don't add it.

### Reading the diagram

A fourth box, `Seams`, joined by an arrow `case>seam` from `use cases`: the seams come from asking what will change in the *use cases*, not from the classes alone. **Two boxes now sit between the model and the code.** Name one change to the parking lot that would be hard with no seams, and one that would be easy with them.

### What an interviewer will push on

*"Why an interface for pricing but not for Ticket?"* "Pricing rules change often and independently, so putting them behind an interface lets me swap them without touching the lot. A ticket is a plain record with no foreseeable second form, so an interface would only add indirection."

*"Isn't more abstraction always more flexible?"* "No. Each abstraction costs reading time and can guess the wrong variation. I add one when a second case exists or is clearly coming, and I say which ones I'm deferring."

> **New words**
> - **Interface:** a declared set of methods a class promises to provide.
> - **Abstract base class (ABC):** Python's way of declaring an interface.
> - **Seam:** a place where one implementation can replace another.
> - **Policy / strategy:** an object that encapsulates one swappable rule.
> - **Speculative abstraction:** an interface added for a change that may never come.

### Check yourself

**1. Which two parts of the parking lot sit behind interfaces, and why?**
Pricing and spot choice, because follow-up questions will most likely change those rules.

**2. When do you add an interface to a concrete class?**
When a second implementation appears or is certain.

## 5
### Make one path work

Now write code, but **one path only**, fully. The caption: *"Write the parking use case fully: allocation, ticket creation and the failure when full."* Not every method of every class, one use case from start to finish, with its failure.

### The lot

```python
from datetime import datetime
from itertools import count

class LotFull(Exception):
    """Raised when no spot fits the vehicle."""

class ParkingLot:
    def __init__(self, spots, pricing: PricingPolicy, chooser: SpotChooser, clock=datetime.now):
        self._spots = list(spots)
        self._pricing = pricing
        self._chooser = chooser
        self._clock = clock                      # injected, so tests can control time
        self._ids = count(1)
        self._open: dict[int, Ticket] = {}       # ticket id → ticket

    def park(self, vehicle: Vehicle) -> Ticket:
        spot = self._chooser.choose(self._spots, vehicle)
        if spot is None:
            raise LotFull(f"no spot for {vehicle.size.name}")
        spot.taken = True
        ticket = Ticket(next(self._ids), vehicle, spot, self._clock())
        self._open[ticket.id] = ticket
        return ticket

    def exit(self, ticket_id: int) -> int:
        ticket = self._open.pop(ticket_id)       # KeyError if unknown: caller bug
        stayed = self._clock() - ticket.entered_at
        ticket.spot.taken = False
        return self._pricing.price(ticket.vehicle, stayed)
```

Walk through `park`:

1. **Allocate:** ask the chooser for a spot. It returns a spot or `None`
2. **Fail early:** if `None`, raise `LotFull` with a useful message. The failure path is *written*, not left for later
3. **Mark and ticket:** mark the spot taken, build a ticket stamped with the current time, remember it as open
4. **Return** the ticket

### Small choices worth saying aloud

- **Clock injected** (`clock=datetime.now`): so a test can pass a fake clock and test pricing without sleeping for hours. That's dependency injection, and it's cheap
- **Custom exception** `LotFull`: a caller can catch exactly that; returning `None` would force every caller to remember to check
- **A dictionary of open tickets** keyed by id: exit is O(1)
- `exit` is written too, because *pay and leave* was one of our main use cases, but `park` carries the most reasoning, and the interviewer will read it first

### What you leave out

No levels, no admin methods, no availability counts. They're agreed use cases, and you'd say: *"Levels and the availability query are the same pattern, so I'll add them if time allows."* **One complete, correct path is worth more than ten stubs.**

### Keep the style readable

Short methods, clear names, no cleverness. The interviewer reads code over your shoulder; a 12-line `park` that tells a story beats a one-liner full of tricks. And write the **happy path first**, then the failure branch, since the failure branch is the one that earns marks.

### Reading the diagram

A fifth box, `code(one use case)`, joined from `Core classes` by `model>code`. **The structure has become running logic.** Before the next step, look at `park` and name the line where a second concurrent caller could cause trouble.

### What an interviewer will push on

*"Why inject the clock?"* "So tests can supply a fake time. Otherwise, pricing logic that depends on elapsed hours would need real waiting or patching global state."

*"Why raise an exception and not return None?"* "A full lot is an expected failure with a name, and an exception makes callers handle it explicitly. A `None` can be silently ignored and fail later somewhere confusing."

> **New words**
> - **Dependency injection:** passing an object a collaborator instead of letting it create or find one.
> - **Happy path:** the flow when everything works.
> - **Custom exception:** an error type with a specific meaning.
> - **Fake clock:** a stand-in time source for tests.

### Check yourself

**1. Which branch of `park` is the failure case?**
`if spot is None: raise LotFull(...)`.

**2. Why does `exit` use `pop` on the open-ticket dictionary?**
It both finds the ticket in O(1) and removes it, so the same ticket can't be used twice.

## 6
### Trace an example

Code written but not run is a rumour. The caption: *"Run one scenario by hand, including the failing case. Most bugs surface here, not in review."* Pick a **tiny** setup and walk it through line by line, out loud.

### The scenario

```
Lot: two spots, S1 (MEDIUM) and S2 (LARGE). Hourly pricing: car ₹20, truck ₹40.
Clock: 10:00.

1. Car KA01 arrives:    park(car)
2. Truck KA02 arrives:  park(truck)
3. Car KA03 arrives:    park(car)        ← should fail: lot full
4. At 11:30, car KA01 leaves: exit(1)
5. Car KA03 retries:    park(car)        ← should succeed in S1
```

### Walk through each call

**Call 1, `park(KA01)`:** the chooser (first fit) scans `[S1, S2]`. `S1.fits(car)`: S1 is not taken and `MEDIUM(2) >= MEDIUM(2)`, so yes. Mark S1 taken, ticket 1 at 10:00.

**Call 2, `park(KA02, truck)`:** `S1.fits(truck)`: S1 is taken → no. `S2.fits(truck)`: not taken, `LARGE(3) >= LARGE(3)` → yes. Ticket 2.

**Call 3, `park(KA03, car)`:** S1 taken, S2 taken. `choose` returns `None`, so `LotFull` is raised. ✓ The failure path works, and nothing was marked taken (we raise *before* changing state).

**Call 4, `exit(1)` at 11:30:** pop ticket 1, `stayed = 1h30m`. Free S1. Price: hours = ceil(5400 / 3600) = 2, so 20 × 2 = **₹40**.

**Call 5, `park(KA03)`:** S1 is free again, fits → ticket 3. ✓

### What a trace usually finds

Doing this honestly turns up real defects:

- **A big car in a bigger spot:** our `fits` allows a car in the truck's LARGE spot (since `3 >= 2`). In call 3, if we added a car after the truck left, it would take S2. Is that desired? It's a *requirement question*, and spotting it by hand is exactly the point
- **Rounding:** a stay of 1 minute should cost one hour, not zero. We used `max(1, ceil(...))`, but did the trace of `-(-x // 3600)` give 2 for 5400? Yes, 2
- **State change before failure:** if we'd marked the spot taken *before* checking for `None`, a failed park would leave junk. The order matters
- **Exit of an unknown ticket:** `KeyError`. Is a raw `KeyError` acceptable, or should it be a `TicketNotFound`? Say which you'd choose

### Write a test for it

The trace is a test in disguise:

```python
def test_full_lot_then_space_after_exit():
    now = [datetime(2026, 1, 1, 10, 0)]
    lot = ParkingLot(
        [Spot("S1", Size.MEDIUM), Spot("S2", Size.LARGE)],
        HourlyPricing(), FirstFit(), clock=lambda: now[0],
    )
    car, truck = Vehicle("KA01", Size.MEDIUM), Vehicle("KA02", Size.LARGE)
    t1 = lot.park(car)
    lot.park(truck)
    with pytest.raises(LotFull):
        lot.park(Vehicle("KA03", Size.MEDIUM))
    now[0] = datetime(2026, 1, 1, 11, 30)
    assert lot.exit(t1.id) == 40
    lot.park(Vehicle("KA03", Size.MEDIUM))      # succeeds
```

If the interviewer lets you, running this is the best close of the code section. If not, narrating it is almost as good.

### Reading the diagram

A sixth box, `walk-through`, joined from `code` by `code>test`. **The verification box connects to the code, not to the requirements:** you are checking what you *built*, though you also glance back at the requirement list to confirm each bullet is covered. Say which of the five calls exercises the failure path.

### What an interviewer will push on

*"How do you test your design in an interview with no runner?"* "I pick a tiny example, here two spots and five calls, and trace it by hand, including the failure and the recovery. That finds off-by-one errors, state changes that happen too early, and unclear requirements, and it doubles as a unit test."

*"What did the trace teach you?"* "That allowing a car in a larger spot is a policy decision, and the order of checking and mutating matters. I'd confirm the first with the interviewer."

> **New words**
> - **Trace (walk-through):** executing the code by hand on a small example.
> - **Test fixture:** the setup shared by tests, such as a small lot.
> - **Round up (ceiling):** rounding to the next whole number.

### Check yourself

**1. Why is the failing call in the scenario valuable?**
It exercises the error path, where bugs hide, and shows the state is unchanged when parking fails.

**2. What question did the trace raise about `fits`?**
Whether a small vehicle may take a larger spot, which is a requirements decision.

## 7
### Answer the follow-up

Interviewers nearly always add a twist after the code works: *"Now support electric vehicles with charging spots."* *"Now add a second lot."* *"What if two cars arrive at the same instant?"* The caption: *"Point at the class that changes. Then mention concurrency: which two calls could race, and which lock or atomic update prevents it."*

### Point at the class that changes

A good answer is **specific** and **small**:

> "Electric vehicles: I'd add a `needs_charger` flag to `Vehicle` and a `has_charger` flag to `Spot`, and `fits` would also check them. Nothing else changes."

> "A new pricing rule for weekends: a new `WeekendPricing(PricingPolicy)` class. The lot is untouched."

> "A second lot: `ParkingLot` already owns its spots, so I'd create another instance; a `Chain` class could hold several and try each."

Because you built the seams in step 4, most follow-ups land on **one class** or **one new class**. Saying so shows the design did its job. If a follow-up forces changes everywhere, say honestly where the design is rigid and how you'd refactor.

### Then raise concurrency yourself

Even if not asked, a strong candidate mentions it: *"If entries can arrive at the same time, `park` has a race."* Show exactly where:

```python
spot = self._chooser.choose(self._spots, vehicle)    # (A) both threads see S1 free
...
spot.taken = True                                    # (B) both mark it taken
```

Two threads can both run (A) and both pick S1 before either runs (B): **two cars in one spot.** This is a *check-then-act race*: the check ("is it free?") and the act ("take it") are not one indivisible step.

### The fix: make check-and-take atomic

Simplest and correct: one lock around the whole of `park` and `exit`.

```python
import threading

class ParkingLot:
    def __init__(self, ...):
        ...
        self._lock = threading.Lock()

    def park(self, vehicle):
        with self._lock:
            spot = self._chooser.choose(self._spots, vehicle)
            if spot is None:
                raise LotFull(...)
            spot.taken = True
            ...
```

Mention the trade-off: one lock serialises all entries, which is fine for a lot with a few gates. For huge scale, you could **lock per level** or per spot, or use an atomic "claim" (a compare-and-set that flips `taken` from False to True and fails if someone else got there first). Say which you'd start with: *"One lock first, measure, then refine."*

### The same pattern in a distributed setting

If the lot's state lives in a database rather than memory, the lock becomes a database transaction with `SELECT ... FOR UPDATE`, or an `UPDATE spots SET taken = true WHERE id = ? AND taken = false` and checking that one row changed. The idea is the same: **make the claim atomic.**

### A closing checklist

Before the buzzer, glance at the requirements list and tick:

- ✓ Main use cases covered, or named as next
- ✓ Failure case handled (lot full)
- ✓ Seams for the likely changes (pricing, spot choice)
- ✓ Abstractions you *didn't* build, named
- ✓ Concurrency risk named, with a fix
- ✓ One example traced

### The whole answer, in one minute

> "I start by asking who uses the system, the three main actions and what's out of scope, and write those down. I turn the actions into sentences and let the verbs suggest methods, putting each one on the object that owns the data it needs. I keep only nouns that remember data or make decisions: vehicle, spot, ticket, level, and a lot that coordinates. I put the rules a follow-up will change, pricing and spot choice, behind interfaces and say which other abstractions I'm deliberately not building. Then I write one full use case, parking, including the lot-full failure, trace a small example by hand, and finally answer the follow-up by pointing at the class that changes. I'd also flag the check-then-act race in `park` and guard it with a lock around the allocation."

### Reading the diagram

The chain is complete: `requirements`, `use cases`, `Core classes`, `Seams`, `code(one use case)`, `walk-through`. **The final picture adds no new box; the follow-up uses what exists.** Choose one follow-up from the list above and say which single box in the chain it touches.

### What an interviewer will push on

*"Two cars arrive at the same moment. What happens?"* "Two threads can both see the same spot as free and both take it, since check and act are separate steps. I'd put a lock around allocation in `park` so that choosing and marking is atomic. For higher throughput I'd lock per level or use an atomic claim of the spot."

*"What would you change with more time?"* "Add levels and availability, a `TicketNotFound` error, tests for pricing boundaries, and decide whether small vehicles may use larger spots."

> **New words**
> - **Race condition:** a bug where the outcome depends on the timing of concurrent operations.
> - **Check-then-act:** a pattern where a check and the action that depends on it can be separated by another thread.
> - **Atomic:** happening as one indivisible step.
> - **Lock (mutex):** a tool that lets only one thread run a section at a time.
> - **Compare-and-set:** an atomic update that only succeeds if the value is still what was expected.

### Check yourself

**1. Where is the race in `park`, and what two things can go wrong?**
Between choosing a spot and marking it taken, two threads can both choose the same spot, so two cars get one spot.

**2. Name two ways to fix it.**
A lock around the allocation, or an atomic claim of the spot such as compare-and-set.

**3. Why do most follow-ups hit only one class in this design?**
The likely changes were put behind interfaces, so a new rule is a new class and the lot is untouched.
