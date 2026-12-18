## 1
### What must it do

Picture the multi-storey car park at a mall in Pune on a Saturday evening. A car rolls up to the gate, a barrier lifts, a slip comes out of a machine, and the driver goes looking for a place. Hours later the driver returns to a pay machine, feeds in the slip, pays, and the exit barrier lifts. The whole system is a few simple promises: *let a car in if there's room, remember when it came, and charge it fairly when it leaves.*

The prompt "Design a parking lot" is famous because it looks easy and hides several decisions. Following the habit from the interview lesson, we **scope first**. The caption lists the agreed behaviour: *"Park a vehicle, issue a ticket, charge on exit, report free spots. Several levels and entrances; payments themselves are out of scope."*

### The requirements, written down

```
Actors: driver, entry gate, exit gate, (operator for reports)
Actions:
  1. park(vehicle)  → returns a ticket, or fails if there is no suitable spot
  2. exit(ticket)   → frees the spot, returns the amount to pay
  3. free_spots()   → how many are free, by size
Vehicles: motorbike, car, truck (three sizes)
Structure: several levels, several entrances and exits
Pricing: by time parked, by vehicle size
Out of scope: taking the payment (card or UPI processing), reservations, CCTV
Concurrency: two entrances may admit cars at the same moment
```

Each line saves you from a wrong build. If you assume one entrance, you will never see the race in step 5. If you forget vehicle sizes, "allocate a spot" becomes trivial and the interviewer's best follow-up disappears.

### Questions worth asking

- *Is the lot one building or a chain across cities?* (This decides step 6)
- *Can a small vehicle use a bigger spot if small ones are full?* (A real policy question)
- *Fixed pricing, or does it change on weekends?* (Decides whether pricing needs to be swappable)
- *What happens if the ticket is lost?* (A failure case you can mention later)
- *Do we need to show "level 2 full" on a board?* (Decides whether `free_spots` matters)

### The shape of what we'll build

Over seven steps the picture grows from three boxes to eight:

```
entrance → ParkingLot → exit
              ├─ Spot, Ticket     (step 2: nouns that earn a class)
              ├─ Allocator        (step 3: how a spot is chosen)
              ├─ Pricing          (step 4: how a bill is computed)
              └─ lock             (step 5: two gates, one spot)
```

Steps 6 and 7 stretch it, from one process to many, and from cars to motorbikes, chargers and reservations.

### Reading the diagram

Three boxes: `entrance`, `ParkingLot` and `exit`, with one arrow `gate>lot` from the entrance into the lot. **The lot is the coordinator everyone talks to.** The exit box is drawn but not yet connected: the ticket that will link them does not exist yet. Say which of the three actions (park, exit, free_spots) the entrance arrow represents.

### What an interviewer will push on

*"Design a parking lot."* "Before drawing anything I'd confirm the scope: vehicle sizes, several levels and gates, hourly pricing by size, a ticket issued on entry and charged on exit, payments themselves out of scope. I'd also ask whether two gates can admit cars at the same moment, because that decides the concurrency design."

*"What would you leave out?"* "Payment processing, reservations and cameras. I'd say so and offer to add reservations later, since it changes only the matching rule."

> **New words**
> - **Level / floor:** one storey of the car park.
> - **Spot (slot, bay):** one parking place of a particular size.
> - **Ticket:** a record of which vehicle took which spot and when.
> - **Entrance / exit gate:** the points where vehicles enter and leave.
> - **Scope:** what the design includes and excludes.

### Check yourself

**1. Name the three main actions.**
Park (get a ticket), exit (pay and free the spot) and report free spots.

**2. Why ask whether there are several entrances?**
Because simultaneous entries are what create the race condition the design must handle.

## 2
### The nouns that earn a class

From the use cases, list the nouns: *lot, level, spot, vehicle, driver, ticket, price, gate*. Apply the two-question test from the interview lesson: does it **remember data** or **make a decision**? The caption gives the survivors: *"A spot has a size and is free or taken. A ticket records the spot, the plate and the entry time. The lot coordinates."*

- **Driver, gate:** actors or devices that call the system. They are not classes in this design
- **Spot:** has an id, a size, and whether it is free. Keep
- **Ticket:** remembers the spot, the plate and the entry time. Keep
- **Vehicle:** a plate and a size. Keep, but tiny (often just a size and a string)
- **Level:** groups spots on one floor. Useful for reporting and "fill one level first"; keep as a light grouping
- **ParkingLot:** the coordinator that handles `park` and `exit`
- **Price:** a decision, not data. Becomes a rule object in step 4

### The code

```python
from dataclasses import dataclass
from enum import IntEnum
from datetime import datetime

class Size(IntEnum):
    MOTORBIKE = 1
    CAR = 2
    TRUCK = 3

@dataclass(frozen=True)
class Vehicle:
    plate: str
    size: Size

class Spot:
    def __init__(self, spot_id: str, level: int, size: Size):
        self.id = spot_id
        self.level = level
        self.size = size
        self.free = True

@dataclass(frozen=True)
class Ticket:
    id: int
    plate: str
    spot_id: str
    size: Size
    entered_at: datetime
```

Two design choices worth saying aloud:

- **`Ticket` is immutable** (`frozen=True`). It's a receipt. Nothing about when a car came should ever change after issue
- **The ticket stores `spot_id`, not the whole `Spot` object.** Then it can be written to a database row, printed as a barcode, or scanned back at the exit without carrying live objects around. The lot looks the spot up by id when needed

### The lot's skeleton

```python
class ParkingLot:
    def __init__(self, spots, allocator, pricing, clock=datetime.now):
        self._spots = {s.id: s for s in spots}
        self._allocator = allocator        # step 3
        self._pricing = pricing            # step 4
        self._clock = clock
        self._tickets: dict[int, Ticket] = {}
        self._next_id = 1
```

The lot **owns** the spots and the issued tickets, and delegates two decisions: *where to park* (allocator) and *what to charge* (pricing). Everything else is bookkeeping.

### A worked mini-example

A lot has three spots: `A1` (motorbike), `A2` (car), `A3` (truck). A car KA05 arrives at 10:00. It needs size CAR (2) or bigger; `A2` and `A3` qualify. Suppose we pick `A2`: mark it not free, issue `Ticket(id=1, plate="KA05", spot_id="A2", size=CAR, entered_at=10:00)`. Free spots now: motorbike 1, car 0, truck 1 (using exact sizes). The ticket is the only thing the driver carries; everything else lives in the lot.

### "Level" without over-building

A common mistake is a `Level` class with its own methods and a nested loop through levels and spots. In this design a level is just a **number on a spot**. Group by it only when reporting ("level 2: 14 free"). If a follow-up needs per-level rules (a valet-only level), then promote it to a class. That is the "don't build the abstraction until it's needed" rule again.

### Relationships

```
ParkingLot  has many  Spot            (looked up by id)
ParkingLot  issued    Ticket          (kept until exit)
Ticket      refers to Spot by id, and to the vehicle by plate
```

### Reading the diagram

Five boxes: `entrance`, `ParkingLot`, `spots by size`, `Ticket(time, spot)` and `exit`. The arrows: `gate>lot`, then from the lot to the tickets (`lot>ticket`) and to the spots (`lot>spots`), and from the exit to the ticket (`exit>ticket`). **The exit reads the ticket, not the car.** That's why the ticket carries everything needed to finish the job. The `changes` line says `+ Spot, Ticket, ParkingLot`. Say what the exit gate must scan to know which spot to free.

### What an interviewer will push on

*"Which classes would you create?"* "Spot, Ticket, ParkingLot, and a tiny Vehicle. Spot knows its size and whether it's taken; Ticket records plate, spot id and entry time and is immutable; the lot coordinates. People and gates are callers, not classes, and pricing and allocation become pluggable rules."

*"Why store a spot id in the ticket instead of the Spot?"* "So the ticket is a plain record I can persist or encode as a barcode. The lot resolves the id when needed."

> **New words**
> - **Immutable:** can't change after creation.
> - **Coordinator:** the object that combines the others to carry out an action.
> - **Dataclass:** a Python class declared to hold fields.
> - **Enum:** a fixed set of named values, like the three sizes.

### Check yourself

**1. Which two nouns do you delete from the candidate list, and why?**
Driver and gate: they are callers outside the system, not objects that hold data or make decisions.

**2. Why does a ticket hold `spot_id` rather than a `Spot`?**
So it can be stored or printed as a plain record and looked up when needed.

## 3
### Allocate: a policy of its own

When a car arrives, *which* spot does it get? The caption: *"Nearest to the entrance, smallest fitting size, or filling one level first are all reasonable, so the choice lives behind one method."* There is no single right answer. A mall wants cars near the lift; a long-stay airport lot wants to pack one level before opening another so lights stay off upstairs. That's a **policy**, and policies change, so give it its own interface:

```python
from abc import ABC, abstractmethod

class Allocator(ABC):
    @abstractmethod
    def take(self, vehicle: Vehicle) -> "Spot | None":
        """Reserve and return a spot, or None if nothing fits."""
```

Note the verb: **`take`**, not `find`. It both chooses *and* marks the spot as taken. Why that matters is the whole subject of step 5.

### The performance callout

*"Keep a free set per size so allocation does not scan every spot."* The naive version scans all spots:

```python
for spot in spots:                 # O(number of spots) on every arrival
    if spot.free and spot.size >= vehicle.size: ...
```

With 5,000 spots, that is up to 5,000 checks per car, repeated at every gate all day. Better: keep, for each size, a collection of **free** spots, and take from it directly.

```python
class SmallestFit(Allocator):
    def __init__(self, spots):
        self._free = {size: set() for size in Size}       # size → ids of free spots
        for s in spots:
            self._free[s.size].add(s.id)
        self._by_id = {s.id: s for s in spots}

    def take(self, vehicle):
        for size in Size:                                 # 1, 2, 3 in order
            if size < vehicle.size:
                continue                                  # too small
            if self._free[size]:
                spot_id = self._free[size].pop()          # O(1): choose and remove
                spot = self._by_id[spot_id]
                spot.free = False
                return spot
        return None

    def release(self, spot):
        spot.free = True
        self._free[spot.size].add(spot.id)
```

**How it works:** for a car (size 2), skip the motorbike set, try the car set; if it's empty, try the truck set. Each step is a set lookup, **O(1) per size**, and there are only three sizes. "Smallest fitting size" falls out of iterating sizes in ascending order, which wastes the least capacity.

### Trace: why smallest-fit

```
Free: motorbike {M1}, car {C1}, truck {T1}.
Car arrives → takes C1.            (smallest that fits)
Another car arrives → car set empty; truck set has T1 → takes T1.
A truck arrives → nothing left → None → "lot full" for trucks.
```

If the first car had taken the truck spot, the truck would be turned away even though a car spot sat empty. Smallest-fit **keeps big spots for big vehicles** as long as possible. (It is not optimal in every case, but it is a good, simple greedy rule.)

### Other policies, same interface

| Policy | How `take` chooses |
|---|---|
| **Smallest fit** (above) | Lowest size that fits |
| **Nearest to entrance** | Each size's free spots in a heap ordered by distance from the gate |
| **Fill one level first** | Prefer the level with fewest free spots |
| **Spread evenly** | Prefer the level with most free spots |
| **EV-first for electric vehicles** | Look in the charger set for EVs |

Nearest-to-entrance can use a **min-heap per size** keyed by distance, giving O(log n) take and release. Say the complexity out loud: it's the kind of detail interviewers listen for.

### Data-structure choice: set vs heap vs list

- **Set:** O(1) add, remove and "pick any", but no ordering. Good when any fitting spot will do
- **Heap:** O(log n) with a *best* element on top, good for "nearest"
- **List scan:** O(n), simplest, fine for a small lot of a few dozen spots. Say so; don't over-build for a toy

### Where the allocator sits

```python
spot = self._allocator.take(vehicle)         # choose AND reserve in one call
if spot is None:
    raise LotFull(...)
```

The lot doesn't know whether it's smallest-fit or nearest-first. Swap the allocator when the airport wants a different rule, and the lot is unchanged.

### Reading the diagram

A new box, `Allocator`, sits between the lot and the spots: `lot>alloc` then `alloc>spots`. **The lot no longer touches spots to find one; it asks the allocator.** The `lot>spots` arrow remains for releasing. Say which of the two arrows is used when a car leaves.

### What an interviewer will push on

*"How do you choose a spot efficiently?"* "I keep a set of free spots per size, so taking one is O(1) per size instead of scanning all spots. Iterating sizes from smallest upward gives smallest-fit. For nearest-to-gate I'd keep a heap per size ordered by distance."

*"Why put allocation behind an interface?"* "Because the rule is the part customers disagree on and change often: nearest, fill-a-level-first, or reserve spots for EVs. A new rule is a new class and the lot is unchanged."

> **New words**
> - **Policy:** a swappable decision rule.
> - **Smallest fit:** choose the smallest spot size that still fits.
> - **Min-heap:** a structure that always gives the smallest item first, in O(log n).
> - **O(1):** constant time, independent of how many spots exist.
> - **Greedy:** choosing the best-looking option at each step.

### Check yourself

**1. Why is the method named `take` and not `find`?**
It both chooses and reserves the spot in one call, which matters for avoiding a race.

**2. What makes smallest-fit cheap with a set per size?**
Only three sizes exist, each lookup and removal from a set is O(1).

## 4
### Price: compute at exit

At the exit, the driver wants to know the bill. The caption: *"Hourly, daily cap and weekend rates are another interchangeable rule. It reads the ticket and returns an amount in integer cents."* Pricing is our second policy, so it too gets an interface:

```python
class Pricing(ABC):
    @abstractmethod
    def amount(self, ticket: Ticket, exited_at: datetime) -> int:
        """Return the fee in the smallest currency unit (paise or cents)."""
```

### Hourly pricing, carefully

```python
from math import ceil

class HourlyPricing(Pricing):
    RATE_PER_HOUR = {Size.MOTORBIKE: 1000, Size.CAR: 2000, Size.TRUCK: 4000}   # paise

    def amount(self, ticket, exited_at):
        seconds = (exited_at - ticket.entered_at).total_seconds()
        hours = max(1, ceil(seconds / 3600))              # minimum one hour, round up
        return self.RATE_PER_HOUR[ticket.size] * hours
```

Walk through: a car entered at 10:00 and leaves at 11:30. `seconds = 5400`. `5400 / 3600 = 1.5`, `ceil → 2`. `2 × 2000 = 4000` paise = ₹40. A car that stays 5 minutes still pays one hour (`max(1, 1)`), as most lots charge.

### Why integers (paise or cents)

The callout in the vending lesson says it too: money as floating point is a trap. In Python, `0.1 + 0.2 = 0.30000000000000004`. A bill that is a fraction of a paisa off will fail an audit, or show "₹40.0000001" on the display. **Store money as integers in the smallest unit** (paise, cents), and format to rupees only when showing. Never use `float` for money.

### More rules, same interface

```python
class DailyCapPricing(Pricing):
    """Hourly, but a full day never costs more than the daily cap."""
    def __init__(self, base: Pricing, cap_per_day: dict):
        self._base, self._cap = base, cap_per_day

    def amount(self, ticket, exited_at):
        stayed = exited_at - ticket.entered_at
        full_days, rest = divmod(stayed.total_seconds(), 86400)
        cap = self._cap[ticket.size]
        rest_fee = self._base.amount(ticket, ticket.entered_at + timedelta(seconds=rest))
        return int(full_days) * cap + min(rest_fee, cap)
```

```python
class WeekendSurcharge(Pricing):
    def __init__(self, base: Pricing, percent=25):
        self._base, self._percent = base, percent
    def amount(self, ticket, exited_at):
        fee = self._base.amount(ticket, exited_at)
        if ticket.entered_at.weekday() >= 5:               # Saturday or Sunday
            fee = fee * (100 + self._percent) // 100
        return fee
```

`WeekendSurcharge` **wraps** another pricing (a decorator from the structural lesson): it asks the base for the fee and adds its own twist. You can stack them: `WeekendSurcharge(DailyCapPricing(HourlyPricing(), caps))`. New rule, new wrapper, no edits to the old ones.

### Trace

```
Car, entered Saturday 10:00, leaves Saturday 12:10.
HourlyPricing: 2h10m → ceil(2.17) = 3 hours → 3 × 2000 = 6000 paise.
WeekendSurcharge(25%): 6000 × 125 // 100 = 7500 paise = ₹75.
```

Note `//` (integer division) keeps the result an integer; the surcharge rounds down at most one paisa.

### Edge cases to mention

- **Daylight saving or clock changes:** store times in UTC, convert only for display
- **Lost ticket:** a flat maximum fee, a separate path (step 7)
- **Free grace period:** the first 10 minutes free is one more pricing wrapper
- **Rounding rule:** "round up to the next hour" versus "per 15 minutes" is a requirement to clarify

### Who reads what

Pricing reads **only the ticket and the exit time**: it doesn't touch the lot or the spots. That keeps it a pure function, easy to unit test with a table of inputs and expected outputs:

```python
@pytest.mark.parametrize("minutes,expected", [(5, 2000), (60, 2000), (61, 4000), (150, 6000)])
def test_car_hourly(minutes, expected):
    t = Ticket(1, "KA05", "A2", Size.CAR, datetime(2026, 1, 5, 10, 0))
    assert HourlyPricing().amount(t, t.entered_at + timedelta(minutes=minutes)) == expected
```

### Reading the diagram

A `Pricing` box joins, with an arrow from the ticket (`ticket>price`): **pricing reads the ticket**, as the caption says. The lot invokes it at exit. Say why there's no arrow from pricing to the spots.

### What an interviewer will push on

*"Why integer cents?"* "Floating point can't represent most decimal fractions exactly, so sums drift. Integers in the smallest unit are exact; I convert to a display format at the edge."

*"How do you support weekend and cap rules?"* "Pricing is an interface. The base hourly rule is one class; the cap and the weekend surcharge are wrappers around another pricing, so rules combine and a new one is a new class."

> **New words**
> - **Smallest currency unit:** paise or cents; integer amounts of it.
> - **Ceiling:** rounding up.
> - **Surcharge:** an extra percentage added to a fee.
> - **Pure function:** output depends only on inputs, with no side effects.
> - **Grace period:** a short time during which no fee applies.

### Check yourself

**1. A car parks 61 minutes at ₹20 an hour. What is the fee?**
`ceil(61/60) = 2` hours, so ₹40 (4,000 paise).

**2. Why make weekend pricing a wrapper around another pricing?**
So rules stack without editing existing classes.

## 5
### Race: two gates, one spot

Now the danger the whole prompt exists to test. Two cars arrive at two different gates at the same moment, and only **one** car-sized spot is left, `A2`. The caption: *"Choosing a free spot and marking it taken are two steps. Without a lock both gates can pick the same one."*

### The buggy version

```python
def park(self, vehicle):
    spot = self._allocator.find(vehicle)       # step 1: look for a free spot
    if spot is None:
        raise LotFull()
    spot.free = False                          # step 2: mark it taken
    return self._issue_ticket(vehicle, spot)
```

Each step is fine alone. Together they're a **check-then-act** race. Interleave two threads, G1 and G2, on a single remaining spot:

```
time  G1 (car KA01)                       G2 (car KA02)
 1    find() → sees A2 free
 2                                         find() → sees A2 free      (G1 hasn't marked yet)
 3    A2.free = False
 4                                         A2.free = False            (overwrites, no error)
 5    ticket 1 for A2                      ticket 2 for A2
```

Both cars hold a valid ticket for the **same** physical spot. Nothing crashed, nothing logged: a silent bug that shows up as two cars nose to nose, or an angry customer. Because it depends on exact timing, it may pass a thousand tests and fail on a busy Saturday.

### The callout: the longer version is the same bug

*"Checking free() first and then parking is the same bug in a longer form."* Code like this tempts people:

```python
if lot.has_free_spot(vehicle.size):      # check
    lot.park(vehicle)                    # act (another thread may have taken it in between)
```

Even if `park` itself is locked, the **check outside the lock** is stale the moment it's done. The fix isn't "lock each method"; it's *make the decision and the claim one indivisible step.*

### Fix 1: one lock around allocation

```python
import threading

class ParkingLot:
    def __init__(self, ...):
        ...
        self._lock = threading.Lock()

    def park(self, vehicle):
        with self._lock:                          # only one thread inside at a time
            spot = self._allocator.take(vehicle)  # choose AND mark in one call
            if spot is None:
                raise LotFull()
            ticket = self._issue_ticket(vehicle, spot)
        return ticket

    def exit(self, ticket_id):
        with self._lock:
            ticket = self._tickets.pop(ticket_id)
            self._allocator.release(self._spots[ticket.spot_id])
        return self._pricing.amount(ticket, self._clock())
```

Now G2 waits while G1 chooses and claims, then finds A2 gone and gets `LotFull`. Notice two things:

- `take` combines choose and mark, which is why step 3 insisted on that verb
- `exit` also takes the lock, because it **modifies the same free sets**. A race between `take` and `release` is as real as between two `take`s
- The price is computed **outside** the lock, since it only reads the ticket (a local value); keep critical sections small

### Fix 2: finer locks, or atomic claim

A single lock serialises every entry. For a lot with 3 gates that's fine: each `park` takes microseconds. If it becomes a bottleneck:

- **Lock per size:** a car's allocation locks only the car set, so a motorbike doesn't wait
- **Lock per level:** separate pools per level
- **Atomic claim:** each spot has a flag you flip with compare-and-set; if the flip fails, try another candidate

Say: *"I'd start with one lock because it's correct and simple, measure, then refine."*

### How to test a race

Races don't show in single-threaded tests. Write a stress test:

```python
def test_no_double_booking():
    lot = make_lot(car_spots=1)
    results = []
    def arrive(plate):
        try:
            results.append(lot.park(Vehicle(plate, Size.CAR)))
        except LotFull:
            results.append(None)
    threads = [threading.Thread(target=arrive, args=(f"KA{i}",)) for i in range(50)]
    [t.start() for t in threads]; [t.join() for t in threads]
    assert sum(r is not None for r in results) == 1      # exactly one winner
```

Run it many times; without the lock it will occasionally fail.

### Reading the diagram

The picture is unchanged from step 4: `entrance`, `ParkingLot`, `Allocator`, `Pricing`, spots, ticket and exit. **The lock isn't a box; it's a rule about the arrows** `lot>alloc` and `alloc>spots`, which must happen as one step. Point at those two arrows and say what would be allowed to happen between them without the lock.

### What an interviewer will push on

*"Two cars arrive at once. What goes wrong?"* "The lot checks for a free spot and then marks it taken. Two threads can both see the same spot free and both claim it, producing two tickets for one spot. I make choosing and claiming one atomic step under a lock, and release goes under the same lock."

*"Why not check `has_free_spot()` first and then park?"* "The answer is stale as soon as it's returned, since another thread may take the spot. The check and the claim must happen together."

*"How would you scale it?"* "Start with one lock. If measured contention is a problem, lock per size or per level, or claim spots with an atomic compare-and-set."

> **New words**
> - **Race condition:** a bug that depends on timing between threads.
> - **Check-then-act:** testing a condition and acting on it as separate steps.
> - **Critical section:** code that only one thread may run at a time.
> - **Mutex / lock:** a tool that enforces one thread at a time.
> - **Contention:** threads waiting for the same lock.
> - **Compare-and-set:** an atomic update that succeeds only if the value is unchanged.

### Check yourself

**1. What is the race in the buggy `park`?**
Two threads both find the same spot free and both mark it taken.

**2. Why does `exit` also need the lock?**
It changes the same free sets that `take` reads, so the two could interleave.

## 6
### Scale: from one process to many

A lock works because every gate shares **one process and one memory**. The caption: *"One lot in one process needs a mutex. A chain with a central service needs a conditional update so only one request wins."* What if the chain, say a company with 200 lots across India, runs this as a **service** with several server instances behind a load balancer, and spot status lives in a **database**?

### Why the in-memory lock stops working

A `threading.Lock` exists only inside one process. If server A and server B each handle a request for the last spot at once, they have **separate locks that don't know about each other**:

```
Server A (lock A)                    Server B (lock B)
 read spot A2 free (from DB)          read spot A2 free (from DB)
 write A2 taken                       write A2 taken
```

Both locks were honoured; the race is back. The lock must be somewhere both servers see: the **database**.

### The fix: a conditional update

Instead of "read, then write", ask the database to do the **check and the claim in one statement**:

```sql
UPDATE spots
   SET free = false, held_by = :ticket_id
 WHERE id = :spot_id
   AND free = true;
```

The database applies this atomically for one row. It reports **how many rows changed**:

- `1` row: *you won the spot*
- `0` rows: someone else got there first, so try another candidate or report full

```python
def try_claim(db, spot_id, ticket_id) -> bool:
    n = db.execute(
        "UPDATE spots SET free = false, held_by = %s WHERE id = %s AND free = true",
        (ticket_id, spot_id)).rowcount
    return n == 1
```

This is **optimistic**: no explicit lock is held; the `WHERE free = true` is the check, fused with the update. It is the SQL form of compare-and-set. Many servers can run it at once and exactly one wins each spot.

### Choosing which spot to attempt

If all servers pick the *same* first candidate, they collide constantly, and losers retry. Reduce this with:

- **Random pick** among the free ones (spreads collisions)
- **Per-gate affinity:** each entrance prefers spots near itself
- **`SELECT ... FOR UPDATE SKIP LOCKED`:** the database hands each caller a *different* free row and skips rows others are already claiming (supported in PostgreSQL and MySQL 8)

```sql
SELECT id FROM spots
 WHERE free = true AND size >= :size
 ORDER BY size, distance
 LIMIT 1
 FOR UPDATE SKIP LOCKED;
```

Inside a transaction, follow it with the `UPDATE`. Each concurrent transaction gets a different row, with no collisions and no waiting.

### Issuing unique ticket numbers

In memory we used a counter. With many servers, use a database sequence, a UUID or a (lot id, sequence) pair, never a counter in each server's memory, which would duplicate numbers.

### What stays local

Each lot is an independent unit: a car in Pune competes only for Pune spots. So **partition by lot**: route all requests for lot 17 to the same database shard or the same server instance. Then even the in-process lock is enough for that lot, which is simpler than distributed coordination. Tell the interviewer: *"The cheapest correct scale-out is to make one owner per lot."*

### Failure modes in a distributed setup

- **Server crashes after claiming, before issuing the ticket:** the spot is marked taken with no ticket. Give the claim an expiry (`held_until`) and sweep stale claims
- **Duplicate requests** (a gate retries a timed-out call): use an idempotency key (the gate's request id) so a retry returns the same ticket instead of a second spot
- **Network partitions:** a gate that can't reach the service needs a degraded mode, perhaps issuing local offline tickets and reconciling later

### Summary of the progression

```
 setting                       │ mechanism
───────────────────────────────┼───────────────────────────────────
 one process, threads          │ mutex around choose + claim
 several processes, one DB     │ conditional UPDATE (or SKIP LOCKED)
 many lots across the country  │ partition by lot; one owner each
```

### Reading the diagram

The picture is the same as before, but now read the `lot>spots` arrow as **a write to a shared database** rather than to local memory. **The arrow that was protected by a mutex is now protected by the `WHERE free = true` in the update.** Say what the result of that update tells the caller.

### What an interviewer will push on

*"Now it's a chain with many servers. How do you prevent double booking?"* "An in-process lock doesn't span servers. I'd let the database arbitrate: claim a spot with an `UPDATE ... WHERE free = true` and check that exactly one row changed, or use `SELECT ... FOR UPDATE SKIP LOCKED` so each transaction gets a different row. Better still, partition by lot so one owner serves each lot."

*"What if a server dies after claiming?"* "Claims carry an expiry and a sweeper releases stale ones. Retried requests carry an idempotency key so they return the original ticket."

> **New words**
> - **Conditional update:** a write that only applies if a condition still holds.
> - **Optimistic:** assume no conflict, detect it afterward.
> - **`SKIP LOCKED`:** a database option to skip rows other transactions have locked.
> - **Partitioning (sharding):** splitting data or load by a key, such as lot id.
> - **Idempotency key:** a token that makes a retried request safe.
> - **Expiry (lease):** a time limit after which a claim is void.

### Check yourself

**1. Why doesn't a Python lock protect two servers?**
Each server has its own lock in its own memory, so they don't exclude each other.

**2. What does "0 rows updated" mean in the conditional update?**
Someone else claimed the spot first, so try another.

## 7
### Extend: follow-ups

The interviewer now throws variations. The caption: *"Motorcycles, chargers and reservations change the matching rule and add fields; the gate-to-ticket flow stays."* Our structure was built to make exactly these cheap. Walk through each, naming the class that changes.

### Motorcycles (more sizes)

Already included as `Size.MOTORBIKE`. If they want *several motorbikes per car spot*, add a **capacity** to `Spot` (a car spot holds up to 4 bikes), and the allocator checks `spot.used < spot.capacity`. Change: `Spot` and `Allocator`. The gate flow, tickets and pricing stay.

### Electric-vehicle chargers

Add `needs_charger: bool` to `Vehicle` and `has_charger: bool` to `Spot`. The allocator keeps a separate free set for charger spots and uses it when `vehicle.needs_charger`. Pricing may add a per-kWh charge as a **wrapper**:

```python
class ChargingFee(Pricing):
    def __init__(self, base, rate_per_kwh): ...
    def amount(self, ticket, exited_at): return base_fee + kwh_used(ticket) * rate
```

Change: `Vehicle`, `Spot`, the allocator, and one pricing wrapper.

### Reservations

A customer books a spot for 6–8 pm tomorrow. Now a spot isn't just "free or taken": it has **time windows**. Options:

- A `Reservation(spot_id, from, to, plate)` record; the allocator treats a spot as unavailable if a reservation overlaps *now*
- Hold a few spots as a reserved pool, and release them after a no-show timeout (say 15 minutes)

The overlap check is an **interval-overlap** problem: two bookings clash if `a.start < b.end and b.start < a.end`. Change: a new `Reservation` class and a new allocator that consults it. The park/exit flow remains.

### Different pricing

Weekends, peak hours, monthly passes, first 15 minutes free: new `Pricing` classes or wrappers, as in step 4. No change to the lot.

### Multiple levels with a display board

A `free_by_level()` query on the allocator gives the board its numbers. Because the free sets already exist, the count is `len(free[size])` per level (keep sets per `(level, size)` if the board needs it).

### The callout: raise the failure questions yourself

*"Offer the failure questions yourself: lost ticket, power cut mid-exit, a spot sensor that disagrees with the database."* Interviewers love a candidate who volunteers these:

- **Lost ticket:** look up by plate (a camera or manual entry); if not found, charge a flat maximum fee. A separate path in the exit logic, with an audit record of who authorised it
- **Power cut mid-exit:** the driver paid and the barrier didn't lift. Persist the payment and the "exit started" state *before* actuating the barrier; on restart, a reconciliation step lifts it or refunds. This is the "persist before you act" rule from the vending lesson
- **A spot sensor disagrees with the database** (the sensor says occupied, the database says free): decide which is the source of truth. Usually the database is for billing, the sensor is for a "check this spot" alert. Mark the spot *suspect*, exclude it from allocation, and notify an attendant
- **Clock drift between gates:** use one time source; store UTC
- **A car enters and leaves without a ticket (tailgating):** a boundary of the software, handled by hardware and process

### A tidy summary of the final design

```
ParkingLot  (coordinator; lock or conditional-update for claims)
 ├─ Allocator   (take / release; strategy: smallest fit, nearest, level-first)
 ├─ Pricing     (amount(ticket, exit_time); wrappers: cap, weekend, charging)
 ├─ Spot        (id, level, size, free)
 └─ Ticket      (id, plate, spot_id, size, entered_at)  — immutable
```

### The whole answer, in one minute

> "I scope first: park, exit and report free spots, several sizes, levels and gates, pricing by size and time, payments out of scope. The classes are Spot, an immutable Ticket with the entry time and spot id, and a ParkingLot that coordinates, with two policies behind interfaces: an Allocator that keeps a free set per size so smallest-fit is O(1), and a Pricing rule that reads the ticket and returns integer paise, with wrappers for caps and weekends. The key hazard is two gates choosing the same spot, since choosing and claiming are two steps, so `take` does both under one lock, and `exit` uses the same lock. Across several servers I'd use a conditional UPDATE or SKIP LOCKED in the database, or partition by lot. Chargers, motorbikes and reservations change the matching rule and add fields; the gate-to-ticket flow stays. And I'd volunteer the failure cases: lost tickets, power loss mid-exit, and sensors that disagree with the database."

### Reading the diagram

The final picture is the complete design: `entrance` to the lot, which uses `Allocator`, `Pricing`, `spots by size` and the ticket, with the `exit` reading the ticket. **A follow-up usually lands on one box**, such as the allocator for chargers or a new wrapper for pricing, and leaves the gate-to-ticket arrows untouched. Pick a follow-up and name the one box that changes.

### What an interviewer will push on

*"How would you add EV charging?"* "A flag on vehicle and spot, a separate free set for charger spots in the allocator, and a pricing wrapper for energy used. The park-and-exit flow is unchanged."

*"What about reservations?"* "A Reservation record with a time window, an overlap check, and an allocator that treats reserved spots as unavailable, with a no-show timeout to release them."

*"What failure cases would you raise?"* "A lost ticket, power loss mid-exit where I persist state before moving the barrier, and a sensor that disagrees with the database, handled by marking the spot suspect and alerting an attendant."

> **New words**
> - **Interval overlap:** two time ranges clash when each starts before the other ends.
> - **Reconciliation:** comparing records after a failure to fix differences.
> - **Source of truth:** the one record trusted when two disagree.
> - **Audit record:** a log entry of who did what and why.
> - **No-show timeout:** releasing a reservation if the customer doesn't arrive.

### Check yourself

**1. Which classes change to support EV chargers?**
Vehicle, Spot, the allocator, plus a pricing wrapper; the gate-to-ticket flow stays.

**2. Why persist the "exit started" state before lifting the barrier?**
If power fails mid-exit, recovery can see what was paid and either lift the barrier or refund.

**3. State the overlap test for two reservations.**
They clash when `a.start < b.end and b.start < a.end`.
