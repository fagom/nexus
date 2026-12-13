## What the letters are for

SOLID is five pieces of advice about making change cheap. Each one is easier to remember through the pain it prevents than through its formal name.

## Single responsibility

A module should have one reason to change. "Reason" means a person or concern that asks for changes: finance changes tax rules, operations changes storage, marketing changes email wording. When those live in one class, unrelated changes collide, tests need a database to check arithmetic, and every edit carries risk.

The mistake in the other direction is splitting until each class has one method and a reader must open eight files to follow a purchase. Responsibility is about cohesion: things that change together should stay together.

## Open to extension, closed to modification

You should be able to add a behaviour by adding code. Compare:

```python
def notify(kind, order):
    if kind == "email": ...
    elif kind == "sms": ...
    elif kind == "push": ...
```

with a `Notifier` interface and one class per channel. The second lets a new channel arrive as a new file. The first is still the better choice when there are two cases that will never grow. The principle is a tool for known axes of change, and it cannot make code open along every axis at once. Choosing the axis is the design decision.

## Substitution

Anything written against a base type must keep working with any subtype. That is stronger than matching method signatures. A subtype may not demand more of its inputs, promise less in its results, throw new kinds of errors, or break invariants the base guarantees. The square-and-rectangle case is famous because it looks right in the real world and is wrong in code: a caller sets width, expects height to stay, and a square changes it.

The practical warning signs are a method that raises "unsupported", an `isinstance` check to special-case one subtype, and documentation that says "do not call this on X". Each means the hierarchy is lying. Split the interface or use composition.

## Interface segregation

Callers should not depend on methods they do not use. A `Storage` interface with twenty methods forces every test double to implement twenty methods and couples a reporting job to delete operations it must never call. Go encourages this naturally: interfaces are small and declared by the consumer. In Java and Python you can get the same effect by defining the narrow interface next to the code that needs it.

## Dependency inversion

High-level policy should not depend on low-level detail; both should depend on an abstraction that the policy owns. `Checkout` declares that it needs `OrderStore.save`. A Postgres class implements it. The import arrow points from the database towards the business rule, so the rule can be tested with a list in memory and the database can change without the rule knowing.

Inversion is not the same as a dependency-injection framework. Passing collaborators into a constructor is enough:

```python
class Checkout:
    def __init__(self, prices, store, notifier):
        self.prices, self.store, self.notifier = prices, store, notifier
```

## Composition over inheritance

Inheritance fixes behaviour at compile time and couples the child to the parent's internals. Two independent variations (say, delivery method and discount rule) need a class for every combination: `ExpressHolidayOrder`, `StandardLoyaltyOrder`, and so on. With composition an order holds a delivery strategy and a discount strategy, and combinations cost nothing.

Inheritance is still right for a genuine "is a kind of" relation with shared behaviour that subclasses do not fight, such as a small hierarchy of errors.

## Two principles that keep SOLID in check

**YAGNI**: do not build for requirements you only imagine. **Rule of three**: tolerate a little duplication until you have seen the shape three times, because the wrong abstraction is harder to remove than copied lines.

## In an interview

Do not recite the acronym. Use it as a source of reasons: "I am separating pricing because the rules change on a different schedule from storage", or "I am not adding an interface for the ticket, because nothing suggests a second kind". When the interviewer proposes a change, show that it lands in one place. That demonstration is worth more than any definition.
