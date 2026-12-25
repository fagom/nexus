---
title: Stretch and shrink
level: intermediate
minutes: 11
summary: "The longest stretch without a repeated letter. The window grows at the front, and shrinks at the back when it breaks the rule. Why two loops inside each other are still O(n) here."
outcomes:
  - Find the longest or shortest range with a condition in O(n)
  - Explain why both pointers only move forwards
  - Decide when to update the answer
  - Recognise when a window isn't allowed
key_points:
  - Extend on the right, shorten on the left while the rule is broken.
  - "Longest wanted: update after shrinking. Shortest wanted: update while shrinking."
  - Each element comes in once and goes out once. So O(n).
  - It only works if growing always goes in one direction for the rule.
references:
  - {kind: course, title: "Two Pointers", url: "https://usaco.guide/silver/two-pointers", source: USACO Guide, minutes: 25, why: "The variable window is called two pointers there. With good exercises."}
  - {kind: course, title: "Sliding Window", url: "https://usaco.guide/gold/sliding-window", source: USACO Guide, minutes: 25, why: "Continues where this lesson stops."}
  - {kind: video, title: "Sliding Window: Best Time to Buy and Sell Stock", url: "https://www.youtube.com/watch?v=1pkOgXD63yU", source: NeetCode, minutes: 8, why: "The same movement, although it doesn't look like a window at first."}
interview:
  - q: There's a while loop inside the for loop. Why isn't that n squared?
    level: intermediate
    a: "Because the left pointer never goes back. Over the whole run it moves at most n steps in total, no matter how they're distributed over the rounds. The right one also moves n steps. Together 2n. One single round can be expensive, but then the next ones are cheap. That's an amortised argument, the same as with a monotonic stack."
  - q: How do you see that a sliding window is allowed?
    level: advanced
    a: "I ask, if a window is valid, are all smaller ones inside it valid too? With no repetition that's true, taking something away doesn't create a duplicate. Then I may shrink from the left until it's valid again, and never have to go back. With sum equals k and negative numbers it isn't true, so prefix sums. For exactly k different ones there's a trick, at most k minus at most k minus one."
---
A game show in Chennai. A strip of letter tiles, `a b c a b d c`. You win with the **longest piece in which no letter occurs twice**.

You put your right index finger on the first letter and move it along. As long as nothing's repeated: on. If something's repeated: the **left** finger moves up until it's right again.

:::slides
title: The longest without repetition
frames:
  - {title: "a b c", step: 4, text: "All different, length 3."}
  - {title: "The a comes again", step: 5, text: "The left one goes past the first a. Now b c a."}
  - {title: "The b again", step: 6, text: "Likewise. c a b."}
  - {title: "d is new", step: 7, text: "**c a b d**, length 4. Record."}
  - {title: "The c again", step: 8, text: "The left goes past the old c. a b d c, 4 again. End."}
:::

```python
def longest_unique(s):
    seen, l, best = set(), 0, 0
    for r, ch in enumerate(s):
        while ch in seen:                # broken: shrink from the left
            seen.remove(s[l])
            l += 1
        seen.add(ch)
        best = max(best, r - l + 1)      # now it's valid again
    return best
```

## A loop inside a loop, and yet O(n)

Count not per round but **over everything**: each letter comes in once (right), and goes out at most once (left). Together at most 2n steps. The inner loop can run long once, but then there's nothing left to throw out next time.

**The left finger never moves back.** That's the whole secret.

:::note
kind: tip
title: Jump instead of walking
text: "If you remember for each letter its **last place**, the left one can jump there directly: `l = max(l, last[ch] + 1)`. The `max` is important: an old place in front of the window must not pull it back."
:::

## Longest or shortest?

:::compare
title: Two templates
tabs:
  - label: Longest that's valid
    text: |
      ```python
      for r in range(n):
          take_in(r)
          while broken():
              take_out(l); l += 1
          best = max(best, r - l + 1)     # AFTER
      ```
      Shrink only as far as you must. Then measure.
  - label: Shortest that's enough
    text: |
      ```python
      for r in range(n):
          take_in(r)
          while enough():
              best = min(best, r - l + 1)  # INSIDE
              take_out(l); l += 1
      ```
      As long as it's enough, try whether less is enough too.
  - label: Count
    text: |
      For a valid window [l, r], **every** window that ends at r and starts at or after l is valid. That's `r − l + 1` at once.
:::

Example for the shortest: the shortest range with a sum of at least 7 in `[2, 3, 1, 2, 4, 3]`.

:::slides
title: "Sum at least 7, as short as possible"
frames:
  - title: "2 + 3 + 1 + 2 = 8"
    text: "Enough. Length 4. Is less enough? Without the 2: 6. No."
    viz:
      - {type: array, values: [2, 3, 1, 2, 4, 3], window: [0, 3]}
  - title: "3 + 1 + 2 + 4 = 10"
    text: "Enough. Without the 3: 7, still enough, **length 3**. Without the 1: 6, no."
    viz:
      - {type: array, values: [2, 3, 1, 2, 4, 3], window: [2, 4]}
  - title: "4 + 3 = 7"
    text: "2 + 4 + 3 = 9 is enough, and without the 2 as well: **length 2**. That's the answer."
    viz:
      - {type: array, values: [2, 3, 1, 2, 4, 3], window: [4, 5], tones: {4: found, 5: found}}
:::

:::quiz
questions:
  - q: "\"Shortest range with sum ≥ k\", but there are negative numbers. Does the window work?"
    options: ["Yes, always", "Only if k is positive", "No. Extending can make the sum smaller, so you no longer know which side to move", "Yes, with a set"]
    answer: 3
    why: "The window needs a direction: taking in brings you closer, taking out takes you further away. With negative numbers that's gone."
  - q: "In the 'shortest' template, why is the answer updated **inside** the while loop?"
    options: ["Habit", "Because the window's valid there. After the loop it's just become too small", "For speed", "Because of r"]
    answer: 2
    why: "With 'longest' it's the other way round: inside it's broken, and after it's valid. Measure when it's valid."
:::

## With some leeway

"The longest range with the same letter if you may change **k** letters."

When's a window valid? You change everything except the most frequent letter. So: `length − most frequent ≤ k`.

```python
from collections import Counter

def longest_after_changes(s, k):
    count, l, top, best = Counter(), 0, 0, 0
    for r, ch in enumerate(s):
        count[ch] += 1
        top = max(top, count[ch])
        if r - l + 1 - top > k:
            count[s[l]] -= 1
            l += 1
        best = max(best, r - l + 1)
    return best
```

Notice that `top` never gets smaller, even if the letter leaves the window. Is that a bug? No: only a larger `top` can produce a new record. A `top` that's too large at most keeps the window at its record size.

:::sort
prompt: Is a variable window possible?
buckets: ["Yes", "No"]
items:
  - {text: "Longest range with at most 2 different types of fruit", into: "Yes", why: "Taking away never makes it more types."}
  - {text: "Longest range with sum exactly 0", into: "No", why: "There must be negative numbers. Prefix sums."}
  - {text: "Shortest range that contains all three colours", into: "Yes", why: "More never does harm. The next lesson."}
  - {text: "Range with **exactly** k different values, count how many", into: "Yes", why: "With a detour: \"at most k\" minus \"at most k − 1\"."}
:::

:::video
youtube_id: wiGpQwVHdE0
title: "Longest Substring Without Repeating Characters - Leetcode 3 - Python"
channel: NeetCode
minutes: 6
why: "The example of this lesson in six minutes."
:::

:::think
prompt: |
  Someone may make at most 100 requests in any 60 seconds. You have the sorted timestamps of all requests by one customer. Find out whether they ever broke the rule, and if so when. Which window? And what changes if it has to run live, at every request?
answer: |
  **Afterwards:** window over the times. The rule: `t[r] − t[l] < 60`. While it isn't true, l moves on. If there are ever more than 100 in the window, it's been broken, and at t[r].

  ```python
  def broken_at(times, limit=100, span=60):
      l = 0
      for r, t in enumerate(times):
          while t - times[l] >= span:
              l += 1
          if r - l + 1 > limit:
              return t
      return None
  ```

  Even simpler, because the limit is fixed: compare each with the one 100 places before it. `t[i] − t[i − 100] < 60` means that 101 requests lie in under 60 seconds. That's a **fixed** window.

  **Live:** a queue per customer. For every request, throw out everything at the front that's older than 60 s, then look at the length. If it's below 100, allow and append. It's the same algorithm, only that r is "now".

  Memory: up to 100 timestamps per customer. With millions of customers, it gets expensive. Then people take an approximation, for example a token bucket or two counters per minute. You'll find that again as "rate limiter" in System Design.
:::
