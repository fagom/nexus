---
title: Who sits where?
level: intermediate
minutes: 10
summary: "Three guests, three chairs, six ways. With ten guests it's 3.6 million. How to go through every order, and how to recognise that you should better not do it."
outcomes:
  - List all the orders
  - Handle duplicates among the elements
  - Build valid sequences rather than sorting out invalid ones
  - Estimate n! and know the alternatives
key_points:
  - Now the order matters. So not a start index but a note of who's already seated.
  - n! grows faster than anything else. 10 works, 13 doesn't any more.
  - Building only what's valid beats creating everything and checking.
  - If only the best is wanted, remember by set. 2ⁿ instead of n!.
references:
  - {kind: article, title: "Heap's algorithm", url: "https://en.wikipedia.org/wiki/Heap%27s_algorithm", source: Wikipedia, minutes: 6, why: "Creates every order from the previous one with a single swap."}
  - {kind: paper, title: "Algorithms, chapter 2: Backtracking", url: "https://jeffe.cs.illinois.edu/teaching/algorithms/book/02-backtracking.pdf", source: Jeff Erickson, minutes: 45, why: "The general template, applied to many tasks."}
  - {kind: course, title: "Complete Search with Recursion", url: "https://usaco.guide/bronze/complete-rec", source: USACO Guide, minutes: 25, why: "Exercises with small limits, for which trying out is intended."}
interview:
  - q: Permutations with duplicates in the input?
    level: intermediate
    a: "Sort, and at each place use each value only once. So I skip element i if it's equal to i minus 1 and i minus 1 isn't being used at the moment. This forces the equal ones to be used only in their original order, so each arrangement is created exactly once. As an alternative I count how often each value is available and choose among the different values, that's easier to understand."
  - q: Travelling salesman with 15 cities. Do you try all the orders?
    level: advanced
    a: "15 factorial is over a trillion, so no. But the best way to go on only depends on which cities I've already visited and where I am now, not on the order. Those are 2 to the 15 times 15 states, half a million, each with 15 options. That runs in a second. That's Held-Karp with a bitmask. Above about 20 cities, it no longer works either, and people take heuristics."
---
Asha, Ravi and Meena come to dinner. Three chairs in a row. **Who sits where?**

For chair 1 there are 3 options, for chair 2 there are 2 left, for chair 3 one. 3 × 2 × 1 = **6**. That's written 3!.

With subsets, [1, 2] and [2, 1] were the same bag. Here they're **two different** seating plans. So the start index is no use: for the second chair, somebody from the front may come as well. Instead you note **who's already seated**.

:::slides
title: Orders of 1, 2, 3
frames:
  - {title: "1 on chair 1", step: 3, text: "`used` remembers: the 1 is seated."}
  - {title: "2 on chair 2", step: 4, text: "Free are 2 and 3. First the 2."}
  - {title: "First plan: 1 2 3", step: 5, text: "All seated. Write it down, get up again."}
  - {title: "3 on chair 2", step: 6, text: "The 2 has got up. Now the 3 may."}
  - {title: "Second plan: 1 3 2", step: 7, text: "And so on, until everyone's sat on chair 1 once."}
:::

```python
def permutations(items):
    out, seats, used = [], [], [False] * len(items)
    def go():
        if len(seats) == len(items):
            out.append(seats[:])
            return
        for i, x in enumerate(items):
            if used[i]:
                continue
            used[i] = True;  seats.append(x)      # choose
            go()                                  # go on
            seats.pop();     used[i] = False      # take back, BOTH
    go()
    return out
```

:::note
kind: warning
title: Undo everything you did
text: "Two things are changed when choosing, so two have to be undone. If you forget `used[i] = False`, exactly one plan comes out, and then nothing."
:::

## Growth

:::bars
title: How many orders?
unit: orders
caption: "At 12, listing them takes minutes. At 15 it's over a trillion. A limit of n ≤ 8 in a task nearly always means \"try all\"."
items:
  - {label: "5 guests", value: 120}
  - {label: "8 guests", value: 40320}
  - {label: "9 guests", value: 362880}
  - {label: "10 guests", value: 3628800}
:::

## Two guests who look alike

`[1, 1, 2]`: without care, six come out, although there are only three different ones. Count instead of marking:

```python
from collections import Counter

def permutations_unique(items):
    left, out, seats = Counter(items), [], []
    def go():
        if len(seats) == len(items):
            out.append(seats[:])
            return
        for x in left:                     # each VALUE only once per place
            if left[x]:
                left[x] -= 1; seats.append(x)
                go()
                seats.pop(); left[x] += 1
    go()
    return out
```

On each chair, each *value* is tried only once. So duplicates can't come about.

:::quiz
questions:
  - q: "You want all the ways of choosing 3 out of 5 letters and **arranging** them. What do you change?"
    options: ["Finished when len(seats) == 3", "Nothing", "A start index", "Sort first"]
    answer: 1
    why: "5 × 4 × 3 = 60. If the order didn't matter, it'd be combinations with a start index: 10."
  - q: "Only **the next** order after [1, 3, 2] is wanted, in alphabetical sequence. How?"
    options: ["Create all and search", "Swap the last two", "Not possible", "Go from the back to the first that's smaller than its successor, swap it with the next larger one behind it, turn the rest round"]
    answer: 4
    why: "Here: 1 < 3, swap with the 2 → [2, 3, 1], turn the rest round → [2, 1, 3]. O(n), without creating anything."
:::

## Build only what's valid

"All correct arrangements of 3 pairs of brackets."

You could go through all 2⁶ = 64 strings and check each. Or **never** write a character that makes it wrong:

- You may open as long as there are any left.
- You may close as long as **more are open than closed**.

```python
def brackets(n):
    out = []
    def go(s, opened, closed):
        if len(s) == 2 * n:
            out.append(s)
            return
        if opened < n:
            go(s + "(", opened + 1, closed)
        if closed < opened:
            go(s + ")", opened, closed + 1)
    go("", 0, 0)
    return out
```

Result: 5. No dead end, nothing to check. With n = 10, it's 16,796 instead of over a million.

:::compare
title: Create and check, or build validly
tabs:
  - label: Create and check
    text: |
      Easy to write. Good for tiny inputs, and as a comparison in tests.

      Most of the work goes in the bin.
  - label: Build validly
    text: |
      A rule at **every step**: what may come next? Everything you start becomes a solution or is recognised early as hopeless.

      Notice: strings are copied here (`s + "("`), so nothing has to be taken back.
:::

## When you only want the best

A courier with 15 addresses, the shortest round trip. 15! = 1.3 trillion orders.

But look at this: you've visited **{A, B, C}** and you're now at C. Does it matter for the remaining way whether you went A-B-C or B-A-C? **No.** Only the shorter one counts.

:::slides
title: Remember by set
frames:
  - title: "Two orders, the same situation"
    text: "Visited the same, standing at the same place. Everything that comes from here is identical."
    viz:
      - {type: table, rows: ["A → B → C", "B → A → C"], cols: ["visited", "now at", "km"], cells: [["ABC", "C", 14], ["ABC", "C", 11]]}
  - title: "Keep only the better"
    text: "So per (set, place) one number is enough."
    viz:
      - {type: table, rows: ["A → B → C", "B → A → C"], cols: ["visited", "now at", "km"], cells: [["ABC", "C", 14], ["ABC", "C", 11]], tones: {"0,2": bad, "1,2": found}}
  - title: "From n! to 2ⁿ · n"
    text: "With 15: from 1.3 trillion to 491,520 situations."
    viz:
      - {type: map, title: "n = 15", entries: [["orders", "1,307,674,368,000"], ["situations", "491,520"]]}
:::

That's dynamic programming over sets. The set's written as a number with 15 bits (more on this in "Bit manipulation").

:::sort
prompt: Try all orders?
buckets: ["Yes", Smarter]
items:
  - {text: "All seating plans for 6 guests with the condition that A and B don't sit side by side", into: "Yes", why: "720, and prune early."}
  - {text: "Shortest round trip over 15 places", into: Smarter, why: "Remember by set."}
  - {text: "In which order do I do 1,000 jobs so that the waiting is as short as possible?", into: Smarter, why: "Sort by duration, shortest first. A greedy solution."}
  - {text: "Telephone keys: all letter combinations for a 4-digit number", into: "Yes", why: "At most 4⁴ = 256. One choice per digit."}
:::

:::video
youtube_id: s7AvT7cGdSo
title: "Backtracking: Permutations - Leetcode 46 - Python"
channel: NeetCode
minutes: 10
why: "Another version: take one out, order the rest, put it at the end."
:::

:::think
prompt: |
  From the digits 1 to 9, each once, the **one-millionth** arrangement in ascending order is wanted. You're not allowed to create 999,999 others. How do you find the first digit immediately?
answer: |
  Sort the arrangements by their first digit. For each first digit there are 8! = **40,320** arrangements. So they lie in blocks of 40,320.

  The millionth has number 999,999 if you start at 0. 999,999 ÷ 362,880 (9!) would be over 2, so with only nine digits there are no more than **362,880** arrangements. The millionth doesn't exist!

  That's the point of the question: **check first whether the question makes sense.** With the digits 0 to 9 there are 10! = 3,628,800, and then it works. Block size 9! = 362,880:

  - 999,999 ÷ 362,880 = 2, remainder 274,239 → the digit with number 2 of [0…9]: **2**
  - 274,239 ÷ 40,320 = 6, remainder 32,319 → number 6 of [0,1,3,4,5,6,7,8,9]: **7**
  - and so on.

  ```python
  from math import factorial

  def kth(digits, k):                       # k from 0
      digits, out = sorted(digits), []
      while digits:
          i, k = divmod(k, factorial(len(digits) - 1))
          out.append(digits.pop(i))
      return out
  ```

  Result: 2783915460. n steps instead of a million.

  Whenever something's sorted **and you know how large the blocks are**, you can jump instead of counting.
:::
