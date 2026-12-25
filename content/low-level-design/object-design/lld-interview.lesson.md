---
title: From one sentence to classes
level: beginner
minutes: 13
summary: "\"Design a parking lot.\" Forty-five minutes. A calm path from a vague sentence to a handful of classes and one piece of code that works."
outcomes:
  - Turn a vague task into a few agreed use cases
  - Find classes through data and decisions rather than through nouns alone
  - Put an interface exactly where something will change
  - Trace a design by hand and answer follow-up questions with it
key_points:
  - Ask first, and write down what's in and what's out.
  - Describe behaviour in sentences before you name a class.
  - A class has to remember something or decide something. Otherwise it goes.
  - An interface is worth it only if you can name the second implementation.
  - One complete path that works beats five half-finished ones.
references:
  - {kind: article, title: "Low Level Design Interview Delivery Framework", url: "https://www.hellointerview.com/learn/low-level-design/in-a-hurry/delivery", source: Hello Interview, minutes: 15, why: "A similar procedure with times for each part."}
  - {kind: code, title: "awesome-low-level-design", url: "https://github.com/ashishps1/awesome-low-level-design", source: Ashish Pratap Singh, minutes: 15, why: "A large collection of tasks with solutions in several languages, good for practising."}
  - {kind: article, title: "Yagni", url: "https://martinfowler.com/bliki/Yagni.html", source: Martin Fowler, minutes: 10, why: "You aren't gonna need it. Why building for later is usually expensive."}
  - {kind: article, title: "Beck Design Rules", url: "https://martinfowler.com/bliki/BeckDesignRules.html", source: Martin Fowler, minutes: 5, why: "Four rules for simple design, in order of importance."}
interview:
  - q: How do you decide whether something becomes a class?
    level: intermediate
    a: "I ask two questions. Does it remember something, and does it decide something? A parking spot remembers its size and whether it's taken, so yes. The driver does neither in my program, they only press a button, so no. A price rule remembers little, but decides, so yes. If a noun has no data and no decision, it becomes a parameter or a string."
  - q: You have five minutes left and three features are missing. What do you do?
    level: advanced
    a: "I don't start the next one in a hurry. I make sure the one path that exists is right, including the failure case, and trace it once out loud. Then I say for each missing feature where it goes, so which class gets a new field or which interface gets a new implementation. That shows that the design holds, and that's what's being assessed."
---
You go to a tailor in Chennai and say: "Make me a shirt."

A bad tailor reaches for the scissors. A good one asks: for whom? Formal? Long sleeves? By when? **That isn't a delay, that's the first half of the work.** A perfect shirt in the wrong size is still wrong.

In a **low-level design round**, it's the same. You get one sentence, such as "design a parking lot", and have about 45 minutes. In system design it's about servers and databases. Here it's about **classes, methods and code** within one program.

:::order
prompt: "Before you read on: what order would you work in?"
items:
  - "Ask questions and agree on three to five use cases"
  - "Describe the use cases as sentences"
  - "Decide on classes and their one job"
  - "Put interfaces where something will change"
  - "Write one use case completely"
  - "Trace it by hand with a small example"
  - "Answer follow-up questions with the design"
why: "Most people begin with the third step. That's why they design something nobody asked for."
:::

## Ask and agree

"Which vehicles are there? One building or many? How is it charged? What happens when it's full?" Four or five questions are enough. Then write down what you've agreed on:

```text
In:   park and get a ticket · pay and leave · reject when full
      motorbike, car, truck · price per hour
Out:  reservations, payment providers, several buildings
```

The line "Out" is worth gold. It protects you from having to build everything, and shows that you left it out **on purpose**.

## Behaviour first

Don't name any classes yet. Write sentences with somebody doing something:

> A driver parks a vehicle and gets a ticket.
> A driver pays at the exit, and the spot becomes free.

From these sentences you can read two methods: `park(vehicle) → ticket` and `leave(ticket) → amount`. **That's the surface of your program.** Everything else only exists to make these two work.

## What earns a class?

Now collect the nouns: *lot, level, spot, vehicle, driver, ticket, price, gate, attendant*. And ask each one two questions: **what does it remember? What does it decide?**

:::sort
prompt: Does it become a class?
buckets: ["Yes", "No"]
items:
  - {text: "Spot", into: "Yes", why: "Remembers its size and whether it's taken."}
  - {text: "Ticket", into: "Yes", why: "Remembers vehicle, spot and arrival time."}
  - {text: "Driver", into: "No", why: "Presses a button. Our program stores nothing about them."}
  - {text: "Price rule", into: "Yes", why: "Decides what it costs, and that'll change."}
  - {text: "Gate", into: "No", why: "Calls park(). As long as nothing depends on it, it's at most a number on the ticket."}
:::

Then give each class **one sentence** about its job. If you need an "and", it's probably two classes.

:::diagram
title: What's left
nodes:
  l: service 5,0 ParkingLot | coordinates
  s: db 0,3 Spot | size, free?
  t: doc 5,3 Ticket | who, where, since when
  p: tool 10,3 Pricing | decides the price
links: ["l -> s: looks for one", "l -> t: issues it", "l -> p: asks"]
hot: [l]
caption: "Four boxes. If you have twelve at this point, you're probably designing more than was agreed."
:::

## An interface where it will change

What will the interviewer ask next? "And at weekends it costs more?" The **price** will change. Whether a ticket has an arrival time won't.

So put an interface in front of the price, and in front of nothing else for now.

:::compare
title: Too little, too much, just right
tabs:
  - label: Too little
    text: |
      The price is right in the middle of `leave()`: `amount = hours * 20`. For weekend prices you change the method that also frees the spot. Something else breaks easily.
  - label: Too much
    text: |
      `ITicketFactory`, `AbstractSpotProvider`, `VehicleVisitor`. Each with exactly one implementation.

      Nobody finds anything any more, and nothing got easier to change.
  - label: Just right
    text: |
      One interface `Pricing` with `amount(ticket, now)`. You can name the second implementation straight away: `WeekendPricing`.

      **If you can't think of a second one, you don't need the interface yet.**
:::

## One path, completely

Now write code. Not every class with empty methods, but **one use case from start to finish, including the failure case**:

```python
from dataclasses import dataclass
from datetime import datetime

class LotFull(Exception):
    """No suitable spot is free."""

@dataclass
class Spot:
    id: str
    size: int                 # 1 motorbike, 2 car, 3 truck
    taken: bool = False

@dataclass(frozen=True)
class Ticket:
    plate: str
    spot: Spot
    since: datetime

class ParkingLot:
    def __init__(self, spots, pricing):
        self._spots, self._pricing = spots, pricing

    def park(self, plate, size, now):
        spot = next((s for s in self._spots if not s.taken and s.size >= size), None)
        if spot is None:
            raise LotFull()
        spot.taken = True
        return Ticket(plate, spot, now)

    def leave(self, ticket, now):
        amount = self._pricing.amount(ticket, now)
        ticket.spot.taken = False
        return amount
```

Notice `now` as a parameter. If the class fetched the time itself, you couldn't test "three hours later" without waiting for three hours.

:::quiz
questions:
  - q: "Why does the example write the failure case LotFull straight away?"
    options: ["Because exceptions impress people", "Because Python demands it", "Because \"what happens when it's full\" is part of the agreed use case, and the design is only right if it can do that too", "It could just as well be left out"]
    answer: 3
    why: "Most mistakes are in the paths that nobody likes to think about. Whoever shows them unasked makes a strong impression."
  - q: "A class has the sentence 'manages spots and calculates prices and prints tickets'. What does that tell you?"
    options: ["It's the main class, so it's fine", "It has three jobs, so three reasons to change", "The sentence is too long", "It needs a better name"]
    answer: 2
    why: "The two \"and\" give it away. At most, it should coordinate those who do these things."
:::

## Trace it

Code that hasn't been run is a rumour. Take a tiny example and go through it out loud:

```text
spots: S1 (size 2), S2 (size 3)

park("KA01", 2)  → S1 taken, ticket
park("KA02", 3)  → S2 taken, ticket
park("KA03", 2)  → nothing free → LotFull  ✓
leave(KA01)      → amount, S1 free
park("KA03", 2)  → S1  ✓
```

And straight away you notice something: if a **car** had come second, it would have got S2, and the truck would have found nothing. That's not a bug but a decision. Say it: "I take the first one that fits. The smallest one that fits would be better."

:::note
kind: insight
title: Follow-up questions are the actual test
text: "\"Now electric cars too.\" \"What if two cars come at the same time?\" The right answer starts with **where**: \"That only changes the choice of the spot, here.\" If you'd have to change four classes, the question has just shown you a weakness. Say so. That's worth more than defending it."
:::

:::video
youtube_id: OhCp6ppX6bg
title: "How I Mastered Low Level Design Interviews"
channel: Ashish Pratap Singh
minutes: 8
why: "What to learn in what order, and how to practise."
:::

:::think
prompt: |
  The task is: "Design the lending desk of a library." Write three questions, two sentences of behaviour, and decide which of these get a class: book, copy, member, loan, librarian, shelf, fine.
answer: |
  **Questions, for example:** Are there several copies of the same book? May people reserve? Is there a fine for being late?

  **Behaviour:** "A member borrows a copy and gets a due date." "A member returns a copy, and any fine is calculated."

  **Classes:**

  - **Book** (title, author) and **copy** (this one object with its barcode). That's the most important point of the task: you don't borrow the book but one copy of it. If you only have "book", you can't lend the second one.
  - **Member:** yes, remembers who they are and their limit.
  - **Loan:** yes, and easily overlooked. It connects copy, member and due date. It's the "ticket" of this task.
  - **Fine rule:** yes, it decides, and will change.
  - **Librarian:** no, they operate the program.
  - **Shelf:** only if somebody wants to know where a copy stands. Then a field on the copy is enough.
:::
