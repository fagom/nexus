---
title: Find the boundary, not the value
level: beginner
minutes: 12
summary: "Everybody knows binary search, and most write it wrongly. With a single template that looks for a boundary between no and yes, the fiddling with +1 and −1 stops."
outcomes:
  - Write a binary search that's right at the first attempt
  - Find the first and the last occurrence
  - Formulate every sorted search as a no/yes question
  - Give reasons why the loop ends
key_points:
  - "Look for the place where no becomes yes."
  - "Half-open range: lo inclusive, hi exclusive. hi = mid, lo = mid + 1."
  - If nothing fits, the answer is n. That isn't an error.
  - 20 steps are enough for a million, 30 for a billion.
references:
  - {kind: docs, title: "Python: bisect", url: "https://docs.python.org/3/library/bisect.html", source: Python, minutes: 8, why: "bisect_left and bisect_right, with ready-made recipes for \"largest below x\" and so on."}
  - {kind: article, title: "Nearly All Binary Searches and Mergesorts are Broken", url: "https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/", source: Google Research, minutes: 5, why: "The story of a bug that sat in the Java library for nine years."}
  - {kind: article, title: "Better binary search", url: "https://byorgey.wordpress.com/2023/01/01/competitive-programming-in-haskell-better-binary-search/", source: Brent Yorgey, minutes: 12, why: "Why you should look for a boundary. The code is Haskell, the thought applies everywhere."}
  - {kind: article, title: "Binary Search", url: "https://cp-algorithms.com/num_methods/binary_search.html", source: CP-Algorithms, minutes: 15, why: "Goes on to continuous values and parallel search."}
interview:
  - q: Find the first and last place of a value in a sorted array.
    level: intermediate
    a: "Two boundaries. The first place at which a of i is greater than or equal to x, and the first at which it's greater than x. The last occurrence is the second one minus 1. If the first boundary is n, or if there isn't an x there, it isn't in it. The same function twice, once with x and with integers once with x plus 1. Searching once and then walking left and right would be O(n) if all are equal."
  - q: Why do you write lo plus hi minus lo by 2?
    level: beginner
    a: "Because lo plus hi can overflow with 32-bit integers if the array is very large, and then mid is negative. This bug was in Java's library for years. In Python integers can't overflow, there it doesn't matter. I still mention it, since in Java and in C it's real."
---
A thick dictionary, you're looking for "mane". You open it in the middle: "nadu", too far. So the front half. The middle again … after a few openings you're there.

The idea is easy. And yet there's hardly any algorithm that's written wrongly so often: `<` or `<=`? `mid` or `mid + 1`? Return `lo` or `hi`?

The solution isn't to memorise harder but to ask **a different question**.

## No, no, no, yes, yes, yes

Don't ask "where's the 5?". Ask at each place: "**is there something ≥ 5 here?**"

```text
a:        1    3    5    5    5    8   10   13
≥ 5?     no   no   yes  yes  yes  yes  yes  yes
                   ↑ find this boundary
```

In a sorted array it's always first no, then yes, with exactly **one** change. And this boundary is found by halving.

:::slides
title: "Where does ≥ 5 begin?"
frames:
  - {title: "Everything's open", step: 1, text: "The answer lies between 0 and 8. **8 is allowed**: it would mean \"nowhere\"."}
  - {title: "Place 4: yes", step: 2, text: "So the boundary is here **or further left**. hi = 4."}
  - {title: "Place 2: yes", step: 3, text: "Here or further left. hi = 2."}
  - {title: "Place 1: no", step: 4, text: "So definitely **further right**. lo = 2."}
  - {title: "lo = hi = 2", step: 5, text: "Only one place left. That's the boundary."}
:::

```python
def first_true(lo, hi, ok):
    while lo < hi:
        mid = (lo + hi) // 2
        if ok(mid):
            hi = mid              # here or further left
        else:
            lo = mid + 1          # definitely further right
    return lo
```

Learn this one version, and forget all others.

:::order
prompt: "Why does every line follow from the meaning?"
items:
  - "The answer is always between lo and hi, both possible"
  - "If mid is a yes, mid itself could be the answer, so hi = mid"
  - "If mid is a no, mid certainly isn't, so lo = mid + 1"
  - "If lo == hi, only one is left, so stop at lo < hi"
why: "You never have to guess at +1. Only a no may be excluded, and a yes never."
:::

**Does it always end?** Yes. `mid` is rounded down, so always smaller than `hi`. So `hi = mid` really shrinks the range, and `lo = mid + 1` does anyway.

## One question, many answers

:::compare
title: "Sorted array a, length n"
tabs:
  - label: "First x"
    text: |
      ```python
      i = first_true(0, n, lambda i: a[i] >= x)
      found = i < n and a[i] == x
      ```
      In Python: `bisect_left(a, x)`.
  - label: "Last x"
    text: |
      ```python
      i = first_true(0, n, lambda i: a[i] > x) - 1
      ```
      The first one that's **larger**, one step back. `bisect_right(a, x) − 1`.
  - label: How many x
    text: |
      `bisect_right − bisect_left`. Two searches, even if there are a million of them.
  - label: "Largest ≤ x"
    text: |
      The same as "last x". If it's −1, there isn't one.
  - label: Insert
    text: |
      `bisect_left` is exactly the place at which x belongs so that it stays sorted.
:::

:::quiz
questions:
  - q: "All elements are smaller than x. What does first_true(0, n, a[i] >= x) return?"
    options: ["n, the place behind the last one", "−1", "0", "Crash"]
    answer: 1
    why: "There isn't a yes, so the boundary lies at the very end. Always check `i < n` before you access a[i]. `ok(n)` is never called, by the way, because mid is always below hi."
  - q: "What does `lo = mid` instead of `lo = mid + 1` do?"
    options: ["Nothing", "It gets faster", "It finds the last one", "With hi = lo + 1, mid = lo, and nothing changes any more: endless loop"]
    answer: 4
    why: "The most common mistake. Test every binary search with an array of **two** elements, that's where it shows itself."
:::

:::note
kind: example
title: A bug that nobody saw for nine years
text: "`mid = (lo + hi) / 2` stood in Java's own library. With arrays of over a billion elements, `lo + hi` exceeds what fits in 32 bits, and mid becomes negative. Correct: `lo + (hi − lo) / 2`. In Python it can't happen."
:::

## Not just arrays

The function never sees an array. It only asks `ok(i)`. So it works for anything that changes **once** from no to yes:

:::sort
prompt: Can you search it by halving?
buckets: ["Yes", "No"]
items:
  - {text: "Since which of 4,000 commits has the test been failing?", into: "Yes", why: "Good, good, bad, bad. That's exactly what `git bisect` does, in 12 steps."}
  - {text: "Integer square root of n: the first i with i·i > n, minus 1", into: "Yes", why: "The condition stays true once it's true."}
  - {text: "Where's the 7 in an unsorted array?", into: "No", why: "A no at mid says nothing about the left or the right."}
  - {text: "Which value did the key have at 14:03? The changes are sorted by time", into: "Yes", why: "The last change with time ≤ 14:03."}
  - {text: "On which day was it warmest?", into: "No", why: "There isn't a boundary between no and yes."}
:::

:::bars
title: Steps for n elements
unit: steps
caption: "Ten times as many elements cost only three to four more steps."
items:
  - {label: "1,000", value: 10}
  - {label: "1,000,000", value: 20}
  - {label: "1,000,000,000", value: 30}
:::

:::video
youtube_id: _eS-nNnkKfI
title: "Bug in Binary Search - Computerphile"
channel: Computerphile
minutes: 12
why: "Demonstrates the overflow, live in Java."
:::

:::think
prompt: |
  A key-value store with history: `set(key, value, time)` and `get(key, time)`, which returns the last value **up to and including** this time. Times always arrive ascending. How do you store it, and which boundary are you looking for? What if someone asks before the very first value?
answer: |
  Per key two lists: times and values. Because the times come in ascending order, the list is automatically sorted. `set` is O(1).

  ```python
  from bisect import bisect_right
  from collections import defaultdict

  class TimeMap:
      def __init__(self):
          self.t, self.v = defaultdict(list), defaultdict(list)
      def set(self, key, value, time):
          self.t[key].append(time)
          self.v[key].append(value)
      def get(self, key, time):
          i = bisect_right(self.t[key], time) - 1
          return self.v[key][i] if i >= 0 else None
  ```

  I'm looking for the **last** time ≤ the one wanted. That's "first one that's larger" minus one.

  **Before the first value:** `bisect_right` returns 0, minus one is −1. Without the check `i >= 0`, Python would return `v[-1]`, that is the **newest** value! No crash, just a wrong answer. Precisely such mistakes are what tests are for.

  If times could arrive out of order, `append` would no longer be enough. Then `insort` (O(n) because of moving), or a sorted tree.
:::
