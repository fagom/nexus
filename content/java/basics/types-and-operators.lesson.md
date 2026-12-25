---
title: The note in your pocket or the locker key
level: beginner
minutes: 10
summary: "A ₹500 note in the shirt pocket is the thing itself. A locker key only leads to it. Java's variables are one or the other. Plus three places at which numbers quietly go wrong."
outcomes:
  - Tell primitive types from references
  - Choose a type for whole numbers and for money
  - Avoid overflow and rounding errors
  - Compare strings correctly
key_points:
  - Primitive types hold the value. Everything else holds a reference.
  - int ends at about 2.1 billion, and then silently turns negative.
  - Never double for money. long in paise, or BigDecimal.
  - Compare objects with equals, not with ==.
references:
  - {kind: docs, title: "Primitive Data Types", url: "https://docs.oracle.com/javase/tutorial/java/nutsandbolts/datatypes.html", source: Oracle, minutes: 8, why: "All eight with their ranges and default values."}
  - {kind: docs, title: "Java Language Basics", url: "https://dev.java/learn/language-basics/", source: dev.java, minutes: 25, why: "Variables, operators and expressions, with exercises."}
  - {kind: article, title: "Nearly All Binary Searches and Mergesorts are Broken", url: "https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/", source: "Joshua Bloch, Google", minutes: 5, why: "An overflow error that sat in Java's own library for nine years."}
interview:
  - q: Why don't you use double for money?
    level: beginner
    a: "Double stores in binary, and 0.1 has no exact representation there. 0.1 plus 0.2 gives 0.30000000000000004. When adding up many amounts that becomes visible, and comparisons fail. I store the smallest unit as long, so paise, or use BigDecimal, created from a string and with a fixed rounding."
  - q: "Why is Integer 127 == 127 true, and 128 == 128 false?"
    level: intermediate
    a: "Because with Integer, == compares references. When boxing, Java uses a cache for the values from minus 128 to 127, so it's the same object there. Above that a new one is created each time. So always compare with equals, or better, use the primitive int."
---
You have a **₹500 note** in your shirt pocket. The value itself is in there. If you copy it (were that allowed), you'd have two independent notes.

In your trouser pocket there's a **locker key**. The jewellery isn't in your pocket, only the way to it. If you have the key copied, there are two keys to **the same** locker. Whoever takes something out has taken it from both.

:::slides
title: Two kinds of variable
frames:
  - title: "int a = 42; int b = a;"
    text: "Primitive: the value's copied. Change `b`, and `a` stays 42."
    viz:
      - {type: map, title: variables, entries: [[a, "42"], [b, "42"]], tones: {a: blue, b: amber}}
  - title: "var x = new ArrayList<String>(); var y = x;"
    text: "Reference: the **key** is copied. There's only one list."
    viz:
      - {type: map, title: variables, entries: [[x, "→ list #1"], [y, "→ list #1"]], tones: {x: blue, y: amber}}
      - {type: map, title: memory, entries: [["list #1", "[ ]"]]}
  - title: "y.add(\"chai\")"
    text: "`x` sees it too, because it's the same list."
    viz:
      - {type: map, title: variables, entries: [[x, "→ list #1"], [y, "→ list #1"]], tones: {x: blue, y: amber}}
      - {type: map, title: memory, entries: [["list #1", "[chai]"]], tones: {"list #1": found}}
:::

There are exactly **eight** primitive types. Three are enough for the beginning: `int` (whole numbers), `double` (decimal numbers), `boolean`. For large numbers `long`. The rest are `byte`, `short`, `char`, `float`.

Everything else (`String`, arrays, lists, your own classes) is a reference. And a reference can be `null`: a key to no locker. Whoever opens it gets a `NullPointerException`.

## 1. Numbers have an end

```java
int max = Integer.MAX_VALUE;       // 2147483647
max + 1                            // -2147483648
```

No error. A mileage counter with too few digits jumps from 99999 to 00000. An `int` jumps from the largest to the smallest.

Two billion sounds like a lot. But milliseconds: 2.1 billion are 24.8 days. For times, IDs and money in paise, therefore: `long`.

Watch out at this place:

```java
long day = 1000 * 60 * 60 * 24 * 30;       // -1702967296
long right = 1000L * 60 * 60 * 24 * 30;    // 2592000000
```

On the right, only `int`s are multiplied, so the overflow happens **before** it gets into the `long`. The `L` makes the first number a `long`, and everything after it.

If you'd rather have an error than a wrong number: `Math.addExact(a, b)`, `Math.multiplyExact(a, b)`.

:::quiz
questions:
  - q: "What's `7 / 2` in Java?"
    options: ["3.5", "4", "Error", "3"]
    answer: 4
    why: "Two ints give an int, and what's behind the point is cut off. `7 / 2.0` gives 3.5."
  - q: "`(low + high) / 2` calculates the middle. When does it go wrong?"
    options: ["Never", "With odd numbers", "When low + high exceeds 2.1 billion: then the middle is negative", "With 0"]
    answer: 3
    why: "This mistake was in Java's own binary search for years. Correct: `low + (high - low) / 2`."
:::

## 2. 0.1 + 0.2

```java
0.1 + 0.2                          // 0.30000000000000004
```

`double` calculates in binary, and one tenth has no end there, like one third in decimal. For distances and temperatures that doesn't matter. For **money** it does.

:::compare
title: Money in Java
tabs:
  - label: long, in paise
    text: |
      ```java
      long price = 19_99;                        // ₹19.99
      long total = price * 3;                    // 5997
      ```
      Simple, fast, exact. Good for most things.
  - label: BigDecimal
    text: |
      ```java
      import java.math.*;
      var p = new BigDecimal("19.99");           // from TEXT!
      p.multiply(new BigDecimal("0.18")).setScale(2, RoundingMode.HALF_UP)   // 3.60
      ```
      If you need percentages and rounding rules. With `new BigDecimal(0.1)`, the error would already be in it.
  - label: double
    text: |
      No.
:::

## 3. == asks: the same locker?

```java
String a = new String("chai");
String b = new String("chai");
a == b                             // false: two different objects
a.equals(b)                        // true: the same content
```

With primitives `==` compares the values, with references the **keys**. Two different lockers with the same content aren't "the same".

The nasty part: with `"chai" == "chai"`, `true` comes out, because Java keeps identical literals only once. So the test is green, and in operation, where the text comes from a file, it's `false`. With the big brother of `int` it's the same:

```java
Integer p = 127, q = 127;
p == q                             // true
Integer r = 128, s = 128;
r == s                             // false
```

Always `equals`. (Or `Objects.equals(a, b)`, if one may be null.)

:::sort
prompt: Which type?
buckets: [int, long, BigDecimal or paise, boolean]
items:
  - {text: "Number of students in a class", into: int, why: "Never two billion."}
  - {text: "Time in milliseconds since 1970", into: long, why: "Already about 1.8 trillion."}
  - {text: "An invoice amount", into: BigDecimal or paise, why: "Exact to the paisa."}
  - {text: "Has the order been paid?", into: boolean, why: "Yes or no."}
  - {text: "ID from a database", into: long, why: "Tables grow. Converting later is painful."}
:::

:::note
kind: tip
title: "int or Integer?"
text: "`Integer` is an `int` in a parcel, for places where only objects are allowed, such as `List<Integer>`. Java packs and unpacks by itself. Unpacking a `null` throws an exception. So: `int`, unless it has to be possible that there's *none*."
:::

`var` saves typing: `var names = new ArrayList<String>();`. The type's fixed all the same, the compiler only reads it off the right-hand side.

:::order
prompt: "A calculation gives a wrong number. What do you check, in this order?"
items:
  - "Division of two whole numbers?"
  - "Overflow: multiplied in int, stored in long?"
  - "double, where it should be exact?"
  - "`==` instead of `equals`?"
why: "Sorted by how often they occur. All four are silent, none of them throws an exception."
:::

:::video
youtube_id: OmcFVHpb0v0
title: "Primitive Types and Reference Types in Java"
channel: Neso Academy
minutes: 6
why: "Draws the boxes and arrows in memory, slowly and clearly."
:::

:::think
prompt: |
  A shop gives 10% discount: `int discount = price / 100 * 10;`. For ₹99.99 (9,999 paise), what comes out? And what if you write `price * 10 / 100`? Which is right, and what does the shop have to decide?
answer: |
  ```java
  int price = 9_999;
  price / 100 * 10                 // 990
  price * 10 / 100                 // 999
  ```

  In the first version, division comes first: 9,999 / 100 = 99 (the 99 paise are cut off!), × 10 = 990. In the second, multiplication: 99,990 / 100 = 999.

  So: **multiply first, then divide.** Then only once is something cut off, and at the end. (And watch for overflow when multiplying: with large amounts, `long`.)

  But exactly right would be 999.9 paise. There's no such thing. **Someone has to decide** what happens to the 0.9: round down, up, or to the nearest? That isn't a technical question but one of business, sometimes one of law. With 3 million orders a year the difference is up to ₹30,000.

  Code that only cuts off has made the decision too. Only nobody noticed.
:::
