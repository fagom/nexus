---
title: Guess the answer and check it
level: advanced
minutes: 11
summary: "How fast does Meena have to eat to finish all the bananas in eight hours? Calculating it directly is hard. Checking a guess is easy. And that's enough for binary search."
outcomes:
  - Recognise when you should search the answer rather than the data
  - Justify that the check changes only once
  - Choose the limits so that the answer lies between them
key_points:
  - Checking a proposal is often much easier than finding the best one.
  - If one speed is enough, every higher one is enough too. That's all you need.
  - "Minimise the maximum and maximise the minimum: nearly always this."
  - Cost = one check times log of the range.
references:
  - {kind: course, title: "Binary Search", url: "https://usaco.guide/silver/binary-search", source: USACO Guide, minutes: 30, why: "The chapter is mainly about searching the answer. Lots of exercises."}
  - {kind: article, title: "Binary Search", url: "https://cp-algorithms.com/num_methods/binary_search.html", source: CP-Algorithms, minutes: 15, why: "Also shows the version for decimal numbers, where you simply halve 100 times."}
  - {kind: article, title: "Better binary search", url: "https://byorgey.wordpress.com/2023/01/01/competitive-programming-in-haskell-better-binary-search/", source: Brent Yorgey, minutes: 12, why: "One function for arrays, answers and decimal numbers."}
interview:
  - q: How do you recognise a binary search on the answer?
    level: advanced
    a: "By words such as the smallest capacity with which it still works, or the largest smallest distance. So minimise something under a condition. Then I ask two things. Can I check a given value quickly? And if it's enough, is every larger one enough as well? If both are true, I search the smallest value for which the check says yes. The costs are one check times the log of the range."
  - q: How do you choose the limits?
    level: intermediate
    a: "The lower one is the smallest that makes sense at all, the upper one a value for which I'm sure that it works. With ship capacity, the lower is the heaviest parcel, because it has to fit on, and the upper is the sum of everything, because then one day is enough. If I choose the upper too generously, that costs only a few steps. If I choose it too small, the answer is wrong. So generous when in doubt."
---
Meena is allowed to eat bananas for 8 hours. Four piles: `3, 6, 7, 11`. She chooses a speed of k bananas an hour. Each hour, she sits down at **one** pile. If it has fewer than k left, she eats those and waits out the rest of the hour.

**How slowly may she eat and still finish everything?**

Is there a formula? Not a simple one. But one thing's easy: if somebody **suggests** a speed, you can check it.

```python
def hours(piles, k):
    return sum((p + k - 1) // k for p in piles)      # rounded up
```

With k = 6: 1 + 1 + 2 + 2 = 6 hours. Fits. With k = 3: 1 + 2 + 3 + 4 = 10. Too slow.

## No, no, no, yes, yes

Write it down for all speeds:

| k | 1 | 2 | 3 | **4** | 5 | 6 | 7 | … | 11 |
|---|---|---|---|---|---|---|---|---|---|
| hours | 27 | 15 | 10 | **8** | 8 | 6 | 5 | … | 4 |
| fits? | no | no | no | **yes** | yes | yes | yes | yes | yes |

You know this picture! A change from no to yes. **You're searching for a boundary, only not in an array but in the possible answers.**

:::slides
title: The slowest speed that's enough
frames:
  - {title: "Everything from 1 to 11", step: 1, text: "11 is certainly enough: then one hour per pile."}
  - {title: "k = 6: 6 hours, fits", step: 3, text: "Maybe it's possible even more slowly. To the left."}
  - {title: "k = 3: 10 hours, too slow", step: 4, text: "3 and everything below is out."}
  - {title: "k = 5: 8 hours, fits", step: 5, text: "To the left."}
  - {title: "k = 4: 8 hours, fits", step: 6, text: "And 3 has already failed."}
  - {title: "4", step: 7, text: "Four checks instead of eleven. If the range went up to a billion, it would be 30."}
:::

```python
def min_speed(piles, h):
    lo, hi = 1, max(piles)
    while lo < hi:
        k = (lo + hi) // 2
        if hours(piles, k) <= h:
            hi = k
        else:
            lo = k + 1
    return lo
```

Exactly the same template. Only `ok(mid)` is now a small calculation.

:::order
prompt: "The four questions, in this order."
items:
  - "What is it I'm looking for? (a number: speed, capacity, distance)"
  - "Can I quickly check a given value?"
  - "If it's enough, is every larger one enough too?"
  - "What's certainly too small, and what's certainly enough?"
why: "The third is the most important one. Without it, halving isn't allowed. Say the reason in one sentence: \"whoever eats faster never needs longer.\""
:::

## The same thing in other clothes

:::compare
title: What's being guessed, how is it checked?
tabs:
  - label: Ship
    text: |
      Parcels in a fixed order, 5 days. **What's the smallest ship?**

      Guess the capacity. Check: load until the next doesn't fit, then a new day. Count the days.

      lo = heaviest parcel, hi = sum of all.
  - label: Desks
    text: |
      Put 4 people on 10 seats so that the smallest distance is **as large as possible**.

      Guess the distance. Check: seat the first at the very front, each next as soon as the distance is reached. Did 4 fit?

      Here it's yes, yes, no, no. Look for the **last yes**.
  - label: Path
    text: |
      From one corner to the other, with the **largest step up** as small as possible.

      Guess the largest step allowed. Check: breadth-first search using only steps up to that. Do you arrive?
  - label: Printing
    text: |
      Three machines, one page takes 2, 3 or 7 s. When are 100 pages finished?

      Guess the time T. Check: T//2 + T//3 + T//7 ≥ 100?
:::

All of these questions contain **"the smallest … that's still enough"** or **"the largest … that still works"**. Make a mental note of these words.

:::quiz
questions:
  - q: "Ship example: why is lo the heaviest parcel and not 1?"
    options: ["It's faster", "Tradition", "Because of rounding", "A smaller ship can never take this parcel. With 1, the check would return nonsense or loop forever"]
    answer: 4
    why: "The check often silently assumes that each single one fits. Below that, it's no longer right."
  - q: "You're looking for the **last** yes (desks). What's the simplest way?"
    options: ["A second template with different +1", "Search backwards", "The same one: look for the first no, and subtract one", "Not possible"]
    answer: 3
    why: "One template, all cases. Whoever memorises a second one confuses them at some point."
:::

:::note
kind: warning
title: Halving with decimal numbers
text: "If the answer is a decimal number, `while lo < hi` may never end. Simply halve a fixed 100 times: `for _ in range(100)`. After that it's more exact than a float can represent."
:::

## How do you recognise it?

:::sort
prompt: Does the check change only once?
buckets: ["Yes, search", "No, careful"]
items:
  - {text: "Can the ship with capacity c do it in 5 days?", into: "Yes, search", why: "More space never needs more days."}
  - {text: "Is there a range of length exactly L with sum ≥ S, with negative numbers?", into: "No, careful", why: "Length 3 may work, 4 may not, and 5 may again."}
  - {text: "Is a cache with m megabytes enough for 95% hits (LRU)?", into: "Yes, search", why: "With LRU, a larger cache contains everything the smaller one does. With FIFO that isn't guaranteed!"}
  - {text: "Does the program run with n threads in under 1 second?", into: "No, careful", why: "From a certain point it gets slower again."}
:::

:::video
youtube_id: U2SozAs9RzA
title: "Koko Eating Bananas - Binary Search - Leetcode 875 - Python"
channel: NeetCode
minutes: 15
why: "The same example, from trying everything to searching."
:::

:::think
prompt: |
  A video service splits a film of 2,000 scenes (each with a known size) into **exactly 20 connected parts**, so that they can be converted in parallel. The slowest part determines the time. How do you find the best split? Check your check: why is it right to always fill up each part as far as possible?
answer: |
  "Make the largest part as **small** as possible". So guess the largest part size allowed.

  ```python
  def parts_needed(sizes, cap):
      parts, now = 1, 0
      for s in sizes:
          if now + s > cap:
              parts, now = parts + 1, 0
          now += s
      return parts

  def best_cap(sizes, k):
      lo, hi = max(sizes), sum(sizes)
      while lo < hi:
          mid = (lo + hi) // 2
          if parts_needed(sizes, mid) <= k:
              hi = mid
          else:
              lo = mid + 1
      return lo
  ```

  **Why fill up?** If somebody closes a part earlier than necessary, the next one has to take *more*. If I push the scene over to the earlier part instead (it still fits), all the later ones have the same or less to do. So filling up is never worse. A swap argument again.

  **Changes only once?** With more space allowed, never more parts are needed. Yes.

  **"Exactly 20", but the check says ≤ 20?** If 17 parts are enough, I can cut three of them once more. That doesn't make any part larger. (With at least 20 scenes.)

  Costs: 2,000 steps × log₂(total size), with sizes in kilobytes about 30 checks. 60,000 steps, done immediately. With dynamic programming it would be 2,000² × 20.
:::
