---
title: "Exercise: a parking lot"
level: intermediate
minutes: 13
summary: "The classic. Four classes, two exchangeable rules, and one second in which two gates want the same spot."
outcomes:
  - Lead the task from the agreement to working code
  - Separate the choice of a spot and the price as rules
  - Explain the race between two gates and close it
  - Answer follow-up questions by naming the class that changes
key_points:
  - The lot coordinates. Spot, ticket and rules hold the details.
  - Choice of spot and price will change, so both sit behind an interface.
  - Finding and taking a spot is one step, or two cars get the same one.
  - The ticket remembers the arrival. The price is calculated only when leaving.
references:
  - {kind: article, title: "Parking Lot Low Level Design", url: "https://www.hellointerview.com/learn/low-level-design/problem-breakdowns/parking-lot", source: Hello Interview, minutes: 25, why: "The same task from an interviewer's point of view, with what's expected at which level."}
  - {kind: docs, title: "PostgreSQL: Explicit Locking", url: "https://www.postgresql.org/docs/current/explicit-locking.html", source: PostgreSQL, minutes: 15, why: "What helps when the state isn't in one program's memory but in a database."}
  - {kind: code, title: "awesome-low-level-design", url: "https://github.com/ashishps1/awesome-low-level-design", source: Ashish Pratap Singh, minutes: 15, why: "Contains a solution for comparison in several languages."}
interview:
  - q: Two cars arrive at two gates at the same moment, and one spot is free. What happens in your design?
    level: intermediate
    a: "In a single program, I hold a lock around looking for and marking the spot, so the second one sees it as taken and gets LotFull. If several servers work on one database, a lock in memory isn't enough. Then I use a conditional update, set taken where the id matches and taken is false, and look at the number of rows changed. If it's zero, somebody else was faster, and I look for the next one."
  - q: How would you extend it for electric cars with chargers?
    level: intermediate
    a: "The spot gets a field has_charger, and the vehicle says whether it needs one. That only affects the choice of the spot. I'd make sure that cars without a need get spots with a charger last, otherwise they're blocked. If electricity is charged for, that's a second price rule that's added up with the first. park and leave stay as they are."
---
Saturday evening at a mall in Pune. A car drives up, the barrier lifts, a ticket comes out. Hours later: ticket in, pay, barrier up.

The system makes three promises: **let in whoever fits. Remember when they came. Charge the right amount.** Let's build it.

## Agree

```text
In:   park (ticket or "full") · leave (amount, spot free) · how many are free?
      three sizes, several levels, several gates
Out:  reservations, licence plate cameras, payment itself
```

"Several gates" sounds like a trifle. **It's the most important word in the task.**

## Four things and two rules

:::diagram
title: Who does what?
nodes:
  l: service 5,1.5 ParkingLot
  s: db 0,0 Spot | level, size, free?
  t: doc 0,3 Ticket | plate, spot, since
  a: tool 10.4,0 Allocator | which spot?
  p: tool 10.4,3 Pricing | how much?
links: ["l -> s", "l -> t", "l -> a: asks", "l -> p: asks"]
hot: [a, p]
caption: "On the left what remembers something. On the right what decides something, and will change."
:::

:::sort
prompt: What do you do with these nouns?
buckets: [Class, Field or parameter, Leave out]
items:
  - {text: "Ticket", into: Class, why: "Connects vehicle, spot and time."}
  - {text: "Level", into: Field or parameter, why: "A number on the spot is enough, until a level can do something itself, such as being closed."}
  - {text: "Vehicle", into: Field or parameter, why: "Plate and size. A class hierarchy Car, Truck, Motorbike without different behaviour helps nobody."}
  - {text: "Barrier", into: Leave out, why: "Hardware that calls our two methods."}
:::

The third point is the most frequent mistake in this task: five vehicle classes that all do nothing.

## The rules

Which spot does a car get? A mall wants short distances. An airport fills level by level so that the lights stay off upstairs. **There isn't one right answer, so it's a rule.**

```python
class SmallestFit:
    """Smallest suitable spot, then the lowest level."""
    def choose(self, free, size):
        fits = [s for s in free if s.size >= size]
        return min(fits, key=lambda s: (s.size, s.level), default=None)

class Hourly:
    def __init__(self, rate, daily_cap): self._rate, self._cap = rate, daily_cap
    def amount(self, ticket, now):
        minutes = (now - ticket.since).total_seconds() / 60
        hours = max(1, math.ceil(minutes / 60))
        days, rest = divmod(hours, 24)
        return days * self._cap + min(rest * self._rate, self._cap)
```

With ₹40 an hour and a cap of ₹300 a day: 2 h 10 min → 3 hours → **₹120**. 26 hours → one day + 2 hours → **₹380**.

:::quiz
questions:
  - q: "Why is the price calculated only when leaving and not saved on the ticket?"
    options: ["Because the duration is only known then, and the ticket already has everything needed for it", "To save memory", "Because prices are secret", "Because the ticket is unchangeable"]
    answer: 1
    why: "What you should note on it, though, is the **tariff that applied on arrival**, if prices can change during the day."
  - q: "Why does SmallestFit give a motorbike the smallest suitable spot and not the nearest?"
    options: ["It's faster", "Motorbikes are slower", "So that large spots stay free for those who only fit there", "By chance"]
    answer: 3
    why: "A motorbike in the only truck spot doesn't bother anyone, until the truck arrives."
:::

## Two gates, one spot

One car spot is still free. At gate 1 and gate 2 a car arrives in the same millisecond.

:::slides
title: The most expensive millisecond
nodes:
  g1: client 0,0 Gate 1
  g2: client 0,3 Gate 2
  s: db 7,1.5 Spot A2
frames:
  - title: "Both look"
    text: "Gate 1: \"Is A2 free?\" Yes. Gate 2: \"Is A2 free?\" Yes. **Both are right.**"
    links: ["g1 ~> s: free?", "g2 ~> s: free?"]
    hot: [g1, g2]
  - title: "Both take"
    text: "Gate 1 marks A2. Gate 2 marks A2. Two tickets, one spot, and upstairs two drivers face each other."
    links: ["g1 ~> s: taken", "g2 ~> s: taken"]
    hot: [s]
  - title: "Looking and taking is one step"
    text: "Gate 1 gets the lock, looks **and** marks, gives it back. Only then does gate 2 look and see: taken."
    links: ["g1 ~> s: lock, look, take", "g2 ..> s: waiting"]
    hot: [g1]
:::

```python
class ParkingLot:
    def __init__(self, spots, allocator, pricing):
        self._free = set(spots)
        self._open = {}                       # plate -> ticket
        self._allocator, self._pricing = allocator, pricing
        self._lock = threading.Lock()

    def park(self, plate, size, now):
        with self._lock:                      # looking AND taking
            if plate in self._open:
                raise AlreadyParked(plate)
            spot = self._allocator.choose(self._free, size)
            if spot is None:
                raise LotFull()
            self._free.remove(spot)
            ticket = self._open[plate] = Ticket(plate, spot, now)
        return ticket

    def leave(self, ticket, now):
        amount = self._pricing.amount(ticket, now)
        with self._lock:
            if self._open.pop(ticket.plate, None) is None:
                raise TicketUsed(ticket.plate)
            self._free.add(ticket.spot)
        return amount
```

`leave` has a trap too: if someone puts in the same ticket twice, the spot mustn't become free twice. In the meantime somebody else may be standing there.

:::compare
title: And if it's no longer one program?
tabs:
  - label: One program
    text: |
      A lock in memory is enough. Looking takes microseconds, so nobody waits noticeably.
  - label: Several servers, one database
    text: |
      The lock of one server means nothing to the other. The database has to decide:

      ```sql
      UPDATE spots SET taken = true
      WHERE id = 'A2' AND taken = false;
      ```
      **1 row changed:** yours. **0 rows:** somebody was faster, take the next one.
  - label: What doesn't work
    text: |
      First `SELECT`, then `UPDATE` without a condition. That's the same mistake as with the gates, only rarer and harder to find.
:::

## "And now also…"

:::cards
title: Follow-up questions and where they go
items:
  - {front: "Chargers for electric cars", back: "A field on `Spot`, and `Allocator` prefers it for whoever needs it. The rest stays."}
  - {front: "At weekends it costs double", back: "A new `Pricing` class, or a wrapper around `Hourly`."}
  - {front: "Show how many are free per level", back: "Keep a counter for each level and change it under the same lock. Don't count through all of them each time."}
  - {front: "Lost ticket", back: "Look it up by plate, that's why `_open` has this key. Without a plate: the daily rate."}
  - {front: "Reservations", back: "**The first real change.** A spot now has three states (free, reserved until, taken), and reservations expire. Say that this one is bigger."}
:::

:::video
youtube_id: tVRyb4HaHgw
title: "Parking Lot Design | Grokking The Object Oriented Design Interview Question"
channel: Think Software
minutes: 27
why: "Goes through it at the whiteboard. Compare which classes you wouldn't need."
:::

:::think
prompt: |
  A bicycle garage at a station: 2,000 places, all the same size, and annual pass holders have a fixed place. Which parts of this design do you keep, which fall away, and what's new?
answer: |
  **Keep:** ticket, the lock around looking and taking, the price rule.

  **Falls away:** sizes and the complicated choice. With identical places a queue of free ones is enough: take one from the front, put it back at the end. No searching.

  **New:** fixed places. These never get into the queue of free ones. The pass holder comes with a card, and the place is found through it. So there are **two ways in**: `park()` for day guests and `enter(pass)` for pass holders. The second changes nothing about free places, it just notes "is there".

  One question I'd ask: may the place of someone who's on holiday for three weeks be given away meanwhile? If yes, it gets as interesting as reservations. If no, we're done.
:::
