## 1
### Behaviour: code as a value

Think of a **restaurant order slip**. The waiter doesn't cook; they hand the kitchen a slip saying *what to do* ("one masala dosa, no onions"). The slip is a small piece of instruction that travels from person to person and gets carried out later, by someone else, possibly more than once. In most programs, data (a number, a name) travels around like this, but *instructions* stay glued to the place they're written. A **lambda** lets you write an instruction on a slip and hand it to another method: "run this when you're ready".

The caption: *"A lambda is an instance of a functional interface."* The picture shows one box: `lambda (x -> x * 2)`.

### The problem lambdas solve

Suppose you need to sort names by length. Before Java 8 (2014) you wrote this:

```java
Collections.sort(names, new Comparator<String>() {
    @Override
    public int compare(String a, String b) {
        return Integer.compare(a.length(), b.length());
    }
});
```

Six lines to say one thing: "compare by length". An anonymous class has to name the interface, the method, the parameter types and the return type, all of which the compiler already knows. The lambda form:

```java
names.sort((a, b) -> Integer.compare(a.length(), b.length()));
// or even shorter, using a method reference and a helper:
names.sort(Comparator.comparingInt(String::length));
```

Same behaviour, a single line, and the reader's attention goes to the *idea* rather than the ceremony.

### Anatomy of a lambda

```
(a, b) -> Integer.compare(a.length(), b.length())
 └─┬─┘    └────────────────────┬─────────────────┘
parameters                     body (an expression, or a { block } with return)
```

Forms you'll meet:

| Form | Example |
|---|---|
| One parameter, no parentheses needed | `x -> x * 2` |
| Several parameters | `(a, b) -> a + b` |
| No parameters | `() -> 42` |
| Explicit types (rarely needed) | `(String s) -> s.trim()` |
| Block body with `return` | `x -> { var y = x * 2; return y + 1; }` |
| Method reference | `String::length`, `System.out::println`, `Order::new` |

The compiler infers parameter types from **where the lambda is used** (its *target type*).

### Functional interfaces: the type of a lambda

A lambda has no type of its own. It always becomes an instance of a **functional interface**: an interface with **exactly one abstract method** (SAM, "single abstract method").

```java
@FunctionalInterface
interface Discount {                        // one abstract method → eligible
    long apply(long priceInPaise);
}

Discount tenPercent = p -> p - p / 10;      // the lambda IS a Discount
long sale = tenPercent.apply(50_000);        // 45_000
```

The compiler matches the lambda's shape to that one method: one `long` parameter, returning `long`. `@FunctionalInterface` is optional but useful: it makes the compiler **reject** the interface if someone later adds a second abstract method and silently breaks every lambda that targets it. Interfaces may still have `default` and `static` methods (they aren't abstract), and `Comparator` even redeclares `equals` from `Object` without counting.

`Runnable`, `Comparator`, `Callable`, `ActionListener` and many older interfaces already qualify, so existing APIs accepted lambdas the day they arrived.

### What the compiler does underneath

A lambda is **not** just an anonymous inner class in disguise. The compiler turns the body into a hidden private method and, at first execution, an `invokedynamic` instruction asks the JVM to build the functional-interface object (using `LambdaMetafactory`). Practical consequences:

- No separate `.class` file per lambda on disk (anonymous classes produce `Outer$1.class` etc.)
- A lambda that captures nothing can be **one shared instance** (no allocation per use); one that captures variables allocates a small object per creation
- Inside a lambda, `this` means the **enclosing** class, whereas inside an anonymous class `this` is the anonymous object itself
- Stack traces show names such as `lambda$process$0`, which can feel cryptic; extract a named method if a lambda grows complicated

### Capturing variables

A lambda body can use local variables from the surrounding method, provided they are **effectively final** (never reassigned after initialisation):

```java
int rate = 18;                                          // effectively final
Function<Long, Long> withGst = price -> price + price * rate / 100;   // captures `rate`

rate = 28;                                              // COMPILE ERROR above: rate is no longer effectively final
```

Why the restriction? The lambda may run *later*, on another thread, after the method has returned and its stack frame is gone. The lambda carries a **copy** of the value; if the variable could change, the copy and the original would silently diverge, and a mutable captured local would be a data race. Fields are different: a lambda can read and write instance and static fields (through `this` or the class), and that is where hidden shared mutable state sneaks in.

Common workarounds when you "need" a counter inside a lambda:

```java
var counter = new AtomicInteger();                       // a final reference to a thread-safe box
items.forEach(i -> counter.incrementAndGet());
// better: avoid the shared counter altogether
long n = items.stream().filter(...).count();
```

### Why this changes how you design

When behaviour is a value, you can:

1. **Pass it** (`list.sort(byPrice)`, `executor.submit(() -> ...)`)
2. **Return it** (a method that builds a `Predicate` from configuration)
3. **Store it** (a `Map<String, Handler>` instead of an `if/else` chain)
4. **Combine it** (`filterA.and(filterB)`)

This is the **strategy pattern** without the boilerplate: instead of an interface, three implementing classes and a factory, you pass the one differing line.

```java
Map<String, BinaryOperator<Long>> ops = Map.of("add", (a, b) -> a + b, "mul", (a, b) -> a * b);
long r = ops.get(op).apply(6L, 7L);          // 13 or 42, no switch needed
```

### Reading the diagram

One box: `lambda (x -> x * 2)`. **The box is the instruction itself, not its result: nothing has been multiplied yet; it's a recipe waiting to be called.** Say which functional interface would hold `x -> x * 2` if `x` and the result were both `int`.

### What an interviewer will push on

*"What is a lambda in Java and what type is it?"* "A concise way to write an implementation of a functional interface, one with a single abstract method. A lambda has no type of its own; the compiler infers the interface from context and creates an instance, typically through `invokedynamic`."

*"Why must captured local variables be effectively final?"* "The lambda can outlive the method and run on another thread, so it captures a copy of the value; forbidding reassignment prevents the copy and the original from diverging and avoids races on locals. Fields can be mutated, which is where shared state hides."

> **New words**
> - **Lambda:** a short anonymous function written as `params -> body`.
> - **Functional interface:** an interface with exactly one abstract method.
> - **Target type:** the interface a lambda is being assigned to.
> - **Effectively final:** a variable that is never reassigned.
> - **Capture:** a lambda using a variable from its surrounding scope.
> - **Method reference:** a shorthand lambda, such as `String::length`.
> - **`invokedynamic`:** the bytecode instruction that links lambdas at run time.

### Check yourself

**1. What makes an interface "functional"?**
It has exactly one abstract method (default and static methods don't count).

**2. What does `this` mean inside a lambda?**
The enclosing class instance, unlike in an anonymous class where it refers to the anonymous object.

## 2
### Standard types: do not invent your own

You could declare a new interface for every lambda shape, but the JDK already ships a family covering nearly every case in `java.util.function`. The caption: *"`Function<T,R>`, `Predicate<T>`, `Supplier<T>`, `Consumer<T>`."* The picture adds `Function (one method)` and `caller (invokes later)`: `lambda → Function → caller`.

### The big four

Think in terms of **what goes in and what comes out**:

| Interface | Method | In → Out | Everyday meaning |
|---|---|---|---|
| `Function<T, R>` | `R apply(T t)` | T → R | Transform: *price → price with GST* |
| `Predicate<T>` | `boolean test(T t)` | T → boolean | Yes/no question: *is the order paid?* |
| `Supplier<T>` | `T get()` | nothing → T | Produce a value: *a fresh id, a default, a connection* |
| `Consumer<T>` | `void accept(T t)` | T → nothing | Do something with it: *print, save, send* |

```java
Function<String, Integer> length = String::length;
Predicate<Order> isPaid          = o -> o.status() == Status.PAID;
Supplier<UUID> newId             = UUID::randomUUID;
Consumer<Order> audit            = o -> log.info("order {}", o.id());

int n         = length.apply("namaste");       // 7
boolean ok    = isPaid.test(order);
UUID id       = newId.get();
audit.accept(order);
```

### Two-argument and special-case versions

| Interface | Shape | Example |
|---|---|---|
| `BiFunction<T,U,R>` | (T, U) → R | `(price, qty) -> price * qty` |
| `BiPredicate<T,U>` | (T, U) → boolean | `(user, role) -> user.has(role)` |
| `BiConsumer<T,U>` | (T, U) → nothing | `map.forEach((k, v) -> ...)` |
| `UnaryOperator<T>` | T → T (a `Function<T,T>`) | `String::trim`, `list.replaceAll(...)` |
| `BinaryOperator<T>` | (T, T) → T | `Integer::sum`, used in `reduce` |
| `Runnable` | nothing → nothing | tasks for threads |
| `Callable<V>` | nothing → V, may throw | tasks for executors |
| `Comparator<T>` | (T, T) → int | sorting |

### Primitive specialisations (avoid boxing)

`Function<Integer, Integer>` boxes every `int` into an `Integer` object. For hot paths use the primitive versions:

| Boxed | Primitive |
|---|---|
| `Function<Integer,Integer>` | `IntUnaryOperator` |
| `Predicate<Integer>` | `IntPredicate` |
| `Supplier<Long>` | `LongSupplier` |
| `Function<T,Integer>` | `ToIntFunction<T>` |
| `BinaryOperator<Integer>` | `IntBinaryOperator` |

The names follow a pattern: `Int`, `Long`, `Double` prefix; `ToIntFunction` = turns a T into an int. A stream of a million numbers with the boxed form allocates roughly a million short-lived objects; `mapToInt` and `IntStream` avoid that entirely.

### When to write your own

Create a custom functional interface only if it **adds meaning or a different shape**:

- It needs to throw a checked exception: `interface IoAction<T> { T run() throws IOException; }` (the standard ones can't)
- It has three or more parameters: `interface TriFunction<A,B,C,R>`
- A named domain concept improves readability and API documentation: `interface PriceRule { long apply(Cart c); }` (but even then `Function<Cart, Long>` is often enough)

Otherwise the standard types win because every library, stream method and teammate already knows them.

### Composing: functions that build functions

The standard interfaces carry `default` methods for combining:

```java
Predicate<Order> paid     = o -> o.status() == Status.PAID;
Predicate<Order> large    = o -> o.total() > 10_000_00;           // ₹10,000 in paise
Predicate<Order> vip      = paid.and(large);                        // both
Predicate<Order> either   = paid.or(large);
Predicate<Order> unpaid   = paid.negate();
Predicate<Order> notPaid2 = Predicate.not(paid);                    // handy with method references

Function<String, String> trim = String::trim;
Function<String, Integer> len = String::length;
Function<String, Integer> trimmedLength = trim.andThen(len);        // trim first, then length
Function<Integer, Integer> twice = x -> x * 2;
Function<Integer, Integer> plusOne = x -> x + 1;
twice.compose(plusOne).apply(5);                                    // twice(plusOne(5)) = 12
twice.andThen(plusOne).apply(5);                                    // plusOne(twice(5)) = 11
Function.identity();                                                // x -> x
```

Worked check: `twice.compose(plusOne).apply(5)`: first `plusOne(5) = 6`, then `twice(6) = 12`. `twice.andThen(plusOne).apply(5)`: `twice(5) = 10`, then `plusOne(10) = 11`. Remember: **compose** = run the argument first; **andThen** = run this one first.

### Method references: four kinds

| Kind | Syntax | Equivalent lambda |
|---|---|---|
| Static method | `Integer::parseInt` | `s -> Integer.parseInt(s)` |
| Bound instance | `log::info` or `System.out::println` | `msg -> log.info(msg)` |
| Unbound instance | `String::length` | `s -> s.length()` |
| Constructor | `ArrayList::new`, `Order::new` | `() -> new ArrayList<>()` |

Use a method reference when it reads more clearly than the lambda, and a lambda when you need to add or reorder something. Don't force it.

### A small design: pluggable pricing rules

```java
record Cart(long subtotal, boolean firstOrder, String city) {}

List<Function<Cart, Long>> discounts = List.of(
    c -> c.firstOrder() ? c.subtotal() / 10 : 0L,               // 10% off first order
    c -> c.subtotal() > 200_000 ? 5_000L : 0L,                  // ₹50 off big baskets
    c -> "Pune".equals(c.city()) ? 2_000L : 0L                  // local promotion
);

long totalDiscount = discounts.stream().mapToLong(d -> d.apply(cart)).sum();
```

Adding a new rule is a new list element, with no edits to the loop, and each rule is tested on its own.

### Checked exceptions and lambdas

The standard interfaces don't declare `throws`, so this won't compile:

```java
paths.forEach(p -> Files.delete(p));      // COMPILE ERROR: unreported IOException
```

Options: wrap in the lambda (`try { ... } catch (IOException e) { throw new UncheckedIOException(e); }`), extract a small helper method that does the wrapping, or define your own throwing interface as above. Don't swallow the exception just to appease the compiler.

### Reading the diagram

Three boxes: `lambda (x -> x * 2)`, `Function (one method)` and `caller (invokes later)`. **The lambda is wrapped as an object implementing the interface, and the caller is the one who decides when to call its single method.** Say which of the four big interfaces fits "take an order and write it to the audit log".

### What an interviewer will push on

*"Name the core functional interfaces and what they're for."* "`Function` transforms T into R, `Predicate` answers yes/no, `Supplier` produces a value, and `Consumer` performs an effect; there are Bi- versions for two arguments, `UnaryOperator` and `BinaryOperator` where types match, and primitive variants like `IntPredicate` to avoid boxing."

*"What's the difference between `compose` and `andThen`?"* "`f.compose(g)` runs g first and then f; `f.andThen(g)` runs f first and then g."

> **New words**
> - **`Function<T,R>`:** transforms a T into an R.
> - **`Predicate<T>`:** tests a T and returns a boolean.
> - **`Supplier<T>`:** produces a T from nothing.
> - **`Consumer<T>`:** accepts a T and returns nothing.
> - **`UnaryOperator` / `BinaryOperator`:** functions whose input and output types match.
> - **Boxing:** wrapping a primitive in an object.
> - **Composition:** building a new function out of existing ones.

### Check yourself

**1. Which interface represents "has no input and produces a value"?**
`Supplier<T>`.

**2. Why prefer `IntPredicate` over `Predicate<Integer>` in a hot loop?**
It avoids boxing every `int` into an `Integer` object.

## 3
### Delay: run it only if needed

A lambda isn't only shorthand; it lets you **postpone work**. The caption: *"A supplier postpones work and can be retried or cached."* The picture's last box: `capture (final locals)`, what the postponed work carries with it.

### Eager versus lazy

Think of a **tiffin service**. Eager: the cook prepares your lunch at 6 a.m. whether or not you'll be home. Lazy: the cook prepares it only if you place an order at noon. If half the days you skip lunch, the lazy cook saves effort. A `Supplier` is that standing instruction: "here's how to make it, but don't make it yet".

```java
// Eager: the expensive message is built every time, even when DEBUG logging is off
log.debug("state: " + order.toJson());

// Lazy: the supplier runs only if DEBUG is enabled
log.debug("state: {}", () -> order.toJson());          // SLF4J 2 / Log4j2 style
```

If `toJson()` takes 200 µs and runs 50,000 times a second at a level that's switched off, the eager form wastes **10 seconds of CPU every second** across threads. The lazy form pays nothing until it's needed.

### Everyday places this appears

```java
Optional<User> u = repo.find(id);
User user = u.orElse(createDefaultUser());              // eager: creates a default EVERY time, even if found
User user2 = u.orElseGet(() -> createDefaultUser());    // lazy: only when empty
User user3 = u.orElseThrow(() -> new NotFoundException("user " + id));   // exception built only on failure

Map<String, List<Order>> byCustomer = new HashMap<>();
byCustomer.computeIfAbsent(customerId, k -> new ArrayList<>()).add(order);   // the list is created only if missing

Objects.requireNonNull(x, () -> "x must not be null: " + expensiveDescription());
```

The pattern to remember: **if computing the fallback has a cost or a side effect, pass a supplier**. `orElse(expensive())` is a classic subtle bug: if `createDefaultUser()` inserts a database row, it does so even when the user exists.

### Memoising: compute once, reuse

A supplier can also be wrapped to run **at most once**:

```java
class Lazy<T> implements Supplier<T> {
    private final Supplier<T> source;
    private volatile T value;
    Lazy(Supplier<T> source) { this.source = source; }
    public T get() {
        T v = value;
        if (v == null) {
            synchronized (this) {
                v = value;
                if (v == null) value = v = source.get();          // double-checked locking with volatile
            }
        }
        return v;
    }
}
Supplier<Config> config = new Lazy<>(() -> loadFromDisk());          // loads on first get(), then cached
```

Libraries ship this ready-made (`Suppliers.memoize` in Guava; `LazyConstant` is a preview feature in recent JDKs). Use it for expensive, rarely needed, immutable values (parsed configuration, compiled regex, a client that connects on first use). Don't reinvent it for something a framework already provides (Spring `@Lazy`).

### Retrying: passing the work, not the result

If you pass a *result*, you can't retry. If you pass the *work*, you can:

```java
static <T> T retry(int attempts, Supplier<T> work) {
    RuntimeException last = null;
    for (int i = 1; i <= attempts; i++) {
        try { return work.get(); }
        catch (RuntimeException e) { last = e; sleep(100L * i); }      // back off 100 ms, 200 ms, ...
    }
    throw last;
}

Invoice inv = retry(3, () -> billingClient.fetchInvoice(id));          // the call runs up to 3 times
```

The same shape underlies timeouts, circuit breakers, metrics wrappers and transaction templates: a method receives a lambda and wraps it with behaviour before and after.

```java
long timed = Timing.measure("fetchInvoice", () -> billingClient.fetchInvoice(id));
txTemplate.execute(status -> { repo.save(order); return order.id(); });   // begin, run your lambda, commit or roll back
```

This is the **execute-around** pattern: the framework owns the boilerplate (open, commit, close, retry), you supply only the interesting middle.

### What a captured lambda carries

When the delayed work runs, it needs the values it was written around. That is the **capture** from step 1: the lambda holds copies of the locals it used.

```java
Supplier<String> greeting() {
    String name = "Asha";                                // effectively final local
    return () -> "Namaste, " + name;                     // captures name
}
// after greeting() returns, its stack frame is gone, yet the supplier still knows "Asha"
```

Cautions about what gets carried:

1. **Memory:** the lambda keeps everything it captured alive. A lambda stored in a long-lived cache that captures a large request object (or `this`, which captures the whole enclosing instance) prevents garbage collection: a classic **memory leak**
2. **Staleness:** it captures the value *at creation*, so a later change to a mutable object it references is still visible, but a reassigned local isn't (and can't be, being effectively final)
3. **Thread context:** it doesn't carry thread-locals (security context, MDC logging ids, transaction) to the thread that eventually runs it; async frameworks need explicit propagation
4. **Exceptions:** if the supplier throws when finally invoked, the stack trace shows the *invoking* code and `lambda$...`, which is far from where it was created; add context to messages

### Laziness and streams (preview)

Streams are the biggest user of delayed work: `filter`, `map` and friends take lambdas that don't run until a terminal operation pulls elements. That is the next lesson. The point to remember here: **because lambdas are values, a pipeline can be assembled first and executed later**.

### Side effects and purity

Lambdas are safest when they are **pure**: same input, same output, no changes to anything outside. Pure lambdas can be run in any order, retried, cached or parallelised. A lambda that mutates shared state (adding to an outer list, incrementing a field, writing to a file) is order-dependent, breaks under parallel streams, and is hard to test. Prefer returning a value over mutating a captured structure; if you must have an effect, make it explicit with a `Consumer` and keep it at the edge.

### Choosing between a lambda, a method reference and a named method

| Situation | Prefer |
|---|---|
| One expression, obvious | Lambda: `x -> x * 2` |
| Just forwarding to an existing method | Method reference: `String::trim` |
| More than ~3 lines, or you need a stack-trace name | Extract a named method and reference it |
| Reused in several places | Named method or a constant `static final Predicate<Order> PAID = ...` |
| Needs documentation or tests of its own | Named method or small class |

### The whole answer, in one minute

> "A lambda is a compact implementation of a functional interface, one with a single abstract method, so behaviour becomes a value I can pass, return, store and combine. I use the standard types: `Function` to transform, `Predicate` to test, `Supplier` to produce, `Consumer` to act, with primitive variants where boxing matters, and I compose them with `and`, `or`, `andThen`. Lambdas capture effectively final locals as copies, so they can run later or elsewhere safely, but they also keep captured objects alive. Passing a supplier instead of a value defers expensive work, as in `orElseGet` or lazy logging, and allows retries, timing and transactions to wrap the work. I keep lambdas short and pure, and extract a named method when they grow."

### Reading the diagram

Four boxes: `lambda (x -> x * 2)`, `Function (one method)`, `caller (invokes later)` and `capture (final locals)`. **The last box hangs off the lambda: whatever locals it uses are copied into it and travel with the function to wherever the caller invokes it.** Say what a lambda stored in a static cache keeps alive if it captured a large request object.

### What an interviewer will push on

*"Why is `orElseGet` preferable to `orElse` when the default is expensive?"* "`orElse` evaluates its argument eagerly, whether or not the Optional has a value, while `orElseGet` takes a `Supplier` that runs only when it's empty, so no unneeded work or side effects."

*"What are the risks of lambdas capturing variables?"* "Only effectively final locals can be captured, and the lambda keeps them, and `this` if it uses instance members, reachable for as long as the lambda lives, which can leak memory in long-lived caches or callbacks; and capturing doesn't propagate thread-local context to whichever thread runs it."

> **New words**
> - **Eager / lazy:** computing now / only when needed.
> - **Memoise:** cache a computed result for reuse.
> - **Execute-around:** a method wrapping your lambda with setup and cleanup.
> - **Pure function:** output depends only on input, with no side effects.
> - **Side effect:** a change visible outside the function.
> - **Double-checked locking:** checking before and after taking a lock.
> - **Thread-local:** a value private to each thread.

### Check yourself

**1. Which is lazy: `opt.orElse(build())` or `opt.orElseGet(() -> build())`?**
`orElseGet`: `build()` runs only if the Optional is empty.

**2. Why can a long-lived lambda cause a memory leak?**
It keeps every captured object (and `this`, if used) reachable, so they can't be garbage collected.
