---
title: The class photo
level: intermediate
minutes: 10
summary: "\"Tall ones at the back, and if they're the same height, by name.\" For sorting you only need a rule that says who of two goes first. How to put such rules together in Java, and when you needn't sort at all."
outcomes:
  - Put comparators together from parts
  - Handle nulls and reversed order properly
  - Avoid faulty comparisons
  - Know what to do with large amounts
key_points:
  - A comparator says of two who comes first.
  - comparing, thenComparing, reversed. Like building blocks.
  - Never subtract. Overflow.
  - Sorting is stable. Equal ones keep their order.
  - For the best ten you don't have to sort everything.
references:
  - {kind: docs, title: "Comparator", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Comparator.html", source: Oracle, minutes: 8, why: "All building blocks on one page, plus the rules a comparator has to keep to."}
  - {kind: docs, title: "Storing Elements in a List", url: "https://dev.java/learn/api/collections-framework/lists/", source: dev.java, minutes: 12, why: "Sorting lists in context."}
  - {kind: docs, title: "Lambda Expressions", url: "https://dev.java/learn/lambdas/", source: dev.java, minutes: 20, why: "Contains a complete chapter on putting comparators together."}
interview:
  - q: Comparable or Comparator?
    level: beginner
    a: "Comparable is the natural order, built into the class itself, one per class, such as for dates or numbers. A comparator is a separate rule from outside, any number of them. For business objects I nearly always take comparators, since an order has no natural order, sometimes it's date, sometimes amount."
  - q: "What's wrong with (a, b) -> a.score() - b.score()?"
    level: intermediate
    a: "Overflow. If a is very large and b very negative, the difference turns negative, and the order's wrong. Sometimes sort then throws 'Comparison method violates its general contract', and only with certain data. Integer.compare or Comparator.comparingInt is right. With doubles, subtracting and casting to int is even worse, 0.4 becomes 0, so equal."
---
A class photo. The teacher says: "Tall ones at the back. If two are the same height, by name." They don't tell each child their place. **One rule for two children** is enough, the rest follows.

In Java the rule's called `Comparator`: it gets two, and returns a negative number (first one first), 0 (equal) or a positive one (second one first).

```java
record Child(String name, int height, String house) {}
var kids = new ArrayList<>(List.of(
    new Child("Ravi", 150, "red"), new Child("Asha", 150, "blue"), new Child("Meena", 142, "red")));

kids.sort(Comparator.comparingInt(Child::height).thenComparing(Child::name));
kids.stream().map(Child::name).toList()              // [Meena, Asha, Ravi]
```

It reads like the teacher's sentence.

:::cards
title: The building blocks
items:
  - {front: "`comparing(Child::name)`", back: "By a property. For numbers `comparingInt`, `comparingLong`, `comparingDouble`."}
  - {front: "`.thenComparing(…)`", back: "Only asked if it's equal so far."}
  - {front: "`.reversed()`", back: "Turns round **everything** up to here!"}
  - {front: "`nullsLast(…)`", back: "Those without a value to the end, instead of a NullPointerException."}
:::

Watch out with `reversed()`:

```java
kids.sort(Comparator.comparingInt(Child::height).reversed().thenComparing(Child::name));
kids.stream().map(Child::name).toList()              // [Asha, Ravi, Meena]
```

Height descending, name ascending. If `reversed()` were at the end, the names would be reversed too.

## Two mistakes that are found late

```java
int bad(int a, int b) { return a - b; }
bad(2_000_000_000, -2_000_000_000)                   // -294967296: "smaller"!
Integer.compare(2_000_000_000, -2_000_000_000)       // 1
```

Subtracting seems clever, and works in every test with small numbers.

The other mistake: a rule that contradicts itself. A before B, B before C, C before A. Then `sort` sometimes throws *"Comparison method violates its general contract!"*. "Sometimes" is the bad part: only with certain data, only above a certain size.

:::quiz
questions:
  - q: "You sort by name first and afterwards the same list by city. What's the order within a city?"
    options: ["By name: sorting is stable, equal ones keep their previous order", "Random", "Reversed", "By city"]
    answer: 1
    why: "So users can click on column after column in a table. Guaranteed for `List.sort` and for arrays of objects."
  - q: "`TreeSet` with a comparator by height only. Asha and Ravi are both 150. How many are in it?"
    options: ["2", "Error", "0", "1: for TreeSet, what compares as 0 is the same"]
    answer: 4
    why: "Trees don't ask `equals`, they ask the comparator. So always bring along a last, unique field such as the ID."
:::

## Names aren't numbers

`"Zoe".compareTo("anna")` puts Zoe first, since capital letters have smaller numbers. `String.CASE_INSENSITIVE_ORDER` helps. For real languages (ä, é, हिंदी) you need a `Collator`:

```java
var coll = java.text.Collator.getInstance(Locale.GERMAN);
var names = new ArrayList<>(List.of("Zebra", "Äpfel", "Birne"));
names.sort(null);
names                                                // [Birne, Zebra, Äpfel]
names.sort(coll);
names                                                // [Äpfel, Birne, Zebra]
```

And file names: "file10" comes before "file2". Whoever wants it the other way has to split off the number.

## Do you have to sort at all?

:::compare
title: Out of a million
tabs:
  - label: Only the smallest
    text: |
      `Collections.min(list, comparator)`. Going through once is enough.
  - label: The best ten
    text: |
      A `PriorityQueue` with ten places. Or in the stream: `.sorted(c).limit(10)`, simple, but sorts everything.
  - label: From the database
    text: |
      `ORDER BY … LIMIT 10`, with an index. Then the database doesn't sort either, it reads the first ten.
  - label: Always sorted, constantly new ones
    text: |
      A `TreeSet` or `TreeMap`.
:::

:::bars
title: Comparisons for the best 10 out of a million (rough)
unit: million
caption: "n · log₂ n when sorting. With the queue nearly every element is compared only once with the smallest of the ten."
items:
  - {label: "Sort everything", value: 20}
  - {label: "Queue with 10 places", value: 1}
:::

:::sort
prompt: Comparable or Comparator?
buckets: [Comparable in the class, Comparator outside]
items:
  - {text: "Version numbers: 1.9 < 1.10", into: Comparable in the class, why: "There's exactly one sensible order."}
  - {text: "Orders in a table, sortable by each column", into: Comparator outside, why: "One per column."}
  - {text: "Money amounts in the same currency", into: Comparable in the class, why: "Obvious."}
  - {text: "Search results by relevance, then recency", into: Comparator outside, why: "Changes with every experiment."}
:::

:::order
prompt: "Sort by a column that the user chooses"
items:
  - "A map from permitted column name to comparator"
  - "Look up the user's choice in it"
  - "Not in it? Error 400, no guessing"
  - "Descending? `.reversed()`"
  - "Then `.thenComparing(id)` so that the order is unique"
why: "The last step seems unnecessary, until pages are involved: without a unique order, the same entry can appear on page 1 and page 2."
:::

:::note
kind: tip
title: Changes the list, or returns a new one?
text: "`list.sort(c)` changes the list itself, and fails with `List.of(…)`. `list.stream().sorted(c).toList()` returns a new one and leaves the old one alone."
:::

:::video
youtube_id: ZA2oNhtNk3w
title: "#95 Comparator vs Comparable in Java"
channel: Telusko
minutes: 16
why: "Writes both live, and shows how the long class becomes a lambda."
:::

:::think
prompt: |
  Sort version numbers: "1.10.0", "1.9.2", "1.9", "2.0-beta", "2.0". As text, 1.10.0 comes before 1.9.2. Write a comparison for the numbers. How does "1.9" relate to "1.9.0", and what do you do with "beta"?
answer: |
  Split at the points and compare number by number. What's missing counts as 0:

  ```java
  int compareVersions(String a, String b) {
      String[] x = a.split("\\."), y = b.split("\\.");
      for (int i = 0; i < Math.max(x.length, y.length); i++) {
          int p = i < x.length ? Integer.parseInt(x[i]) : 0;
          int q = i < y.length ? Integer.parseInt(y[i]) : 0;
          if (p != q) return Integer.compare(p, q);
      }
      return 0;
  }
  var v = new ArrayList<>(List.of("1.10.0", "1.9.2", "1.9", "2.0"));
  v.sort((a, b) -> compareVersions(a, b));
  v                                      // [1.9, 1.9.2, 1.10.0, 2.0]
  ```

  "1.9" and "1.9.0" are thus equal (0), although as strings they aren't. In a `TreeSet` one of them would therefore vanish. Is that wanted? For versions, probably. But know it.

  "2.0-beta": `parseInt("0-beta")` throws. According to the usual rules (semantic versioning), beta comes **before** the finished 2.0. So: separate at the `-`, compare the numbers first, and if equal, the one *with* a suffix is smaller.

  At the latest now, a type of its own is worthwhile: `record Version(int major, int minor, int patch, String pre) implements Comparable<Version>`, which reads the text **once** and checks it. Then the splitting isn't in the comparator, where it would run twice with each of 20 comparisons per element.
:::
