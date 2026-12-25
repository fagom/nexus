---
title: Coins and backpacks
level: advanced
minutes: 13
summary: "Making change for ₹6 with coins of 1, 3 and 4. Being greedy is wrong here. A small table that asks which coin was the last solves it, and with it a whole family of tasks."
outcomes:
  - Find the fewest coins for an amount
  - Tell the three basic forms apart (once, as often as you like, count)
  - Explain what the direction of the loop decides
  - Recognise a backpack in a disguised task
key_points:
  - The state is the amount left. The question is which coin was the last.
  - Each only once means loop backwards. As often as you like means forwards.
  - When counting, coins outside means combinations, amounts outside means orders.
  - Cost is amount times number of coins. With an amount of a billion, it doesn't work.
references:
  - {kind: article, title: "Knapsack Problem", url: "https://cp-algorithms.com/dynamic_programming/knapsack.html", source: CP-Algorithms, minutes: 15, why: "All variants in one place, including limited quantities."}
  - {kind: course, title: "Knapsack DP", url: "https://usaco.guide/gold/knapsack", source: USACO Guide, minutes: 30, why: "Exercises, sorted by difficulty."}
  - {kind: article, title: "Change-making problem", url: "https://en.wikipedia.org/wiki/Change-making_problem", source: Wikipedia, minutes: 8, why: "With which coins greedy is right (and why that's true for real money)."}
interview:
  - q: Why do you go backwards over the capacity with 0/1 knapsack in one dimension?
    level: advanced
    a: "Because dp of c minus w still has to be the value without the current item. If I go forwards, this cell has already been updated in the same round, and the item would be counted twice. Backwards, the smaller cells are still from the previous round. With unlimited quantities, being used again is exactly what I want, so there I go forwards. One small change, two different problems."
  - q: Is knapsack polynomial?
    level: advanced
    a: "Pseudo-polynomial. It's n times W, and W is a number in the input, not its length. If I add ten zeros to the weights, the input is only a little longer, and the table is ten billion times as large. In general the problem is NP-hard. For large capacities I need something else. If the values are small, a table over value instead of weight. Or for up to 40 items, meet in the middle."
---
A country with coins of **1, 3 and 4**. A shopkeeper has to give ₹6 in change, with as **few** coins as possible.

The hand goes to the largest: 4, then 1, then 1. Three coins. But **3 + 3** is only two. Being greedy went wrong.

(With real coins like 1, 2, 5, 10, greedy works. That's not a coincidence but intentional.)

## Which was the last coin?

You remember: look at the last decision. If there's a pile of ₹6 on the table, the last coin was a 1, a 3 or a 4. Before it, there were 5, 3 or 2 there.

> dp[a] is the smallest number of coins for amount a.
> dp[a] = 1 + min( dp[a−1], dp[a−3], dp[a−4] )

:::slides
title: "Fewest coins with 1, 3, 4"
frames:
  - {title: "₹1", step: 2, text: "Only the 1 fits."}
  - {title: "₹2", step: 3, text: "1 + 1."}
  - {title: "₹3", step: 4, text: "One 3."}
  - {title: "₹4", step: 5, text: "One 4."}
  - {title: "₹5", step: 6, text: "4 + 1."}
  - {title: "₹6", step: 7, text: "The last was a 3, and for the other 3 one coin was enough. **2.**"}
:::

```python
def fewest_coins(coins, amount):
    dp = [0] + [float("inf")] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a:
                dp[a] = min(dp[a], dp[a - c] + 1)
    return dp[amount] if dp[amount] < float("inf") else -1
```

`inf` stands for "impossible". Infinity plus 1 is still infinity, so it doesn't need any special treatment.

## Each only once

Now the backpack: it holds 5 kg. Each item's there **once**.

| | weight | value |
|---|---|---|
| Tent | 3 | 5 |
| Stove | 2 | 3 |
| Rope | 4 | 6 |

> dp[c] is the largest value with capacity c.

```python
def knapsack(items, capacity):                  # (weight, value)
    dp = [0] * (capacity + 1)
    for w, v in items:
        for c in range(capacity, w - 1, -1):    # BACKWARDS
            dp[c] = max(dp[c], dp[c - w] + v)
    return dp[capacity]
```

:::slides
title: "Why backwards? Stove (2 kg, value 3), capacity 5"
frames:
  - title: "Forwards: c = 2"
    text: "dp[2] = 3. Right, one stove."
    viz:
      - {type: array, title: "forwards", values: [0, 0, 3, 0, 0, 0], tones: {2: active}}
  - title: "Forwards: c = 4"
    text: "dp[4] = dp[2] + 3 = **6**. But dp[2] already contains this stove! You've packed it twice."
    viz:
      - {type: array, title: "forwards", values: [0, 0, 3, 3, 6, 0], tones: {4: bad, 2: active}}
  - title: "Backwards: c = 4 before c = 2"
    text: "dp[2] is still 0, as it was before the stove. So dp[4] = 3. Right."
    viz:
      - {type: array, title: "backwards", values: [0, 0, 0, 0, 3, 3], tones: {4: found, 2: active}}
:::

> **Backwards** = each at most once. **Forwards** = as often as you like.

:::quiz
questions:
  - q: "The best for tent, stove, rope with 5 kg?"
    options: ["8 (tent and stove)", "6 (rope)", "9", "14"]
    answer: 1
    why: "3 + 2 = 5 kg, 5 + 3 = 8. By value per kilo: tent 1.67, stove 1.5, rope 1.5."
  - q: "You always take the one with the best value per kilo. Is that right?"
    options: ["Yes, always", "Only if you may cut things up. With whole items, some space can be left over which another selection would use better", "Never", "Only with equal weights"]
    answer: 2
    why: "Rice you can divide, a tent you can't. If you may divide, greedy is exactly right."
:::

## Counting

"In how many ways can I pay ₹5 with coins 1, 2, 5?" Now `+` instead of `min`. And the **order of the loops** suddenly decides what's being counted:

:::compare
title: Same line, two answers
tabs:
  - label: Coins outside
    text: |
      ```python
      def combinations(coins, amount):
          dp = [1] + [0] * amount
          for c in coins:
              for a in range(c, amount + 1):
                  dp[a] += dp[a - c]
          return dp[amount]
      ```
      First all the 1s, then all the 2s. So 1+2 and 2+1 are the same. **Combinations:** 4.
  - label: Amounts outside
    text: |
      ```python
      def orders(coins, amount):
          dp = [1] + [0] * amount
          for a in range(1, amount + 1):
              for c in coins:
                  if c <= a:
                      dp[a] += dp[a - c]
          return dp[amount]
      ```
      At each amount, every coin may be the last. So 1+2 and 2+1 are different. **Orders:** 9.
:::

`dp[0] = 1`: there's exactly **one** way to pay nothing. Take no coin.

## Recognising disguises

Hardly any task says "backpack". Look for: **a selection, a sum that's limited, small numbers.**

:::sort
prompt: Which form?
buckets: [Each once, As often as you like, Not a backpack]
items:
  - {text: "Can the numbers be divided into two groups with the same sum?", into: Each once, why: "Is there a selection with exactly half the sum?"}
  - {text: "Cut a rod of length n so that the pieces bring in the most", into: As often as you like, why: "The length 2 may be cut several times."}
  - {text: "Put + or − in front of each number so that the sum is T", into: Each once, why: "Choose those with +. Their sum must be (total + T) / 2."}
  - {text: "Split text into words from a dictionary", into: As often as you like, why: "Words may repeat. The state is how many letters are already done. (The order is fixed here.)"}
  - {text: "Largest sum of a connected range", into: Not a backpack, why: "Not a free selection. Kadane, one pass."}
:::

For "possible or not" it's enough to remember the **set of reachable sums**:

```python
def can_halve(nums):
    total = sum(nums)
    if total % 2:
        return False
    reach = 1                                   # bit i set: sum i is possible
    for x in nums:
        reach |= reach << x
    return bool(reach >> (total // 2) & 1)
```

One single large number as a table, and moving it adds x to **all** the sums at once. Short, and surprisingly fast.

:::note
kind: warning
title: Not for large amounts
text: "The table is as large as the amount. For ₹6 wonderful, for ₹1,000,000,000 (in paise a hundred times more) impossible. Mention that by yourself: \"this is O(amount × coins), so it depends on the size of the number.\""
:::

:::video
youtube_id: H9bfqozjoqs
title: "Coin Change - Dynamic Programming Bottom Up - Leetcode 322"
channel: NeetCode
minutes: 19
why: "From trying everything out via the greedy trap to the table."
:::

:::think
prompt: |
  A cloud provider rents servers: small (4 cores, ₹30), medium (8 cores, ₹50), large (16 cores, ₹110). You need **at least** 28 cores, as cheaply as possible, any number of each. What's your state? What's different from the coins, where the amount had to be exact?
answer: |
  > dp[c] is the lowest price for **at least** c cores.
  > dp[c] = min over all types: price + dp[ max(0, c − cores) ]

  The `max(0, …)` is the only difference: too much is allowed. If I still need 3 and take 4, 0 are left over, not −1.

  ```python
  def cheapest(types, need):
      dp = [0] + [float("inf")] * need
      for c in range(1, need + 1):
          for cores, price in types:
              dp[c] = min(dp[c], price + dp[max(0, c - cores)])
      return dp[need]
  ```

  By price per core: small 7.5, **medium 6.25**, large 6.9. For 28: three medium ones (24, ₹150) + one small one (4, ₹30) = **₹180**. Four medium ones would be 32 cores for ₹200.

  A table with 28 cells. If I need 10,000 cores, 10,000 cells, still nothing.

  In real life more comes along: memory per server, a minimum number for reliability, discounts for quantity. Each further limited quantity (memory, for example) would be a **further dimension** of the table. With two it works, with five no longer. Then you use a solver for integer programmes.
:::
