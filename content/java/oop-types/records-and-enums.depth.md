## Going deeper

A record's components are final, and `equals`, `hashCode` and `toString` use all of them. A compact constructor validates and normalises. Arrays inside a record compare by identity, so prefer lists and copy them. `toString` prints every component, including secrets, unless overridden. Enums are full classes with fields and methods, are safe singletons and work well in `EnumMap` and `EnumSet`, which are compact and fast. Never persist `ordinal()`: reordering constants silently changes stored meaning.

## Harder questions, answered

**What happens when an old service reads a new enum value from a message?** Parsing fails unless you plan for it, for instance with an explicit unknown constant. This matters in rolling deploys.

**When is a record the wrong choice?** For an entity with identity and changing state, such as a JPA entity.

## A worked example

```java
record Money(long cents, String currency) {
    Money {
        Objects.requireNonNull(currency);
    }
    Money plus(Money other) {
        if (!currency.equals(other.currency)) throw new IllegalArgumentException("currency mismatch");
        return new Money(Math.addExact(cents, other.cents), currency);
    }
}
```

The method returns a new value and leaves both inputs unchanged. Mixing currencies fails loudly, and `addExact` turns overflow into an exception. Because equality is by value, `new Money(5, "INR").equals(new Money(5, "INR"))` is true with no code.

## Common mistakes

- Treating a record as deeply immutable when a component is a mutable list or array. Copy it in the compact constructor.
- Using a record for an entity with identity that changes over time.
- Persisting `ordinal()`.
- Calling `valueOf` on user input without handling `IllegalArgumentException`.

## What interviewers probe

You may be asked when a record is the wrong choice: when you need inheritance from a class, mutable state, or to hide the representation, since every component has a public accessor. For enums, know that `EnumMap` and `EnumSet` are compact and fast, and that a single-constant enum is a concise, serialisation-safe singleton. A common design question is replacing a chain of `if` statements on strings with an enum that carries the behaviour, so a new option is added in one place.

## Check yourself

**Can a record implement an interface?** Yes, any number. It cannot extend a class, and it is implicitly final, which is why records pair so well with sealed interfaces.

**Why compare enums with `==`?** There is one instance per constant, so identity and equality coincide, and `==` is null-safe: comparing a null variable returns false, where calling `equals` on it would throw.

**What is the risk of `values()` in a hot loop?** It returns a new copy of the array on every call, to protect the constants. Cache it in a static field if it is called very often.

## Before you move on

Write an enum for order states with a method that says which states may follow each one, using an `EnumSet`. Test that a shipped order cannot become new again. This keeps the whole state machine in one readable place and makes an illegal move impossible to express by accident.

Then store it by name and parse it back safely.

## In one minute

Records hold validated values; enums hold fixed sets with behaviour.
