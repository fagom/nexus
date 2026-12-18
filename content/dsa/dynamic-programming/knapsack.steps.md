## 1
### Giving change with awkward coins

Imagine a small country where the only coins are worth **1**, **3** and **4** rupees. A shopkeeper must hand back change of **6** rupees using as few coins as possible. What should the shopkeeper do?

The natural idea is **greedy**: always hand over the biggest coin that still fits. For 6: take a 4 (2 left), then a 1 (1 left), then a 1 again. That's **three coins**: 4 + 1 + 1.

But look: **3 + 3 = 6** uses only **two coins.** Greed lost. It grabbed the 4, which seemed best locally, but left an awkward remainder of 2 that needed two 1-coins.

(With real coins, such as 1, 2, 5, 10, greedy happens to work. It's a special property of those denominations. For arbitrary coin values, you can't rely on it.)

### The DP idea: solve every smaller amount first

Don't try to be clever about 6 directly. Instead answer the question for **every amount** from 0 up to 6, building up. Define:

```
dp[a] = the fewest coins needed to make exactly amount a
```

The table starts like this, as in the picture:

```
amount:   0   1   2   3   4   5   6
dp:       0   ∞   ∞   ∞   ∞   ∞   ∞
```

- `dp[0] = 0`: making zero rupees takes zero coins. That's the **base case**
- `∞` (infinity) means "not known yet / not reachable yet". It's a placeholder bigger than any real answer, so that `min` ignores it

The caption: *"Greedy takes 4+1+1 = three coins, but 3+3 is two. Compute the best count for **every** amount up to the target."*

### The recurrence: try each coin as the last one

To make amount `a`, suppose the **last coin** handed over is `c`. Then before that coin, we had to make `a − c`. So:

```
dp[a] = 1 + dp[a − c]       if the last coin is c
```

We don't know which coin is best as the last, so we **try each coin** and take the smallest:

```
dp[a] = 1 + min over coins c ≤ a of dp[a − c]
```

This is the key idea. It is the same shape as House Robber: a cell depends on **earlier cells**. Here those cells are `a − 1`, `a − 3` and `a − 4`, one for each coin, which aren't just "the previous two", but a set determined by the coin values.

### The code

```python
def coin_change(coins, amount):
    INF = float("inf")
    dp = [0] + [INF] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a and dp[a - c] + 1 < dp[a]:
                dp[a] = dp[a - c] + 1
    return dp[amount] if dp[amount] != INF else -1

coin_change([1, 3, 4], 6)       # 2
coin_change([2], 3)             # -1  (3 can't be made from 2s)
```

The `-1` case matters: some amounts **can't** be made at all, so the answer must say so. That's what the `∞` placeholder is for: if `dp[amount]` is still infinite at the end, no combination exists.

### Why it's fast

```
cells:            amount + 1
work per cell:    one step per coin type (k coins)

time    O(amount × k)
space   O(amount)
```

For amount = 10,000 and 12 coin types, that's 120,000 steps. Brute force (trying every combination) would be astronomically larger.

### Why the order is safe

To fill `dp[a]` we need `dp[a − c]` for each coin `c ≥ 1`, which are all **smaller amounts**. Filling from 1 upward guarantees every cell we read is already final. Four things to say, as in the last lesson:

1. **State:** `dp[a]` = fewest coins for amount a
2. **Recurrence:** `dp[a] = 1 + min(dp[a − c])` over coins `c ≤ a`
3. **Base:** `dp[0] = 0`
4. **Order:** `a` from 1 up to the target

### Reading the diagram

A single array titled *fewest coins for amount* with seven cells, indexed 0 to 6: `0 ∞ ∞ ∞ ∞ ∞ ∞`. **Only the base case is known.** There's no coins array yet; it appears in the next step. Before moving on, fill in `dp[1]` by hand: which coin can be the last one for amount 1?

### What an interviewer will push on

*"Why does greedy fail for coin change?"* "Taking the largest coin first can leave a remainder that needs many small coins. With coins 1, 3, 4 and amount 6, greedy picks 4+1+1 for three coins, while 3+3 uses two."

*"Describe the DP for fewest coins."* "dp[a] is the fewest coins to make amount a, with dp[0] = 0 and everything else infinity. For each amount from 1 upwards, I try each coin as the last one: dp[a] = 1 + min(dp[a − c]). The answer is dp[target], or −1 if it's still infinity. It's O(amount × number of coins)."

> **New words**
> - **Coin change:** making an amount from given coin values.
> - **Infinity placeholder:** a very large value meaning "not yet reachable".
> - **Unbounded:** each item (coin) may be used any number of times.
> - **Denomination:** the face value of a coin.

### Check yourself

**1. What is `dp[0]` and why?**
0: no coins are needed to make zero.

**2. Why is it useful to store infinity for unreached amounts?**
`min` then ignores them naturally, and an amount still infinite at the end is known to be impossible.

## 2
### Amount 1

Compute `dp[1]`. Try each coin as the last one:

```
coin 1:  1 ≤ 1, so  1 + dp[1 − 1] = 1 + dp[0] = 1 + 0 = 1
coin 3:  3 > 1, doesn't fit: skip
coin 4:  4 > 1, doesn't fit: skip
dp[1] = 1
```

The caption: *"Try each coin as the **last** one: 1 → 1."* The notation `coin → count` lists what each usable coin would give.

```
amount:   0   1   2   3   4   5   6
dp:       0   1   ∞   ∞   ∞   ∞   ∞
```

The picture shows `dp[1] = 1` tinted found, `dp[0]` tinted blue (the cell we read), and below, the coins array `[1, 3, 4]` with the 1 tinted found, showing which coin was used.

### A coin must fit

A coin larger than the amount can't be the last one, since the previous amount `a − c` would be negative. The check `c <= a` skips those. Forgetting it gives an index error (`dp[-2]`) or, worse in Python, a silent wrong answer from negative indexing: `dp[-2]` is a valid cell (counting from the end) and would give nonsense.

```python
if c <= a:          # never skip this guard
    ...dp[a - c]...
```

### The structure of the table

Each cell records the *answer*, and the pictures also show *which coin was last* (the tinted coin). Keeping that second piece of information is how we recover the actual coins:

```python
def coin_change_coins(coins, amount):
    INF = float("inf")
    dp = [0] + [INF] * amount
    last = [0] * (amount + 1)            # last[a] = the coin used last for amount a
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a and dp[a - c] + 1 < dp[a]:
                dp[a] = dp[a - c] + 1
                last[a] = c
    if dp[amount] == INF:
        return None
    used, a = [], amount
    while a > 0:
        used.append(last[a])
        a -= last[a]
    return used

coin_change_coins([1, 3, 4], 6)      # [3, 3]
```

Walking back from 6: `last[6] = 3`, then amount 3, `last[3] = 3`, then amount 0. The coins are 3 and 3.

### Trace table

```
 amount │ coin 1       │ coin 3       │ coin 4       │ dp[a]
────────┼──────────────┼──────────────┼──────────────┼──────
   1    │ 1 + dp[0] = 1│ doesn't fit  │ doesn't fit  │  1
```

### Reading the diagram

The `dp` array now shows `0 1 ∞ ∞ ∞ ∞ ∞`: cell 1 is tinted found and cell 0 blue. The coins array `1 3 4` appears, with the **1** tinted found. **The only way to make 1 is with a single coin of value 1.** Predict `dp[2]`: which coin fits, and which earlier cell does it read?

### What an interviewer will push on

*"What is the guard `c <= a` for?"* "A coin bigger than the amount can't be the last coin, since the remaining amount would be negative. Without the guard I'd read a negative index, which in Python silently reads from the end of the list."

*"How would you return the coins and not just the count?"* "Store which coin gave each cell's best value, then walk back from the target subtracting that coin until I reach zero."

> **New words**
> - **Last coin:** the final coin in a decomposition, used to split the problem into a smaller one.
> - **Parent pointer / choice array:** storing which choice gave each cell's value.

### Check yourself

**1. Which coins can be the last one for amount 1?**
Only the 1-coin: the others are bigger than the amount.

**2. Why is a bad index like `dp[-2]` dangerous in Python?**
It doesn't raise an error. It reads from the end of the list, giving a wrong result silently.

## 3
### Amount 2

```
coin 1:  1 + dp[1] = 1 + 1 = 2
coin 3:  3 > 2: skip
coin 4:  4 > 2: skip
dp[2] = 2
```

The caption: *"Try each coin as the **last** one: 1 → 2."*

```
amount:   0   1   2   3   4   5   6
dp:       0   1   2   ∞   ∞   ∞   ∞
```

The picture shows `dp[2] = 2` tinted found and `dp[1]` blue.

### Reading the recurrence in words

*"To make 2 rupees, hand over a 1-coin last, and before it, make 1 rupee (which costs 1 coin). Total 2."* There's only one option because only one coin fits.

### Reusing the answer for 1

This is where DP earns its keep. We **did not** work out "how to make 1" again: we read `dp[1]` from the table, one lookup. Without the table, making 2 would recurse into 1, and making 3 into 2, 0 and so on, with repeated work growing exponentially:

```
fewest(6) → fewest(5), fewest(3), fewest(2)
fewest(5) → fewest(4), fewest(2), fewest(1)
fewest(4) → fewest(3), fewest(1), fewest(0)
...                                 fewest(2) is asked for from several places
```

The number of distinct questions is only 7 (amounts 0 to 6), but the plain recursion asks them over and over. For amount 30 with coins 1, 3, 4, the unmemoised recursion makes millions of calls, while the table needs 31 cells.

### Top-down version

```python
from functools import lru_cache

def coin_change_memo(coins, amount):
    @lru_cache(None)
    def fewest(a):
        if a == 0:
            return 0
        best = float("inf")
        for c in coins:
            if c <= a:
                best = min(best, 1 + fewest(a - c))
        return best
    ans = fewest(amount)
    return ans if ans != float("inf") else -1
```

Same recurrence, same answer. It computes only amounts actually needed, which can be fewer than all of 0..target when the coins are large (for coins 5 and 7 and amount 1,000, many amounts are never reached). The bottom-up version has less overhead and no recursion limit; the top-down is closer to the recurrence on paper.

### Trace table

```
 amount │ coin 1       │ coin 3       │ coin 4       │ dp[a]
────────┼──────────────┼──────────────┼──────────────┼──────
   1    │ 1 + dp[0] = 1│ doesn't fit  │ doesn't fit  │  1
   2    │ 1 + dp[1] = 2│ doesn't fit  │ doesn't fit  │  2
```

### Reading the diagram

`dp` reads `0 1 2 ∞ ∞ ∞ ∞`, with cell 2 tinted found and cell 1 blue. The coin **1** is tinted. **Only the smallest coin fits, so the answer is just one more than the previous cell.** Predict `dp[3]`: now two coins fit (1 and 3). Which will win?

### What an interviewer will push on

*"Why not just recurse?"* "The plain recursion asks for the same amounts many times, so it takes exponential time. A table, or memoisation, answers each of the amount + 1 distinct questions once."

> **New words**
> - **Top-down:** starting from the target and recursing to smaller cases, caching results.
> - **Bottom-up:** filling the table from the smallest case upward.

### Check yourself

**1. Why is `dp[2] = 2`?**
Only the 1-coin fits, so it's one coin plus the best for amount 1, which is 1.

**2. What's the advantage of top-down over bottom-up for coin change?**
It computes only the amounts it actually needs, which can be fewer when the coins are large.

## 4
### Amount 3: a coin appears that fits exactly

```
coin 1:  1 + dp[2] = 1 + 2 = 3
coin 3:  1 + dp[0] = 1 + 0 = 1       ← best
coin 4:  4 > 3: skip
dp[3] = 1
```

The caption: *"Try each coin as the **last** one: 1 → 3, 3 → 1."*

```
amount:   0   1   2   3   4   5   6
dp:       0   1   2   1   ∞   ∞   ∞
```

The picture shows `dp[3] = 1` tinted found, with `dp[2]` and `dp[0]` blue (the cells read), and the **3-coin** tinted in the coins array.

### One coin does it

A single 3-coin makes 3. Using only 1-coins would have taken 3. The `min` picks 1. **This is the first time the table finds a better answer than the greedy-by-smallest.** From here the 3-coin starts to matter: it makes `dp[6]` equal to 2 (3 + 3) in the last step.

### Two blue cells

Two cells are read here: `dp[2]` (through the coin 1) and `dp[0]` (through the coin 3). The colours show **every coin tried**, not just the winner. The tinted-found coin in the coin array is the winner. A good habit when explaining: *"for each amount I look back by every coin value; the smallest result wins."*

### Counting coin usage: the unbounded property

Because the recurrence reads `dp[a − c]` for *any* coin at *any* amount, the same coin can be used many times: `dp[6] = 1 + dp[3]` uses a 3 after a 3. That's what **unbounded** means: each coin type has unlimited supply. If each coin could be used at most once (the **0/1** variant), the recurrence would also need to know which coins were used so far, which changes the loops (see the last step).

### Feasibility: can we make it at all?

A cousin of this problem, not asking for the fewest but only *whether* an amount can be made, uses booleans:

```python
def can_make(coins, amount):
    ok = [True] + [False] * amount
    for a in range(1, amount + 1):
        ok[a] = any(c <= a and ok[a - c] for c in coins)
    return ok[amount]
```

`ok[a]` is true if some coin leaves a reachable remainder. It's the same table with `or` in place of `min`. A **template**:

| Question | Combine with | Base value |
|---|---|---|
| Fewest coins | `min`, +1 | 0 for amount 0 |
| Can it be made? | `or` | True for amount 0 |
| Number of ways | `+` | 1 for amount 0 |
| Most valuable | `max`, + value | 0 for amount 0 |

### Trace table

```
 amount │ coin 1       │ coin 3       │ coin 4       │ dp[a]
────────┼──────────────┼──────────────┼──────────────┼──────
   2    │ 1 + dp[1] = 2│ doesn't fit  │ doesn't fit  │  2
   3    │ 1 + dp[2] = 3│ 1 + dp[0] = 1│ doesn't fit  │  1
```

### Reading the diagram

`dp` reads `0 1 2 1 ∞ ∞ ∞`. Cell 3 is found, with cells 2 and 0 in blue. The coin **3** is tinted found. **A single coin now does the job that three small ones did.** Predict `dp[4]`: three coins fit. Which will give the smallest?

### What an interviewer will push on

*"What does unbounded mean here?"* "Each coin value can be used any number of times. The recurrence allows it because it reads dp[a − c] for the same coin set at every amount."

*"How would the table change if you only needed to know whether the amount is reachable?"* "Use booleans, with ok[0] = True and ok[a] true when any coin c has ok[a − c] true. It's the same structure with `or` instead of `min`."

> **New words**
> - **Feasibility:** whether an answer exists at all.
> - **0/1 variant:** each item may be used at most once.

### Check yourself

**1. What is `dp[3]` and which coin gives it?**
1, using the 3-coin on top of `dp[0]`.

**2. How does the table change for "can the amount be made?"**
Booleans replace counts: `ok[a]` is true if some coin c has `ok[a − c]` true, with `ok[0] = True`.

## 5
### Amount 4

```
coin 1:  1 + dp[3] = 1 + 1 = 2
coin 3:  1 + dp[1] = 1 + 1 = 2
coin 4:  1 + dp[0] = 1 + 0 = 1       ← best
dp[4] = 1
```

The caption: *"Try each coin as the **last** one: 1 → 2, 3 → 2, 4 → 1."*

```
amount:   0   1   2   3   4   5   6
dp:       0   1   2   1   1   ∞   ∞
```

The picture shows `dp[4] = 1`, with blue cells at 3, 1 and 0 (one for each coin tried), and the **4-coin** tinted.

### All three coins used

This is the first amount where all three coins fit. The options are: 4 = 3 + 1 (two coins), 4 = 1 + 3 (two coins, the same thing in another order), or 4 itself (one coin). The recurrence compares them all and finds the single coin.

### The order of coins is irrelevant for the minimum

`1 + dp[3]` (last coin 1, before it a 3) and `1 + dp[1]` (last coin 3, before it a 1) are both "one 3 and one 1" in a different order. For the **fewest** coins, the order doesn't matter, so the duplicates are harmless. For **counting ways**, it does matter, as the last step explains: the two orders would be counted separately unless you structure the loops differently.

### Why greedy with a "largest coin" fails here

Greedy would take the 4 here and get it right. It only fails at 6. This is how greedy bugs hide: it works on many inputs and fails on a few. A test with many random inputs against the DP catches it:

```python
import random
for _ in range(10000):
    coins = sorted(random.sample(range(1, 10), random.randint(1, 4)))
    amount = random.randint(0, 30)
    if greedy_count(coins, amount) != coin_change(coins, amount):
        print("greedy fails for", coins, amount)
        break
```

For coins `[1, 3, 4]`, greedy fails at amounts 6 and 10, among others. (Many real coin systems, such as 1, 2, 5, 10, 20, 50, 100, are designed so that greedy works.)

### Trace table

```
 amount │ coin 1       │ coin 3       │ coin 4       │ dp[a]
────────┼──────────────┼──────────────┼──────────────┼──────
   3    │ 1 + dp[2] = 3│ 1 + dp[0] = 1│ doesn't fit  │  1
   4    │ 1 + dp[3] = 2│ 1 + dp[1] = 2│ 1 + dp[0] = 1│  1
```

### Reading the diagram

`dp` reads `0 1 2 1 1 ∞ ∞`. Cell 4 is found with blue cells at 3, 1 and 0. The coin **4** is tinted. **Every coin fits and the largest wins.** Predict `dp[5]`: compute the three candidates and name the smallest.

### What an interviewer will push on

*"How would you convince me greedy is wrong?"* "Give a counterexample: coins 1, 3, 4 and amount 6, where greedy gives 4+1+1 but 3+3 is better. For a stronger check, run both against random coin sets and compare."

> **New words**
> - **Counterexample:** a single input that shows a claim to be false.

### Check yourself

**1. What are the three candidates for `dp[4]`?**
2 (last coin 1), 2 (last coin 3) and 1 (last coin 4).

**2. At which amounts below 11 does greedy fail for coins 1, 3, 4?**
At 6 and 10.

## 6
### Amount 5

```
coin 1:  1 + dp[4] = 1 + 1 = 2
coin 3:  1 + dp[2] = 1 + 2 = 3
coin 4:  1 + dp[1] = 1 + 1 = 2
dp[5] = 2        (tie between coin 1 and coin 4; the first one found wins)
```

The caption: *"Try each coin as the **last** one: 1 → 2, 3 → 3, 4 → 2."*

```
amount:   0   1   2   3   4   5   6
dp:       0   1   2   1   1   2   ∞
```

The picture shows `dp[5] = 2` with blue cells at 4, 2 and 1, and the **1-coin** tinted (the first to reach 2).

### Ties

Two coins give 2: 4 + 1 and 1 + 4. The code uses `<`, so the first coin to achieve the minimum (the 1) is kept. The answer's **value** is the same either way; only the recovered coin set differs in order. If the problem needs a specific tie-break, state it.

### The coin 3 is not wasted

Notice the coin 3 gives 3, worse. It's tried and loses. DP never needs to guess in advance which coin is best: it tries them all and keeps the winner. That's why the algorithm is correct without any cleverness about the coins, and why the cost has the factor k (number of coins).

### The shape of the pattern

```
dp:  0  1  2  1  1  2  ?
amount 5 looked back at: 4, 2, 1
amount 6 will look back at: 5, 3, 2
```

Each amount looks back at `a − 1`, `a − 3`, `a − 4`. In a picture, each cell has up to three arrows pointing to earlier cells. The whole table is a **DAG** (a graph with directed edges and no cycles) on the amounts: edges from `a` to `a − c`. In fact, **coin change is a shortest-path problem**: the fewest coins is the fewest edges from amount `a` down to 0. BFS from 0 over "add a coin" moves also solves it, in the same O(amount × k):

```python
from collections import deque

def coin_change_bfs(coins, amount):
    if amount == 0:
        return 0
    seen = {0}
    q = deque([(0, 0)])
    while q:
        total, steps = q.popleft()
        for c in coins:
            nxt = total + c
            if nxt == amount:
                return steps + 1
            if nxt < amount and nxt not in seen:
                seen.add(nxt)
                q.append((nxt, steps + 1))
    return -1
```

DP and BFS are two lenses on the same structure. Mention this link if the interviewer asks "is there another way?"

### Trace table

```
 amount │ coin 1       │ coin 3       │ coin 4       │ dp[a]
────────┼──────────────┼──────────────┼──────────────┼──────
   4    │ 1 + dp[3] = 2│ 1 + dp[1] = 2│ 1 + dp[0] = 1│  1
   5    │ 1 + dp[4] = 2│ 1 + dp[2] = 3│ 1 + dp[1] = 2│  2
```

### Reading the diagram

`dp` reads `0 1 2 1 1 2 ∞`, with cell 5 tinted found and blue cells at 4, 2 and 1. The 1-coin is tinted. **There's a tie between two coins.** Predict `dp[6]`: the three candidates are `1 + dp[5]`, `1 + dp[3]` and `1 + dp[2]`. Which is smallest?

### What an interviewer will push on

*"Is there another way to see coin change?"* "As a shortest path: amounts are nodes, each coin is an edge from a to a + c, and the fewest coins is the shortest path from 0 to the target. BFS gives the same answer."

> **New words**
> - **Tie:** two options giving the same value.

### Check yourself

**1. Which coins tie for amount 5?**
The 1-coin (1 + dp[4]) and the 4-coin (1 + dp[1]), each giving 2.

**2. How is coin change a shortest-path problem?**
Amounts are nodes, coins are edges, and the fewest coins is the fewest edges from 0 to the target.

## 7
### Amount 6: the answer

```
coin 1:  1 + dp[5] = 1 + 2 = 3
coin 3:  1 + dp[3] = 1 + 1 = 2       ← best
coin 4:  1 + dp[2] = 1 + 2 = 3
dp[6] = 2
```

The caption: *"Try each coin as the **last** one: 1 → 3, 3 → 2, 4 → 3."*

```
amount:   0   1   2   3   4   5   6
dp:       0   1   2   1   1   2   2
```

The picture shows `dp[6] = 2` tinted found, with blue cells at 5, 3 and 2, and the **3-coin** tinted: the coin that beats greedy.

### The answer is 2: 3 + 3

`dp[6] = 1 + dp[3] = 1 + 1`. The last coin is a 3, and before it we made 3 with a single 3-coin. **Two coins, beating the greedy count of three.** The table found this without ever "deciding" to avoid the 4.

### Walking back to find the coins

```
amount 6: last coin 3  →  remaining 3
amount 3: last coin 3  →  remaining 0
coins: [3, 3]
```

### Complexity, done properly

```
table cells        amount + 1 = 7
per cell           up to k = 3 coin lookups
time               O(amount × k) = about 18 steps here
space              O(amount)
```

For real-world sizes (amount 10⁴, 12 coins) that's 120,000 steps, instant.

### A common mistake: initialising with 0 and using min

Initialising `dp = [0] * (amount + 1)` instead of infinity makes `min` always return 0 (nothing can beat it), and the answer is zero everywhere. The placeholder must be **bigger than any real answer**. Using `amount + 1` works too, as it exceeds the maximum possible count (all 1-coins):

```python
dp = [0] + [amount + 1] * amount
...
return dp[amount] if dp[amount] <= amount else -1
```

This avoids floating point infinity and mixed types, a style many prefer.

### Trace table

```
 amount │ coin 1       │ coin 3       │ coin 4       │ dp[a]
────────┼──────────────┼──────────────┼──────────────┼──────
   5    │ 1 + dp[4] = 2│ 1 + dp[2] = 3│ 1 + dp[1] = 2│  2
   6    │ 1 + dp[5] = 3│ 1 + dp[3] = 2│ 1 + dp[2] = 3│  2
```

### Reading the diagram

`dp` reads `0 1 2 1 1 2 2`, with cell 6 tinted found and blue cells at 5, 3 and 2. The **3-coin** is tinted. **The table beats greedy at exactly the amount we started with.** Compare the final array with the greedy counts for 1 to 6 and say which amounts greedy gets wrong.

### What an interviewer will push on

*"What should the array be initialised with, and why?"* "The base `dp[0] = 0` and a value larger than any real answer elsewhere, such as infinity or amount + 1, so `min` ignores unreached amounts. Initialising everything with 0 would make min return 0."

*"What is the time complexity?"* "O(amount × number of coins): one table cell per amount, each looking back once per coin. Space is O(amount)."

> **New words**
> - **Sentinel:** a special value, like infinity, marking "none yet".

### Check yourself

**1. What is `dp[6]` and which coins make it?**
2, from 3 + 3.

**2. Why is `amount + 1` a safe stand-in for infinity?**
No valid answer can use more than `amount` coins (all 1s), so `amount + 1` is bigger than any real count.

## 8
### Loop order decides what you count

The same coins and the same table, but a different *question*, change how you write the loops. This final step is about the three big variants. The caption: *"Coins outside, amounts inside counts **combinations**. Amounts outside counts **ordered** sequences. For 0/1 items, loop amounts downward so each is used once."*

The picture shows the final `answer` array `0 1 2 1 1 2 2` with cell 6 tinted found.

### Variant 1: how many ways to make the amount?

*"In how many ways can you make 6 from coins 1, 3, 4, where 1+3 and 3+1 count as the **same** way?"* That counts **combinations**. The standard loops put the **coins on the outside**:

```python
def ways_combinations(coins, amount):
    ways = [1] + [0] * amount
    for c in coins:                           # coins outside
        for a in range(c, amount + 1):        # amounts inside
            ways[a] += ways[a - c]
    return ways[amount]

ways_combinations([1, 3, 4], 6)     # 4
```

The four ways: `1+1+1+1+1+1`, `1+1+1+3`, `3+3`, `1+1+4`. Order is ignored because each coin type is processed in turn: all 1s are decided before any 3 is considered, so each multiset appears once.

### Variant 2: ordered sequences

*"How many **sequences** of coins add to 6, where 1+3 and 3+1 are different?"* (This is the "combination sum IV" problem, confusingly named.) Put the **amounts on the outside**:

```python
def ways_sequences(coins, amount):
    ways = [1] + [0] * amount
    for a in range(1, amount + 1):            # amounts outside
        for c in coins:                       # coins inside
            if c <= a:
                ways[a] += ways[a - c]
    return ways[amount]

ways_sequences([1, 3, 4], 6)        # 9
```

Now at each amount we consider **every coin as the last one**, so `1+3` (last coin 3) and `3+1` (last coin 1) are counted separately. More ways: 9 rather than 4.

The only difference between the two functions is which loop is outside. **That swap changes the question from "combinations" to "arrangements".** A very common source of wrong answers.

```
coins outside, amounts inside:   each coin type is "finished" before the next → combinations
amounts outside, coins inside:   every coin may be last at each amount        → sequences
```

### Variant 3: 0/1 knapsack, each item once

Now a different story: a thief (or a hiker) has a **bag with limited capacity** and a list of items, each with a **weight** and a **value**. Each item can be taken **at most once**. Maximise the total value without exceeding the capacity.

```
dp[w] = the best value achievable with total weight at most w
```

For each item in turn, update the table. Here the direction of the inner loop is the whole trick:

```python
def knapsack_01(weights, values, capacity):
    dp = [0] * (capacity + 1)
    for wt, val in zip(weights, values):
        for w in range(capacity, wt - 1, -1):     # DOWNWARD
            dp[w] = max(dp[w], dp[w - wt] + val)
    return dp[capacity]

knapsack_01([1, 3, 4], [15, 20, 30], 4)    # 35  (items 1 and 3)
```

Why **downward**? When we update `dp[w]`, it reads `dp[w − wt]` from a *smaller* weight. If we looped upward, `dp[w − wt]` might already include the **current item** (updated earlier in the same pass), so the item could be used twice. Looping downward means the smaller cells haven't been updated yet in this pass, so they still reflect "before this item". Each item is used at most once.

```
upward inner loop:    item can be reused   →  unbounded knapsack (like our coin change)
downward inner loop:  item used at most once →  0/1 knapsack
```

The coin change (unbounded) loops **upward**, which is exactly why a coin can be used again.

### A summary table of the family

| Problem | Items | Question | Loops |
|---|---|---|---|
| Coin change (fewest) | Unlimited | min coins | amounts up; try each coin |
| Coin change II | Unlimited | number of **combinations** | coins outside, amounts up |
| Combination sum IV | Unlimited | number of **sequences** | amounts outside, coins inside |
| 0/1 knapsack | Once each | max value | items outside, capacity **down** |
| Partition equal subset sum | Once each | can reach half the sum? | 0/1, with booleans |
| Target sum | Once each | ways to reach a signed total | 0/1, counting |
| Unbounded knapsack | Unlimited | max value | items outside, capacity up |

All of these are "choose items under a capacity". Identify: (1) can each item repeat? (2) what's asked: min, max, can, or count? (3) does order matter? Then write the loops.

### The whole answer, in one minute

> "Greedy fails for arbitrary coins, so I'd use DP. dp[a] is the fewest coins for amount a, with dp[0] = 0 and infinity elsewhere. For each amount from 1 up, I try each coin as the last one: dp[a] = 1 + min(dp[a − c]), skipping coins larger than a. The answer is dp[target], or −1 if it's still infinity. It's O(amount × coins) time and O(amount) space. For coins 1, 3, 4 and amount 6, the table is 0 1 2 1 1 2 2, so the answer is two coins, 3 + 3. Variants differ in the loops: for counting combinations I put coins in the outer loop, for ordered sequences the amount outer, and for 0/1 items I iterate capacity downwards so each item is used at most once."

### Reading the diagram

The picture shows only the final `answer` array, `0 1 2 1 1 2 2`, with the last cell tinted found. **The whole table is the answer to six questions at once**, one for each amount, and the last is the one we asked. Say what the entry at amount 4 means, and which loop direction would turn this into a 0/1 problem.

### What an interviewer will push on

*"How do you count the number of ways to make the amount, and why does the loop order matter?"* "I keep ways[0] = 1 and add ways[a − c] for each coin. With coins in the outer loop, each coin type is finished before the next, so each multiset is counted once: combinations. With amounts in the outer loop, every coin can be last at each amount, so different orders are counted separately: sequences."

*"Why does 0/1 knapsack loop capacity downward?"* "Updating dp[w] reads smaller capacities. Going downward means those cells still hold values from before the current item, so the item can't be used twice. An upward loop lets an item be reused, which gives the unbounded version."

*"How would you decide between DP and BFS for coin change?"* "Both are O(amount × coins). DP is a simple table; BFS treats amounts as nodes and finds the shortest path. I'd write DP, and mention BFS as an alternative view."

> **New words**
> - **Combination vs. sequence:** an unordered selection versus an ordered one.
> - **0/1 knapsack:** choosing items, each at most once, to maximise value within a capacity.
> - **Unbounded knapsack:** the same with unlimited copies of each item.
> - **Capacity:** the limit on total weight.

### Check yourself

**1. How many ways make 6 from coins 1, 3, 4 as combinations, and which are they?**
Four: 1×6, 1+1+1+3, 3+3 and 1+1+4.

**2. What single change turns unbounded knapsack into 0/1 knapsack?**
Loop the capacity downward in the inner loop, so each item can't be used again within its own pass.

**3. What does swapping the two loops in the counting problem do?**
It changes the count from combinations (unordered) to sequences (ordered), since every coin can then be the last one at each amount.
