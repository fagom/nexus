## 1
### Close: name the alternatives

Think of a **railway ticket's status**: it can be *Confirmed*, *RAC* (reservation against cancellation) or *Waitlisted*, and **nothing else**. Each comes with different details: a Confirmed ticket has a coach and berth; a Waitlisted one has a queue position. A new status (say, "Chart prepared") is a big event, and everybody who handles tickets must be told.

In code, that shape, "exactly one of these kinds, each with its own data", is called a **sum type** or **algebraic data type**. Java 17 added **sealed types** to model it. The caption: *"`sealed interface Result permits Success, Failure {}`."* The picture shows one box: `Result (sealed)`.

### The problem with open hierarchies

```java
interface Result {}
class Success implements Result { ... }
class Failure implements Result { ... }
```

Anyone, anywhere, in any jar, may write `class Timeout implements Result`. So when you handle a `Result`, you can never be sure you've seen every kind, and the compiler can't help.

### Sealing it

```java
public sealed interface Result<T> permits Success, Failure {}

public record Success<T>(T value) implements Result<T> {}
public record Failure<T>(String reason, int code) implements Result<T> {}
```

`sealed ... permits` restricts which classes may implement the interface. Each permitted subtype must be:

- `final` (records are implicitly final), or
- `sealed` itself (continuing the closed hierarchy), or
- `non-sealed` (explicitly re-opening it)

If the permitted classes are in the same file, `permits` can be omitted (the compiler infers them).

### A closed family, written down

```
Result<T>  (sealed)
 ├── Success<T>(value)
 └── Failure<T>(reason, code)
```

A `Result` is **either** a `Success` **or** a `Failure`, never a third thing, and the compiler knows it. Contrast with an enum: an enum is a closed set where every case has the **same shape**; a sealed hierarchy is a closed set where each case can have **different data**.

### More examples of alternatives

```java
sealed interface PaymentMethod permits Card, Upi, NetBanking, Cash {}
record Card(String last4, String network) implements PaymentMethod {}
record Upi(String vpa) implements PaymentMethod {}
record NetBanking(String bankCode) implements PaymentMethod {}
record Cash() implements PaymentMethod {}

sealed interface Shape permits Circle, Rect, Triangle {}
record Circle(double r) implements Shape {}
record Rect(double w, double h) implements Shape {}
record Triangle(double b, double h) implements Shape {}

sealed interface Event permits OrderPlaced, OrderPaid, OrderShipped {}
```

Natural uses: **results** (success or error), **parsed ASTs** (expressions: number, add, multiply), **commands and events** in event-driven systems, **API response variants**, **state machines** (each state carries its own data), **optional values** (`Some` / `None`).

### Why not a class with a type field?

```java
class Result { String type; Object value; String reason; Integer code; }    // "tagged union" done badly
```

Every field exists for every instance: a `Success` has a meaningless `reason`; a `Failure` has a null `value`; nothing stops `type = "success"` with `reason` set. Illegal states are representable. With sealed records, **illegal states are unrepresentable**: a `Success` has no `reason` field at all.

### Why not exceptions or `null`?

| Style | Weakness |
|---|---|
| Return `null` for failure | Caller forgets to check; no reason is carried |
| Throw an exception | Fine for *exceptional* conditions; heavy for expected outcomes (validation failures, "not found"); not visible in the signature (unchecked) |
| Return a `Result<T>` | The signature says "this can fail"; the caller **must** handle both cases (with the exhaustive switch of the next step) |

Neither replaces exceptions for programming errors or truly exceptional I/O failures, but for **expected alternative outcomes** a sealed result type is explicit and checkable.

### Sealed classes, not just interfaces

```java
public abstract sealed class Account permits Savings, Current {}
public final class Savings extends Account { ... }
public non-sealed class Current extends Account { ... }       // others may extend Current
```

The keywords: `sealed` (restricted), `permits` (the allowed list), `final` / `sealed` / `non-sealed` (what each subclass must declare). Permitted subclasses must be in the same module (or same package if unnamed).

### Reading the diagram

One box: `Result (sealed)`. **The box is closed on all sides: no new arrows to subtypes can be drawn from outside the file that defines it.** Say which two subtypes the next step adds to the picture.

### What an interviewer will push on

*"What are sealed types for?"* "They define a closed set of subtypes, so the compiler knows all the alternatives. Combined with records, they model sum types like a result that is success or failure, with different data for each, and enable exhaustive switches without a default."

*"Enum versus sealed interface?"* "An enum is a closed set of values that all have the same shape. A sealed interface is a closed set of types that can each carry different data. If every case is just a name with the same fields, I'd use an enum; if the cases differ, a sealed hierarchy of records."

> **New words**
> - **Sealed type:** a class or interface with a restricted list of subtypes.
> - **`permits`:** declares the allowed subtypes.
> - **`non-sealed`:** a permitted subclass that re-opens extension.
> - **Sum type / algebraic data type:** a value that is exactly one of several alternatives.
> - **Illegal state unrepresentable:** the type can't express an invalid combination.
> - **Tagged union:** a value with a tag and a payload.

### Check yourself

**1. What must each permitted subclass of a sealed type declare?**
`final`, `sealed` or `non-sealed` (records are implicitly final).

**2. Why is a single class with `type` and nullable fields worse than sealed records?**
It can represent invalid combinations, such as a success carrying a failure reason; sealed records make those states impossible.

## 2
### Match: take it apart

Once the alternatives are closed, you need a clean way to **ask which one you have** and **get at its contents**. The caption: *"`case Success(var value) -> ...` tests the type and binds the field."* The picture adds `Success (value)` and `Failure (reason)` under `Result`.

### The old way: instanceof and casts

```java
if (r instanceof Success) {
    Success<String> s = (Success<String>) r;            // unchecked cast
    use(s.value());
} else if (r instanceof Failure) {
    Failure<String> f = (Failure<String>) r;
    log(f.reason());
}
```

Verbose, repetitive, and the compiler can't tell you that you forgot a case.

### Pattern matching for `instanceof` (Java 16)

```java
if (r instanceof Success<String> s) {                   // test and declare in one step
    use(s.value());
}
```

If `r` is a `Success`, `s` is bound with the right type: no cast. The binding is in scope only where the test is known to be true (`if (!(r instanceof Success<String> s)) return; use(s.value());` also works).

### Pattern matching for `switch` (Java 21)

```java
String describe(Result<String> r) {
    return switch (r) {
        case Success<String> s -> "ok: " + s.value();
        case Failure<String> f -> "failed (" + f.code() + "): " + f.reason();
    };
}
```

Each `case` has a **type pattern**: it tests the runtime type and binds a variable.

### Record patterns: destructuring

The caption's `case Success(var value)` goes one step further: it **takes the record apart** and binds its components directly:

```java
return switch (r) {
    case Success<String>(var value) -> "ok: " + value;
    case Failure<String>(var reason, var code) -> "failed (" + code + "): " + reason;
};
```

No accessor calls: `value`, `reason` and `code` are variables, typed automatically. **Nested** patterns reach several levels deep:

```java
record Point(int x, int y) {}
record Line(Point from, Point to) {}

String kind(Object o) {
    return switch (o) {
        case Line(Point(var x1, var y1), Point(var x2, var y2)) when x1 == x2 -> "vertical";
        case Line(Point(var x1, var y1), Point(var x2, var y2)) when y1 == y2 -> "horizontal";
        case Line l -> "slanted";
        case null -> "nothing";
        default -> "unknown";
    };
}
```

### Guards with `when`

A case may add a condition:

```java
case Success<Integer>(var n) when n > 100 -> "big";
case Success<Integer>(var n) -> "small";
```

Cases are tried **top to bottom**; put specific (guarded) cases before general ones. The compiler rejects a case that an earlier one makes unreachable ("dominated").

### A worked example: an expression evaluator

```java
sealed interface Expr permits Num, Add, Mul, Neg {}
record Num(double value) implements Expr {}
record Add(Expr left, Expr right) implements Expr {}
record Mul(Expr left, Expr right) implements Expr {}
record Neg(Expr operand) implements Expr {}

static double eval(Expr e) {
    return switch (e) {
        case Num(var v) -> v;
        case Add(var l, var r) -> eval(l) + eval(r);
        case Mul(var l, var r) -> eval(l) * eval(r);
        case Neg(var o) -> -eval(o);
    };
}

// (2 + 3) * -4
eval(new Mul(new Add(new Num(2), new Num(3)), new Neg(new Num(4))));    // -20.0
```

Trace:

```
eval(Mul(Add(2,3), Neg(4)))
  → eval(Add(2,3)) * eval(Neg(4))
  → (eval(2) + eval(3)) * (-eval(4))
  → (2 + 3) * (-4) = -20
```

A compiler or calculator in a dozen lines, with no `instanceof` chains and no visitor boilerplate. Adding an operation (printing, simplifying) is **a new function with one switch**, without touching the classes.

### Patterns versus polymorphism: two ways to organise

| Style | Adding a new **operation** | Adding a new **type** |
|---|---|---|
| **Methods on the types** (OOP polymorphism) | Edit every class | Easy: one new class |
| **Sealed types + switch** (functional style) | Easy: one new function | Compiler lists every switch to update |

Neither is universally better (this is the "expression problem"). Use **polymorphism** when the set of types is open and behaviour is central to each type; use **sealed + switch** when the set of types is closed and you have many operations over them (parsers, results, events, protocol messages).

### `null` in patterns

A switch on `null` throws `NullPointerException` unless it has `case null`. Make that explicit for data from outside; for domain types, don't let null in at all.

### Generic sealed types and pattern limits

Type patterns on generics are checked against the **erased** type: `case Success<String> s` is allowed when the compiler can prove the type argument from the selector's declared type (`Result<String>`); otherwise you get an "unchecked" error. Records and sealed generics are best used with the type argument known.

### Everyday library use

```java
Object o = fetch();
String text = switch (o) {
    case Integer i -> "int " + i;
    case Long l -> "long " + l;
    case String s when s.isBlank() -> "blank";
    case String s -> "string " + s;
    case int[] a -> "int array of " + a.length;
    default -> o.toString();
};
```

A tidy replacement for `instanceof` ladders, such as in `equals` implementations, JSON tree walkers or event dispatchers.

### Reading the diagram

Three boxes: `Result (sealed)` with two children, `Success (value)` and `Failure (reason)`. **The labels in brackets are the data each case carries; `case Success(var value)` pulls exactly that field out.** Say which variable names `case Failure(var reason, var code)` binds.

### What an interviewer will push on

*"What is pattern matching in a switch?"* "Cases can be type patterns that test the runtime type and bind a variable, record patterns that also destructure components, and guards with `when`. It replaces instanceof chains and casts, and combined with sealed types the compiler checks exhaustiveness."

*"Sealed types or polymorphism for modelling alternatives?"* "If I have a closed set of cases and keep adding operations, sealed types with switches keep each operation in one function. If the set of types is open or behaviour belongs to each type, ordinary polymorphism fits better."

> **New words**
> - **Type pattern:** `case Success s`: tests a type and binds.
> - **Record pattern:** `case Success(var v)`: destructures a record.
> - **Guard (`when`):** an extra condition on a case.
> - **Binding variable:** the variable a pattern introduces.
> - **Dominated case:** unreachable because an earlier case covers it.
> - **Expression problem:** the trade-off between adding types and adding operations.
> - **Visitor pattern:** the older, heavier way to add operations to closed hierarchies.

### Check yourself

**1. What does `case Add(var l, var r)` do?**
Tests that the value is an `Add` and binds `l` and `r` to its two components.

**2. Why order guarded cases before general ones?**
Cases are tried top to bottom, so a general case first would swallow the specific ones.

## 3
### Safety: no forgotten case

The payoff of all the structure. The caption: *"Add a third type and every switch stops compiling until handled."* The picture adds `switch (handles all)`.

### Exhaustiveness for sealed types

When the selector is a sealed type, the compiler knows the full list of subtypes, so a `switch` **expression** (or a pattern switch) must cover them all, **without** a `default`:

```java
String render(Result<String> r) {
    return switch (r) {
        case Success<String>(var v) -> "ok: " + v;
        case Failure<String>(var reason, var code) -> "error " + code + ": " + reason;
    };
}
```

Now a teammate adds a third alternative:

```java
public sealed interface Result<T> permits Success, Failure, Pending {}
public record Pending<T>(Duration retryAfter) implements Result<T> {}
```

**Every switch over `Result` that lacks a `Pending` case stops compiling:**

```
error: the switch expression does not cover all possible input values
```

The compiler delivers a precise to-do list: the dozen places that must now decide what pending means. Compare with an open hierarchy and `default`: the new case would flow into the `default` branch in production, perhaps showing "unknown error" to a customer, perhaps being treated as success.

### The `default` trap, again

Adding `default ->` to a sealed switch **disables the check** for any future subtype. Rule of thumb:

- Over a sealed type or enum, **no `default`**
- If you need a default behaviour for *some* cases, list them explicitly: `case Pending<String> p, Failure<String> f -> retryLater();`
- `default` is for open types (`Object`, strings, ints), where a throwing default is the safe choice

### Designing for change

Think of `permits` as a **versioned public contract**. Adding a subtype is a breaking change for consumers' switches: that is the *feature* inside one codebase (the compiler guides the migration), but across libraries it means a public sealed hierarchy shouldn't change lightly (consumers' code stops compiling when they upgrade). For an API intended to stay extensible, don't seal it.

### Modelling states precisely

Sealed records make "impossible states" unrepresentable. Compare modelling an order:

```java
// Weak: every field exists in every state
class Order { String status; Instant paidAt; String trackingNo; Instant deliveredAt; String cancelReason; }

// Strong: each state carries only what it can have
sealed interface Order permits Pending, Paid, Shipped, Delivered, Cancelled {}
record Pending(String id, List<Item> items) implements Order {}
record Paid(String id, List<Item> items, Instant paidAt) implements Order {}
record Shipped(String id, List<Item> items, Instant paidAt, String trackingNo) implements Order {}
record Delivered(String id, Instant deliveredAt) implements Order {}
record Cancelled(String id, String reason) implements Order {}
```

A function that needs a tracking number takes a `Shipped`, not an `Order`: **"a delivered order has no tracking-number field to read" is a compile-time fact.** Transitions become functions between types:

```java
static Shipped ship(Paid p, String trackingNo) { return new Shipped(p.id(), p.items(), p.paidAt(), trackingNo); }
// ship(pendingOrder, "X1") does not compile: a Pending can't be shipped
```

This is "make illegal states unrepresentable", one of the most powerful design ideas from typed functional programming, now first-class in Java.

### Error handling with results

A chain of operations that may fail, without exceptions:

```java
Result<User> user = findUser(id);
String text = switch (user) {
    case Success<User>(var u) -> "Hi " + u.name();
    case Failure<User>(var reason, var code) -> "Could not load user: " + reason;
};
```

You can add helper methods on the sealed interface (default methods) such as `map`, `flatMap`, `orElse`, for chaining. Libraries (Vavr's `Either`/`Try`, Arrow in Kotlin, Rust's `Result`) provide this; in Java, `Optional` is the built-in partial equivalent for the "absent" case.

When to throw instead: programming errors (illegal argument, null), unrecoverable system failures, or when every caller would just propagate the error anyway. When to return a result type: **expected** alternatives the caller must handle (validation, not found, rate-limited).

### Testing exhaustiveness

Because the compiler enforces it, you don't write tests to check every switch handles all cases; you write tests for what each case **does**. For the rare switch with a default over a *non-sealed* type, add a test with an unknown subtype.

### JSON and databases

Sealed hierarchies map to JSON with a discriminator field (Jackson `@JsonTypeInfo`/`@JsonSubTypes`, or custom logic) and to database rows with a `type` column plus nullable columns (or separate tables). Parse at the boundary into the sealed type, and unknown discriminators become a `Failure`/validation error, not an exception deep in your logic.

### The whole answer, in one minute

> "A sealed interface with records lists the exact alternatives, each with its own data, so illegal combinations can't be represented: a result is a Success or a Failure, an order is Pending, Paid, Shipped and so on. A pattern-matching switch tests the type and destructures the record in one step, with `when` guards for extra conditions. Because the compiler knows every subtype, the switch must be exhaustive and I leave out `default`, so adding a new subtype breaks the build at every switch that must handle it, rather than falling into a catch-all in production. I use sealed types with switches when the set of cases is closed and operations keep growing, polymorphism when the set is open, and exceptions for genuinely exceptional errors rather than expected alternative outcomes."

### Reading the diagram

Four boxes: `Result (sealed)`, `Success (value)`, `Failure (reason)` and `switch (handles all)`. **The last box sits below both cases: it only compiles if it has an arm for each box above it.** Say what appears in the picture, and what the compiler tells you, when a third type `Pending` is added.

### What an interviewer will push on

*"How do sealed types make code safer?"* "The compiler knows all subtypes, so a switch over them must be exhaustive. When someone adds a subtype, every switch that doesn't handle it fails to compile, instead of silently taking a default branch at run time. Combined with records, states carry only valid data."

*"What is 'make illegal states unrepresentable'?"* "Model alternatives with distinct types instead of one class with flags and nullable fields, so invalid combinations can't be constructed, such as a Delivered order with a missing delivery time or a Cancelled order with a tracking number."

> **New words**
> - **Exhaustive switch:** covers every possible subtype.
> - **Illegal states unrepresentable:** invalid combinations can't be built.
> - **Result type:** a value that is either a success or a failure.
> - **Discriminator:** a field naming which subtype a JSON object is.
> - **Breaking change:** a change that makes existing consumers stop compiling or working.
> - **Sum type:** a type that is exactly one of several alternatives.

### Check yourself

**1. What happens to existing switches when a new permitted subtype is added?**
Those without a `default` fail to compile until they handle it.

**2. Why avoid `default` in a switch over a sealed type?**
It turns off the compiler's check, so a future subtype would silently go to the catch-all.
