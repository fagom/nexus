---
title: Which tray does the letter go in?
level: beginner
minutes: 9
summary: "In the post office, a clerk looks at the first digit and puts the letter into exactly one tray. The modern switch does the same, and the compiler checks that no tray's missing. Plus loops, and how to avoid deep nesting."
outcomes:
  - Use the switch expression
  - Have the compiler check for completeness
  - Return early instead of nesting
  - Choose the right loop
key_points:
  - The switch with an arrow returns a value and doesn't fall through.
  - With enums, leave out default. Then a new case is a compile error.
  - Deal with exceptions at the top, the normal case stays flat.
  - for-each, unless you need the index.
references:
  - {kind: docs, title: "Branching with Switch Expressions", url: "https://dev.java/learn/language-basics/switch-expression/", source: dev.java, minutes: 8, why: "The new form next to the old one, with yield."}
  - {kind: docs, title: "Java Language Basics", url: "https://dev.java/learn/language-basics/", source: dev.java, minutes: 25, why: "if, loops, break and continue."}
  - {kind: docs, title: "JEP 441: Pattern Matching for switch", url: "https://openjdk.org/jeps/441", source: OpenJDK, minutes: 15, why: "Where switch is going: it can also distinguish types. More on this later."}
interview:
  - q: What does the switch expression do better than the old switch?
    level: beginner
    a: "It returns a value, so the variable's assigned exactly once. With the arrow there's no falling through, so no forgotten break. And over enums and sealed types the compiler checks that every case is covered. So I leave out default there. If someone adds a new status, the build breaks at every place that has to be adapted."
  - q: What are guard clauses?
    level: beginner
    a: "I check the special cases at the beginning of the method and return or throw at once. After that I know that everything's valid, and the actual work stands at the left margin instead of in the fourth nesting. It's easier to read, since you can tick off each condition."
---
At the post office. The clerk takes a letter, looks at the first digit of the PIN code, and puts it into **exactly one** tray: 4 → Maharashtra, 1 → Delhi, 6 → Kerala or Tamil Nadu. What can't be read goes in the tray "Clarify".

One input, one way, one result. No letter lies in two trays, none falls next to them.

## switch returns a value

```java
String region(int first) {
    return switch (first) {
        case 1 -> "Delhi";
        case 4 -> "Maharashtra";
        case 5, 6 -> "South";
        default -> "clarify";
    };
}
region(4)                          // "Maharashtra"
region(9)                          // "clarify"
```

In older code you see it like this, and like this it bites:

```java
String old(int first) {
    String r = "clarify";
    switch (first) {
        case 1: r = "Delhi";
        case 4: r = "Maharashtra"; break;
    }
    return r;
}
old(1)                             // "Maharashtra"  !
```

At `case 1`, the `break` is missing, so it simply runs on into the next case. With the arrow `->` that can't happen.

:::quiz
questions:
  - q: "Why is `String r = switch …` better than `String r; if … r = …; else r = …;`?"
    options: ["It must give a value in every case. Forgetting one isn't possible", "It's faster", "It uses less memory", "It isn't better"]
    answer: 1
    why: "An expression has a value, always. With `if` there can be a branch in which you forget the assignment."
  - q: "What does `while (i < 10) { System.out.println(i); }` do, with i = 0?"
    options: ["Prints 0 to 9", "Prints 0 for ever: nobody increases i", "Nothing", "Error"]
    answer: 2
    why: "In every loop, something must move towards the end. Search for that line first."
:::

## Let the compiler count

With fixed lists of possibilities (`enum`), leave out the `default`:

```java
enum Status { PENDING, PAID, SHIPPED }

String text(Status s) {
    return switch (s) {
        case PENDING -> "Waiting for payment";
        case PAID -> "We're packing";
        case SHIPPED -> "On its way";
    };
}
text(Status.PAID)                  // "We're packing"
```

Next month somebody adds `CANCELLED`. The build breaks: *"the switch expression does not cover all possible input values"*, at all twelve places at which there's something to be done.

With a `default -> "unknown"` it would've been translated without a murmur, and customers would read "unknown".

:::diagram
title: When do you find the forgotten case?
nodes:
  a: note 0,1.4 New status
  b: guardrail 4.6,0 Compiler | without default
  c: user 9.4,0 You, at once
  d: server 4.6,2.8 Operation | with default
  e: client 9.4,2.8 Customer, in 3 weeks
links: ["a -> b", "b -> c", "a -> d", "d -> e"]
hot: [b]
caption: "The error is the same. Only the person who finds it isn't."
:::

## Return early

:::compare
title: The same check
tabs:
  - label: Nested
    text: |
      ```java
      long price(Integer qty, boolean active) {
          if (qty != null) {
              if (qty > 0) {
                  if (active) {
                      return qty * 40L;
                  } else {
                      throw new IllegalStateException("inactive");
                  }
              } else {
                  throw new IllegalArgumentException("quantity");
              }
          } else {
              throw new IllegalArgumentException("quantity");
          }
      }
      ```
      Which `else` belongs to which `if`?
  - label: Flat
    text: |
      ```java
      long price(Integer qty, boolean active) {
          if (qty == null || qty <= 0) throw new IllegalArgumentException("quantity: " + qty);
          if (!active) throw new IllegalStateException("inactive customer");

          return qty * 40L;
      }
      ```
      First everything that can't be, then the actual matter. At the left margin.
:::

Like a doorman: whoever has no ticket is turned away at the entrance and not in the third hall.

## Loops

```java
for (String item : List.of("chai", "samosa")) System.out.println(item);

for (int i = 0; i < 3; i++) System.out.print(i + " ");       // 0 1 2
```

:::sort
prompt: Which one?
buckets: [for-each, for with index, while]
items:
  - {text: "Print every item of an order", into: for-each, why: "You don't need the number. Nothing to get wrong."}
  - {text: "Compare every element with its neighbour", into: for with index, why: "You need i and i + 1."}
  - {text: "Read lines until the file's finished", into: while, why: "You don't know how many beforehand."}
  - {text: "Number the results 1., 2., 3.", into: for with index, why: "The number is needed."}
:::

`break` leaves the loop, `continue` goes to the next round. If you need to leave two nested loops at once, that's usually a sign that the inner one should be a method of its own with a `return`.

:::order
prompt: "Tidy up a method with five levels of nesting"
items:
  - "Write a test that records the current behaviour"
  - "Turn the conditions round and return early"
  - "Take out the inner loop into a method of its own"
  - "Replace long if-else chains by a switch expression"
  - "Run the test"
why: "First the test. When turning conditions round, you easily turn a `&&` into the wrong thing."
:::

:::note
kind: tip
title: "The condition with a name"
text: "`if (o.total() > 500 && o.city().equals(\"Pune\") && !o.gift())`, what's that? Better: `boolean freeDelivery = …; if (freeDelivery)`. Now it says so, and the next one needn't guess."
:::

:::video
youtube_id: AZb1wLIQ1R4
title: "What's new in Java Switch | Switch Statement and Expression"
channel: Telusko
minutes: 11
why: "Rebuilds an old switch step by step into the new one."
:::

:::think
prompt: |
  A delivery service calculates: up to 1 kg ₹50, up to 5 kg ₹90, above that ₹150. In the north ₹20 more. For business customers always free. Somebody has written 40 lines of nested ifs. How do you structure it so that somebody from the business side could read it?
answer: |
  Separate the questions. There are three, and they've nothing to do with one another:

  ```java
  long base(double kg) {
      if (kg <= 0) throw new IllegalArgumentException("weight: " + kg);
      if (kg <= 1) return 50;
      if (kg <= 5) return 90;
      return 150;
  }

  long delivery(double kg, boolean north, boolean business) {
      if (business) return 0;
      return base(kg) + (north ? 20 : 0);
  }
  delivery(3, true, false)         // 110
  ```

  - The special case (business customers) first and out.
  - The staircase of weights by itself. Since every `if` returns, "over 1 and at most 5" needn't be written.
  - The surcharge is an addition, not a further branch.

  In the nested version, there were 3 × 2 × 2 = 12 ways through, each with its own number. Now there are 3 + 1 + 1 rules.

  And ask about the **limits**: is exactly 5 kg the second or the third step? That's where complaints come from, and it's exactly what tests are worthwhile for: 1, 1.01, 5, 5.01.
:::
