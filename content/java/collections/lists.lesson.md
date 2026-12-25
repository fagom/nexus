---
title: A notebook that grows by itself
level: beginner
minutes: 10
summary: "A notebook with ten pages, four written on, and a slip that says 4. That's an ArrayList. What happens when it's full, which operation's cheap and which expensive, and why deleting in a loop goes wrong."
outcomes:
  - Say what operations on a list cost
  - Delete safely while going through
  - Use unmodifiable lists correctly
  - Leave LinkedList alone, with reasons
key_points:
  - ArrayList is an array plus a counter.
  - At the end cheap, in the middle everything after it has to move.
  - Growing copies everything, but rarely. On average adding is constant.
  - Never remove in a for-each. removeIf.
  - List.of can't be changed. That's a feature.
references:
  - {kind: docs, title: "Storing Elements in a List", url: "https://dev.java/learn/api/collections-framework/lists/", source: dev.java, minutes: 12, why: "Reading, changing, sorting, sub-lists."}
  - {kind: docs, title: "The Collections Framework", url: "https://dev.java/learn/api/collections-framework/", source: dev.java, minutes: 10, why: "The overview: which interface is good for what."}
  - {kind: article, title: "Gallery of Processor Cache Effects", url: "https://igoro.com/archive/gallery-of-processor-cache-effects/", source: Igor Ostrovsky, minutes: 12, why: "Why \"lies in one piece\" is worth so much."}
interview:
  - q: ArrayList or LinkedList?
    level: beginner
    a: "ArrayList, practically always. LinkedList is supposedly good for inserting in the middle, but you have to get there first, node by node, and each one can lie somewhere else in memory. With ArrayList moving is one fast block copy. For adding and removing at both ends I take ArrayDeque, that's faster than LinkedList too."
  - q: What does ConcurrentModificationException mean?
    level: beginner
    a: "The list was changed while an iterator was going through it, usually in the same thread, by a remove in the for-each. The list counts changes, the iterator notices that the number no longer matches. I use removeIf or the iterator's remove. It isn't guaranteed, with the second-to-last element nothing happens and one is skipped, so I don't rely on the exception."
---
A notebook with ten numbered pages. Four are written on. On the cover there's a slip: **"4 pages used"**. A new entry? On page 5, change the slip to 5. Done.

That's an `ArrayList`: an array inside, and a counter.

```java
var list = new ArrayList<>(List.of("chai", "samosa", "lassi"));
list.add("jalebi");                    // at the end
list.get(1)                            // "samosa"
list.add(1, "vada");                   // in the middle: samosa and all after it move
list                                   // [chai, vada, samosa, lassi, jalebi]
list.remove("lassi")                   // true
```

:::slides
title: When the notebook is full
frames:
  - title: "Full"
    text: "Room for 4, 4 in it. Number 5 comes."
    viz:
      - {type: array, values: [a, b, c, d], tones: {0: blue, 1: blue, 2: blue, 3: blue}}
  - title: "A larger one"
    text: "A new array, half as large again. Copy everything over."
    viz:
      - {type: array, title: old, values: [a, b, c, d], tones: {0: dim, 1: dim, 2: dim, 3: dim}}
      - {type: array, title: new, values: [a, b, c, d, "", ""], tones: {0: active, 1: active, 2: active, 3: active}}
  - title: "Now there's room again"
    text: "The next one costs nothing. Because each time it grows by **half**, copying becomes rarer the longer the list. Distributed over all, it's about two to three copies per element, whether with 1,000 or 10 million."
    viz:
      - {type: array, values: [a, b, c, d, e, ""], tones: {4: found}}
:::

For you as a user this means: `add` is cheap, apart from a tiny pause every now and then. When elements are deleted, by the way, the array doesn't shrink by itself. If you know the size: `new ArrayList<>(50_000)`. Saves the copying.

## What does it cost?

:::sort
prompt: "With 100,000 elements: cheap or expensive?"
buckets: [Cheap, Expensive]
items:
  - {text: "`get(77_000)`", into: Cheap, why: "A calculation."}
  - {text: "`add(x)` at the end", into: Cheap, why: "Page + slip."}
  - {text: "`remove(0)`", into: Expensive, why: "99,999 move up by one."}
  - {text: "`contains(x)`", into: Expensive, why: "Looks at each one. If you ask often: `HashSet`."}
  - {text: "`removeLast()`", into: Cheap, why: "Only the counter. (Since Java 21 there are getFirst, getLast, removeLast …)"}
:::

The most common slow spot in real programs is `contains` in a loop: 10,000 × 10,000 = 100 million comparisons. `new HashSet<>(list)` beforehand makes 10,000 out of it.

:::quiz
questions:
  - q: "You need a queue: in at the back, out at the front. `ArrayList` with `remove(0)`?"
    options: ["Yes, simple", "LinkedList is mandatory", "No, each remove(0) moves everything. ArrayDeque does both ends cheaply", "An array"]
    answer: 3
    why: "Next but one lesson."
  - q: "`List<Integer> n = new ArrayList<>(List.of(5, 6, 7)); n.remove(1);` What's left?"
    options: ["[5, 7]: remove(int) means the position", "[5, 6, 7]", "Error", "[6, 7]"]
    answer: 1
    why: "There are two `remove`: by position (int) and by object. `n.remove(Integer.valueOf(6))` means the value."
:::

## Deleting while going through

```java
var n = new ArrayList<>(List.of(1, 2, 3, 4, 5, 6));
for (int x : n) if (x == 2) n.remove(Integer.valueOf(x))      // ConcurrentModificationException
```

You're reading aloud from a notebook, and somebody's tearing out pages. The next page is no longer the next one. Java notices and breaks off.

```java
n = new ArrayList<>(List.of(1, 2, 3, 4, 5, 6));
n.removeIf(x -> x % 2 == 0);
n                                      // [1, 3, 5]
```

If you need more than one condition or want to do something with the deleted ones, there's the long form with an `Iterator` and its own `remove()`. It's the only one who may tear out pages while reading, because it knows where it is. In everyday life, `removeIf` is enough.

And don't rely on the exception. With some positions (the second to last element) the loop simply ends one round early, without an error and with one element that was never looked at.

## Lists that nobody changes

:::compare
title: Three "copies"
tabs:
  - label: "List.of(…), List.copyOf(x)"
    text: |
      Really unchangeable. `add` throws `UnsupportedOperationException`. No `null` allowed. Your default for constants and for giving out.
  - label: "Collections.unmodifiableList(x)"
    text: |
      A **window** onto x. Through the window you can't change anything. But if x is changed, you see it.
  - label: "new ArrayList<>(x)"
    text: |
      A changeable copy of your own.
:::

```java
var base = new ArrayList<>(List.of("a"));
var view = Collections.unmodifiableList(base);
var copy = List.copyOf(base);
base.add("b");
view.size() + " " + copy.size()        // "2 1"
```

:::note
kind: tip
title: Declare as List, create as ArrayList
text: "`List<String> names = new ArrayList<>();`, and as a parameter `List` or even `Collection`. Then callers can pass in what they have."
:::

:::order
prompt: "A page with 5,000 products loads slowly, and it isn't the database. What do you look for?"
items:
  - "Measure where the time goes"
  - "`contains` or `indexOf` in a loop?"
  - "`remove(0)` or `add(0, …)` in a loop?"
  - "Replace by a set, a map or a deque"
  - "Measure again"
why: "Always something in the loop that itself loops. It looks harmless: one line, no second `for` to be seen."
:::

:::video
youtube_id: 5dscMs2hnDI
title: "LinkedList vs ArrayList in Java Tutorial - Which Should You Use?"
channel: Coding with John
minutes: 12
why: "Shows both from the inside, and gives a clear answer."
:::

:::think
prompt: |
  A method returns `List<Order> findOpen()`. Sometimes there's nothing. What do you return: `null`, an empty list, or an exception? And should the caller be allowed to add something to the list?
answer: |
  **An empty list.** `List.of()`. "No open orders" is a perfectly normal answer. With `null` *every* caller has to check, and one will forget. With an empty list, `for`, `size()` and `stream()` simply work, zero times.

  An exception only if the question couldn't be **answered** (database gone). "None found" and "couldn't look" are two different things, and the worst method returns an empty list for both. Then the shop shows "You have no orders", although the database is down.

  Adding: if you return your internal list, the caller can empty it, and your object's broken. So `List.copyOf(orders)`, or `stream().toList()`, which is unmodifiable too. If the caller wants to change something, they make their own copy, and that's then visible in *their* code.

  As a rule for all your methods:

  - Never `null` for collections.
  - Giving out: unmodifiable.
  - Accepting: copy if you store it.
:::
