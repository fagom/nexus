## 1
### Absence: say it in the type

Imagine you ask a **railway enquiry counter** "is there a seat on the 6 a.m. Shatabdi?". A good clerk answers *"yes, coach C2, seat 41"* or *"no seats"*. A bad one hands you a sealed envelope; sometimes it holds a ticket, sometimes nothing, and you only find out at the platform when the guard says "this is empty". Java's `null` is the sealed envelope: any method returning an object might secretly hand you nothing, and the compiler says nothing about it. The failure arrives later, somewhere else, as a **`NullPointerException`**.

The caption: *"`Optional<User>` tells the caller there may be none."* The picture shows one box: `find (by id)`.

### Why null is a problem

Tony Hoare, who introduced null references in 1965, called it his "billion-dollar mistake". The trouble is not that "no value" exists, but that it is **invisible**:

```java
User u = repository.findById(42);        // might return null: nothing in the signature says so
String city = u.getAddress().getCity();   // NPE if u, or its address, is null
```

Every call becomes a guessing game, and the defensive fix is a ladder of `if (x != null)` checks that clutter the code and still get forgotten. Real services crash on this at 2 a.m.

### `Optional<T>`: a box that may be empty

`Optional<T>` (Java 8) is a container holding **either one value or nothing**. Putting it in a return type makes absence part of the contract:

```java
Optional<User> findById(long id);           // the signature says: there may be no such user

Optional<User> maybe = repository.findById(42);
```

The caller cannot ignore the question. To get at the value they must handle the empty case:

```java
User u = maybe.orElseThrow(() -> new UserNotFoundException(42));            // not found is an error
User v = maybe.orElse(User.GUEST);                                          // fall back to a constant
User w = maybe.orElseGet(() -> User.createGuest());                         // fall back lazily (lesson on lambdas)
maybe.ifPresent(user -> audit.log(user.id()));                              // do something only if there
maybe.ifPresentOrElse(user -> greet(user), () -> askToSignUp());            // both branches
boolean has = maybe.isPresent();    // or isEmpty() (Java 11): usually a sign you should use the methods above
```

Create one with:

```java
Optional.of(value)          // value must NOT be null (throws NPE immediately: fail fast)
Optional.ofNullable(value)  // value may be null → empty
Optional.empty()
```

### What `Optional` is for, and not for

**Use it as a return type** for "might not have a result" in a method that would otherwise return null: lookups (`findById`), searches (`findFirst`), parsing, optional configuration.

**Don't use it for:**

| Anti-pattern | Why | Instead |
|---|---|---|
| **Fields** (`private Optional<String> nickname;`) | Not `Serializable`, adds an object per field, awkward for frameworks | A nullable field with a getter returning `Optional` |
| **Method parameters** (`void send(Optional<String> cc)`) | Callers pass `Optional.of(...)`, or worse `null`; forces wrapping | Overloads, or a nullable parameter documented as optional |
| **Collection elements** (`List<Optional<X>>`) | Noise | Filter out the empty ones; a list can simply be shorter |
| **Returning `Optional<List<X>>`** | Two ways to say "nothing" | Return an empty list |
| **`Optional.get()` without checking** | It throws `NoSuchElementException`: just a null by another name | `orElseThrow`, `orElse`, `ifPresent` |
| **Wrapping everything** | Cost without benefit | Use for genuinely optional results |
| **`isPresent()` then `get()`** | Verbose, error-prone | `map`/`orElse`... (step 2) |
| **Primitive wrappers** | `Optional<Integer>` boxes | `OptionalInt`, `OptionalLong`, `OptionalDouble` |

Also remember `Optional` itself is a reference: `Optional<User> o = null;` is legal and terrible. Never return a null Optional; return `Optional.empty()`.

### Where the standard library returns it

```java
list.stream().findFirst();                 // Optional<T>
stream.max(comparator);                    // Optional<T>
map.entrySet().stream().min(...);          // Optional<Map.Entry<K,V>>
Optional<String> prop = Optional.ofNullable(System.getenv("REGION"));
Stream.of(...).reduce(Integer::sum);       // Optional<Integer>
```

`Map.get` still returns null for a missing key (an old API): wrap with `Optional.ofNullable(map.get(key))` when you want to chain.

### Choosing how to represent absence

| Situation | Representation |
|---|---|
| Lookup that may find nothing | `Optional<T>` |
| A collection with nothing in it | Empty collection, **never** null |
| An array with nothing | Empty array |
| Operation that failed (with a reason the caller needs) | An exception, or a result type (`Result<T, Error>`) |
| A text with no content | Empty string (when "empty" and "absent" mean the same) |
| Optional field in a record or a DTO | Nullable component plus documentation, or a separate type for each shape |
| Null object pattern | A real object with neutral behaviour, such as `NoDiscount` |

The *null object* pattern deserves a mention: instead of `Optional<Discount>` everywhere, return a `Discount` whose `apply()` does nothing. Callers need no check at all.

### Annotations and tools for the rest

`Optional` doesn't cover everything (a legacy method with a null parameter, framework-injected fields). Use `@Nullable` / `@NonNull` annotations (JSpecify, Checker Framework, Spring's `@Nullable`, IntelliJ's) and a static analyser (NullAway, SpotBugs, the IDE) to catch unchecked nulls at build time. Kotlin builds nullability into its type system (`String` vs `String?`), which is the direction the ecosystem is heading.

### Reading the diagram

One box: `find (by id)`. **The question "is there one?" begins here; what leaves this box is either a value or an honest "nothing", and the type says which kinds of answer to expect.** Say what the signature `User findById(long id)` fails to tell the caller.

### What an interviewer will push on

*"What problem does Optional solve?"* "It makes the possibility of an absent result explicit in a method's return type, so the caller must handle it, instead of a hidden null that causes a NullPointerException far from the cause."

*"Where should you not use Optional?"* "For fields, method parameters and collection elements, and not as `Optional<List<T>>`: return an empty collection. And I avoid `get()` without a check; `orElseThrow`, `orElse` and `ifPresent` express intent."

> **New words**
> - **`null`:** a reference pointing to no object.
> - **`NullPointerException`:** thrown when using a null reference.
> - **`Optional<T>`:** a container holding zero or one value.
> - **Null object pattern:** a harmless object standing in for "nothing".
> - **`@Nullable` / `@NonNull`:** annotations documenting null-ability.
> - **Fail fast:** report a problem as early as possible.
> - **Contract:** what a method promises in its signature and documentation.

### Check yourself

**1. What does `Optional.of(null)` do?**
Throws a `NullPointerException` immediately; use `ofNullable` when null is possible.

**2. What should a method return when there are no matching rows: `null` or an empty list?**
An empty list.

## 2
### Chain: work inside the box

Taking a value out of the box early throws away the benefit. The caption: *"`map`, `filter` and `flatMap` skip cleanly when empty."* The picture adds `store (maybe)` and `Optional (empty or value)`: `find → store → Optional`.

### The null-checking ladder

*"What's the city of the user's primary address?"* Without Optional:

```java
String city = null;
User u = repo.findById(id);
if (u != null) {
    Address a = u.getPrimaryAddress();
    if (a != null) {
        city = a.getCity();
    }
}
if (city == null) city = "Unknown";
```

Three levels of nesting for a single lookup. With Optional's chaining methods:

```java
String city = repo.findById(id)                       // Optional<User>
        .map(User::getPrimaryAddress)                  // Optional<Address> (empty if user empty or address null)
        .map(Address::getCity)                         // Optional<String>
        .orElse("Unknown");
```

Each stage runs **only if the previous one had a value**; once any stage is empty, the rest are skipped and `orElse` supplies the default. The pipeline reads top to bottom as one sentence.

### The methods

| Method | Does | Empty stays empty? |
|---|---|---|
| `map(f)` | Applies `f` to the value; wraps the result (`null` result → empty) | Yes |
| `flatMap(f)` | `f` itself returns an `Optional`; avoids `Optional<Optional<T>>` | Yes |
| `filter(p)` | Keeps the value only if `p` is true, else becomes empty | Yes |
| `or(supplier)` (Java 9) | If empty, try another Optional-returning source | Provides fallback |
| `stream()` (Java 9) | A stream of 0 or 1 element, for `flatMap` into a larger stream | |
| `orElse(x)` | Value, or `x` (always evaluated: eager) | Ends the chain |
| `orElseGet(s)` | Value, or `s.get()` (lazy) | Ends the chain |
| `orElseThrow(s)` | Value, or throw `s.get()` | Ends the chain |
| `ifPresent(c)` / `ifPresentOrElse(c, r)` | Perform an action | Ends the chain |

### `map` versus `flatMap`

```java
Optional<User> u = findUser(id);

Optional<String> email = u.map(User::getEmail);                      // getEmail returns String → Optional<String>

Optional<Address> addr = u.flatMap(User::findPrimaryAddress);        // findPrimaryAddress returns Optional<Address>
// with map it would be Optional<Optional<Address>>: awkward
```

Rule: if your function returns a **plain value**, use `map`; if it returns an **Optional**, use `flatMap`.

### `filter`: a condition inside the box

```java
Optional<Coupon> valid = findCoupon(code)
        .filter(c -> c.expiresAt().isAfter(Instant.now()))
        .filter(c -> c.minimumOrder() <= cart.total());
```

If the coupon is missing, expired or the cart is too small, `valid` is empty: one outcome, no nested ifs.

### Fallback sources: `or`

```java
Optional<Config> cfg = fromEnvironment()                     // each returns Optional<Config>
        .or(() -> fromFile("/etc/shop.yml"))
        .or(() -> fromClasspath("default.yml"));
```

Tries each source in order until one yields a value; later suppliers are not called once one succeeds.

### Optional in streams

```java
List<String> emails = userIds.stream()
        .map(repo::findById)                      // Stream<Optional<User>>
        .flatMap(Optional::stream)                // drop the empties (Java 9+)
        .map(User::getEmail)
        .toList();
```

Before Java 9 you wrote `.filter(Optional::isPresent).map(Optional::get)`. `flatMap(Optional::stream)` is the clean version.

### What not to do inside the chain

```java
// Anti-pattern: unwrap, check, rewrap
if (opt.isPresent()) { return Optional.of(opt.get().foo()); } else { return Optional.empty(); }
// Just:
return opt.map(Foo::foo);

// Anti-pattern: side effects in map
opt.map(u -> { audit(u); return u; });          // use ifPresent for effects

// Anti-pattern: eager expensive default
opt.orElse(expensiveDefault());                 // evaluated even when value present → orElseGet(() -> expensiveDefault())
```

### Performance note

Each `Optional` is an extra object, and each `map` allocates another (often removed by the JIT's escape analysis). For a lookup in a web request that does I/O, this is irrelevant. In a tight loop over millions of items, prefer plain null-checks or primitive Optionals.

### Optional with exceptions

```java
User u = repo.findById(id).orElseThrow(() -> new UserNotFoundException(id));      // lazy: the exception is built only on failure
```

This is the standard pattern for "must exist": it replaces `if (u == null) throw ...`, keeps the happy path flat, and gives a precise message.

### A small design exercise

Fetch an order, make sure it belongs to the caller and is not cancelled, then return its tracking URL, or a 404 otherwise:

```java
Optional<String> tracking = orderRepo.findById(orderId)
        .filter(o -> o.ownerId() == callerId)               // someone else's order looks like "no such order" (no information leak)
        .filter(o -> o.status() != Status.CANCELLED)
        .flatMap(Order::trackingUrl);                         // trackingUrl() returns Optional<String>

return tracking.map(ResponseEntity::ok).orElse(ResponseEntity.notFound().build());
```

Notice the security detail: returning 404 for orders belonging to someone else avoids confirming that the id exists.

### Reading the diagram

Three boxes: `find (by id)`, `store (maybe)` and `Optional (empty or value)`. **The value (or the lack of one) is carried between boxes inside an Optional; each arrow is a `map`, `filter` or `flatMap` that only does its work when something is inside.** Say which method you would use to turn `Optional<User>` into `Optional<Address>` when `findAddress(User)` itself returns `Optional<Address>`.

### What an interviewer will push on

*"Difference between `map` and `flatMap` on Optional?"* "`map` wraps the function's plain result in an Optional; `flatMap` expects the function to return an Optional and flattens it, so you don't end up with a nested `Optional<Optional<T>>`."

*"Why `orElseGet` instead of `orElse`?"* "`orElse` always evaluates its argument; `orElseGet` calls the supplier only if the Optional is empty, so expensive or side-effecting defaults aren't run unnecessarily."

> **New words**
> - **`map` / `flatMap` / `filter`:** transform, flatten or test the value inside.
> - **`or`:** supplies an alternative Optional when empty.
> - **`orElseThrow`:** returns the value or throws.
> - **`Optional::stream`:** a stream of zero or one element.
> - **Escape analysis:** the JIT's removal of short-lived allocations.
> - **Chain:** several operations applied in sequence.
> - **Information leak:** revealing facts through different error responses.

### Check yourself

**1. What does `opt.filter(p)` return if the value fails `p`?**
An empty Optional.

**2. How do you drop empty Optionals from a stream of `Optional<User>`?**
`flatMap(Optional::stream)`.

## 3
### Boundaries: check once

The wider lesson from null: where you check matters as much as how. The caption: *"Validate inputs where they enter, then trust them inside."* The picture's last box: `caller (must decide)`.

### The boundary idea

Think of **airport security**: everyone is checked once at the entrance. After that, you move freely between shops and gates without being searched again at every door. Imagine if every shop frisked you: slow, repetitive, and the checks would be inconsistent. Software has the same structure: the **boundary** (an HTTP handler, a message consumer, a file reader, a public method of a library) is where untrusted, messy input arrives. Inside, code should be able to **trust** what it's given.

```java
// At the boundary: validate once, convert to a trusted type
@PostMapping("/orders")
ResponseEntity<?> create(@RequestBody OrderRequest req) {
    var order = Order.from(req);               // throws a clear ValidationException if invalid
    return ResponseEntity.ok(service.place(order));
}

// Inside: a valid Order is a fact; no null checks, no re-validation
void place(Order order) {
    ... order.items() ...                       // never null, never empty: the type guarantees it
}
```

### Make invalid states unrepresentable

Put the checks in the **constructor**, so an object that exists is valid:

```java
public record Money(long paise, Currency currency) {
    public Money {                                     // compact constructor
        Objects.requireNonNull(currency, "currency");
        if (paise < 0) throw new IllegalArgumentException("paise must be non-negative: " + paise);
    }
}

public record Order(OrderId id, List<Item> items, Money total) {
    public Order {
        Objects.requireNonNull(id);
        if (items == null || items.isEmpty()) throw new IllegalArgumentException("order needs at least one item");
        items = List.copyOf(items);                    // defensive, immutable copy
    }
}
```

Now any method that receives an `Order` can rely on non-null id, non-empty immutable items: **one check at creation replaces hundreds of scattered ones**. Compare with passing around raw `String`s and `Map`s that every function must re-inspect.

Tools: `Objects.requireNonNull(x, "message")`, `Objects.requireNonNullElse`, Bean Validation annotations (`@NotNull`, `@Size`, `@Email`, `@Valid`: the Spring validation lesson), and **value types** (`OrderId`, `Email`, `Money`) instead of raw `String` and `long`, so the compiler stops you passing an order id where a customer id is expected.

### Designing methods that are hard to misuse

Good APIs make the right thing easy and the wrong thing hard (Joshua Bloch's principle: *"when in doubt, leave it out"*, *"easy to use, hard to misuse"*):

| Principle | Example |
|---|---|
| **Make illegal states unrepresentable** | A `Shipped` record with a tracking number, a separate `Draft` record without one, rather than an `Order` with nullable `trackingNo` and a `status` string |
| **Return empty collections, not null** | `List<Order> findOrders(...)` |
| **Express optional results with `Optional`** | `Optional<User> findByEmail(String e)` |
| **Throw early with clear messages** | `if (qty <= 0) throw new IllegalArgumentException("qty must be positive: " + qty)` |
| **Prefer exact types to flags** | Two methods `ship()` and `cancel()` rather than `update(order, "SHIP")` |
| **Avoid boolean parameters** | `send(msg, true, false)` is unreadable; use an enum, a builder or named methods |
| **Limit parameters** | More than ~3–4: use a record or builder |
| **Immutability by default** | Records, `List.copyOf`, `final` fields |
| **Consistent naming and ordering** | `from`/`of`/`to`/`with`/`find`/`get` meaning the same things everywhere |
| **Use types to carry units** | `Duration timeout` rather than `long timeoutMillis` (was it seconds?) |
| **Fail fast, not late** | Validate in the constructor, not three layers down |
| **Document the contract** | Javadoc: what is `@throws`, is null accepted, thread-safety |

A famous cautionary example: `Calendar` months are 0-based (January = 0), `Date` years are offset from 1900. Each was an API that was easy to misuse; `java.time` fixed it with `Month.JANUARY`, `LocalDate.of(2026, Month.DECEMBER, 18)`, immutable types and clear names.

### Where null still lives and how to contain it

- **Framework boundaries:** JSON that omits a field, database NULLs, map lookups. Convert at the edge: `Optional.ofNullable(map.get(k))`, or fill a default in the DTO's compact constructor
- **Legacy APIs:** wrap them in a small adapter that returns `Optional` or throws
- **Arguments:** public methods check with `requireNonNull` (fail at the point of misuse, with a name in the message, not 20 frames later); private methods may rely on the contract
- **Return values:** never `null` for collections or `Optional`; for domain objects, declare in Javadoc or annotate `@Nullable` if you must

### The caller must decide

The last box in the picture: when a method returns `Optional`, the **caller** has to decide what absence means *in their context*, and the type forces them to:

| Caller | Decides |
|---|---|
| Web controller | 404 Not Found |
| Billing job | Skip this record and log |
| Login | Treat as "unknown user", return a generic error |
| Cache | Load from the database, then store |
| Admin tool | Create it |

The repository doesn't know which is right; it just tells the truth ("there isn't one"). That separation (the **provider reports, the consumer decides**) is the heart of the design. Throwing `NotFoundException` from the repository would force one policy on every caller.

### A checklist for a new method

1. Can the result be absent? → `Optional<T>`; can it be many? → a collection, empty if none
2. Can it fail in a way the caller can fix? → a precise exception (or a result type) with a message naming the values
3. Which parameters may be null? → none (`requireNonNull`); document otherwise
4. Are there flags or long parameter lists? → replace by types, enums, records or a builder
5. Is the returned structure safe to expose? → immutable or a copy
6. Is the name an honest description of what it does?
7. Is there a test for the empty, invalid and boundary cases?

### The whole answer, in one minute

> "`null` hides absence, so failures appear as NullPointerExceptions far from the cause. I make absence explicit: `Optional<T>` as a return type for lookups that may find nothing, empty collections instead of null, and never `Optional` for fields, parameters or collection elements. I work inside the Optional with `map`, `flatMap` and `filter`, and finish with `orElseThrow`, `orElseGet` or `ifPresent`, instead of `isPresent` followed by `get`. More importantly I validate once at the boundary, in constructors and compact record constructors, so inside the system objects are always valid and I can drop repeated null checks, and I design APIs that are hard to misuse: value types, enums instead of flags, clear exceptions, immutability. The provider reports honestly that there's nothing; the caller decides what that means."

### Reading the diagram

Four boxes: `find (by id)`, `store (maybe)`, `Optional (empty or value)` and `caller (must decide)`. **The last arrow ends with a person's decision: the empty-or-present answer travels out of the repository, and only the caller knows whether empty is a 404, a skipped record or a reason to create one.** Say where in the picture validation should happen, and why it should not be repeated in the other boxes.

### What an interviewer will push on

*"Where do you validate inputs?"* "Once, at the system boundary: the controller, message consumer or file reader, converting raw input into validated domain types whose constructors enforce the invariants. Inside the system I rely on those types instead of re-checking everywhere."

*"How do you design an API that's hard to misuse?"* "Use specific types instead of strings and flags, make invalid states unrepresentable, return empty collections or Optionals instead of null, fail fast with precise messages, keep objects immutable, and keep parameter lists short, with records or builders for more."

> **New words**
> - **Boundary:** where untrusted input enters the system.
> - **Invariant:** a condition that must always hold for an object.
> - **Value type:** a small type wrapping one concept, such as `Email`.
> - **Compact constructor:** a record constructor without a parameter list, used for validation.
> - **Defensive copy:** copying input so callers can't alter it later.
> - **Null object pattern:** a neutral stand-in object.
> - **Unrepresentable state:** a state the types make impossible to construct.
> - **Boolean trap:** an unreadable flag parameter.

### Check yourself

**1. Why validate in a constructor rather than in every method that uses the object?**
Then any existing object is valid by construction, replacing many scattered checks with one.

**2. Who should decide what an empty lookup means: the repository or the caller?**
The caller, because only it knows whether absence is an error, a skip or a case to create.
