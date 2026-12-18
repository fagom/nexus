## 1
### Data: say what it holds

Think of a **receipt slip**. It carries a few facts (item, amount, date) and nothing else; no one expects a receipt to "behave". Two slips with the same facts are, for practical purposes, the same receipt. Writing a Java class just to carry facts like this used to need a page of boilerplate. The caption: *"`record Money(long cents, Currency currency) {}` is a complete value type."* The picture shows one box: `record (Money)`.

### The old way

```java
public final class Money {
    private final long cents;
    private final Currency currency;

    public Money(long cents, Currency currency) { this.cents = cents; this.currency = currency; }
    public long getCents() { return cents; }
    public Currency getCurrency() { return currency; }

    @Override public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof Money)) return false;
        Money m = (Money) o;
        return cents == m.cents && currency == m.currency;
    }
    @Override public int hashCode() { return Objects.hash(cents, currency); }
    @Override public String toString() { return "Money[cents=" + cents + ", currency=" + currency + "]"; }
}
```

Thirty lines to say two facts, and every time a field is added, four places must change together, or `equals` silently goes out of date.

### The record

```java
public record Money(long cents, Currency currency) {}
```

One line. The compiler generates:

- A **private final field** for each component
- A **canonical constructor** `Money(long, Currency)`
- **Accessors** named after the components: `m.cents()`, `m.currency()` (no `get` prefix)
- **`equals`** and **`hashCode`** based on *all* components
- **`toString`**: `Money[cents=500, currency=INR]`

A record is therefore a **value type**: its identity *is* its content.

```java
var a = new Money(500, Currency.getInstance("INR"));
var b = new Money(500, Currency.getInstance("INR"));
a.equals(b);          // true: same content
a == b;               // false: different objects (== still means identity)
Set.of(a, b);         // throws IllegalArgumentException: duplicate element (they are equal)
```

### What a record is, and is not

- **Implicitly final**: can't be extended
- **Fields are final**: shallowly immutable (a `List` component can still be mutated: copy it in the compact constructor with `List.copyOf`)
- **Can't declare extra instance fields**, but can have static fields, static methods and **instance methods**
- **Can implement interfaces**
- Not a replacement for entities with identity and changing state (a `Customer` whose address changes over time); a replacement for **DTOs, value objects, map keys, tuples, results, events**

```java
public record Money(long cents, Currency currency) implements Comparable<Money> {
    public static Money zero(Currency c) { return new Money(0, c); }          // static factory

    public Money plus(Money other) {                                           // behaviour on data
        if (!currency.equals(other.currency)) throw new IllegalArgumentException("currency mismatch");
        return new Money(Math.addExact(cents, other.cents), currency);
    }
    public String display() { return currency.getSymbol() + cents / 100 + "." + String.format("%02d", cents % 100); }
    @Override public int compareTo(Money o) { return Long.compare(cents, o.cents); }
}
```

### Why records matter in design

1. **Intent is visible**: "this is just data"
2. **Fewer bugs**: `equals`, `hashCode`, `toString` can't drift out of sync
3. **Immutability by default**, which is safe to share, cache and use as keys (see the equals-hashCode lesson)
4. **Fit modern Java**: pattern matching deconstructs records, sealed hierarchies of records model alternatives, streams produce records for groupings
5. **Serialisation**: Jackson 2.12+ and Gson understand records

```java
record Point(int x, int y) {}
record Line(Point from, Point to) {}

Object o = new Line(new Point(0, 0), new Point(3, 4));
if (o instanceof Line(Point(var x1, var y1), Point(var x2, var y2))) {      // Java 21 record patterns
    System.out.println(Math.hypot(x2 - x1, y2 - y1));                         // 5.0
}
```

### Memory and performance notes

A record is an ordinary class at run time: an object header plus the fields. `Money` above has a 12-byte header, 8 bytes for `cents`, 4 for the (compressed) reference: ~24 bytes. A million of them is ~24 MB plus the `Currency` objects (shared). Project Valhalla's *value classes* aim to remove the header and allow flat layouts later; today, for big numeric data prefer primitive arrays.

### When *not* to use a record

| Situation | Better |
|---|---|
| A JPA/Hibernate **entity** (needs a no-arg constructor, mutable fields, proxies) | Normal class (records can be used as embeddables in recent versions, or for query projections) |
| Many optional fields | Builder pattern or a regular class |
| State that changes through the life of the object | Normal class with encapsulated mutation |
| You need inheritance from a class | Not possible with records |
| Binary-compatible evolution of a public API | Adding a component changes the constructor and accessors: plan for it |

### Reading the diagram

One box: `record (Money)`. **The whole definition is the box: names and types of the components, and the compiler supplies everything else.** Say which of the generated members you would have to maintain by hand in the old version if you added a `String reference` field.

### What an interviewer will push on

*"What is a record?"* "A concise, shallowly immutable data class: you declare the components and the compiler generates private final fields, a canonical constructor, accessors, and `equals`, `hashCode` and `toString` based on all components. I use them for value objects, DTOs, events and map keys."

*"Are records fully immutable?"* "Their fields are final, but a component that is itself mutable, like a `List` or an array, can still change, so I copy mutable components defensively in a compact constructor."

> **New words**
> - **Record:** a compact immutable data class.
> - **Component:** a named field in a record header.
> - **Canonical constructor:** the constructor taking all components.
> - **Value object / value type:** equality by content, not identity.
> - **DTO:** data transfer object, a carrier of data between layers.
> - **Record pattern:** deconstructing a record in `instanceof` or `switch`.
> - **Shallow immutability:** the fields can't be reassigned, but referenced objects may change.

### Check yourself

**1. What accessor name does a record component `cents` get?**
`cents()`, with no `get` prefix.

**2. Why is a `record` with a `List` component only shallowly immutable?**
The field can't be reassigned, but the list object it points to can still be modified unless it's copied or made immutable.

## 2
### Validate: compact constructor

The caption: *"Reject bad values once, at creation."* The picture adds `constructor (validates)` and `value (immutable)`: `record → constructor → value`.

### The compact constructor

A record's header defines the components; the **compact canonical constructor** (no parameter list) runs your checks **before** the fields are assigned:

```java
public record Money(long cents, Currency currency) {
    public Money {                                          // note: no parentheses
        Objects.requireNonNull(currency, "currency");
        if (cents < 0) throw new IllegalArgumentException("cents must not be negative: " + cents);
    }
}
```

After the body runs, the compiler assigns `this.cents = cents; this.currency = currency;` automatically. You can **normalise** by reassigning the parameters:

```java
public record Email(String value) {
    public Email {
        Objects.requireNonNull(value);
        value = value.strip().toLowerCase(Locale.ROOT);                // normalise before storing
        if (!value.matches("[^@\\s]+@[^@\\s]+\\.[^@\\s]+")) throw new IllegalArgumentException("bad email: " + value);
    }
}
```

Now two emails typed as "Asha@Example.com " and "asha@example.com" become **equal** records. Because equality is by content, normalising at construction gives sensible equality for free.

### Why validating once matters

The rule from the classes lesson: a constructor that makes it impossible to build an invalid object. With records, that is a few lines, and the effect spreads:

```java
void charge(Money amount) {
    // no need to check amount != null or amount.cents() >= 0 here: a Money cannot exist unless valid
}
```

Every method that accepts a `Money` is **relieved** of repeating checks. This is the "parse, don't validate" idea: convert raw input (`long`, `String`) to a **rich type** at the boundary, and the type itself carries the proof.

Types that carry meaning also stop mix-ups:

```java
void transfer(long from, long to, long amount) { ... }              // which long is which?
transfer(100, 7, 5000);                                              // easy to swap by mistake

record AccountId(long value) {}
record Paise(long value) {}
void transfer(AccountId from, AccountId to, Paise amount) { ... }   // the compiler catches a swapped argument
```

### Defensive copies for mutable components

```java
public record Order(String id, List<String> items) {
    public Order {
        items = List.copyOf(items);          // immutable copy; rejects nulls; independent of the caller's list
    }
}
```

Without this, the caller keeps a handle on the same `ArrayList` and can modify the "immutable" order later. For arrays, clone in the constructor and in the accessor (or avoid arrays in records).

### Customising other members

You may override accessors, add static factories or extra constructors (which must delegate to the canonical one):

```java
public record Range(int lo, int hi) {
    public Range { if (lo > hi) throw new IllegalArgumentException(lo + " > " + hi); }
    public Range(int single) { this(single, single); }                // delegates
    public static Range of(int lo, int hi) { return new Range(lo, hi); }
    public int length() { return hi - lo; }
    public boolean contains(int x) { return x >= lo && x < hi; }
}
```

You can override `equals` and `hashCode` (e.g. ignore a cached component) but it's rarely wise; if you need that, a normal class may fit better.

### Immutability and "withers"

Changing a record means making a **new** one:

```java
Money more = new Money(m.cents() + 100, m.currency());
// or add a helper:
public Money withCents(long cents) { return new Money(cents, currency); }
```

Java has no built-in `with` syntax yet (a proposal exists); libraries and IDEs generate them. Creating a new small object per change is cheap, and the JIT's escape analysis often removes the allocation.

### Immutable value flowing through a system

```
raw input ──▶ constructor (validate, normalise) ──▶ immutable value ──▶ passed anywhere, any thread, cached, used as key
```

The final box in the picture, `value (immutable)`, is the reward: a value you can share without copying, locking or fearing that someone changes it (but see the next lesson for the one subtle rule about keys).

### Serialisation and records

JSON mapping works with records: Jackson maps components by name, using the canonical constructor, so **your validation runs on deserialisation too**: a request with a negative amount fails at the edge with a clean error, exactly where you want it.

```java
record CreateOrderRequest(@NotBlank String customerId, @Positive long amountPaise) {}   // plus Bean Validation annotations
```

### Testing records

Because behaviour is small and equality is generated, tests are simple:

```java
@Test void rejectsNegative() { assertThrows(IllegalArgumentException.class, () -> new Money(-1, INR)); }
@Test void equalByContent() { assertEquals(new Money(5, INR), new Money(5, INR)); }
@Test void emailIsNormalised() { assertEquals(new Email("Asha@Example.com "), new Email("asha@example.com")); }
```

### Reading the diagram

Three boxes: `record (Money)`, `constructor (validates)`, `value (immutable)`. **The middle box is the only door from raw numbers to a `Money` value, and it checks everyone on the way in.** Say what happens at that box for `new Money(-5, INR)`.

### What an interviewer will push on

*"Where do you put validation for a record?"* "In the compact canonical constructor: it runs before the fields are assigned, so I can check, normalise or defensively copy once. Every `Money` that exists is then valid, and code that receives one needn't recheck."

*"What is 'parse, don't validate'?"* "Convert untrusted raw data into a specific type at the boundary, so the type itself guarantees validity afterward, instead of passing primitives around and re-validating everywhere."

> **New words**
> - **Compact constructor:** a record constructor without a parameter list, for validation.
> - **Normalise:** convert to a canonical form (trim, lower-case).
> - **Rich type / domain type:** a type that carries meaning (`AccountId`).
> - **Wither:** a method returning a copy with one field changed.
> - **Boundary:** where outside data enters the program.
> - **Defensive copy:** copying mutable input to protect internals.

### Check yourself

**1. When does a compact constructor's body run relative to field assignment?**
Before the fields are assigned; the compiler assigns them afterwards.

**2. Why make `AccountId` and `Paise` separate records instead of two `long`s?**
The compiler then rejects passing them in the wrong order or mixing them up.

## 3
### Sets: enums are classes

The second kind of small type: a fixed set of constants. The caption: *"Constants can hold fields and implement behaviour."* The picture adds `enum (Currency)`, which the `Money` record uses.

### Why an enum

How would you represent "the status of an order"?

```java
static final int PENDING = 0, PAID = 1, SHIPPED = 2;     // int constants: any int is accepted by mistake
static final String PAID = "PAID";                          // strings: typos compile fine ("PIAD")
```

An **enum** defines a closed set of named instances the compiler understands:

```java
public enum OrderStatus { PENDING, PAID, SHIPPED, DELIVERED, CANCELLED }

OrderStatus s = OrderStatus.PAID;
s == OrderStatus.PAID                // identity comparison is correct and idiomatic: there's exactly one instance each
switch (s) { case PAID -> ...; }     // exhaustive checking (control-flow lesson)
OrderStatus.valueOf("PAID")          // parse; throws IllegalArgumentException for an unknown name
OrderStatus.values()                 // array of all constants
s.name(), s.ordinal()                // "PAID", 1
```

Properties: a type-safe closed set; each constant is a **singleton object**; `==` works; they work as map keys (`EnumMap` is an array-backed, very fast map), in sets (`EnumSet` is a bit vector), in `switch`, and they serialise by name.

### Enums are full classes

The caption's point: constants can carry **data** and **behaviour**.

```java
public enum Currency {
    INR("₹", 2, "Indian Rupee"),
    USD("$", 2, "US Dollar"),
    JPY("¥", 0, "Japanese Yen");                     // yen has no minor unit

    private final String symbol;
    private final int minorUnits;
    private final String displayName;

    Currency(String symbol, int minorUnits, String displayName) {   // constructor is implicitly private
        this.symbol = symbol; this.minorUnits = minorUnits; this.displayName = displayName;
    }

    public String symbol() { return symbol; }
    public int minorUnits() { return minorUnits; }
    public long toMinor(double major) { return Math.round(major * Math.pow(10, minorUnits)); }
}
```

Each constant calls the constructor once, when the enum class loads. Now `Currency.INR.symbol()` is `"₹"`, and the knowledge about each currency lives **with the currency**, not scattered across switch statements.

### Behaviour per constant

Constants can implement abstract methods differently (a built-in strategy pattern):

```java
public enum Operation {
    ADD("+") { public long apply(long a, long b) { return a + b; } },
    MULTIPLY("*") { public long apply(long a, long b) { return a * b; } };

    private final String symbol;
    Operation(String symbol) { this.symbol = symbol; }
    public abstract long apply(long a, long b);
}

Operation.ADD.apply(2, 3);       // 5
```

Or implement an interface and let each constant be a plug-in:

```java
public enum PaymentMode implements Fee {
    UPI { public long feeFor(long paise) { return 0; } },
    CARD { public long feeFor(long paise) { return paise * 2 / 100; } },
    NET_BANKING { public long feeFor(long paise) { return 1_500; } };
}
```

Adding a payment mode is a new constant that *must* define its behaviour: the compiler enforces it, and there is no `switch` to forget to update (the "replace conditional with polymorphism" refactor).

### State machines in an enum

```java
public enum OrderStatus {
    PENDING, PAID, SHIPPED, DELIVERED, CANCELLED;

    private static final Map<OrderStatus, Set<OrderStatus>> NEXT = new EnumMap<>(Map.of(
        PENDING, EnumSet.of(PAID, CANCELLED),
        PAID, EnumSet.of(SHIPPED, CANCELLED),
        SHIPPED, EnumSet.of(DELIVERED),
        DELIVERED, EnumSet.noneOf(OrderStatus.class),
        CANCELLED, EnumSet.noneOf(OrderStatus.class)));

    public boolean canMoveTo(OrderStatus next) { return NEXT.get(this).contains(next); }
}
```

Illegal transitions (`DELIVERED → PENDING`) are rejected in one place.

### Pitfalls with enums

| Pitfall | Advice |
|---|---|
| Storing `ordinal()` in a database or file | Reordering or inserting constants changes meaning silently. Store the **name** (or an explicit stable code) |
| Persisting by name and then renaming a constant | Same problem: treat names as part of your data contract; map old names |
| Adding a constant breaks old clients (a service receiving an unknown value) | Parse tolerantly at the boundary (`UNKNOWN` constant, `Enum.valueOf` in try/catch) |
| `valueOf` on user input throws | Wrap, or build a lookup map keyed by a code |
| Huge enums with logic | Keep an enum small; move complex behaviour to services; enums can't be extended (but can implement interfaces) |
| Mutable state in constants (`private int counter`) | Enum constants are global singletons: shared mutable state is a hidden global |
| Enum singleton pattern | `enum Config { INSTANCE; ... }` is a safe singleton (serialisation- and reflection-proof), but dependency injection is usually better |

### Enums and records together

```java
record Money(long cents, Currency currency) { ... }        // data, using a closed set
sealed interface Event permits OrderPlaced, OrderPaid {}    // alternatives with different data (next lesson)
```

Rule of thumb:

- **Enum:** a fixed set of *values*, all of the same shape (statuses, currencies, days, directions)
- **Sealed interface of records:** a fixed set of *cases with different data* (a `Success(value)` vs `Failure(reason)`)
- **Record:** one shape of data with many possible values

### `EnumMap` and `EnumSet`

```java
Map<OrderStatus, Integer> counts = new EnumMap<>(OrderStatus.class);       // array indexed by ordinal: O(1), ordered by declaration
EnumSet<DayOfWeek> weekend = EnumSet.of(DayOfWeek.SATURDAY, DayOfWeek.SUNDAY);   // a bit mask internally
```

Much faster and smaller than `HashMap`/`HashSet` for enum keys, and iteration order is the declaration order.

### The whole answer, in one minute

> "A record is a concise immutable data carrier: I declare the components and get fields, constructor, accessors, `equals`, `hashCode` and `toString` generated, with equality by content. I validate and normalise once in the compact constructor, copying any mutable component, so every instance that exists is valid and downstream code needn't recheck; distinct record types for ids and amounts also stop argument mix-ups. Enums model a closed set of named values; they're real classes, so constants can hold data and behaviour, which removes scattered switches, they're singletons so `==` works, and `EnumMap` and `EnumSet` are compact and fast. I store enums by name, never ordinal, and parse unknown values tolerantly at the boundary."

### Reading the diagram

Four boxes: `record (Money)`, `constructor (validates)`, `value (immutable)` and `enum (Currency)`. **The enum hangs off the immutable value: it's the closed list of currencies the record may refer to.** Say which part of the `Currency` enum you'd use to format an amount in yen.

### What an interviewer will push on

*"When would you use an enum with behaviour?"* "When each constant has data or its own rule, such as a currency's symbol and minor units or a payment mode's fee, so adding a constant means defining its behaviour in one place instead of editing switches everywhere."

*"Why not persist `ordinal()`?"* "It depends on declaration order, so inserting or reordering a constant would silently change the meaning of stored data. I persist the name or an explicit code."

> **New words**
> - **Enum:** a class with a fixed set of named instances.
> - **Constant-specific body:** an enum constant overriding methods.
> - **`ordinal()`:** the constant's position in declaration order.
> - **`EnumMap` / `EnumSet`:** compact collections specialised for enums.
> - **State machine:** a set of states with allowed transitions.
> - **Singleton:** a class with exactly one instance.

### Check yourself

**1. Why compare enum values with `==`?**
Each constant is a single instance, so identity comparison is correct, null-safe on the left and fast.

**2. Why is storing `ordinal()` in a database risky?**
Reordering or inserting constants changes the numbers' meaning, corrupting the interpretation of stored data.
