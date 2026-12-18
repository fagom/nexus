## 1
### Values: eight primitives

Think of the pockets of a kurta. A **shirt pocket** holds the thing itself: a ₹500 note, a pen. A **locker key** in the pocket doesn't hold your jewellery; it holds a way to *reach* the jewellery in the bank. Java has exactly these two kinds of variables: ones that hold the **value itself**, and ones that hold a **key to something stored elsewhere**. This step is the first kind. The caption: *"`byte`, `short`, `int`, `long`, `float`, `double`, `char` and `boolean` hold the value itself."* The picture shows one box, `primitive (int 42)`.

### The eight primitives

| Type | Size | Range / meaning | Typical use |
|---|---|---|---|
| `byte` | 8 bits | −128 to 127 | raw bytes, binary data |
| `short` | 16 bits | −32,768 to 32,767 | rarely used |
| **`int`** | 32 bits | about ±2.1 billion (−2³¹ to 2³¹−1 = −2,147,483,648 to 2,147,483,647) | the default whole number |
| **`long`** | 64 bits | about ±9.2 × 10¹⁸ | IDs, timestamps in milliseconds, money in paise |
| `float` | 32 bits | ~7 significant digits | graphics, memory-tight arrays |
| **`double`** | 64 bits | ~15–16 significant digits | the default decimal number |
| `char` | 16 bits | one UTF-16 code unit (0 to 65,535) | single text units |
| **`boolean`** | JVM-defined | `true` or `false` | conditions |

Bold ones are the ones you'll use daily. Literals: `42` is an `int`, `42L` a `long`, `3.14` a `double`, `3.14f` a `float`, `'A'` a `char`, `0xFF` hexadecimal, `0b1010` binary, `1_000_000` (underscores for readability).

```java
int age = 34;
long population = 1_400_000_000L;   // doesn't fit in int: needs L
double ratio = 0.75;
boolean active = true;
char grade = 'A';
```

### Why 32 bits means ±2.1 billion

An `int` has 32 binary digits. Using **two's complement**, one bit effectively marks the sign, so there are 2³² = 4,294,967,296 patterns, split into half negative and half non-negative: −2,147,483,648 to +2,147,483,647. A `long` is 64 bits: 2⁶⁴ ≈ 1.8 × 10¹⁹ patterns. Quick memory aid: `int` ≈ 2 billion (10⁹), `long` ≈ 9 quintillion (10¹⁸).

Practical consequences:

- India's population (1.4 billion) fits in an `int`, but the world's (8 billion) doesn't
- A Unix time in **milliseconds** (about 1.7 × 10¹²) needs a `long`
- A database row id may exceed 2.1 billion on a busy table: use `long`

### Local versus field defaults

```java
class Cart {
    int items;            // field: defaults to 0
    boolean paid;         // field: defaults to false
    String owner;         // field: defaults to null

    void demo() {
        int x;            // local: NO default
        System.out.println(x);   // compile error: variable x might not have been initialized
    }
}
```

Fields get zero/false/null automatically. **Local variables** get nothing, and the compiler **refuses to compile** a read before an assignment (definite assignment analysis). This is deliberate: reading garbage memory is how C programs go wrong.

### `var`: inference, not dynamic typing

```java
var total = 0L;                  // inferred: long
var names = new ArrayList<String>();   // inferred: ArrayList<String>
```

`var` (Java 10+) lets the compiler infer the type of a **local** variable from its initialiser. The type is still fixed at compile time (`total = "x"` is an error). Use it when the type is obvious from the right-hand side; avoid when it hides what something is (`var data = process();`).

### Constants and `final`

```java
final int MAX_RETRIES = 3;       // cannot be reassigned
static final double GST = 0.18;  // class-level constant, by convention UPPER_SNAKE_CASE
```

`final` on a variable means it can be assigned **once**. It does not make an object immutable (a `final List` can still be modified), only the variable fixed.

### `char` and text

A `char` is a 16-bit **UTF-16 code unit**. Characters beyond the basic plane (emoji, some Chinese characters) take two chars (a surrogate pair). `"😀".length()` is 2. For true characters use **code points** (`codePointCount`, `codePoints()`). The text lesson returns to this.

### Wrapper classes

Every primitive has an object twin: `Integer`, `Long`, `Double`, `Boolean`, `Character`, … needed where an object is required (collections hold objects, not primitives):

```java
List<Integer> scores = new ArrayList<>();
scores.add(90);          // autoboxing: int → Integer
int first = scores.get(0);   // unboxing: Integer → int
```

Costs: a boxed `Integer` is a heap object (about 16 bytes, versus 4 for an `int`), plus the reference to it, so a `List<Integer>` of a million numbers takes several times the memory of an `int[]` and chases pointers. And unboxing a `null` throws `NullPointerException`.

### Reading the diagram

One box: `primitive (int 42)`. **The number 42 is stored right in the variable. There's no arrow leaving the box, because there's nothing else to follow.** Say how many bytes a `long` variable holding 42 takes, compared with an `int`.

### What an interviewer will push on

*"What are Java's primitive types, and why do they exist?"* "Eight: byte, short, int, long, float, double, char and boolean. They hold their value directly, without an object header or indirection, which is faster and uses far less memory than boxed objects; wrappers exist for places that need objects, like collections and generics."

*"What's the default value of a local versus a field?"* "Fields default to zero, false or null. Locals have no default, and the compiler refuses to compile a read before a definite assignment."

> **New words**
> - **Primitive:** a type that holds its value directly.
> - **Literal:** a value written in source (`42`, `3.14f`).
> - **Two's complement:** how signed integers are stored in binary.
> - **Definite assignment:** the compiler's proof that a variable was set before use.
> - **`var`:** local type inference.
> - **Wrapper class:** the object version of a primitive (`Integer`).
> - **Autoboxing:** automatic conversion between primitive and wrapper.
> - **UTF-16 code unit:** the 16-bit piece Java's `char` stores.

### Check yourself

**1. Which type holds a millisecond timestamp, and why?**
`long`; the value (about 1.7 × 10¹²) is far beyond `int`'s ±2.1 billion.

**2. What happens if you read a local variable you haven't assigned?**
The code doesn't compile.

## 2
### References: everything else

Now the locker key. The caption: *"A variable of a class type holds a reference. Copying it copies the reference, not the object."* The picture adds `reference (String s)` and `object (on the heap)`, joined: `primitive → reference → object`.

### What a reference is

For every type that isn't one of the eight primitives (`String`, `List`, arrays, your own classes), the variable doesn't hold the object. It holds a **reference**: a small value (typically 4 or 8 bytes) that tells the JVM *where on the heap* the object lives.

```java
String s = "namaste";           // s holds a reference; "namaste" lives on the heap
```

```
stack (variables)              heap (objects)
┌──────────────┐             ┌────────────────────┐
│ s ───────────┼──────────▶  │ String "namaste"   │
└──────────────┘             └────────────────────┘
```

Primitives and references are both stored in the variable; the difference is *what is stored*: the value, or the address-like handle.

### Copying a reference copies the key, not the house

```java
List<Integer> a = new ArrayList<>();
List<Integer> b = a;            // b gets the same reference
b.add(1);
System.out.println(a);          // [1]  → a sees the change
```

```
a ──┐
    ├──▶ [ArrayList: 1]
b ──┘
```

There is **one list** and two names for it. That's *aliasing*. Compare primitives:

```java
int x = 5;
int y = x;     // y gets its own copy of the value 5
y = 9;
// x is still 5
```

This single difference explains a large share of bugs: "I changed it in one place and it changed elsewhere."

### `==` versus `equals`

```java
String p = new String("hi");
String q = new String("hi");
p == q          // false: two different objects
p.equals(q)     // true: same contents
```

- `==` on references asks: **are these the same object?** (same address)
- `.equals(...)` asks: **do they represent the same value?** (as defined by the class)
- `==` on primitives compares values, which is why `5 == 5` is true

Always compare strings and boxed numbers with `equals` (or `Objects.equals(a, b)`, which is null-safe). A well-known trap:

```java
Integer a = 127, b = 127;   a == b   // true  (cached small values -128..127)
Integer c = 1000, d = 1000; c == d   // false (different objects)
```

`Integer.valueOf` caches -128 to 127, so identity comparison *sometimes works by accident*.

String literals also have a trap: `"hi" == "hi"` is usually true because literals are **interned** (shared in a pool); `new String("hi")` isn't. Never rely on it.

### `null`

A reference can hold the special value **`null`**: "points at nothing".

```java
String name = null;
name.length();                  // NullPointerException at run time
```

Calling a method or reading a field through `null` throws **`NullPointerException`** (NPE). Tony Hoare called inventing null his "billion-dollar mistake". Java helps in ways:

- **Helpful NPE messages** (Java 14+): `Cannot invoke "String.length()" because "name" is null`
- **`Optional<T>`** for return values that may be absent (a later lesson)
- **`Objects.requireNonNull(x, "x must not be null")`** at boundaries, to fail early with a clear message
- **Annotations** (`@Nullable`/`@NonNull`) and static analysers (NullAway, Checker Framework, IDE inspections)
- **Prefer empty collections to null**, and avoid returning null where an empty list will do

### Passing and storing references

Because a reference is a handle, this is cheap: copying a million-element array reference costs 8 bytes, not 4 MB. It also means objects are **shared by default**, and sharing mutable objects is the root of many concurrency and design bugs, one reason **immutable** objects (strings, records, `List.of`) are favoured.

### Memory picture of an object

An object on the heap has a small **header** (about 12 to 16 bytes: class pointer and flags), then its fields, padded to 8-byte multiples. So `new Object()` costs ~16 bytes, and a `String` costs the header plus a reference to its byte array plus the array. This is why "a million small objects" is heavier than people expect.

```
class Point { int x; int y; }      → 12 header + 4 + 4 = 20 → padded to 24 bytes
Point[] of 1,000,000               → 1,000,000 × 4–8 byte references + 1,000,000 × 24 = ~30 MB
int[] xs and int[] ys, same data   → 8 MB   (the "struct of arrays" win)
```

### Garbage collection frees what nothing refers to

An object stays alive while some reference can reach it. When the last reference goes (the variable is reassigned, goes out of scope, the collection drops it), the object becomes **unreachable** and the **garbage collector** may reclaim it. There's no `delete`. A *leak* in Java means references you didn't mean to keep: a static map that only grows, listeners never removed.

### Reading the diagram

Three boxes: `primitive (int 42)`, `reference (String s)` and `object (on the heap)`, with arrows from one to the next. **The arrow from the reference to the object is the key; copying the variable copies the arrow, not the box at its end.** Say how many objects exist after `List<Integer> b = a;`.

### What an interviewer will push on

*"Is Java pass-by-reference?"* "No: everything is passed by value, but for objects the value is a reference, so the method and caller point at the same object. I'll go through that in the methods lesson."

*"`==` versus `equals`?"* "`==` compares references for objects, whether they're the very same object, and values for primitives. `equals` compares logical content as defined by the class, so I use it for strings and boxed numbers, ideally through `Objects.equals` to handle nulls."

> **New words**
> - **Reference:** a variable's handle to an object on the heap.
> - **Heap:** memory region holding objects.
> - **Aliasing:** two references to one object.
> - **`null`:** the reference to nothing.
> - **`NullPointerException`:** error from using a `null` reference.
> - **Interning:** sharing one copy of equal string literals.
> - **Unreachable:** no live reference can reach the object.
> - **Garbage collector:** reclaims unreachable objects.

### Check yourself

**1. After `var b = a;` for a list, how many lists exist, and what does `b.add(1)` do to `a`?**
One list; `a` sees the added element, since both names point to it.

**2. Why is `new String("hi") == new String("hi")` false?**
They are two distinct objects, and `==` compares references, not contents.

## 3
### Limits: numbers have edges

The last surprise in this lesson is silent. The caption: *"`Integer.MAX_VALUE + 1` is `Integer.MIN_VALUE`. No error, just a wrong answer."* The picture adds `overflow (wraps silently)`.

### Overflow wraps around

```java
int max = Integer.MAX_VALUE;     // 2,147,483,647
int boom = max + 1;              // -2,147,483,648
```

Imagine a car odometer with a fixed number of digits: after 99,999 it shows 00,000. An `int` is that odometer in binary. In 32 bits, `0111…1` (max) plus one becomes `1000…0`, which is the most negative number. Java doesn't throw, doesn't warn: arithmetic on `int` and `long` **wraps** (two's complement).

Real-world consequences:

- A counter of events that passes 2.1 billion becomes negative
- **Binary search's midpoint**: `(low + high) / 2` overflows when both are big. This bug lived in the JDK's own `Arrays.binarySearch` for about nine years (found in 2006). Fix: `low + (high - low) / 2` or `(low + high) >>> 1`
- A **file size** in bytes as `int` breaks at 2 GiB
- **Prices**: ₹1,500 crore in paise is 1.5 × 10¹² paise: far beyond an `int`
- Timestamps in 2038: 32-bit Unix seconds overflow on 19 January 2038 (the "Year 2038 problem")
- `Math.abs(Integer.MIN_VALUE)` is **still negative**, because +2,147,483,648 doesn't exist in an `int`

```java
int hash = key.hashCode();
int bucket = Math.abs(hash) % n;     // BUG when hash == Integer.MIN_VALUE → negative index
int bucket2 = Math.floorMod(hash, n);// correct
```

### Detecting overflow

```java
Math.addExact(a, b);         // throws ArithmeticException on overflow
Math.multiplyExact(a, b);
Math.toIntExact(someLong);   // throws if the long doesn't fit in an int
```

Or use `long` (64 bits) for anything that could plausibly exceed two billion, or `BigInteger` for unbounded integers (slow, but exact).

### Narrowing conversions silently lose data

Widening is automatic (`int` → `long` → `double`); **narrowing** needs a cast and **loses information without complaint**:

```java
long big = 3_000_000_000L;
int small = (int) big;           // -1,294,967,296   (upper bits chopped)

double d = 9.99;
int i = (int) d;                 // 9   (truncates toward zero, doesn't round)

int n = 130;
byte b = (byte) n;               // -126   (wraps)
```

Beware `int` → `float`: a `float` has only about 24 bits of precision, so `(float) 16_777_217` is `1.6777216E7`: off by one. And compound assignment hides a cast: `byte b = 10; b += 5;` compiles because `+=` includes an implicit cast, whereas `b = b + 5;` doesn't.

### Integer division and remainder

```java
7 / 2         // 3     (integer division drops the remainder; it doesn't round)
-7 / 2        // -3    (truncates toward zero)
7 % 2         // 1
-7 % 2        // -1    (the remainder has the sign of the dividend)
7 / 2.0       // 3.5   (one double operand → floating-point division)
1 / 0         // ArithmeticException: / by zero (for integers)
1.0 / 0       // Infinity (floating-point doesn't throw)
0.0 / 0       // NaN
```

For a mathematical modulus that's always non-negative use `Math.floorMod(-7, 3)` = 2.

### Floating point is approximate

```java
System.out.println(0.1 + 0.2);        // 0.30000000000000004
System.out.println(0.1 + 0.2 == 0.3); // false
```

`double` stores binary fractions (IEEE 754). Just as 1/3 can't be written exactly in decimal (0.3333…), 0.1 can't be written exactly in binary: it's 0.1000000000000000055511151231257827…. Errors are tiny but real, and they accumulate. Rules:

- **Never use `==` on doubles.** Compare with a tolerance: `Math.abs(a - b) < 1e-9`
- **Never store money in `double`.** Use `long` paise/cents (exact, fast) or `BigDecimal`
- `BigDecimal` caveats: construct from a **String** (`new BigDecimal("0.1")`), not a double; set a scale and `RoundingMode` for division, or it throws for non-terminating results (`1/3`)
- `NaN != NaN`; check with `Double.isNaN(x)`; use `Double.compare` for sorting

```java
long totalPaise = 0;
totalPaise += 19_999;                // ₹199.99
BigDecimal tax = new BigDecimal("199.99").multiply(new BigDecimal("0.18"))
                    .setScale(2, RoundingMode.HALF_EVEN);   // 36.00
```

### Operators worth knowing

| Operator | Notes |
|---|---|
| `+ - * / %` | Arithmetic; `+` also concatenates strings |
| `++ --` | Increment; prefix (`++i`) returns the new value, postfix (`i++`) the old |
| `== != < > <= >=` | Comparison |
| `&& \|\|` | Logical, **short-circuit**: `a != null && a.size() > 0` doesn't evaluate the right side if the left is false |
| `& \| ^ ~` | Bitwise (and non-short-circuit logical on booleans) |
| `<< >> >>>` | Shifts: `>>` keeps the sign, `>>>` fills with zeros |
| `?:` | Ternary: `x > 0 ? "pos" : "non-pos"` |
| `instanceof` | Type test (with pattern matching: `o instanceof String s`) |

Precedence tips: use parentheses when in doubt, and note `a & b == c` parses as `a & (b == c)`.

### A one-line summary of safe numeric habits

- `long` for counts, ids, time and money in minor units
- `Math.xxxExact` where overflow would be a bug, not a feature
- `BigDecimal` (strings!) for exact decimals
- Compare doubles with tolerance
- Beware casts and integer division

### Reading the diagram

The box `overflow (wraps silently)` hangs off the object box at the end of the chain. **Its arrow is dashed in spirit: no exception follows it, so nothing in the program signals that a number just turned negative.** Say which of the guards above you would apply to `(low + high) / 2`.

### What an interviewer will push on

*"What happens when an `int` overflows?"* "It wraps around silently in two's complement, so `Integer.MAX_VALUE + 1` becomes `Integer.MIN_VALUE`. I use `long`, `Math.addExact` and friends, or restructure arithmetic like `low + (high - low) / 2` to avoid it."

*"Why shouldn't you use `double` for money?"* "Binary floating point can't represent most decimal fractions exactly, so `0.1 + 0.2 != 0.3` and errors accumulate. I store money as integer minor units in a `long`, or use `BigDecimal` constructed from strings with an explicit rounding mode."

### The whole answer, in one minute

> "Java has eight primitives that hold their value directly, with `int`, `long`, `double` and `boolean` doing most of the work, and locals must be definitely assigned. Everything else is a reference to a heap object, so copying a variable copies the handle, `==` compares identity while `equals` compares content, and null is a legal reference that throws when dereferenced. Numbers have edges: integer arithmetic wraps silently on overflow, casts truncate, integer division drops remainders, and `double` is binary and approximate, so I use `long`, the exact-arithmetic methods, `BigDecimal` for money and tolerance comparisons for doubles."

> **New words**
> - **Overflow:** a result too large for its type, wrapping around.
> - **Widening / narrowing conversion:** to a larger / smaller type.
> - **Cast:** an explicit type conversion, `(int) x`.
> - **IEEE 754:** the standard for floating-point numbers.
> - **`NaN`:** "not a number", the result of invalid operations.
> - **`BigDecimal` / `BigInteger`:** exact arbitrary-size decimals and integers.
> - **Short-circuit:** skipping the right operand when the left decides.
> - **Minor unit:** the smallest currency unit (paise, cents).

### Check yourself

**1. What does `(int) 3_000_000_000L` produce, and why?**
A negative number (−1,294,967,296), because the upper bits are dropped and the remaining 32 bits are read as signed.

**2. How should ₹199.99 be stored for exact arithmetic?**
As 19,999 paise in a `long`, or a `BigDecimal` built from the string "199.99".

**3. Why is `a == b` wrong for two `double`s computed differently?**
Rounding errors mean mathematically equal values may differ in the last bits; compare within a tolerance.
