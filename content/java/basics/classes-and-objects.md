## Classes and objects

A class declares fields and methods; `new` creates an instance. `this` is the current object. Constructors have the class name and no return type, and can call each other with `this(...)`. Objects are reclaimed by the garbage collector when nothing reaches them.

Access levels: `private` (this class), package (no keyword), `protected` (package and subclasses) and `public`. Start private and open up only when needed.

## static and final

`static` members belong to the class. A `static final` constant is fine; a `static` mutable field is shared by everything in the process. `final` on a field means it is assigned once, which makes objects easier to reason about and safe to publish to other threads. It does not freeze the object a field refers to.

## Decisions and trade-offs

- **Mutable or immutable?** Immutable objects are thread-safe and predictable, at the price of allocating new ones on change. Default to immutable for values; use mutable objects for things with identity and a lifecycle.
- **Getters and setters** for every field are not encapsulation. Offer operations (`withdraw`) rather than access (`setBalance`).
- **Constructor or factory method?** A named factory (`Money.ofCents`) can validate, cache and return a subtype.

## How it fails

- A setter lets one caller skip a rule that another path enforces.
- A static cache with no bound is a memory leak that appears days after deploy.
- Calling an overridable method from a constructor runs subclass code before the subclass is initialised.
- Exposing an internal mutable list lets callers change your state without your knowledge.

## In production

Objects that hold resources (files, sockets, connections) implement `AutoCloseable` and belong in try-with-resources. In server applications a single instance of a service class is shared by many threads, so keep request data out of its fields: that mistake shows one user another user's data.
