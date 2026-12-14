## Contracts and implementations

`interface Sender { void send(Message m); }` says what, not how. A class states `implements Sender`. A variable of the interface type can hold any implementation, and the method that runs is picked from the object at run time. Interfaces can have `default` methods, which lets a published interface grow without breaking implementers.

`extends` inherits fields and behaviour from one superclass. `@Override` makes the compiler check you really are overriding. `super.method()` calls the parent's version; `final` stops further overriding.

## Substitutability

A subtype must honour the parent's promises: accept at least the same inputs, return results the caller can use, and not throw surprising exceptions. If `ReadOnlyList.add` throws, code written for lists breaks at run time.

## Composition

Wrap an object to add logging, retries, caching or metrics. Each wrapper is small, can be tested alone and can be stacked in any order. This is the decorator pattern, and it is how much of the JDK's I/O and many frameworks are built.

## Decisions and trade-offs

- **Where to put an interface:** at boundaries you want to fake or replace (storage, network, clock). An interface for every class adds indirection with no benefit.
- **Order of wrappers matters:** retry outside a timeout means each attempt gets its own timeout; timeout outside retry bounds the whole operation. Decide which you mean.

## How it fails

The fragile base class problem: a parent starts calling its own `add` from `addAll`, and a subclass that counts in both now counts twice. Deep hierarchies also make it hard to find which method actually runs.

## In production

Put cross-cutting behaviour (metrics, tracing, retries) in wrappers around the interface so every implementation gets it. When you change a public interface used by other teams, add a default method or a new interface; removing or changing a signature breaks their builds, or worse, fails at run time with `AbstractMethodError` if they do not rebuild.
