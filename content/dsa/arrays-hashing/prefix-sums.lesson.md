---
title: Like in a passbook
level: intermediate
minutes: 12
summary: "How much did I take in between Tuesday and Thursday? Balance on Thursday minus balance on Monday. From this small idea comes a method that counts all suitable ranges in one pass."
outcomes:
  - Answer range sums in O(1)
  - Count subarrays with a given sum in one pass
  - Explain why the empty beginning belongs in the map
  - Transfer the trick to divisibility, zeros and ones, and tables
key_points:
  - Sum from l to r = balance after r minus balance before l.
  - Put a zero at the front. It saves every special case.
  - "Counting subarrays with sum k means: how many earlier balances were equal to now minus k?"
  - Works with negative numbers, where a sliding window fails.
  - If the values change constantly, you need another structure.
references:
  - {kind: course, title: "Introduction to Prefix Sums", url: "https://usaco.guide/silver/prefix-sums", source: USACO Guide, minutes: 25, why: "With exercises, up to two dimensions."}
  - {kind: article, title: "Summed-area table", url: "https://en.wikipedia.org/wiki/Summed-area_table", source: Wikipedia, minutes: 6, why: "The same in two dimensions. It's inside every image processing program."}
  - {kind: docs, title: "itertools.accumulate", url: "https://docs.python.org/3/library/itertools.html", source: Python, minutes: 3, why: "Running totals in one line, with `initial=0` for the zero at the front."}
interview:
  - q: Count the subarrays with sum k. Why doesn't a sliding window work?
    level: intermediate
    a: "The window relies on the sum growing when I extend it and falling when I shorten it. With negative numbers that isn't true, so I never know which side to move. With prefix sums it's different. A subarray ending here has the sum k if there was an earlier balance of current minus k. I keep a map with how often each balance has occurred, and add that up. One pass, O(n) memory."
  - q: Why do you begin with {0 to 1} in the map?
    level: intermediate
    a: "It stands for the empty beginning, the balance before the first element. If the balance is exactly k, the subarray starts at the very front, and then I look for 0. Without this entry, all the subarrays that start at index 0 would be missing. It's the most common mistake, and a test with a single element equal to k shows it immediately."
---
Sreeja runs a flower stall and writes down what's left over each day: `3, 4, −2, 5, 2` (in hundreds of rupees).

"How much did you make from Tuesday to Thursday?" Add up: 4 − 2 + 5 = 7. And if the tax office asks a thousand such questions? Add up again every time?

A bank does it differently. It writes down the **balance**. And then every question is a subtraction.

:::slides
title: The passbook
frames:
  - {title: "Without a passbook", step: 1, text: "Each question adds up from scratch: O(n)."}
  - {title: "With one", step: 2, text: "One pass, and each balance is there. **At the front is a 0**, the balance before the first day."}
  - title: "Tuesday to Thursday"
    text: "Balance after Thursday (10) minus balance before Tuesday (3) = **7**. Two look-ups, no matter how long the period is."
    viz:
      - {type: array, title: "days", values: [3, 4, -2, 5, 2], window: [1, 3], tones: {1: active, 2: active, 3: active}}
      - {type: array, title: "balance", values: [0, 3, 7, 5, 10, 12], tones: {1: bad, 4: found}}
:::

```python
balance = [0]
for x in nums:
    balance.append(balance[-1] + x)

def total(l, r):                          # both inclusive
    return balance[r + 1] - balance[l]
```

:::note
kind: tip
title: The zero at the front
text: "It makes the list one longer than `nums`, and that's the point: `balance[i]` is the sum of the **first i** elements. Without it you'd need an `if l == 0`, and you'd forget it at some point."
:::

## Turning the question round

Now it gets interesting. **How many consecutive stretches of days brought in exactly 7?**

You could try all beginnings and ends, with prefix sums O(n²). But look at the formula:

```text
balance now − balance back then = 7
balance back then = balance now − 7
```

So on each day you ask: "**How often have I already had the balance 'now minus 7'?**" And you know that question. It's Two Sum, only with balances.

:::slides
title: "How many stretches make 7?"
frames:
  - {title: "Day 1: balance 3, look for −4", step: 4, text: "Never had it. In the map there's only the 0 from the beginning, once."}
  - {title: "Day 2: balance 7, look for 0", step: 5, text: "**Had it once, right at the beginning.** So days 1 and 2 make 7. Thanks to the zero in the map!"}
  - {title: "Day 3: balance 5, look for −2", step: 6, text: "No. Write it down."}
  - {title: "Day 4: balance 10, look for 3", step: 7, text: "**Had it after day 1.** So days 2 to 4."}
  - {title: "Day 5: balance 12, look for 5", step: 8, text: "**After day 3.** So days 4 and 5. That makes three."}
:::

```python
def count_sum(nums, k):
    seen = {0: 1}                         # the empty beginning
    balance = found = 0
    for x in nums:
        balance += x
        found += seen.get(balance - k, 0)
        seen[balance] = seen.get(balance, 0) + 1
    return found
```

Why a count and not just "yes, had it"? Because the same balance can occur several times (with negative numbers or zeros), and each one is a beginning of its own.

:::quiz
questions:
  - q: "nums = [7], k = 7. What does the code return if you start with `seen = {}`?"
    options: ["1", "An error", "7", "0. The balance is 7, it looks for 0, and that's not in there"]
    answer: 4
    why: "All stretches that begin at the very front would be missing. This tiny test finds the most common mistake."
  - q: "nums = [0, 0], k = 0. How many stretches?"
    options: ["1", "3", "2", "0"]
    answer: 2
    why: "The first zero, the second, and both together. The balance 0 has then occurred several times, which is why you have to count."
:::

## Window or balance?

:::compare
title: Both find consecutive ranges
tabs:
  - label: Sliding window
    text: |
      Needs O(1) memory. But only works if extending always goes **in one direction**, that is with positive numbers.

      "Sum at most k", "at least k".
  - label: Prefix sum + map
    text: |
      O(n) memory. Works with **negative** numbers too.

      "Sum exactly k", "divisible by k", "as many zeros as ones".
:::

## The same trick, disguised

:::cards
title: What do you put in the map?
items:
  - {front: "As many zeros as ones, the longest stretch", back: "Count a 0 as −1. Then the sum is 0. In the map: balance → **first** place where it occurred."}
  - {front: "Sum divisible by k", back: "Two balances with the **same remainder** on division by k. In the map: remainder → count."}
  - {front: "Product of all except yourself", back: "Everything before me times everything after me. One pass from the front, one from the back."}
  - {front: "Sum of a rectangle in a table", back: "Large minus top minus left plus corner (which was taken away twice)."}
:::

:::order
prompt: "How do you get to the solution for a task like \"count ranges with property X\"?"
items:
  - "Write the property as an equation between two balances"
  - "Solve it for the earlier balance"
  - "Decide what you need to know about it: count, first or last place"
  - "Enter the empty beginning into the map"
  - "One pass: update the balance, look up, then write"
why: "The middle question is the most important one. For \"how many\" the count, for \"the longest\" the first place, for \"the shortest\" the last."
:::

:::note
kind: warning
title: If the values change
text: "If one day changes, all balances after it change, O(n). With constant changes **and** constant questions you need a Fenwick tree or a segment tree. Both do each in O(log n)."
:::

:::video
youtube_id: fFVZt-6sgyo
title: "Subarray Sum Equals K - Prefix Sums - Leetcode 560 - Python"
channel: NeetCode
minutes: 15
why: "Shows why the window fails, and draws the balances."
:::

:::think
prompt: |
  A metro line with 40 stops. You know for every trip where the person got on and off, 5 million trips. How many people were on the train between each pair of neighbouring stops? Going through all the stops for each trip is too slow. (Tip: the passbook backwards.)
answer: |
  Not "everything between A and B plus one", but only the **changes**: at A one gets on (+1), at B one gets off (−1).

  ```python
  change = [0] * 41
  for a, b in trips:
      change[a] += 1
      change[b] -= 1
  # and then the running total
  load, now = [], 0
  for c in change[:40]:
      now += c
      load.append(now)
  ```

  Per trip only two steps, and at the end one pass over 40 stops. Altogether around 10 million instead of up to 200 million.

  It's called a **difference array** and is the exact mirror image: with the prefix sum, you prepare so that many *questions* are cheap. Here you prepare so that many *range changes* are cheap, and add up once at the end.

  You'll meet it again as "sweep line", when the stops become points in time.
:::
