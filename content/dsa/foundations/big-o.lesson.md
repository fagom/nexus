---
title: How cost grows
level: beginner
minutes: 11
summary: "Your name on a list, a round of handshakes, a guessing game. Three stories that hold nearly all of Big-O, and how to tell from the size of the input which solution can work at all."
outcomes:
  - Explain O(n), O(n²) and O(log n) without formulas
  - Read the cost of a piece of code
  - Work backwards from the limits in a task to a suitable algorithm
  - Trade memory for time deliberately
key_points:
  - Big-O says how the work grows when the input grows. It says nothing about seconds.
  - Constants and smaller terms are dropped. What's left is the shape.
  - Loops inside each other multiply, loops after each other add up.
  - Assume about 10⁷ simple steps a second in Python, and 10⁸ in Go or Java.
  - Look at the limits first. They tell you which cost is allowed.
references:
  - {kind: article, title: "Big-O: How Code Slows as Data Grows", url: "https://nedbatchelder.com/text/bigo.html", source: Ned Batchelder, minutes: 15, why: "The clearest text for people who can program but don't like maths."}
  - {kind: docs, title: "Python: TimeComplexity", url: "https://wiki.python.org/moin/TimeComplexity", source: Python Wiki, minutes: 5, why: "What each operation on lists, dicts and sets costs. Worth learning by heart."}
  - {kind: course, title: "Time Complexity", url: "https://usaco.guide/bronze/time-comp", source: USACO Guide, minutes: 15, why: "Contains the table from input size to allowed cost."}
  - {kind: course, title: "Introduction to Algorithms (6.006)", url: "https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/", source: MIT, minutes: 90, why: "The complete university course, free. If you want to go into the proofs."}
interview:
  - q: The input has up to 200,000 elements. What does that tell you?
    level: beginner
    a: "That n squared is out. That would be 4 times 10 to the 10, minutes even in a fast language. So I need n log n or n. That narrows it down to a few ideas, sorting, a hash map, two pointers, a heap or binary search. I'd say this out loud before writing any code, because it shows why I'm not starting with the double loop."
  - q: Two algorithms are both O(n). Is one of them possibly ten times faster?
    level: intermediate
    a: "Easily. Big-O drops the constant. One might walk over an array, which the processor reads in advance, the other follows pointers all over the memory. Or one needs a hash function per element. For large inputs with different classes, the class decides. Within the same class I measure."
---
The results of an entrance exam hang at the college gate. A list of numbers, **in no order**. Is yours there?

There's only one way: start at the top and read. If you're unlucky, to the end. With twice as many names it takes twice as long.

That's **O(n)**. You've understood the first and most important class.

## Three stories

**Everyone shakes hands.** Eight people come to a meeting. The first shakes 7 hands, the second another 6 … 28 altogether. With 16 people it isn't 56 but **120**. Twice as many people, about four times the work. That's **O(n²)**: everyone with everyone.

**Guess the number.** Between 1 and 100, and you only hear "higher" or "lower". You say 50, then 75, then 62. Each question halves what's left. After 7 you've got it. For a **million** you need 20. That's **O(log n)**.

:::bars
title: Steps for 1,000 items
unit: steps
caption: "log n is so small that you can't even see it. n² is so large that you can't see the others."
items:
  - {label: "O(log n)", value: 10}
  - {label: "O(n)", value: 1000}
  - {label: "O(n log n)", value: 10000}
  - {label: "O(n²)", value: 1000000}
:::

And if you go from 1,000 to 100,000 items? log n goes from 10 to 17. n² from a million to **ten billion**.

## What the O leaves out

Say an algorithm needs `3n² + 50n + 200` steps. For n = 1,000 that's 3,000,000 + 50,000 + 200. The last two hardly matter, and with larger n even less.

So: only the largest term, without the factor in front. **O(n²).**

:::note
kind: warning
title: Big-O isn't a stopwatch
text: "It says how something **grows**, not how fast it is. For 20 elements, a simple O(n²) is often faster than a clever O(n log n). Python's `sort` uses this itself: it sorts small pieces with a simple method."
:::

## Reading it from the code

:::compare
title: What does this cost?
tabs:
  - label: One after another
    text: |
      ```python
      for x in a: ...
      for x in a: ...
      ```
      n + n = 2n → **O(n)**. After each other: add.
  - label: Inside each other
    text: |
      ```python
      for x in a:
          for y in a: ...
      ```
      n × n → **O(n²)**. Inside each other: multiply.
  - label: Hidden
    text: |
      ```python
      for x in a:
          if x in b: ...     # b is a list
      ```
      Looks like one loop. But `in` on a **list** searches through it. So O(n × m). With `b` as a **set** it's O(n).
  - label: Halving
    text: |
      ```python
      while n > 0:
          n //= 2
      ```
      **O(log n)**. Whenever something halves each round.
:::

:::sort
prompt: Which class?
buckets: [O(1), O(n), O(n²)]
items:
  - {text: "a[5]", into: O(1), why: "Calculate the address, go there. No matter how long the list is."}
  - {text: "max(a)", into: O(n), why: "It has to look at each one."}
  - {text: "a.insert(0, x)", into: O(n), why: "Everyone moves up by one place."}
  - {text: "key in my_dict", into: O(1), why: "On average, thanks to hashing."}
  - {text: "for x in a: a.count(x)", into: "O(n²)", why: "`count` walks through the entire list, and that n times."}
:::

## Work backwards

This is the trick that makes the difference in interviews. The task says: "up to 200,000 transactions". Before you write anything, calculate:

200,000² = 4 × 10¹⁰ steps. At 10⁸ a second in a fast language: 400 seconds. **Forget the double loop.** You don't have to try it.

| n up to | allowed | typical ideas |
|---|---|---|
| 10 | O(n!) | try all orders |
| 20 | O(2ⁿ) | try all subsets |
| 500 | O(n³) | three loops |
| 5,000 | O(n²) | all pairs, tables |
| 10⁶ | O(n log n) | sort, heap |
| 10⁸ | O(n) | one pass |
| larger | O(log n) | binary search, formula |

:::quiz
questions:
  - q: "A task has n ≤ 18. What's that hinting at?"
    options: ["O(n) is needed", "Sorting", "Nothing", "Trying all subsets is probably intended"]
    answer: 4
    why: "2¹⁸ is 262,144, easily done. Such a tiny limit is rarely a coincidence."
  - q: "`for i in range(n): for j in range(i): …` — which class?"
    options: ["O(n)", "O(n log n)", "O(n²)", "O(1)"]
    answer: 3
    why: "0 + 1 + 2 + … = n(n−1)/2. That's half of n², and the half is dropped. Those are the handshakes."
:::

## Buy time with memory

A receptionist is asked a hundred times a day: "Has this patient been here before?" Each time, they could go through 40,000 names. Or they spend one hour putting them all in alphabetical order.

You'll meet this trade constantly: **remember something once so that you don't have to search each time.** A dict costs O(n) memory and turns a double loop into a single one.

Memory has a Big-O too. And one is easily overlooked: **recursion**. Every open call takes up space. If it's n deep, that's O(n) memory, even without a list.

:::video
youtube_id: __vX2sjlpXU
title: "Big-O notation in 5 minutes"
channel: Michael Sambol
minutes: 5
why: "The most important classes with a small piece of code for each. Good for repeating."
:::

:::think
prompt: |
  You have two lists of email addresses, each with 100,000 entries, and want those that are in both. A colleague writes `[x for x in a if x in b]`. Estimate how long it takes, and suggest something better. What do you pay for it?
answer: |
  `x in b` searches a list: 50,000 comparisons on average, or all 100,000 if it's not in there. Times 100,000 → 5 to 10 **billion** comparisons. In Python that's several minutes, more likely longer.

  Better: `b = set(b)`, then the same line. Building the set: 100,000 steps. After that, each question is O(1). Altogether around 200,000 steps, **a few hundredths of a second**.

  The price is memory: the set takes up a few extra megabytes. Here that's nothing.

  One more subtlety: if an address appears twice in `a`, it's twice in the result. If that's not wanted: `set(a) & set(b)`. Always ask about that.
:::
