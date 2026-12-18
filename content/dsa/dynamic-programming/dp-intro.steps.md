## 1
### A thief on a quiet street in Jaipur

Picture a row of five houses on a street. Each house holds some cash, written here in thousands of rupees: `[2, 7, 9, 3, 1]`. A burglar wants the biggest haul, with one catch. **The houses have linked alarms: robbing two neighbouring houses sets them off.** So the thief may never take from two houses side by side.

Which houses should be robbed? (This is the well-known "House Robber" problem. We use it as a gentle first look at **dynamic programming**, usually shortened to **DP**.)

### Why the obvious idea fails

The tempting plan is **greedy**: always grab the richest house you can. The richest house is 9 (the third one). Take it. That rules out its neighbours 7 and 3. What is left? The 2 and the 1. Total: 9 + 2 + 1 = **12**.

That happens to be right here, but greed fails in general. Try `[2, 10, 3, 4, 10]`: greed takes the 10 in the middle first? There are two 10s. Take the first (10), which blocks 2 and 3. Then the 4 or the last 10 are available; take the last 10. Total 20. The better plan is 10 + 10 = 20 as well. Try `[5, 6, 5]`: greed takes 6 and gets 6, but the better plan is 5 + 5 = **10**. **Grabbing the biggest item can block two good ones.** Greed looks only at what's in front of it.

Trying every combination works too: for n houses there are about 1.6ⁿ legal plans (no two adjacent), which for 40 houses is already hundreds of millions. We want something much faster.

### The DP way of thinking

Dynamic programming is the idea of **solving a big problem by first solving smaller versions of it, and reusing those answers**. Here is how it applies.

Ask a smaller question: *"What's the most the thief can get from just the first few houses?"* Let's name that answer:

```
best[i]  =  the most money from houses 0 .. i  (the first i + 1 houses)
```

If we know `best[i]` for each i from 0 up to the last house, then the final answer is simply `best[4]`. The table to fill in looks like this:

```
houses:   2   7   9   3   1
best:     ?   ?   ?   ?   ?
```

This is exactly the picture: the array `houses` with values `2 7 9 3 1`, and under it an empty array `best` of five blanks, to be filled from left to right.

### The four things to say before coding

Every DP solution is described by four statements. If you can say them clearly, the code writes itself, and an interviewer hears a structured answer instead of guesswork.

1. **State.** What does one table cell mean? Here: `best[i]` = max loot from the first i + 1 houses.
2. **Recurrence.** How is a cell computed from smaller cells? At house `i`, the thief has two options:
   - **Skip** house i. The loot is then whatever was best up to the house before: `best[i-1]`
   - **Rob** house i. Then house i − 1 must be skipped, so we add this house's money to the best from two houses back: `houses[i] + best[i-2]`

   Pick the larger: `best[i] = max(best[i-1], houses[i] + best[i-2])`
3. **Base case.** Where does it start? `best[0] = houses[0]` (only one house: take it), and `best[1] = max(houses[0], houses[1])`. Equivalently, treat `best[-1]` and `best[-2]` as 0.
4. **Order.** In which order are the cells filled? Left to right, because each cell depends on the two before it.

This is the key sentence of the caption: *"Define `best[i]` = the most from the first i + 1 houses."*

### The code

```python
def rob(houses):
    n = len(houses)
    if n == 0:
        return 0
    best = [0] * n
    best[0] = houses[0]
    if n > 1:
        best[1] = max(houses[0], houses[1])
    for i in range(2, n):
        best[i] = max(best[i - 1], houses[i] + best[i - 2])
    return best[-1]

rob([2, 7, 9, 3, 1])       # 12
```

Six lines, and the whole algorithm: **one pass, each cell computed once**.

### Why it's fast

```
cells in the table      n
work per cell           O(1)   (one max of two values)

time    O(n)
space   O(n)    →  reducible to O(1), as step 7 shows
```

Compare with trying all plans: exponential. DP turns a problem that looks exponential into a linear one. The reason: many partial plans **share** the same sub-answers. Whether you reached house 3 by robbing 0 and 2, or by robbing 1, the best you can do from there on only depends on "how much money so far, and was the previous house robbed?" DP caches that instead of re-deriving it.

### Two flavours: top-down and bottom-up

There are two equivalent ways to write it.

**Bottom-up** (what we just did, filling a table from the smallest case). It uses a loop.

**Top-down** with **memoisation** starts from the question "best of all houses" and recurses on smaller ones, caching each answer:

```python
from functools import lru_cache

def rob_memo(houses):
    @lru_cache(None)
    def best(i):
        if i < 0:
            return 0
        return max(best(i - 1), houses[i] + best(i - 2))
    return best(len(houses) - 1)
```

The cache (`lru_cache`) makes sure each `best(i)` is computed once. Without it the recursion recomputes the same values again and again and takes exponential time, like the naive Fibonacci. Top-down is often easier to write straight from the recurrence; bottom-up avoids recursion limits and is slightly faster. Be ready to write either.

### Reading the diagram

Two arrays, one above the other. The top one, `houses`, shows `2 7 9 3 1`. The bottom one, `best`, has five empty cells. **Nothing is computed yet.** Before the next step, work out `best[0]` by hand, and decide which of the two options (skip or rob) applies to the very first house.

### What an interviewer will push on

*"Why doesn't greedy work for House Robber?"* "Taking the largest house can block two neighbours whose total is bigger. For `[5, 6, 5]`, greedy takes 6 but the best is 5 + 5 = 10. Each choice affects what's allowed later, so I need to compare the options systematically."

*"How do you recognise that a problem is DP?"* "Two signs: the answer for the whole is built from answers to smaller versions of the same problem (optimal substructure), and different choices lead to the same sub-problems, so caching helps (overlapping sub-problems)."

*"What four things do you say before coding a DP?"* "The state, meaning what a cell stands for; the recurrence, meaning how a cell comes from smaller ones; the base cases; and the order in which cells are filled."

> **New words**
> - **Dynamic programming (DP):** solving a problem by solving and reusing answers to smaller sub-problems.
> - **State:** the information that identifies one sub-problem, here the index i.
> - **Recurrence:** the formula giving a state's answer from smaller states.
> - **Base case:** the smallest states, answered directly.
> - **Greedy:** always taking the locally best choice, which can fail.
> - **Optimal substructure:** a best answer to the whole contains best answers to its parts.
> - **Overlapping sub-problems:** the same sub-problem arising from many different paths.
> - **Memoisation:** caching each sub-problem's answer so it is computed once.

### Check yourself

**1. In `best[i]`, what does `i` mean and what does the value mean?**
`i` is the last house considered, and the value is the most money from houses 0 to i.

**2. What are the two options at house i, and what do they give?**
Skip it, giving `best[i-1]`, or rob it, giving `houses[i] + best[i-2]`.

## 2
### i = 0: the first house

We fill the first cell. House 0 holds 2. There's no house before it, so there are only two options and the formula reads:

```
best[0] = max( skip → 0,  take → 2 )  =  2
```

The caption: *`best[0] = max(skip 0, take 2)`.* Skipping gives zero (no earlier house to take from). Taking gives 2. The larger is 2.

```
houses:   2   7   9   3   1
best:     2   ?   ?   ?   ?
```

The picture shows house 0 tinted active (being processed) and the new value 2 tinted found.

### Why the formula works even at the edge

The general rule is `best[i] = max(best[i-1], houses[i] + best[i-2])`. For `i = 0`, the entries `best[-1]` and `best[-2]` don't exist. We treat them as **0**: "the best from no houses is nothing". Then:

```
best[0] = max(best[-1], houses[0] + best[-2]) = max(0, 2 + 0) = 2
```

A common trick to avoid special-casing: add two zero entries at the front of the table.

```python
def rob(houses):
    best = [0, 0]                 # best[-2] and best[-1] as padding
    for h in houses:
        best.append(max(best[-1], h + best[-2]))
    return best[-1]
```

Here `best[-1]` means "the previous cell" in Python's negative indexing, and `best[-2]` the one before. The padding keeps the loop uniform from the very first house. This version is short, and a favourite once the idea is clear.

### What "best" means precisely

It's important that `best[i]` is the best over the **first i + 1 houses**, *not* "the best when house i is robbed". The difference matters:

```
best[i]   = best possible using houses 0..i, robbing house i or not
```

So `best` never decreases: more houses can't hurt (we can always ignore the new one). In our final table the values 2, 7, 11, 11, 12 are non-decreasing. If you ever see your `best` array go down, a definition has slipped.

### The meaning of each option in terms of the thief's story

- **Skip house i:** "I walk past it. My loot is whatever I'd made from the houses up to i − 1." The previous house may or may not have been robbed in that plan, and we don't care
- **Rob house i:** "I take it, so I must have skipped house i − 1. So my previous loot comes from houses up to i − 2, plus this house."

The beauty of this definition is that **we never need to remember whether the previous house was robbed.** The two branches cover it automatically.

### Trace table

```
 i │ house │ skip = best[i-1] │ rob = house + best[i-2] │ best[i]
───┼───────┼──────────────────┼─────────────────────────┼────────
 0 │   2   │ 0                │ 2 + 0 = 2               │   2
```

### Reading the diagram

The top array has its first cell tinted active (the house under consideration, with a pointer marked `i` above it at index 0). The bottom array shows `2` in its first cell, tinted found. **One cell of the table is filled.** Predict `best[1]`: house 1 holds 7, and its two options involve `best[0]` and the base value 0.

### What an interviewer will push on

*"How do you handle the first house or two, where best[i-2] doesn't exist?"* "I treat the missing earlier values as zero, since the best from no houses is nothing. Padding the table with two zeros at the front keeps the loop uniform."

> **New words**
> - **Padding:** extra dummy entries at the start of a table so the formula works without special cases.

### Check yourself

**1. What is `best[0]` and why?**
2: either skip the house for 0 or take it for 2, and 2 is larger.

**2. Does `best[i]` ever decrease as i grows?**
No. More houses can only help, since the thief can always ignore the new house.

## 3
### i = 1: the second house

House 1 holds **7**. Two options:

```
skip:   best[0]            = 2
rob:    houses[1] + best[-1]  = 7 + 0 = 7        (house 0 must be skipped; nothing before it)
best[1] = max(2, 7) = 7
```

The caption: *`best[1] = max(skip 2, take 7)`.*

```
houses:   2   7   9   3   1
best:     2   7   ?   ?   ?
```

The picture shows house 1 tinted active, `best[1] = 7` tinted found, and `best[0]` tinted blue (a cell we read from).

### The colours

In these pictures, the **blue** cells are the earlier table cells that the current computation looks back at. For `i = 1`, the blue cell is `best[0]`: it's the "skip" option. (The "rob" option would look two back, to `best[-1]`, which is the padding zero, so there is nothing to tint.) The colouring shows the **dependency pattern**: each new cell depends on the previous one or two.

### An important point: the better plan is not always "take the most recent"

At this point the thief's best total is 7, by robbing only house 1, and *not* house 0. That means the best plan up to house 1 is **different** from the best plan up to house 0 (rob house 0, giving 2). The DP doesn't care: it records only the **value**, not the plan. Each cell is the best total for its prefix, and it happily changes which houses are robbed from one cell to the next.

### How to recover the actual houses

The table gives the **amount**. If an interviewer asks "which houses?", walk backward through the table:

```python
def rob_with_choice(houses):
    n = len(houses)
    best = [0] * (n + 2)            # shifted by 2 for padding: best[i+2] is for house i
    for i in range(n):
        best[i + 2] = max(best[i + 1], houses[i] + best[i])
    chosen = []
    i = n - 1
    while i >= 0:
        if houses[i] + best[i] >= best[i + 1]:   # robbing house i was at least as good
            chosen.append(i)
            i -= 2
        else:
            i -= 1
    return best[n + 1], chosen[::-1]

rob_with_choice([2, 7, 9, 3, 1])      # (12, [0, 2, 4])
```

At each step it asks: *"Did this cell come from robbing the house (rob ≥ skip) or from skipping?"* and jumps back by two or one. This **reconstruction** pattern, "fill the table, then walk back along the choices", appears in every DP problem that asks for the solution and not just its value.

### Trace table

```
 i │ house │ skip = best[i-1] │ rob = house + best[i-2] │ best[i]
───┼───────┼──────────────────┼─────────────────────────┼────────
 0 │   2   │ 0                │ 2 + 0 = 2               │   2
 1 │   7   │ 2                │ 7 + 0 = 7               │   7
```

### Reading the diagram

House 1 (value 7) is tinted active with the pointer `i` at index 1, `best[0]` is tinted blue, and `best[1]` shows 7 tinted found. **The second cell is filled using the first.** Predict `best[2]`: the house holds 9. Which two earlier cells does it need, and which option do you expect to win?

### What an interviewer will push on

*"The table gives the maximum, but which houses are robbed?"* "I walk backwards from the last cell. If robbing house i gave at least the skip value, house i was taken, so jump back two; otherwise it was skipped, so jump back one. For this input the houses at indices 0, 2 and 4 are robbed."

> **New words**
> - **Reconstruction:** recovering the actual choices by walking back through a filled table.
> - **Dependency pattern:** which earlier cells a cell is computed from.

### Check yourself

**1. What are the two options for house 1 and which wins?**
Skip it and keep `best[0] = 2`, or rob it for 7 + 0 = 7. Robbing wins, so `best[1] = 7`.

**2. How do you find which houses were robbed?**
Walk back from the end, checking at each cell whether robbing the house matched the cell's value.

## 4
### i = 2: house 2 holds 9

```
skip:   best[1]               = 7
rob:    houses[2] + best[0]   = 9 + 2 = 11
best[2] = max(7, 11) = 11
```

The caption: *`best[2] = max(skip 7, take 11)`.*

```
houses:   2   7   9   3   1
best:     2   7  11   ?   ?
```

The picture shows house 2 tinted active, `best[2] = 11` tinted found, and `best[1]` and `best[0]` tinted blue.

### Both earlier cells are used

This is the first step where both options look at different earlier cells:

- **Skip** reads one cell back: `best[1] = 7`
- **Rob** reads **two** cells back: `best[0] = 2`, then adds this house's 9

That is why both earlier cells are blue. The "two back" is because house 1 (the neighbour) cannot be robbed together with house 2.

### Why 11 beats 7

Robbing 9 and combining it with the best from the houses up to **house 0** (which is 2) gives 11: houses 0 and 2. The alternative, skipping house 2, keeps 7 (house 1 alone). 11 > 7, so rob. **The thief takes the 2 and the 9, not the 7**: a reminder that the best plan can change completely as the street grows.

### The shape of the dependency

```
best[2]  ←  best[1]            (skip)
best[2]  ←  best[0] + houses[2]  (rob)
```

Each cell looks at two predecessors, like **Fibonacci**: `fib[i] = fib[i-1] + fib[i-2]`. House Robber has the same dependency shape with `max` and an added value instead of a sum. Many 1-D DPs share this: climbing stairs (1 or 2 steps), decode ways, min cost climbing stairs, and house robber. If you can solve one in your head, the rest are changes of the formula.

| Problem | Recurrence |
|---|---|
| Fibonacci | `f[i] = f[i-1] + f[i-2]` |
| Climbing stairs (1 or 2 steps) | `ways[i] = ways[i-1] + ways[i-2]` |
| Min cost climbing stairs | `cost[i] = c[i] + min(cost[i-1], cost[i-2])` |
| House robber | `best[i] = max(best[i-1], h[i] + best[i-2])` |
| Decode ways | `ways[i] = (ways[i-1] if valid 1-digit) + (ways[i-2] if valid 2-digit)` |

### The danger of recursion without a cache

Writing the recurrence recursively *without* memoisation:

```python
def best(i):
    if i < 0: return 0
    return max(best(i - 1), houses[i] + best(i - 2))
```

computes `best(5)` through `best(4)` and `best(3)`, and `best(4)` computes `best(3)` and `best(2)` again, so `best(3)` is computed twice, `best(2)` three times, and so on. The number of calls grows like the Fibonacci numbers: roughly 1.6ⁿ. For n = 40, over 100 million calls. With a cache, it's 40.

```
calls without cache, n = 5:   best(4) → best(3) + best(2)  →  ...   about 15 calls
calls with cache,    n = 5:   5 distinct calls, each computed once
```

### Trace table

```
 i │ house │ skip = best[i-1] │ rob = house + best[i-2] │ best[i]
───┼───────┼──────────────────┼─────────────────────────┼────────
 0 │   2   │ 0                │ 2 + 0 = 2               │   2
 1 │   7   │ 2                │ 7 + 0 = 7               │   7
 2 │   9   │ 7                │ 9 + 2 = 11              │  11
```

### Reading the diagram

House 2 (value 9) is active, with `best[0]` and `best[1]` in blue, and `best[2] = 11` found. **The best plan so far uses houses 0 and 2.** Predict `best[3]`: the next house holds 3. Compare "skip" (the current 11) with "rob" (3 plus a cell two back), and say which wins.

### What an interviewer will push on

*"What other problems have the same shape as House Robber?"* "Any 1-D DP where each cell depends on the previous one or two: climbing stairs, min-cost climbing stairs, decode ways. The recurrence changes, but the table and fill order are the same."

*"What goes wrong with the plain recursive version?"* "It recomputes the same sub-problems exponentially many times, like naive Fibonacci. Memoising, or filling the table bottom-up, makes each sub-problem computed once and the time linear."

> **New words**
> - **1-D DP:** a DP whose state is a single index.

### Check yourself

**1. Which houses give `best[2] = 11`?**
Houses 0 and 2: 2 + 9.

**2. Why does the unmemoised recursion take exponential time?**
It recomputes the same sub-problems repeatedly, so the number of calls grows like the Fibonacci numbers.

## 5
### i = 3: house 3 holds 3

```
skip:   best[2]               = 11
rob:    houses[3] + best[1]   = 3 + 7 = 10
best[3] = max(11, 10) = 11
```

The caption: *`best[3] = max(skip 11, take 10)`.*

```
houses:   2   7   9   3   1
best:     2   7  11  11   ?
```

### Skipping wins this time

The thief **leaves house 3 alone**. If it took this house (3) and added the best from two houses back (7), the total would be 10, less than the 11 we already have. So `best[3]` simply **copies** the previous cell. The table stays the same.

```
best:  2  7  11  11
              ↑   ↑
              same value: house 3 added nothing
```

### What a repeated value means

When `best[i] == best[i-1]`, house i is not part of the best plan for that prefix. That's why the table can have plateaus. In the walk-back for the reconstruction: at i = 3, `houses[3] + best[1] = 10 < best[3] = 11`, so the walk moves down by one without taking the house.

### The decision structure, in a table

```
 house │ value │ rob would give   │ skip gives │ choice
───────┼───────┼──────────────────┼────────────┼────────
   0   │   2   │   2              │   0        │ rob
   1   │   7   │   7              │   2        │ rob   (replaces the plan)
   2   │   9   │  11              │   7        │ rob
   3   │   3   │  10              │  11        │ skip
   4   │   1   │  12              │  11        │ rob   (next step)
```

The final plan, tracing back: house 4 is robbed (so skip 3), then from `best[2]`: house 2 robbed (so skip 1), then `best[0]`: house 0 robbed. Houses **0, 2, 4**: 2 + 9 + 1 = 12.

### Variants of the problem

| Variant | Change |
|---|---|
| **House Robber II** | The houses are in a **circle**: first and last are neighbours. Solve twice (without the first house, then without the last) and take the larger |
| **House Robber III** | The houses form a **tree**; no parent and child both. A tree-DP returning a pair (rob this node, skip this node) |
| **Delete and Earn** | Group by value, then it becomes House Robber |
| **Paint House** | State gets a second dimension: which colour the previous house used |
| **Maximum sum with no two adjacent** | The identical problem, in a different story |

The circle variant is a nice illustration of how to **reduce** a new problem to a solved one: the first and last cannot both be taken, so either the first is out or the last is out.

```python
def rob_circle(houses):
    if len(houses) == 1:
        return houses[0]
    return max(rob(houses[:-1]), rob(houses[1:]))
```

### Trace table

```
 i │ house │ skip = best[i-1] │ rob = house + best[i-2] │ best[i]
───┼───────┼──────────────────┼─────────────────────────┼────────
 2 │   9   │ 7                │ 9 + 2 = 11              │  11
 3 │   3   │ 11               │ 3 + 7 = 10              │  11
```

### Reading the diagram

House 3 (value 3) is tinted active, `best[3] = 11` tinted found, and `best[2]` and `best[1]` tinted blue. **The new cell equals the one before it.** Predict the final step: house 4 holds 1, and the two cells it looks back at are 11 (one back) and 11 (two back). Which option wins, and by how much?

### What an interviewer will push on

*"What if the houses are arranged in a circle?"* "The first and last are adjacent, so they can't both be robbed. I solve the line problem twice, once excluding the first house and once excluding the last, and take the larger result."

*"What does it mean when best[i] equals best[i−1]?"* "House i isn't used in the best plan for that prefix: skipping it was at least as good as robbing it."

> **New words**
> - **Reduction:** turning a new problem into one already solved.
> - **Plateau:** consecutive table cells with the same value.

### Check yourself

**1. Why is `best[3]` equal to `best[2]`?**
Robbing house 3 would give only 3 + 7 = 10, which is less than 11, so the thief skips it.

**2. How do you handle the circular-street variant?**
Solve the line version twice, without the first house and without the last, and take the larger.

## 6
### i = 4: the last house

House 4 holds **1**.

```
skip:   best[3]               = 11
rob:    houses[4] + best[2]   = 1 + 11 = 12
best[4] = max(11, 12) = 12
```

The caption: *`best[4] = max(skip 11, take 12)`.*

```
houses:   2   7   9   3   1
best:     2   7  11  11  12
```

### The answer: 12

The final answer is the **last cell**, `best[4] = 12`. A tiny house worth only 1 still improved the total, because it comes after a house two away (house 2 holding 9, through `best[2] = 11`) and isn't adjacent to it.

The thief's plan: **houses 0, 2 and 4**, for 2 + 9 + 1 = 12.

### Checking against brute force

For a small input, always cross-check a DP against brute force. Here are all the legal plans (no two adjacent) for `[2, 7, 9, 3, 1]`:

```
{0,2,4}  2+9+1 = 12   ← best
{0,2}    2+9   = 11
{0,3}    2+3   =  5
{0,4}    2+1   =  3
{1,3}    7+3   = 10
{1,4}    7+1   =  8
{2,4}    9+1   = 10
{1}      7 ... etc.
```

The maximum is 12. A test like this is worth writing:

```python
from itertools import combinations

def rob_brute(houses):
    n, best = len(houses), 0
    for mask in range(1 << n):
        picked = [i for i in range(n) if mask >> i & 1]
        if all(b - a > 1 for a, b in zip(picked, picked[1:])):
            best = max(best, sum(houses[i] for i in picked))
    return best

import random
for _ in range(1000):
    h = [random.randint(0, 20) for _ in range(random.randint(0, 10))]
    assert rob(h) == rob_brute(h)
```

Comparing a fast solution with a slow but obviously-correct one on random small inputs is the best way to catch recurrence mistakes. It takes five minutes and finds subtle edge cases (empty list, one house, all zeros).

### Counting the work

```
cells filled:     5
operations:       5 maxes and 4 additions  (one of each per cell)
time:             O(n)
```

A constant amount of work per cell, with n cells.

### Trace table

```
 i │ house │ skip = best[i-1] │ rob = house + best[i-2] │ best[i]
───┼───────┼──────────────────┼─────────────────────────┼────────
 0 │   2   │ 0                │ 2 + 0 = 2               │   2
 1 │   7   │ 2                │ 7 + 0 = 7               │   7
 2 │   9   │ 7                │ 9 + 2 = 11              │  11
 3 │   3   │ 11               │ 3 + 7 = 10              │  11
 4 │   1   │ 11               │ 1 + 11 = 12             │  12
```

### Reading the diagram

House 4 is tinted active, `best[4] = 12` is tinted found, and `best[3]` and `best[2]` are blue. **The table is full**, and its last cell is the answer. Compare the values `2, 7, 11, 11, 12` and note they never decrease. Say which cells were computed by "skip" and which by "rob".

### What an interviewer will push on

*"How would you verify your DP solution?"* "Write a brute-force version that tries every legal subset, and compare it with the DP on many small random inputs, including empty and single-element lists."

*"What is the answer to [2, 7, 9, 3, 1] and which houses give it?"* "12, from the houses at indices 0, 2 and 4."

> **New words**
> - **Cross-checking:** testing a fast algorithm against a slow, obviously correct one.

### Check yourself

**1. What does the last cell mean?**
The best total from all five houses, which is the answer, 12.

**2. Which cells came from skipping, and which from robbing?**
Only `best[3]` came from skipping. Cells 0, 1, 2 and 4 came from robbing.

## 7
### Space: only two values are needed

Look at how each cell is computed: `best[i]` needs only `best[i-1]` and `best[i-2]`. Once we've moved past a cell, **nobody ever looks at it again.** The earlier cells are dead weight. So we can throw them away and keep only the last two values.

```
rolling window:   [11, 12]       (best[3], best[4])
```

The picture shows this: a short array titled *rolling window* holding just `11` and `12`.

### The code with O(1) space

```python
def rob(houses):
    prev2, prev1 = 0, 0               # best[i-2], best[i-1]
    for h in houses:
        prev2, prev1 = prev1, max(prev1, h + prev2)
    return prev1

rob([2, 7, 9, 3, 1])     # 12
```

Trace it:

```
start        prev2 = 0    prev1 = 0
house 2      prev2 = 0    prev1 = max(0, 2 + 0)  = 2
house 7      prev2 = 2    prev1 = max(2, 7 + 0)  = 7
house 9      prev2 = 7    prev1 = max(7, 9 + 2)  = 11
house 3      prev2 = 11   prev1 = max(11, 3 + 7) = 11
house 1      prev2 = 11   prev1 = max(11, 1 + 11)= 12
```

At each house the two variables slide forward by one place. This is called a **rolling array** (or "space optimisation"). The time is still O(n), and the space drops from O(n) to **O(1)**.

### The cost

```
time    O(n)
space   O(1)
```

### The trade-off

You can no longer **reconstruct** which houses were robbed, since the earlier cells are gone. If the problem asks only for the value, use the rolling version. If it asks for the plan, keep the full table (O(n) space) or store a parent pointer per cell.

| You need | Keep |
|---|---|
| Only the best value | The last two cells (O(1)) |
| The actual choices | The whole table (O(n)), then walk back |

### The same idea in other shapes

- **Fibonacci:** keep two numbers instead of an array
- **A 2-D DP over a grid or two strings:** each row depends on the previous row, so keep two rows instead of the whole grid (O(rows × cols) → O(cols)). The next lessons use this
- **Knapsack:** one array of capacity size, updated in place, with a loop direction that preserves the old values (next lesson)

The rule: **look at how far back the recurrence reaches. Only that many layers need to be kept.**

### The whole answer, in one minute

> "This is House Robber. I'd define `best[i]` as the most I can get from the first i + 1 houses. At each house I either skip it, keeping `best[i-1]`, or rob it and add its value to `best[i-2]`, since the neighbour must be skipped: `best[i] = max(best[i-1], houses[i] + best[i-2])`. The base values are zero for no houses. I fill the table from left to right, so every cell is computed once: O(n) time. Because each cell reads only the previous two, I keep just two variables, giving O(1) space. Greedy fails here since a big house can block two good neighbours, which is why I compare both options at every step. If I need the chosen houses, I keep the full table and walk back."

### Reading the diagram

A single short array titled *rolling window* shows `11` and `12`, with the second tinted found. **Only the two latest values are kept; everything else has been forgotten.** Say what the window held after house 2 (index 2), and what would be lost if the problem asked for the list of houses.

### What an interviewer will push on

*"Can you reduce the space?"* "Yes. Each cell depends only on the previous two, so I keep two variables and slide them forward, giving O(1) space. The cost is that I can't reconstruct the chosen houses without extra bookkeeping."

*"How do you decide how much of the table to keep?"* "By how far back the recurrence reaches. If it reads only the previous k cells (or the previous row), I need only that many."

> **New words**
> - **Rolling array:** keeping only the most recent cells of a DP table.
> - **Space optimisation:** reducing a DP's memory by discarding cells that can no longer be read.

### Check yourself

**1. What are the two variables in the O(1)-space House Robber, and how do they update?**
`prev2` and `prev1`. For each house, `prev2` becomes `prev1`, and `prev1` becomes `max(prev1, house + prev2)`.

**2. Why does the rolling version lose the ability to rebuild the plan?**
The earlier cells that record where choices were made have been discarded.

**3. Name the four things you say before coding a DP.**
The state, the recurrence, the base case and the fill order.
