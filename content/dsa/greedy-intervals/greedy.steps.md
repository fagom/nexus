## 1
### Hopping across stepping stones

A row of stepping stones crosses a stream near a village in Kerala. The stones are numbered from 0, and on each stone someone has painted a number: **the longest jump you may make from that stone.** Not exactly that many stones, but *up to* that many. Our row is:

```
stone:    0  1  2  3  4  5  6
painted:  2  3  1  1  4  0  1
```

You start on stone 0. **Can you reach the last stone, number 6?** (This is the well-known "Jump Game" problem.)

From stone 0 you may jump 1 or 2 stones ahead. From stone 1 you may jump 1, 2 or 3. And so on. Notice stone 5 has a **0**: if you land there you're stuck. The question is whether there's a safe way across, avoiding traps.

### The slow way: try every path

One approach is to try all the routes. From stone 0, branch into stones 1 and 2. From each, branch again. The number of routes can multiply with every stone, so for a long row this is exponential, or at best O(n²) with a DP that asks, for each stone, "can I reach the end from here?" We can do much better.

### The greedy idea: just track the farthest reach

Instead of tracing paths, keep **one number**:

```
farthest = the furthest stone you could possibly have reached so far
```

Walk along the stones from left to right. At each stone `i` that you can actually reach (that is, `i ≤ farthest`), update:

```
farthest = max(farthest, i + painted[i])
```

If at any moment you are standing at a stone **beyond** `farthest`, you can't have got there, and the answer is "no". If `farthest` reaches or passes the last stone, the answer is "yes".

The caption says it: *"Each value is the longest jump from there. Instead of trying paths, track the **farthest reachable index**."*

### The code

```python
def can_jump(nums):
    farthest = 0
    for i, jump in enumerate(nums):
        if i > farthest:
            return False                   # a gap we can't cross
        farthest = max(farthest, i + jump)
        if farthest >= len(nums) - 1:
            return True
    return True

can_jump([2, 3, 1, 1, 4, 0, 1])      # True
can_jump([3, 2, 1, 0, 4])            # False  (everything leads to the 0)
```

Seven lines, one pass, **O(n) time and O(1) space**. No table, no recursion.

### What "greedy" means

A **greedy algorithm** makes the best-looking choice at each step and **never looks back or reconsiders**. Here, "best-looking" is "reach as far as possible". There are problems where this works beautifully (this one, activity selection, merging intervals, Huffman coding, Dijkstra) and problems where it fails badly (coin change with odd coins, knapsack). The skill is **knowing when it's safe**. The last step explains the test: an **exchange argument**, or the "no information is lost" argument used here.

```
greedy:  one pass, a few variables, very fast
DP:      a table of sub-answers, slower, but always correct for the same problems
```

When you can't prove greedy is safe, use DP.

### Why the farthest-reach idea is compact

The set of stones you can reach is **always a solid block from 0 up to `farthest`**, with no holes. Why? If you can reach stone 5, you can reach everything before it that's within a single jump... more precisely, if you could jump from some earlier stone `p` to stone 5, you could also jump from `p` to any stone between `p` and 5, since a jump may be shorter. So the reachable set is an unbroken range `[0, farthest]`. That's why one number summarises it completely. The last step turns this into a proof.

### Reading the diagram

The array `2 3 1 1 4 0 1` is shown with the painted numbers. There are no pointers yet. **We'll slide a pointer `i` along the stones, and a second pointer `far` that marks the farthest reachable stone.** Before the next step, work out by hand: from stone 0 with painted number 2, how far can you reach?

### What an interviewer will push on

*"Can you reach the end?"* "Yes, with a greedy scan. I keep the farthest reachable index. For each index I can reach, I update it to the larger of itself and i + nums[i]. If I ever stand at an index beyond the farthest, I return False; if the farthest covers the last index, I return True. It's O(n) time and O(1) space."

*"Why is that better than DP?"* "The DP would store, for each stone, whether the end is reachable, taking O(n) space and up to O(n²) time. The reachable stones always form one contiguous block, so a single number is enough."

> **New words**
> - **Greedy algorithm:** one that picks the locally best option at each step without reconsidering.
> - **Farthest reachable index:** the largest position you could have got to so far.
> - **Contiguous:** forming one unbroken block, with no gaps.
> - **Jump game:** the problem of reaching the last index with bounded jumps.

### Check yourself

**1. With `[3, 2, 1, 0, 4]`, why is the answer False?**
Every route lands on index 3, which holds 0, so you can never get past it to index 4.

**2. What is the one number the greedy method tracks?**
The farthest index reachable so far.

## 2
### i = 0: the first stone

We stand on stone 0, which holds a **2**.

```
farthest = max(0, 0 + 2) = 2
```

The caption: *"From 0 you can reach 2."* The picture shows the pointer `i` at index 0 (tinted active), the pointer `far` at index 2, and a **window** covering indices 0 to 2: the stones we can currently reach.

```
stone:      0   1   2   3   4   5   6
painted:    2   3   1   1   4   0   1
            ▲
            i
            [─────────]
            window: reachable = 0 .. 2
```

### The window is the reachable set

The shaded window from 0 to 2 says: *"stones 0, 1 and 2 can all be reached."* Stone 0 is where we are. Stone 1 is one jump of length 1 away, and stone 2 is one jump of length 2 away. Both are reachable. This window is what we mean by "a solid block".

### Why a short jump from 0 to 2 also covers 1

From stone 0, a jump of *at most* 2 can land on stone 1 or stone 2. Landing on 1 is a legal move (we chose to jump less than the maximum). So every stone up to the farthest is reachable, not only the farthest. If the rules demanded jumping **exactly** the painted number, the argument would break and we'd need a different method (a BFS or DP). That's a good clarifying question to ask: *"Is it up to that many, or exactly?"*

### Looking ahead

We haven't looked at stones 1 and 2 yet, but they are in the window, so each might extend it further. As the pointer `i` walks through the window, we'll update `farthest` from each stone's own reach. The scan continues until `i` passes the end of the window (fail) or the window covers the last stone (success).

### Trace table

```
 i │ painted │ reach = i + painted │ farthest after │ window
───┼─────────┼─────────────────────┼────────────────┼────────
 0 │    2    │         2           │       2        │ 0..2
```

### Reading the diagram

The pointer `i` is on index 0 (tinted active), and `far` is at index 2. The shaded window spans indices 0 to 2. **Three stones are reachable.** Predict the next step: stone 1 holds 3. How far can it reach, and will that extend the window?

### What an interviewer will push on

*"What if the rule is to jump exactly the painted number?"* "Then the reachable set isn't a contiguous block, so tracking one number isn't enough. I'd use BFS or DP over indices, marking which stones are reachable."

> **New words**
> - **Window (here):** the range of stones currently known to be reachable.

### Check yourself

**1. After stone 0, what is `farthest`?**
2.

**2. Why are stones 1 and 2 both reachable from stone 0?**
A jump may be shorter than the maximum, so any landing within 2 stones is allowed.

## 3
### i = 1: a bigger reach

Stone 1 holds **3**. It's inside the window (1 ≤ 2), so we can stand on it.

```
reach from stone 1 = 1 + 3 = 4
farthest = max(2, 4) = 4
```

The caption: *"From 1 you can reach 4."* The picture shows the pointer `i` at index 1 and `far` at index 4, with the window now spanning 0 to 4.

```
stone:      0   1   2   3   4   5   6
painted:    2   3   1   1   4   0   1
                ▲
                i
            [─────────────────]
            window: 0 .. 4
```

### The window grows

Looking from stone 1, we can jump up to 3, landing on stone 4. So the window stretches from 0..2 to 0..4. **Stones 3 and 4 have just become reachable**, by going through stone 1. We have not decided to jump yet; we only noted that it's possible.

### A path exists, even if we don't record it

One real route so far: `0 → 1 → 4`. The greedy method doesn't keep the route, only the extent. If the problem asked for **the minimum number of jumps** (the sequel, "Jump Game II"), we'd also count how many "windows" we need to pass through. Here, we only need a yes or no.

### The minimum-jumps variant, as a taste

```python
def min_jumps(nums):
    jumps = 0
    current_end = 0           # the farthest reachable with `jumps` jumps
    farthest = 0
    for i in range(len(nums) - 1):
        farthest = max(farthest, i + nums[i])
        if i == current_end:  # we've used up the current jump's range
            jumps += 1
            current_end = farthest
    return jumps

min_jumps([2, 3, 1, 1, 4])    # 2   (0 → 1 → 4)
```

This is BFS in disguise: each "window" is one level of the BFS, and the number of levels is the number of jumps. It runs in O(n) as well, and is a classic follow-up.

### Trace table

```
 i │ painted │ reach = i + painted │ farthest after │ window
───┼─────────┼─────────────────────┼────────────────┼────────
 0 │    2    │         2           │       2        │ 0..2
 1 │    3    │         4           │       4        │ 0..4
```

### Reading the diagram

The pointer `i` is on index 1, `far` has jumped to index 4, and the window now covers 0 to 4. **The window grew by two stones.** Predict stone 2, which holds 1: where can it reach, and will it grow the window further?

### What an interviewer will push on

*"Jump Game II: the minimum number of jumps."* "A greedy scan in the style of BFS: keep the end of the range reachable with the current number of jumps and the farthest reachable overall. When the scan reaches the end of the current range, count a jump and extend the range to the farthest. It's O(n)."

> **New words**
> - **Level (BFS):** all positions reachable with the same number of jumps.

### Check yourself

**1. How far does stone 1 reach and why does the window grow?**
It reaches 1 + 3 = 4, which is beyond the old farthest of 2.

**2. How is the minimum-jumps solution related to BFS?**
Each range of positions reachable with k jumps is a BFS level, and the answer is the number of levels needed.

## 4
### i = 2: no improvement

Stone 2 holds **1**. It's in the window (2 ≤ 4).

```
reach from stone 2 = 2 + 1 = 3
farthest = max(4, 3) = 4          (unchanged)
```

The caption: *"From 2 you can reach 3."* The picture shows `i` at index 2 and `far` still at 4, the window still 0 to 4.

### Nothing gained

Stone 2 can reach stone 3, which is **already inside the window**. So it adds nothing new. The scan **keeps going**, because we can't know without looking whether stone 3 or 4 might have a larger reach.

### Why we don't stop or backtrack

A tempting but wrong thought: "the 1 on stone 2 is a poor stone, so go back and take another route." The greedy method has no need: all reachable stones remain available as stepping points, and the scan will visit each in turn. The `max` simply ignores stones that don't improve the reach. **A weak stone costs nothing**, since nothing forces us to land on it.

### The trace is a simple, repeated rule

```
for each stone i inside the window:
    farthest = max(farthest, i + painted[i])
```

Some stones push the edge outward, others don't. At the end, `farthest` is the best of all of them.

### What if we reach a zero?

Suppose stone 5 had a 0 and nothing before it reached past stone 5. Then `farthest` would stay at 5, and when `i` moved to 6, `i > farthest` would be true: the loop returns False. The failing example `[3, 2, 1, 0, 4]` goes:

```
i = 0: farthest = 3
i = 1: farthest = max(3, 3) = 3
i = 2: farthest = max(3, 3) = 3
i = 3: farthest = max(3, 3) = 3      (painted 0: no gain)
i = 4: 4 > 3  →  False
```

Every stone's reach is stuck at index 3. The only way past a zero is to jump over it from an earlier stone, and none could.

### Trace table

```
 i │ painted │ reach = i + painted │ farthest after │ window
───┼─────────┼─────────────────────┼────────────────┼────────
 1 │    3    │         4           │       4        │ 0..4
 2 │    1    │         3           │       4        │ 0..4
```

### Reading the diagram

The pointer `i` is on index 2, and `far` stays at index 4. The window hasn't changed. **The stone's own reach (index 3) is inside the window already.** Predict the next stone, index 3, which holds 1 as well. Will it reach beyond 4?

### What an interviewer will push on

*"What happens when you hit a zero?"* "A zero stone adds nothing to the reach. If no earlier stone's reach extends past it, the farthest index stays at the zero, and when the scan moves beyond it, `i > farthest` fails and I return False."

> **New words**
> - **Dead end (here):** a stone from which no further progress is possible.

### Check yourself

**1. Why does stone 2 not change `farthest`?**
Its reach, 3, is already inside the window ending at 4.

**2. In `[3, 2, 1, 0, 4]`, what is `farthest` when `i` reaches 4?**
3, so `i > farthest` and the answer is False.

## 5
### i = 3: still 4

Stone 3 holds **1**.

```
reach from stone 3 = 3 + 1 = 4
farthest = max(4, 4) = 4          (unchanged)
```

The caption: *"From 3 you can reach 4."* The picture shows `i` at index 3 and `far` at 4.

### The edge of the window

Stone 3 reaches stone 4, exactly the current edge, so it ties. The window remains 0 to 4. We are now at the far end of what we know we can reach. The next stone, 4, is the **last in the window**. If its reach doesn't extend the window, the scan would end and fail at stone 5.

```
 i = 4 is the last stone we can stand on.
 If painted[4] were 0, then farthest stays 4, and at i = 5:  5 > 4 → False.
```

It's a nail-biting moment: everything depends on stone 4's value.

### Skipping the details: is a stone with 4 really the one?

Stone 4 holds **4**: a large number. From stone 4 you can jump up to 4 stones: well beyond the end of the row (stone 6 is only 2 away). So the next step settles everything.

### A different view: this is interval merging

Each stone `i` contributes an interval `[i, i + painted[i]]`: the stones you can jump to from there. The question "can I get to the end?" asks whether these intervals, taken together, **cover** every point from 0 to the end without a gap:

```
stone 0:  [0, 2]
stone 1:  [1, 4]
stone 2:  [2, 3]
stone 3:  [3, 4]
stone 4:  [4, 8]
stone 5:  [5, 5]
stone 6:  [6, 7]
```

Merging overlapping intervals (the next lesson) from left to right gives `[0, 8]`, which includes 6. The greedy scan is exactly that merge, done on the fly. This connection is a nice insight to share: **jump game is interval coverage.**

### Trace table

```
 i │ painted │ reach = i + painted │ farthest after │ window
───┼─────────┼─────────────────────┼────────────────┼────────
 2 │    1    │         3           │       4        │ 0..4
 3 │    1    │         4           │       4        │ 0..4
```

### Reading the diagram

The pointer `i` is on index 3, `far` is still at index 4, and the window covers 0 to 4. **We have just one more stone to stand on before the window ends.** Predict stone 4's effect, given that it holds a 4.

### What an interviewer will push on

*"Is there a different way to see this problem?"* "Each stone gives an interval of positions it can reach. The end is reachable if these intervals, chained from index 0, leave no gap before the last index, which is the same as merging intervals left to right."

> **New words**
> - **Coverage:** whether a collection of intervals leaves no gap over a range.

### Check yourself

**1. What is `farthest` after stone 3 and why?**
Still 4, since stone 3 reaches exactly 4.

**2. What does the scan do if stone 4 holds a 0?**
`farthest` stays at 4, and at stone 5 the check `i > farthest` returns False.

## 6
### i = 4: the end is within reach

Stone 4 holds **4**.

```
reach from stone 4 = 4 + 4 = 8
farthest = max(4, 8) = 8
```

The caption: *"The end is within reach."* The picture shows `i` at index 4 and `far` at index 6, the last stone: the picture caps the pointer at the end of the row, even though the arithmetic gives 8. The window spans 0 to 6, the whole row.

```
stone:      0   1   2   3   4   5   6
painted:    2   3   1   1   4   0   1
                            ▲
                            i
            [─────────────────────────]
            window: 0 .. 6  (reach 8, capped at the last stone)
```

### 8 is beyond the end

The reach of 8 overshoots the last index (6). That's fine: **a jump is "up to" the painted number**, so we can jump a shorter distance and land exactly on stone 6. The test is `farthest >= last index`, not `==`. The code returns `True` as soon as this holds:

```python
if farthest >= len(nums) - 1:
    return True
```

### The path

One real path: `0 → 1 → 4 → 6`. Jump 1 from stone 0 to stone 1 (allowed, since 1 ≤ 2); jump 3 from stone 1 to stone 4; jump 2 from stone 4 to stone 6 (allowed, since 2 ≤ 4). Notice we **skip the dangerous stone 5** (with its 0) by jumping over it.

The greedy algorithm tells us the path exists without finding it. If we need the path, keep the index that gave each new `farthest`:

```python
def jump_path(nums):
    n = len(nums)
    farthest, best_from = 0, [0] * n
    for i in range(n):
        if i > farthest:
            return None
        if i + nums[i] > farthest:
            farthest = i + nums[i]
            best_from[min(farthest, n - 1)] = i
        if farthest >= n - 1:
            break
    # follow back-pointers from the last index (details omitted: store prev when extending)
```

For interviews, stating the idea ("remember which stone extended the reach, then follow those back") is enough.

### Trace table

```
 i │ painted │ reach = i + painted │ farthest after │ window
───┼─────────┼─────────────────────┼────────────────┼────────
 3 │    1    │         4           │       4        │ 0..4
 4 │    4    │         8           │       8 (≥ 6)  │ the whole row
```

### Reading the diagram

The pointer `i` is on index 4, tinted active, and the window now covers every stone to the end (0 to 6). **The last stone is inside the reachable block, so the answer is yes.** Say which path the greedy scan implies, and which stone it jumps over to avoid the zero.

### What an interviewer will push on

*"Why `>=` and not `==` when checking the last index?"* "A jump may be shorter than the painted maximum, so reaching beyond the last stone means I can land exactly on it. Any farthest at or past the last index is enough."

> **New words**
> - **Overshoot:** a reach beyond the end, which still counts as success when jumps can be shorter.

### Check yourself

**1. What is the farthest reach after stone 4, and what does it mean?**
8, beyond the last index 6, so the end is reachable.

**2. Which route reaches the end?**
0 → 1 → 4 → 6.

## 7
### Why greedy is allowed here

The final picture shows the whole array with the window covering all of it, 0 to 6. The caption: *"Every index up to `farthest` is reachable, so nothing is lost by remembering only that number. When you can't argue that, use DP."*

### The proof, in three sentences

1. The set of reachable stones is always a contiguous block `[0, farthest]`: if a stone is reachable, so is every earlier stone within its jump, and so on by induction
2. A single number therefore describes the whole set exactly: **no information is lost** by discarding the individual paths
3. Moving `i` forward through the block and taking the max of `i + nums[i]` finds every stone any reachable stone can add

So the one number `farthest` is a **complete summary** of what matters. When a summary is complete, a greedy scan with just that summary is correct.

### The general test: the exchange argument

Many greedy proofs use an **exchange argument**: *"Suppose an optimal solution doesn't make the greedy choice. Show you can swap its first choice for the greedy one without making it worse."* Therefore, some optimal solution makes the greedy choice, and by repeating, greedy is optimal. For jump game the reasoning above is simpler. For **activity selection** (next lesson), the exchange argument goes: "any schedule can swap its first meeting for the one ending earliest without losing any later meeting, since the earliest-ending one leaves the most room."

### When greedy does not work

| Problem | Why greedy fails | Use |
|---|---|---|
| Coin change with 1, 3, 4 | The biggest coin can block the best combination | DP |
| 0/1 knapsack | Taking the best value-per-weight item can waste capacity | DP |
| Longest path in a graph with a cycle | Locally good steps can lead to dead ends | Search |
| Edit distance | The cheapest next edit doesn't give the cheapest total | DP |
| Fractional knapsack (items can be split) | Greedy **does** work: take the best ratio first | Greedy |

The difference between 0/1 and fractional knapsack is the classic illustration: when items can be split, taking the best ratio first never wastes space; when they can't, a leftover gap can ruin the choice.

### A checklist before using greedy

1. **Can you describe the whole state with a small summary?** (here: `farthest`)
2. **Does one local choice dominate the alternatives?** (here: reaching farther is never worse)
3. **Can you give a short proof or exchange argument, or at least a counterexample search?** If not sure, brute-force small cases and compare with a DP
4. If still unsure, **use DP**: it is always safe, and greedy is the optimisation

### The whole answer, in one minute

> "Instead of exploring paths, I track the farthest index reachable so far. I scan left to right: if the current index is beyond the farthest, I can't have got here, so I return False; otherwise I update the farthest to the larger of itself and i + nums[i], and return True once it covers the last index. Greedy is safe because the reachable set is always a contiguous block from zero, so one number summarises it with no loss. That gives O(n) time and O(1) space, against O(n²) for a DP over positions. If the rule were an exact jump length, the block would have gaps and I'd use DP or BFS. For the minimum number of jumps, the same scan works in BFS layers."

### Reading the diagram

The whole array `2 3 1 1 4 0 1` is shown with a window over every index from 0 to 6. **The reachable block covers the entire row.** Say which single number the algorithm remembered the whole time, and why remembering the individual paths would have added nothing.

### What an interviewer will push on

*"How do you know when a greedy approach is valid?"* "I look for a small summary that captures everything relevant, and a local choice that dominates the alternatives, then justify it with an exchange argument: any optimal solution can be changed to include the greedy choice without getting worse. If I can't argue that, I use DP or test greedy against brute force on small inputs."

*"Give an example where greedy fails."* "Coin change with coins 1, 3 and 4 for amount 6: taking the biggest coin gives 4 + 1 + 1, three coins, but 3 + 3 is two."

*"Fractional versus 0/1 knapsack?"* "With fractional items, taking the best value-per-weight ratio first is optimal because no capacity is wasted. With whole items, a leftover gap can make that greedy choice suboptimal, so I need DP."

> **New words**
> - **Exchange argument:** a proof that an optimal solution can be changed to use the greedy choice without becoming worse.
> - **Induction:** proving a statement for every case by proving the first and showing each follows from the previous.
> - **Fractional knapsack:** knapsack where items may be split.

### Check yourself

**1. Why does one number, `farthest`, capture everything about reachability?**
The reachable stones always form an unbroken block from 0 to `farthest`, so nothing else needs remembering.

**2. What does an exchange argument show?**
That some optimal solution makes the greedy choice, so greedy loses nothing.

**3. Why does fractional knapsack allow greedy but 0/1 doesn't?**
Splitting items means no capacity is ever wasted, while whole items can leave a gap that a different choice would have filled.
