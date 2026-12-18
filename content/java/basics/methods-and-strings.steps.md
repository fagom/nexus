## 1
### Call: a copy of the reference

Imagine you hand a friend a **slip of paper with the address of your shared Google Sheet**. You didn't give them the sheet, only the address. They can open it and edit cells, and you'll see their edits. But if they scribble a different address on *their* slip, your slip is unaffected. That is exactly how Java passes arguments, and it's one of the most misunderstood facts in the language.

The caption: *"The method and the caller point at one object."* The picture shows `caller (list)`.

### Everything is passed by value

Java has one rule: **arguments are passed by value**. The method gets a **copy** of whatever is in the caller's variable.

- For a **primitive** (`int`, `double`, …), the value is the number itself, so the method works on its own copy
- For an **object**, the value in the variable is a **reference**. The method receives a copy *of the reference*, so both the caller's variable and the parameter point at the **same object**

```java
static void bump(int n) { n = n + 1; }                 // changes only the local copy

int x = 5;
bump(x);
System.out.println(x);                                  // 5: unchanged
```

```java
static void addTax(List<Integer> prices) { prices.add(18); }   // reaches the shared object

var list = new ArrayList<Integer>();
addTax(list);
System.out.println(list);                               // [18]: the caller sees it
```

### Why people say "pass by reference" (and why it's wrong)

In true pass-by-reference (C++ `&`, C# `ref`), the method could make the **caller's variable** point somewhere else. Java can't:

```java
static void replace(List<Integer> prices) {
    prices = new ArrayList<>();       // reassigns only the local copy of the reference
    prices.add(99);
}

var list = new ArrayList<Integer>();
replace(list);
System.out.println(list);             // []: the caller's variable still points to the original list
```

```
before the call:   caller.list ──▶ [ ]
inside replace:    caller.list ──▶ [ ]      prices ──▶ [ ] (same object)
after prices = new ...:
                   caller.list ──▶ [ ]      prices ──▶ [99] (a new object)
back in the caller: caller.list ──▶ [ ]     (the 99 list is garbage)
```

So the precise statement: **Java passes object references by value.** Two operations on a parameter behave differently:

| Operation inside the method | Visible to the caller? |
|---|---|
| **Mutate** the object it points to (`prices.add(18)`) | **Yes**, same object |
| **Reassign** the parameter (`prices = new ArrayList<>()`) | **No**, only the local copy changes |

### Stack frames

Each method call creates a **stack frame**: a block holding the method's parameters, local variables and the return address. The frame is destroyed when the method returns.

```
main frame: [ list ──▶ heap object ]
   │ calls addTax(list)
   ▼
addTax frame: [ prices (copy of the reference) ]
```

Local variables live in the frame (the stack); objects live on the **heap**. When `addTax` returns, its frame, and the `prices` copy of the reference, disappear. The object lives on, because `main` still references it.

Stack depth is limited (default stack is ~512 KB to 1 MB per thread): infinite or very deep recursion ends in **`StackOverflowError`**, typically after 10,000–20,000 frames.

### Method basics, quickly

```java
static int add(int a, int b) { return a + b; }           // static: no object needed
double average(List<Integer> xs) { ... }                  // instance method: called on an object

static int sum(int... nums) { ... }                       // varargs: sum(1, 2, 3); it's an int[] inside
static void log(String msg) { ... }
static void log(String msg, int level) { ... }            // overloading: same name, different parameters
```

- **Overloading:** the compiler picks the method by the *compile-time* types of the arguments. `print(Object o)` versus `print(String s)`: calling `print((Object) "hi")` picks the Object version even though the value is a String
- **Return:** exactly one value (or `void`). To return several things, return a **record** (`record MinMax(int min, int max) {}`)
- **No default parameters, no named arguments:** use overloads, builders, or an options record
- **Pure vs side-effecting:** a method that only computes from its arguments is easier to test and reason about

### Defensive copies

Because objects are shared, a method that stores or returns a mutable object can leak control of its internals:

```java
class Roster {
    private final List<String> names = new ArrayList<>();
    List<String> names() { return names; }                   // BAD: caller can modify our internals
    List<String> namesSafe() { return List.copyOf(names); }  // immutable copy
    // or: Collections.unmodifiableList(names)  → a read-only *view* (still changes if names changes)
}
```

And on the way in: `this.items = List.copyOf(items);` so a caller can't mutate your list after handing it over. This is **defensive copying**, essential for immutable-style classes.

### Reading the diagram

One box: `caller (list)`. **The list variable lives in the caller; when the call happens, a second variable (the parameter) will point at the same object.** Say how many list objects exist, and how many variables point at them, while `addTax` is running.

### What an interviewer will push on

*"Is Java pass-by-value or pass-by-reference?"* "Strictly pass-by-value. For objects the value copied is the reference, so the method can mutate the shared object, which the caller sees, but reassigning the parameter doesn't change the caller's variable."

*"How do you stop a method from changing a list I pass in?"* "Pass an unmodifiable view or an immutable copy, such as `List.copyOf`, or design the API so the callee doesn't need to mutate. On the receiving side, I'd copy defensively before storing it."

> **New words**
> - **Pass by value:** the callee gets a copy of the argument.
> - **Parameter / argument:** the method's variable / the value supplied.
> - **Stack frame:** the memory block for one method call.
> - **Overloading:** several methods of one name with different parameters.
> - **Varargs:** a parameter accepting any number of arguments.
> - **Defensive copy:** copying a mutable object to protect internal state.
> - **`StackOverflowError`:** the call stack ran out of room.

### Check yourself

**1. After `bump(x)` on an `int x`, what is `x`?**
Unchanged, because the method works on a copy of the number.

**2. Why does `prices = new ArrayList<>()` inside a method not affect the caller?**
It only changes the method's own copy of the reference.

## 2
### Mutate: visible outside

Now the consequences. The caption: *"Adding to the list changes what the caller sees. Reassigning the parameter does not."* The picture adds `method (copy of ref)` and `same object (mutated)`: `caller → method → same object`.

### A walk through a real example

```java
record Cart(List<String> items) {}

static void addFreeGift(List<String> items) {
    items.add("sticker");               // MUTATION: affects the one shared list
}
static void clear(List<String> items) {
    items = List.of();                  // REASSIGNMENT: affects nothing outside
}

var items = new ArrayList<>(List.of("tea", "biscuits"));
addFreeGift(items);                     // items → [tea, biscuits, sticker]
clear(items);                           // items → still [tea, biscuits, sticker]
items.clear();                          // the way to actually empty it
```

### Why mutation surprises people

A method called `total(cart)` might sort the list you gave it, or remove items, and nothing in its signature warns you.

```java
static double median(List<Double> xs) {
    Collections.sort(xs);                // sorts the CALLER'S list in place: a hidden side effect
    return xs.get(xs.size() / 2);
}
```

After `median(prices)`, the caller's `prices` is reordered. The fix: copy first (`var copy = new ArrayList<>(xs); Collections.sort(copy);`), or use `xs.stream().sorted()`, which doesn't alter the source. **Rule: don't mutate arguments unless that's the documented purpose** (like `Collections.sort`), and name such methods accordingly (`sortInPlace`).

### Shallow versus deep copies

```java
var original = new ArrayList<StringBuilder>();
original.add(new StringBuilder("a"));

var copy = new ArrayList<>(original);       // SHALLOW: new list, same StringBuilder objects
copy.get(0).append("!");
System.out.println(original.get(0));        // a!   the element is shared
```

A **shallow copy** duplicates the outer container but shares what's inside. A **deep copy** duplicates everything recursively (copy constructors, serialisation round-trips, libraries). The cheapest way to avoid the problem is **immutable elements** (strings, records of immutable fields), where sharing is harmless.

### Arrays and varargs behave the same

```java
static void zero(int[] a) { for (int i = 0; i < a.length; i++) a[i] = 0; }   // caller's array zeroed
static void swapBad(int a, int b) { int t = a; a = b; b = t; }                 // can't swap caller's ints
```

The famous interview question *"write a `swap(a, b)` in Java"* is a trap: with primitives you can't (no pass-by-reference), unless you pass an array or a holder object or return both values.

### Return values: the safe channel

Rather than mutate, return a result:

```java
static List<Integer> withTax(List<Integer> prices) {
    return prices.stream().map(p -> p + p * 18 / 100).toList();      // new list; input untouched
}
```

Immutable-style code (return new values, don't change inputs) is easier to test, safe to share between threads, and removes the "who changed my list" class of bug. It's slightly more allocation, which the JVM handles well.

### `final` parameters

```java
static void process(final List<String> items) { ... }
```

`final` on a parameter forbids *reassigning* the parameter inside the method (items = ...). It does **not** make the list immutable. Many teams skip it, or enforce style via the linter.

### Mutation and concurrency

Two threads receiving the same list and mutating it is a race (see the concurrency lessons). If a method is meant to be called from several threads, make arguments immutable or copy them.

### Method calls on `this`

Inside an instance method, `this` is another hidden reference parameter: the object the method was called on. So `account.deposit(50)` is, in effect, `deposit(account, 50)`. Mutating fields through `this` is the normal way objects change state (next lessons), and it's visible to everyone holding a reference to that object.

### Reading the diagram

Three boxes: `caller (list)`, `method (copy of ref)` and `same object (mutated)`, linked in a chain. **Two arrows end at the same object: one from the caller's variable, one from the method's parameter; mutating through either arrives in the same place.** Say which of the two arrows `items = List.of()` rewires, and which object it leaves untouched.

### What an interviewer will push on

*"A method sorts the list I gave it. How did that happen, and how do you avoid it?"* "The method received a copy of the reference, so it sorted the shared object. I'd copy before sorting, return a new sorted list or stream, or document in-place behaviour in the name. And on the callee side, I'd treat arguments as read-only."

*"Why can't you write a swap method for two ints in Java?"* "Because primitives are passed by value, so the method only sees copies. You'd need to return both values in a record or array, or pass a mutable holder."

> **New words**
> - **Mutation:** changing an object's state in place.
> - **Side effect:** an observable change outside the returned value.
> - **Shallow copy:** copies the container but shares the contents.
> - **Deep copy:** copies the contents recursively.
> - **Immutable:** cannot change after creation.
> - **`this`:** the object an instance method was called on.

### Check yourself

**1. What does `Collections.sort(xs)` do to the caller's list?**
It reorders it in place, since the method works on the shared object.

**2. Why is a shallow copy of a list of `StringBuilder`s risky?**
The new list holds the same `StringBuilder` objects, so changing one through either list shows in both.

## 3
### Strings: every change is a new object

Text is the type you'll use most, and it breaks the mutation rule on purpose. The caption: *"`s.toUpperCase()` returns a new string and leaves `s` alone."* The picture adds the final box `caller (sees change)` for contrast, completing the chain.

### Strings are immutable

```java
String s = "chai";
s.toUpperCase();                 // returns "CHAI" but we threw it away
System.out.println(s);           // chai: unchanged
s = s.toUpperCase();             // now s points to the new string "CHAI"
```

A `String` object, once created, **never changes**. Methods like `toUpperCase`, `trim`, `replace`, `substring`, `concat` return **new** strings. A very common bug is calling the method and ignoring the return value, as in the first line.

Why did the designers do this?

1. **Safe sharing:** a string can be passed anywhere without defensive copying. No method can change a string you hold
2. **Security:** file paths, class names and database URLs can't be altered after validation (a check-then-use attack is impossible)
3. **Hash stability:** a string's `hashCode` is cached; a `HashMap` key that can't change never ends up in the wrong bucket
4. **Thread safety:** immutable objects need no locks
5. **String pool:** identical literals share one object, saving memory (**interning**)

### The cost of concatenation in loops

```java
String result = "";
for (int i = 0; i < 100_000; i++) {
    result += i + ",";           // creates a new, longer String each time
}
```

Each `+=` copies everything built so far: total work grows as 1 + 2 + … + n, i.e. **O(n²)**. For 100,000 numbers that's billions of character copies (several seconds). The fix is a **`StringBuilder`**, a *mutable* buffer:

```java
var sb = new StringBuilder();
for (int i = 0; i < 100_000; i++) {
    sb.append(i).append(',');
}
String result = sb.toString();   // O(n) total
```

Modern javac and the JIT optimise a single expression like `"a" + b + "c"` automatically (using `invokedynamic`), so use `+` for a few pieces and `StringBuilder` for loops. Other helpers: `String.join(",", list)`, `Collectors.joining(",")`, `String.format("%s has ₹%d", name, amount)`, text blocks (`"""` multi-line strings, Java 15+).

`StringBuilder` is not thread-safe; its older twin `StringBuffer` is synchronised (rarely needed).

### Everyday string operations

| Task | Code | Notes |
|---|---|---|
| Length | `s.length()` | UTF-16 code units, not characters |
| Compare content | `s.equals(t)`, `s.equalsIgnoreCase(t)` | **never `==`** |
| Order | `s.compareTo(t)` | lexicographic by code unit |
| Search | `s.contains("x")`, `indexOf`, `startsWith`, `endsWith` | |
| Slice | `s.substring(2, 5)` | start inclusive, end exclusive |
| Split / join | `s.split(","), String.join("-", parts)` | `split` takes a **regex** |
| Clean | `strip()`, `isBlank()` | `strip` is Unicode-aware; `trim` isn't |
| Repeat | `"ab".repeat(3)` | |
| Chars | `s.chars()`, `s.codePoints()` | streams |
| Format | `"%-10s|%5.2f".formatted(name, x)` | |

### Characters, bytes, encodings

A **string** is a sequence of UTF-16 code units in memory. A **byte array** is how text travels on disk and networks. Turning one into the other requires an **encoding**:

```java
byte[] bytes = "₹100".getBytes(StandardCharsets.UTF_8);     // 7 bytes: ₹ takes 3 in UTF-8
String back  = new String(bytes, StandardCharsets.UTF_8);
```

The classic bug: **using the platform's default charset**. `new String(bytes)` and `getBytes()` with no argument depended on the machine (Windows-1252 on one server, UTF-8 on another), so `₹` turns into `?` or `â‚¹` in production. **Always name the charset** (`StandardCharsets.UTF_8`). Since Java 18, UTF-8 is the default for most APIs (JEP 400), but explicit is still the safer habit.

Other text traps:

- **`length()` counts code units:** `"😀".length()` is **2**; `"😀".codePointCount(0, 2)` is 1. Even code points aren't "what users see": "é" can be one code point or two (e + combining accent); use `java.text.Normalizer` and `BreakIterator` for user-perceived characters
- **Case and locale:** `"TITLE".toLowerCase()` in a **Turkish locale** turns `I` into dotless `ı`, breaking comparisons like `"FILE".toLowerCase().equals("file")`. Use `toLowerCase(Locale.ROOT)` for machine text, and the user's locale only for display
- **Number and date formatting** depend on the locale: `1,234.56` versus `1.234,56`. Use `NumberFormat`, `DateTimeFormatter` with an explicit `Locale` when output matters
- **Sorting names:** `compareTo` isn't linguistically correct; use `Collator` for human-facing sorts
- **Regex:** `split`, `replaceAll` and `matches` use regular expressions. `"a.b".split(".")` returns an empty array, because `.` means any character; escape it (`"\\."`) or use `Pattern.quote`. Beware catastrophic backtracking on user-supplied patterns
- **Null and empty:** `s == null` versus `s.isEmpty()` versus `s.isBlank()`; `"".equals(s)` is null-safe on the left

### Immutability and sensitive data

Because strings are immutable, a **password** held as a `String` stays in memory until garbage collected, and may show in heap dumps. APIs for secrets use `char[]` so they can be overwritten (`Arrays.fill(pw, '\0')`). In practice, avoid logging or storing secrets at all.

### The string pool and `intern`

```java
String a = "hi";                        // literal: lives in the pool
String b = "hi";                        // same pooled object
String c = new String("hi");            // a new object outside the pool
a == b          // true  (same object)
a == c          // false
a == c.intern() // true   (intern returns the pooled one)
```

Don't use `==` on strings, and avoid `intern()` in normal code (pool-size tuning and overhead).

### Memory: compact strings

Since Java 9, a string holding only Latin-1 characters stores **one byte per char** instead of two. A 1 million-character English string costs ~1 MB; add one emoji and the whole string switches to 2 bytes per char (~2 MB). Mostly invisible, but useful when sizing caches.

### The whole answer, in one minute

> "Java passes everything by value: primitives are copied, and for objects the copied value is a reference, so a method can mutate a shared object and the caller sees it, but reassigning the parameter changes only the local copy. That's why I avoid mutating arguments, return new values, and make defensive copies of mutable state. Strings are the deliberate exception: they're immutable, so every operation like `toUpperCase` returns a new string, which makes them safe to share, cache and use as map keys. The cost is quadratic concatenation in loops, so I use `StringBuilder` there. And text goes wrong at the edges, so I always name the charset, remember `length` counts UTF-16 units, use `Locale.ROOT` for machine text, and never compare strings with `==`."

### Reading the diagram

The chain is complete: `caller (list) → method (copy of ref) → same object (mutated) → caller (sees change)`. **For lists the last box shows the mutation; for strings it never would, because the method can't change the object, only return a new one.** Say what would have to change in `s.toUpperCase();` for the caller to see the result.

### What an interviewer will push on

*"Why are strings immutable in Java?"* "So they can be shared freely without copies or locks, are safe as map keys because their hash can't change, can be pooled, and can't be altered after security checks. The trade-off is that repeated concatenation creates many objects, which I avoid with `StringBuilder`."

*"What are common bugs with Java text?"* "Using the default charset instead of naming UTF-8, assuming `length()` equals the number of characters, locale-sensitive case conversion such as the Turkish dotless I, using `==` instead of `equals`, and regex metacharacters in `split`."

> **New words**
> - **Immutable string:** a string object that never changes.
> - **String pool / interning:** shared storage for equal literals.
> - **`StringBuilder`:** a mutable text buffer.
> - **Charset / encoding:** the rules mapping characters to bytes (UTF-8).
> - **Code unit / code point:** a 16-bit piece / a Unicode character number.
> - **Locale:** language and region rules for formatting.
> - **Text block:** a multi-line string literal (`"""`).
> - **Catastrophic backtracking:** a regex taking exponential time.

### Check yourself

**1. Why is `s.toUpperCase();` on its own line a bug?**
Strings are immutable; the method returns a new string, which is discarded, so `s` is unchanged.

**2. Why does building a 100,000-piece string with `+=` in a loop get slow?**
Each step copies the whole string built so far, giving quadratic total work; a `StringBuilder` appends in linear time.

**3. What should you pass to `getBytes`?**
An explicit charset such as `StandardCharsets.UTF_8`.
