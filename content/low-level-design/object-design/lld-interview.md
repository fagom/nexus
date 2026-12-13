## What this round is testing

A low-level design round (also called object-oriented design or machine coding) asks you to turn a vague request into code structure. The interviewer is not looking for one right answer. They watch how you remove ambiguity, how you divide responsibility, whether the code would actually run, and how your design reacts when the requirements move. At senior and staff level the last point carries most of the weight, because it is what your colleagues live with after you ship.

Formats vary. Some rounds are whiteboard class design. Others give you an editor and expect a working program with a driver that exercises it. Ask which one you are in before you start, because it changes how much you type.

## A 45-minute plan

| Minutes | What you do | What you leave behind |
|---|---|---|
| 0–7 | Clarify scope and users | A short list of use cases and non-goals |
| 7–15 | Name classes and their jobs | A sketch with one sentence per class |
| 15–20 | Walk one use case through the sketch | Method signatures that are known to fit |
| 20–38 | Code the core path | Working code with the main failure case |
| 38–45 | Extend and discuss | The follow-up, concurrency, testing |

Say the plan out loud at the start. It tells the interviewer you know where you are going and gives them a chance to steer you towards the part they care about.

## Clarifying without stalling

Good questions change the design. "Can a vehicle occupy two spots?" changes the model. "What colour is the gate?" does not. Useful families of questions are: who are the actors, what are the three most important actions, what are the limits (one machine or many, how many concurrent users), what must persist, and what is explicitly out of scope. When the interviewer says "you decide", decide, state the assumption, and move on.

## Finding the classes

The textbook advice is to underline nouns. It is a fine first pass and a poor last one, because it produces classes that hold nothing and decide nothing. Test each candidate with two questions: what does it remember, and what does it decide? A class with neither is a function or a field. A class that remembers and decides too much is two classes.

Then place each behaviour with the data it needs. If `Lot` must read four fields of `Spot` to work out whether a vehicle fits, the question `fits(vehicle)` belongs on `Spot`. This single habit removes most of the awkward getters that make a design feel procedural.

Prefer composition over inheritance. Vehicle types that differ only in size do not need subclasses; a field will do. Use a subclass or an interface when behaviour differs, not when data does.

## Where to put interfaces

An interface is a bet that something will vary. Make the bet where the domain says variation is likely: pricing rules, selection policies, storage, external services, the clock. Passing the clock in is worth the one extra line, because it lets you test expiry and billing without sleeping.

Do not put an interface in front of every class. It doubles the reading, and the guess about what varies is usually wrong. "I would extract an interface when a second implementation appears" is a perfectly strong answer.

## Writing the code

Write the types first, then the main method of the main use case, then the failure path. Use enums for closed sets and integers for money. Return a clear result or raise a specific error; do not return `None` for three different reasons. Keep names from the domain, because the interviewer will follow them more easily than `Manager` and `Helper`.

Leave time to run it, even mentally. Trace one successful case and one refused case with concrete values. Off-by-one errors and forgotten state changes show up immediately.

## Concurrency and persistence

Near the end, name the shared mutable state and the operations that must be atomic. For a booking system it is check-and-reserve; for a cache it is lookup-and-evict. Offer the simplest correct answer (one lock) and then the refinement (finer locks, or a conditional database write), with the cost of each. If the system must survive a restart, say which objects are persisted and where transactions begin and end.

## Common ways to lose

- Designing for a scale the prompt never mentioned, with queues and microservices in a single-machine problem.
- Listing patterns instead of solving the problem.
- A god class that does everything, or a swarm of one-method classes that do nothing.
- Silent typing. Narrate decisions, including the ones you reject.
- Running out of time with no working path. A small design that runs beats a large one that does not.

## What changes with level

A mid-level candidate is expected to produce correct classes and code. A senior candidate should drive the scoping and justify each abstraction. A staff candidate should also talk about the life of the design: how it is tested, which decision is hardest to reverse, how two teams would work on it, and what they would deliberately leave simple for now.
