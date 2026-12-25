---
title: From both ends
level: beginner
minutes: 10
summary: "Six snacks sorted by price, two for exactly ten rupees. One finger on the cheapest, one on the dearest. Why each step safely excludes one snack, and never the wrong one."
outcomes:
  - Find a pair in a sorted array in O(n) without extra memory
  - Give the reason why a step can't miss anything
  - Recognise the pattern in palindromes, containers and rainwater
key_points:
  - The array has to be sorted or symmetrical. Otherwise a step means nothing.
  - Too much means the right finger moves left, too little means the left moves right.
  - Each step excludes one element for good, with a reason.
  - It needs no extra memory, unlike a hash map.
references:
  - {kind: course, title: "Two Pointers", url: "https://usaco.guide/silver/two-pointers", source: USACO Guide, minutes: 25, why: "Explanation, video and graded exercises."}
  - {kind: article, title: "3SUM", url: "https://en.wikipedia.org/wiki/3SUM", source: Wikipedia, minutes: 6, why: "Where the method leads, and why nobody knows a much faster one."}
  - {kind: docs, title: "Python: bisect", url: "https://docs.python.org/3/library/bisect.html", source: Python, minutes: 5, why: "The alternative on sorted data: binary search for each partner, O(n log n)."}
interview:
  - q: Prove that two pointers don't overlook a pair.
    level: intermediate
    a: "Suppose the sum of left and right is too large. Left is the smallest that's still in play. If right together with the smallest is already too large, then with every other one it's even larger. So right can't be part of any solution, and I may exclude it. For too small it's mirrored. Each step excludes exactly one element that can't be in a solution, so at the end nothing's missing."
  - q: "Container with most water: why do you always move the shorter side?"
    level: intermediate
    a: "The water is limited by the shorter side. If I keep the shorter one and move the longer one inwards, the width gets smaller, and the height can't get larger, because the shorter one is still there. So with this shorter one there's nothing better to find, and I can exclude it. If I move the shorter one, there's at least a chance of a higher one."
---
A vending machine with six snacks, sorted from cheap to dear: `1, 3, 4, 6, 8, 11`. You want exactly **two**, for exactly **₹10**.

You could write everything in a notebook, as with the hash map. But the prices are **sorted**, and that's information you can use. Left finger on the cheapest, right finger on the dearest.

:::slides
title: "Two that make 10"
frames:
  - {title: "1 + 11 = 12, too much", step: 2, text: "The 11 is too dear **even with the cheapest snack**. So it's too dear with all of them. Away with it, for good."}
  - {title: "1 + 8 = 9, too little", step: 3, text: "The 1 isn't enough even with the dearest one left. Away with it."}
  - {title: "3 + 8 = 11, too much", step: 4, text: "The 8 goes."}
  - {title: "3 + 6 = 9, too little", step: 5, text: "The 3 goes."}
  - {title: "4 + 6 = 10", step: 6, text: "Found, after five looks instead of up to 15 pairs."}
:::

```python
def pair(a, target):
    l, r = 0, len(a) - 1
    while l < r:
        s = a[l] + a[r]
        if s == target:
            return l, r
        if s < target:
            l += 1
        else:
            r -= 1
    return None
```

At most n steps, **no** extra memory.

## Why nothing is overlooked

This is the question that really matters. In a sentence:

> If the dearest is already too dear with the **cheapest**, it fits with nobody.

Every step excludes one snack for which that's **proven**. You don't throw anything away on suspicion. If you use two pointers, you should be able to say this sentence for your own task. If you can't, the method is probably wrong.

:::quiz
questions:
  - q: "The array isn't sorted: [8, 1, 11, 3]. You use the code anyway. What happens?"
    options: ["It may miss pairs, because 'too much' no longer proves anything", "It's a bit slower", "An error", "Nothing, it works"]
    answer: 1
    why: "Without order, the left one isn't the smallest. So sort first (O(n log n), and the original places are lost), or use a hash map."
  - q: "Why `l < r` and not `l <= r`?"
    options: ["Doesn't matter", "It's faster", "With l == r you'd use the same snack twice", "Because of the zero"]
    answer: 3
    why: "You need two different ones. With binary search it's different, there a single element can be the answer."
:::

## Three relatives

:::compare
title: The same movement, another reason
tabs:
  - label: Palindrome
    text: |
      Is "level" the same backwards? Compare the first and last letter, move inwards. If two differ, it's over.

      Not sorted, but **symmetrical**.
  - label: Container
    text: |
      Walls of different heights. Which two hold the most water?

      Water = width × **shorter** wall. Start on the very outside. **Move the shorter one**: with it, it can't get better, because the width only shrinks.
  - label: Rainwater
    text: |
      How much rain collects between the bars? Above each: `min(highest left, highest right) − own height`.

      From both sides, remember the highest one so far. On the side where it's **lower**, you already know the answer.
:::

The container in code:

```python
def most_water(h):
    l, r, best = 0, len(h) - 1, 0
    while l < r:
        best = max(best, (r - l) * min(h[l], h[r]))
        if h[l] < h[r]:
            l += 1
        else:
            r -= 1
    return best
```

:::note
kind: tip
title: If both are the same height
text: "Which one do you move? It doesn't matter. With equal walls, neither can be part of a better container, because every narrower one is limited by it. Many people get nervous about this in interviews, for no reason."
:::

## When is it allowed?

:::sort
prompt: Two pointers from both ends?
buckets: [Fits, Doesn't fit]
items:
  - {text: "Sorted array, two numbers with a given difference", into: Doesn't fit, why: "Moving either one inwards makes the difference smaller. So nothing's decided. Here both run in the same direction."}
  - {text: "Reverse an array in place", into: Fits, why: "Swap the outer two, move inwards."}
  - {text: "Sorted array, how many pairs have a sum below 10?", into: Fits, why: "If l + r fits, then l fits with everything in between too. So count r − l at once."}
  - {text: "Unsorted, return the original places", into: Doesn't fit, why: "Hash map. Sorting would lose the places."}
:::

:::video
youtube_id: UuiTKBwPgAo
title: "Container with Most Water - Leetcode 11 - Python"
channel: NeetCode
minutes: 12
why: "Explains in detail why the shorter wall may move."
:::

:::think
prompt: |
  A boat carries at most two people and at most 100 kg. Weights: `[70, 50, 80, 50, 30]`. What's the smallest number of boats? Describe the method, and give the reason why the heaviest should go with the lightest.
answer: |
  Sort: 30, 50, 50, 70, 80. Left the lightest, right the heaviest.

  ```python
  def boats(w, limit):
      w.sort()
      l, r, n = 0, len(w) - 1, 0
      while l <= r:
          if w[l] + w[r] <= limit:
              l += 1
          r -= 1
          n += 1
      return n
  ```

  - 30 + 80 = 110, too heavy. 80 goes alone. (1)
  - 30 + 70 = 100, fits. (2)
  - 50 + 50 = 100, fits. (3)

  **Three boats.**

  **Reason:** the heaviest has to go sometime. If they don't fit even with the lightest, they fit with nobody, so alone. If they do fit with the lightest: could it be better to save the lightest for somebody else? No. Whoever fits with the heaviest, fits with *everyone*. So if the optimal solution had paired the heaviest with X and the lightest with Y, I could swap: heaviest with lightest works, and X with Y works too, because Y is no heavier than the heaviest.

  Such a swap argument is the way to justify a greedy method. You'll meet it again.

  Here `l <= r`, by the way: a single remaining person needs a boat too.
:::
