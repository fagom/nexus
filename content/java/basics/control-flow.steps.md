## 1
### Branch: one value in, one out

Think of the sorting trays at a Mumbai post office. A letter arrives, the clerk reads its PIN code's first digit, and drops it in exactly one tray: 4 for Maharashtra, 1 for Delhi, 6 for Kerala, and a "problem" tray for anything unreadable. Nobody drops a letter in two trays or forgets to drop it anywhere. That's what a **branch** is for: one input, one chosen path, one outcome.

The caption shows the modern Java way: `var label = switch (code) { case 200 -> "ok"; default -> "other"; };`. The picture shows one box: `input (status)`.

### The old tools

```java
// if / else
if (code == 200) {
    label = "ok";
} else if (code == 404) {
    label = "not found";
} else {
    label = "other";
}

// old-style switch statement
switch (code) {
    case 200:
        label = "ok";
        break;                 // forget this and execution FALLS THROUGH to the next case
    case 404:
        label = "not found";
        break;
    default:
        label = "other";
}
```

The old `switch` had three traps:

1. **Fall-through:** without `break`, execution continues into the next case. A forgotten `break` was a classic source of bugs (and a famous 1990 AT&T outage was blamed on a misplaced `break` in C)
2. It's a **statement**, so you assign `label` from inside each branch, and can forget one branch, leaving `label` unassigned or stale
3. It can't easily say "this returns a value"

### The modern switch expression

Since Java 14 (stable), `switch` can be an **expression** that produces a value, using arrows:

```java
String label = switch (code) {
    case 200 -> "ok";
    case 201, 202 -> "accepted";          // several values in one case
    case 404 -> "not found";
    case 500, 502, 503 -> "server error";
    default -> "other";
};
```

What changed:

- **`->` cases don't fall through.** No `break` needed
- **It yields a value.** The whole `switch` evaluates to one result, assigned once
- **Every path must produce a value** (or throw): the compiler checks
- Multiple labels per case with commas

When a case needs several statements, use a block and `yield`:

```java
int fee = switch (plan) {
    case "FREE" -> 0;
    case "PRO" -> {
        int base = 499;
        yield isAnnual ? base * 10 : base;     // yield returns the block's value
    }
    default -> throw new IllegalArgumentException("unknown plan " + plan);
};
```

### What you can switch on

`int`, `char`, `byte`, `short` (and their wrappers), `String`, **enums**, and since Java 21, **any object type with pattern matching** (see the sealed-types lesson):

```java
String describe(Object o) {
    return switch (o) {
        case Integer i when i > 100 -> "big int " + i;
        case Integer i -> "int " + i;
        case String s -> "string of length " + s.length();
        case null -> "nothing";
        default -> "something else";
    };
}
```

### Trace of one evaluation

```
code = 404
switch (404):
   case 200?   no
   case 201,202?   no
   case 404?   YES → value "not found"
(no other case is examined, no fall-through)
label = "not found"
```

### Loops, briefly

Branching chooses; loops repeat.

```java
for (int i = 0; i < 5; i++) { ... }              // counted loop
for (String name : names) { ... }                 // enhanced for: any Iterable or array
while (queue.size() > 0) { ... }                  // test first
do { ... } while (retry());                       // test last: body runs at least once
```

Control keywords: `break` (leave the loop), `continue` (skip to the next iteration), and labelled forms for nested loops (`outer: for (...) { ... break outer; }`). Prefer the enhanced `for` when you don't need the index; prefer streams or helper methods when the loop is just mapping and filtering.

Classic loop traps:

- **Off-by-one:** `i <= n` versus `i < n`
- **Modifying a collection while iterating it:** `ConcurrentModificationException`; use an `Iterator.remove()` or `removeIf`
- **Infinite loops:** forgetting to update the condition
- **Using a `float`/`double` loop counter:** accumulating error (`for (double x = 0; x != 1; x += 0.1)` never ends)

### if-else chains versus switch

| Use | When |
|---|---|
| `if / else if` | Conditions are different kinds of tests (ranges, combinations) |
| `switch` expression | One value selects among discrete cases; you want a result and compiler checks |
| **A map or polymorphism** | The cases keep growing, or each does substantial work; a `Map<String, Handler>` or an interface per case is cleaner than a 40-line switch |

### Reading the diagram

One box: `input (status)`. **The branch has one entrance, the status; the next step will show the box that decides, and the box that returns.** Say what the value of `label` would be for `code = 202`.

### What an interviewer will push on

*"What's the difference between the old `switch` statement and the new switch expression?"* "The old one falls through unless you `break`, and it's a statement, so each branch assigns separately. The expression form uses arrows with no fall-through, produces a single value, allows several labels per case, and the compiler checks that every input is covered."

*"When would you replace a switch with polymorphism or a map?"* "When the same switch appears in many places or each branch is large: adding a case then means editing many places. An interface with one implementation per case, or a map from key to handler, keeps additions local."

> **New words**
> - **Branch:** choosing one path of execution.
> - **Fall-through:** continuing into the next `case` when no `break`.
> - **Switch expression:** a `switch` that produces a value.
> - **`yield`:** returns a value from a block inside a switch expression.
> - **Enhanced `for`:** iterates elements without an index.
> - **Labelled break:** leaving an outer loop by name.

### Check yourself

**1. What does `case 201, 202 -> "accepted"` do?**
Matches either value and yields "accepted", with no fall-through.

**2. Why is a missing `break` in an old switch dangerous?**
Execution continues into the next case and runs code that was never meant to run.

## 2
### Exhaustive: let the compiler check

The great benefit of the new switch. The caption: *"Leave out `default` on enums and sealed types so a new case breaks the build instead of production."* The picture adds `switch (cases)` and `value (returned)`: `input → switch → value`.

### The setup

A switch **expression** must produce a value for *every possible input*. That property is **exhaustiveness**. For an `int` or `String` the compiler can't know every value, so you must include a `default`. For an **enum** (a closed set), it can verify you listed every constant:

```java
enum Status { PENDING, PAID, SHIPPED, CANCELLED }

String message(Status s) {
    return switch (s) {
        case PENDING -> "Waiting for payment";
        case PAID -> "Packing your order";
        case SHIPPED -> "On the way";
        case CANCELLED -> "Cancelled";
        // no default!
    };
}
```

The compiler checks all four constants are covered. If this switch has no `default`, it compiles.

### The payoff: a new case breaks the build

Six months later someone adds `REFUNDED` to the enum:

```java
enum Status { PENDING, PAID, SHIPPED, CANCELLED, REFUNDED }
```

Every exhaustive switch *without* a `default` now fails to compile:

```
error: the switch expression does not cover all possible input values
```

The compiler gives you a **to-do list**: every place that must now decide what to do with refunds. Compare the alternatives:

| Style | What happens when `REFUNDED` is added |
|---|---|
| Exhaustive switch, **no default** | Compile error at each switch: you handle it deliberately |
| Switch with `default -> "Unknown"` | Silently returns "Unknown" in production; a customer sees nonsense |
| Switch with `default -> throw ...` | Fails at run time, maybe weeks later, maybe in a rarely-run path |
| `if/else if` chain on the enum | No checks at all |

So the caption's advice is a design rule: **on enums and sealed types, don't write `default`**, because `default` turns a compile-time check into a silent catch-all. (If you must have a fallback for a *non-closed* type like `String`, a `default` that throws is better than one returning a plausible value.)

### Sealed types: exhaustiveness for hierarchies

Java 17+ **sealed** classes restrict which classes may extend them, creating a closed set, and switch can check them with pattern matching (Java 21):

```java
sealed interface Payment permits Card, Upi, Cash {}
record Card(String last4) implements Payment {}
record Upi(String vpa) implements Payment {}
record Cash() implements Payment {}

String receipt(Payment p) {
    return switch (p) {
        case Card c -> "Card ending " + c.last4();
        case Upi u -> "UPI " + u.vpa();
        case Cash c -> "Cash";
    };    // exhaustive: add `record Wallet() implements Payment` and this stops compiling
}
```

This is the modern way to model "one of several shapes" (algebraic data types), and it makes **adding a case a guided refactor** instead of a hunt.

### Switch statements are not (always) exhaustive

An old-style switch **statement** (not an expression) isn't required to be exhaustive, unless it uses pattern matching or `null` cases. So `switch (status) { case PAID -> ship(); }` compiles and silently ignores the other constants. To force the check, use it as an expression, or assign the result:

```java
var unused = switch (s) { case PENDING -> 1; case PAID -> 2; ... };   // clumsy but enforced
```

Better: make the switch return the useful thing, so it's naturally an expression.

### What if the enum value is null?

`switch (s)` on a `null` enum throws `NullPointerException` (unless there's a `case null`, Java 21). Validate at boundaries.

### Defensive `default` for external data

Where the input comes from outside (a JSON string, a database column, a message from another service that might be newer than your code), you **can't** rely on the enum being closed at run time:

```java
Status parse(String raw) {
    try { return Status.valueOf(raw); }
    catch (IllegalArgumentException e) { return Status.UNKNOWN; }   // model "unknown" explicitly
}
```

Parse at the boundary into your closed type (with an explicit `UNKNOWN` if the world can send surprises), then use exhaustive switches inside your code.

### Same idea elsewhere

The principle is "make illegal or unhandled states unrepresentable or compile-time errors": Kotlin's `when` on sealed classes, Rust's `match`, TypeScript's `never` exhaustiveness trick, Scala's sealed traits. Java now has it too.

### Reading the diagram

Three boxes: `input (status)` → `switch (cases)` → `value (returned)`. **The middle box is where the compiler stands guard: if some input has no arm, the chain breaks at build time, not at run time.** Say which constants the switch must list if `Status` has five values.

### What an interviewer will push on

*"Should a switch over an enum have a default?"* "Not if the switch is an expression over a closed enum or sealed type. Without a default, adding a new constant fails compilation at every switch that must handle it. A default would hide the new case behind a catch-all. For open-ended input like strings I'd use a default that throws."

*"What are sealed types good for?"* "They define a closed set of subtypes, so a switch over them can be checked for exhaustiveness. Combined with records, they model alternatives like payment methods, and adding a variant becomes a compiler-guided change."

> **New words**
> - **Exhaustive:** covers every possible input.
> - **Enum:** a fixed set of named constants.
> - **Sealed type:** a class or interface with a permitted, closed list of subtypes.
> - **Pattern matching (`case Card c`):** testing a type and binding a variable.
> - **Record:** a compact immutable data class.
> - **Closed set:** a type whose possible values are all known.

### Check yourself

**1. What happens to a `default`-less switch expression when a new enum constant is added?**
It stops compiling, pointing to every place that needs updating.

**2. Why parse external strings into an enum at the boundary?**
So the rest of the code can use exhaustive switches on a closed type, with unknown values handled once, explicitly.

## 3
### Guards: return early

The last habit: how to keep branching readable. The caption: *"Handle invalid input first and leave the main logic flat."* The picture adds a `default (unknown)` box for the "everything else" path.

### The pyramid of doom

```java
double price(Order order) {
    if (order != null) {
        if (order.items() != null && !order.items().isEmpty()) {
            if (order.customer() != null) {
                if (order.customer().isActive()) {
                    double total = 0;
                    for (Item item : order.items()) { total += item.price() * item.qty(); }
                    return total;
                } else {
                    throw new IllegalStateException("inactive customer");
                }
            } else {
                throw new IllegalArgumentException("no customer");
            }
        } else {
            throw new IllegalArgumentException("no items");
        }
    } else {
        throw new IllegalArgumentException("no order");
    }
}
```

Four levels deep before the real work. The reader must hold four conditions in their head, and the error for each condition sits far away from its test.

### Guard clauses

Invert each check and **leave immediately** when something is wrong:

```java
double price(Order order) {
    if (order == null) throw new IllegalArgumentException("no order");
    if (order.items() == null || order.items().isEmpty()) throw new IllegalArgumentException("no items");
    if (order.customer() == null) throw new IllegalArgumentException("no customer");
    if (!order.customer().isActive()) throw new IllegalStateException("inactive customer");

    double total = 0;
    for (Item item : order.items()) {
        total += item.price() * item.qty();
    }
    return total;                       // the happy path, flat and at the left margin
}
```

Benefits:

- **Flat structure:** the main logic isn't buried
- **Locality:** each rule and its error message sit together
- **Easier changes:** adding a rule adds one line
- **The "happy path" reads top to bottom**

The same principle applies in loops: `continue` for items to skip, instead of wrapping the body in an `if`:

```java
for (Order o : orders) {
    if (o.isCancelled()) continue;
    if (o.items().isEmpty()) continue;
    process(o);
}
```

(One caution: don't let a method have a dozen exits scattered everywhere; guards at the top, one clear result at the bottom, is the sweet spot.)

### Validate once, at the boundary

Putting guards in every method duplicates checks. Better: check at the **edge** (the controller, the constructor) and pass **valid-by-construction** types inward. The classes lesson shows constructors that refuse invalid state, so deeper code needs fewer guards.

Useful standard helpers:

```java
Objects.requireNonNull(order, "order");           // throws NullPointerException with a message
Objects.requireNonNullElse(name, "guest");
Objects.checkIndex(i, list.size());               // IndexOutOfBoundsException
if (qty <= 0) throw new IllegalArgumentException("qty must be positive: " + qty);
```

Choose the exception type to say what's wrong: `IllegalArgumentException` (bad argument), `IllegalStateException` (wrong time to call), `NullPointerException` (null where not allowed), `UnsupportedOperationException`, and your own domain exceptions.

### Guards in switch: `when`

Since Java 21, a pattern case can carry a **guard** (`when`):

```java
String classify(Object o) {
    return switch (o) {
        case Integer i when i < 0 -> "negative";
        case Integer i when i == 0 -> "zero";
        case Integer i -> "positive";
        case String s when s.isBlank() -> "blank text";
        case String s -> "text";
        default -> "other";
    };
}
```

Order matters: cases are tried top to bottom, and the compiler rejects a case that's unreachable because an earlier one already covers it (a dominated pattern).

### The `default` arm and the unknown

The picture's `default (unknown)` box is the route for "none of the above". Decide on purpose what it does:

| Situation | Sensible default |
|---|---|
| Closed enum/sealed type | **No default** (step 2) |
| External string that must be one of a few values | `default -> throw new IllegalArgumentException("unknown: " + x)` |
| A tolerant reader (ignore unknown event types) | `default -> { log.warn("ignoring {}", x); yield Result.IGNORED; }` |
| A fallback with a safe meaning (unknown country → "global" pricing) | A named, documented default value |

### Common branching smells and fixes

| Smell | Fix |
|---|---|
| Deep nesting | Guard clauses; extract a method |
| Boolean flags changing a method's behaviour (`process(order, true, false)`) | Separate methods or an options object/enum |
| `if (x == true)` or `return cond ? true : false;` | `if (x)`; `return cond;` |
| Repeated `switch` on the same type in many places | Polymorphism, or a sealed type with a single switch per operation |
| Magic numbers in conditions (`if (code == 4)`) | Named constants or enums |
| Complex condition | Name it: `boolean eligible = age >= 18 && kycDone && !blocked;` |
| `else` after `return` | Remove the `else`, so the code stays flat |

### A short exercise in refactoring

```java
// before
String shipping(double weightKg, boolean express, String zone) {
    String result;
    if (weightKg <= 0) {
        result = "invalid";
    } else {
        if (express) {
            if (zone.equals("LOCAL")) result = "₹99";
            else result = "₹249";
        } else {
            if (weightKg < 1) result = "₹40";
            else result = "₹70";
        }
    }
    return result;
}

// after
String shipping(double weightKg, boolean express, String zone) {
    if (weightKg <= 0) throw new IllegalArgumentException("weight must be positive");
    if (express) return zone.equals("LOCAL") ? "₹99" : "₹249";
    return weightKg < 1 ? "₹40" : "₹70";
}
```

Fewer lines, no mutable `result`, and the invalid case is an error instead of a magic string.

### The whole answer, in one minute

> "I use `if` for different kinds of tests and the switch expression when one value selects among discrete cases. The arrow form has no fall-through and yields a value. On enums and sealed types I leave out `default`, so adding a constant breaks the build at every switch that must handle it, instead of silently taking a catch-all in production; for open-ended input like strings I use a default that throws. To keep logic readable I write guard clauses: reject invalid input first with a clear exception and leave the happy path flat, validating once at the boundary so inner code can rely on valid types."

### Reading the diagram

Four boxes now: `input (status)`, `switch (cases)`, `value (returned)` and `default (unknown)`. **The default box hangs off the side: a deliberate exit for the unexpected, drawn apart from the main flow.** Say what each of the main-flow boxes would be for the `shipping` method above, and what the side box does.

### What an interviewer will push on

*"What are guard clauses and why use them?"* "Checks at the top of a method that handle invalid or special cases and return or throw immediately, so the main logic is not nested inside conditions. The code reads top to bottom, each rule sits next to its error, and adding a rule is one line."

*"Which exception for a bad argument versus a bad state?"* "`IllegalArgumentException` when the caller passed something invalid, `IllegalStateException` when the call is invalid for the object's current state, and `NullPointerException` via `requireNonNull` for unexpected nulls."

> **New words**
> - **Guard clause:** an early check that returns or throws.
> - **Happy path:** the main flow when everything is valid.
> - **`when` guard:** an extra condition on a pattern case.
> - **Dominated pattern:** a case made unreachable by an earlier case.
> - **Boundary:** where outside data enters the program.
> - **Magic number:** an unexplained literal in code.

### Check yourself

**1. What is the main benefit of guard clauses over nested `if`s?**
The main logic stays flat and readable, and each rule sits beside its error handling.

**2. Which exception type signals "this object isn't ready for that call"?**
`IllegalStateException`.
