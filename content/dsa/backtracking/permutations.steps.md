## 1
### Seating three guests in a row

You are hosting three friends, Asha, Ravi and Meena, for dinner in Chennai, and you have three chairs in a row. Who sits where? The seating **Asha, Ravi, Meena** is different from **Ravi, Asha, Meena**, because the order matters. Writing down every possible seating is the problem of **permutations**.

In the previous lesson, a bag of items had no order: `[1,2]` and `[2,1]` were the same bag. Here the order is the whole point. For our numbers `[1, 2, 3]`, the six permutations are:

```
[1,2,3]  [1,3,2]  [2,1,3]  [2,3,1]  [3,1,2]  [3,2,1]
```

### How many are there?

Fill the chairs one at a time:

```
chair 1:  3 choices (any of the three friends)
chair 2:  2 choices (anyone but the one already seated)
chair 3:  1 choice  (the one left)

3 × 2 × 1 = 6          written 3! and read "three factorial"
```

For n items, there are **n!** (n factorial) permutations: n × (n−1) × ... × 1. This grows ferociously:

```
n    n!
3    6
5    120
8    40,320
10   3,628,800
12   479,001,600
15   1,307,674,368,000
```

So permutation problems in interviews have small n, usually ≤ 8 or so. At n = 10 you are already producing millions of answers.

### What changes from subsets?

In subsets, we kept a `start` index so we only moved forward, never looking back. Here that restriction would be wrong: after choosing 2 first, the **1 is still allowed next** (to make `[2,1,3]`). So:

> **Any unused element may come next.** There is no `start` index. Instead we need to remember **which elements are already used**, with a `used` set (or a boolean array).

The caption puts it directly: *"Any unused element may come next, so there is no `start` index, just a `used` set."*

### The tree

Every node is a partial arrangement. The root is the empty seating. Each level adds one more person:

```
                         []
          ┌───────────────┼───────────────┐
         [1]             [2]             [3]
       ┌──┴──┐         ┌──┴──┐         ┌──┴──┐
    [1,2] [1,3]     [2,1] [2,3]     [3,1] [3,2]
      │     │         │     │         │     │
  [1,2,3][1,3,2]  [2,1,3][2,3,1]  [3,1,2][3,2,1]
```

Count the leaves: 3 × 2 × 1 = 6. The **leaves are the answers**: only a complete seating counts. (In subsets, every node was an answer; here only the nodes at depth n are.)

### The code

```python
def permutations(nums):
    result = []
    current = []
    used = [False] * len(nums)

    def backtrack():
        if len(current) == len(nums):          # a complete arrangement
            result.append(current[:])
            return
        for i in range(len(nums)):
            if used[i]:
                continue                       # already seated
            used[i] = True                     # choose
            current.append(nums[i])
            backtrack()                        # explore
            current.pop()                      # un-choose
            used[i] = False

    backtrack()
    return result

permutations([1, 2, 3])
# [[1,2,3], [1,3,2], [2,1,3], [2,3,1], [3,1,2], [3,2,1]]
```

Compare with the subsets code line by line:

```
subsets                              permutations
──────────────────────────────────   ────────────────────────────────────
record at every node                 record only when the bag is full
range(start, n)                      range(n), skipping used ones
recurse with i + 1                   recurse with nothing (no start)
undo: pop                            undo: pop AND clear the used flag
```

There are now **two** pieces of state to restore: the list and the `used` flags. Forgetting the second is the classic bug.

### The cost

```
leaves                n!
nodes (all depths)    n! · (1 + 1/1! + 1/2! + ...) ≈ e · n!      still O(n!)
copy per answer       n
time                  O(n · n!)
space                 O(n)   recursion depth, the list and the flags
```

### Reading the diagram

You see the array `1 2 3` and an empty stack titled `current`. There is **no `start` pointer**, unlike the subsets lesson, because any element is allowed. A second array titled `found` will collect completed arrangements as the search finds them. Before the next step, predict the first and the last permutation the code will produce.

### What an interviewer will push on

*"Generate all permutations of an array of distinct numbers."* "Backtracking with a used array: build the arrangement one position at a time, trying every unused element, recording a copy when the length reaches n, and undoing the choice and the used flag after each recursive call. It's O(n·n!)."

*"How does that differ from generating subsets?"* "Subsets use a start index to go only forward and record at every node. Permutations let any unused element come next, so they track used elements instead, and record only when the arrangement is complete."

> **New words**
> - **Permutation:** an arrangement of items in which order matters.
> - **Factorial (n!):** n × (n−1) × ... × 1, the number of permutations of n items.
> - **Used set:** the record of which elements are already in the current arrangement.

### Check yourself

**1. How many permutations does a list of 4 distinct items have?**
4! = 24.

**2. What state must permutations restore after each recursive call?**
Both the current list (pop) and the used flag for that element.

## 2
### The start: nothing chosen

We call `backtrack()` with everything empty.

```
current = []
used    = [F, F, F]
found   = []
```

The picture shows the array `1 2 3` with nothing dimmed, an empty `current` stack, and an empty `found` list. The caption: *"Pick any unused element."*

### The first decision

The loop at the root will try each index in turn:

```
i = 0  →  choose 1     (the whole subtree of arrangements starting with 1)
i = 1  →  choose 2     (those starting with 2)
i = 2  →  choose 3     (those starting with 3)
```

The first branch, starting with 1, will itself produce 2! = 2 arrangements: `[1,2,3]` and `[1,3,2]`. So the three top-level branches have two leaves each, 6 in all.

### The order we'll see

Because the loop tries indices in increasing order, the permutations come out in **lexicographic order** (dictionary order, as with numbers): `123, 132, 213, 231, 312, 321`. That's a nice property, and the lessons' `found` array will show exactly this sequence. It's true only when the input is sorted.

### Why this tree has no "start"

Think about `[2]`. What may come next? Both 1 and 3. In the subsets tree, `[2]` could only go on to `[2,3]`. Here, `[2]` goes to `[2,1]` and `[2,3]`. The set of allowed next elements is **everything not yet used**, which is why the `used` array exists.

```
allowed(next) = { i : used[i] is False }
```

### How `used` could be represented

| Representation | Check | Notes |
|---|---|---|
| Boolean list `used[i]` | O(1) | Most common, as above |
| A set of values | O(1) | Fails if there are duplicate values |
| A bitmask integer | O(1) | Compact: `used & (1 << i)` |
| Check `x in current` | O(n) | Simple, but each check is a scan |

For small n, `if nums[i] in current` is the shortest to type, and the extra O(n) per check barely matters next to n!. For clarity in interviews, the boolean list is the usual choice.

### Another way: swapping

A well-known alternative needs no `used` array: **swap** elements into position. For position `k`, swap each later element into `k`, recurse, and swap back:

```python
def permutations_swap(nums):
    result = []
    def backtrack(k):
        if k == len(nums):
            result.append(nums[:])
            return
        for i in range(k, len(nums)):
            nums[k], nums[i] = nums[i], nums[k]       # choose
            backtrack(k + 1)                          # explore
            nums[k], nums[i] = nums[i], nums[k]       # un-choose
    backtrack(0)
    return result
```

The first `k` positions are the "chosen" part and the rest are "still available". It uses no extra list and is slightly faster, but the output order is not lexicographic, and it's a little harder to explain. Know both; use the `used` version when order matters or clarity does.

### Trace table, to be filled step by step

```
 step │ action               │ current   │ used       │ found
──────┼──────────────────────┼───────────┼────────────┼───────
  2   │ the root             │ []        │ F F F      │ —
```

### Reading the diagram

All three numbers are plain, the stack `current` is empty, and `found` is empty. **No element has been used.** Predict which element the loop picks first, and what will change in the picture when it does.

### What an interviewer will push on

*"Can you generate permutations without a used array?"* "Yes, by swapping: for position k, swap each element from k onwards into place, recurse on k + 1, and swap back. The prefix is the chosen part, so no used array is needed."

> **New words**
> - **Lexicographic order:** dictionary order.
> - **Swap-based permutation:** generating arrangements by exchanging elements in place.

### Check yourself

**1. What are the allowed choices at the root?**
All three elements, since none is used.

**2. In which order does the used-array version produce results for a sorted input?**
Lexicographic order.

## 3
### Choose 1

The root's loop picks `i = 0`, the element **1**.

```
used[0] = True         used = [T, F, F]
current.append(1)      current = [1]
backtrack()            recurse
```

The picture shows the 1 **dimmed** (tone `dim`): it's used, and not available. The stack `current` shows `1`. The `found` list is still empty, since `[1]` is not a complete arrangement.

### Dim means "taken"

In this lesson's pictures, a dimmed number is one that's in use. You can read off what's still available by looking for the un-dimmed numbers: here 2 and 3. That's the `used` array, drawn.

### What the next call sees

Inside the new call, `len(current)` is 1, not 3, so it isn't complete. Its loop runs over all three indices:

```
i = 0:  used[0] is True  →  skip
i = 1:  free  →  choose 2
i = 2:  free  →  choose 3
```

It tries 2 first. Note that the loop **scans all n indices** each time, skipping the used ones, so each level costs O(n) even when few are free. That is why the total time is O(n · n!) at least; the n factor is fine.

### Counting what lies beneath

Below `[1]` there are two complete arrangements: `[1,2,3]` and `[1,3,2]`. In general, below a node at depth d, there are (n − d)! leaves. The numbers shrink fast:

```
depth 0 (root):   3! = 6 leaves below
depth 1:          2! = 2 leaves below each node
depth 2:          1! = 1 leaf below each node
depth 3:          the node is a leaf
```

### Duplicates in the input

If the input is `[1, 1, 2]`, the same arrangement shows up more than once (swapping the two 1s gives the same list). The standard fix, like in subsets:

1. **Sort** the input
2. In the loop, **skip** an element if it equals the previous one **and the previous one is not currently used** (that is, `nums[i] == nums[i-1] and not used[i-1]`)

```python
def permutations_unique(nums):
    nums.sort()
    result, current = [], []
    used = [False] * len(nums)
    def backtrack():
        if len(current) == len(nums):
            result.append(current[:])
            return
        for i in range(len(nums)):
            if used[i]:
                continue
            if i > 0 and nums[i] == nums[i - 1] and not used[i - 1]:
                continue                  # avoid the same arrangement twice
            used[i] = True
            current.append(nums[i])
            backtrack()
            current.pop()
            used[i] = False
    backtrack()
    return result

permutations_unique([1, 1, 2])
# [[1,1,2], [1,2,1], [2,1,1]]      3 results, not 6
```

The rule enforces that equal elements are always used **in order**: the second 1 can only be used after the first 1 is in. That forces one canonical ordering of the equal elements.

### Trace table

```
 step │ action               │ current   │ used       │ found
──────┼──────────────────────┼───────────┼────────────┼───────
  2   │ the root             │ []        │ F F F      │ —
  3   │ choose 1             │ [1]       │ T F F      │ —
```

### Reading the diagram

The number 1 is dimmed, and the stack `current` reads `1`. The `found` list is still empty. **Position 1 of the seating is filled.** Predict the next choice, and what the dimming will look like after it.

### What an interviewer will push on

*"Permutations II: the input has duplicates."* "Sort first. In the loop, skip an element if it equals the previous one and the previous one is unused, which forces equal values to be used in left-to-right order and so yields each distinct arrangement once."

*"How many leaves lie beneath a node at depth d?"* "(n − d)!, since the remaining n − d elements can be arranged in any order."

> **New words**
> - **Dimmed:** in the pictures, an element currently in use.

### Check yourself

**1. After choosing 1, which indices does the next call skip?**
Index 0, because `used[0]` is True.

**2. Why does Permutations II need the input sorted?**
So that equal values sit next to each other, letting the code compare each element with its predecessor.

## 4
### Choose 2: the arrangement is [1, 2]

Inside the call with `current = [1]`, the loop reaches `i = 1`, the element **2**.

```
used[1] = True         used = [T, T, F]
current.append(2)      current = [1, 2]
backtrack()
```

The picture shows 1 and 2 dimmed, `current` reading `1, 2`, and `found` still empty. Only 3 is free.

### One free element

With two of three seats filled, the next call has exactly one choice. Its loop scans:

```
i = 0: used  →  skip
i = 1: used  →  skip
i = 2: free  →  choose 3
```

There is no real decision: **the last seat is forced.** In a permutation tree, the last two levels have branching factors of 2 and then 1. A small optimisation: when only one element is left, you can append it directly without a loop. It's a minor gain, but it shows the structure: the number of real decisions is n − 1, not n.

### Pruning vs. no pruning

Notice this algorithm has **no failing branches**: every partial arrangement can be completed to a full one. There's nothing to prune. Compare this with the next lesson (N-Queens), where many partial placements are dead ends, and cutting them early is the whole game.

```
permutations:    every branch reaches a leaf    →  nothing to prune
N-Queens:        most branches die early        →  pruning is essential
```

When the output is "all arrangements", the work is at least the output size, and n! leaves it is. When the problem adds a **rule** ("no two neighbours adjacent", "the sum of each pair is a prime"), a partial arrangement can already break it, and you can stop going down right there.

### A rule-based example

*"Arrange the numbers 1 to n so that every two adjacent numbers sum to a perfect square."* (Squares: 4, 9, 16, ...) Add a check on choosing:

```python
def squareful(nums):
    ...
    for i in range(len(nums)):
        if used[i]:
            continue
        if current and not is_square(current[-1] + nums[i]):
            continue                        # prune: this neighbour fails the rule
        ...
```

A branch is abandoned the moment its newest neighbour breaks the rule, instead of finishing the arrangement and testing it. For n = 15 that can cut billions of leaves to a few thousand explored.

### Trace table

```
 step │ action               │ current   │ used       │ found
──────┼──────────────────────┼───────────┼────────────┼───────
  3   │ choose 1             │ [1]       │ T F F      │ —
  4   │ choose 2             │ [1, 2]    │ T T F      │ —
```

### Reading the diagram

Both 1 and 2 are dimmed, the stack reads `1, 2`, and only 3 is plain. **The third seat has only one candidate.** Predict what happens: what gets added, and what gets recorded in `found`.

### What an interviewer will push on

*"Where could you prune in a permutation search?"* "When a rule restricts arrangements, such as adjacent pairs that must satisfy a condition. I'd check the rule as I add each element and abandon the branch immediately if it fails. For plain permutations there's nothing to prune."

> **New words**
> - **Forced choice:** a step with only one option.
> - **Prune:** abandon a branch as soon as it can't lead to a valid answer.

### Check yourself

**1. How many unused elements remain after choosing 1 then 2?**
One: the element 3.

**2. Why is there no pruning in plain permutations?**
Every partial arrangement can be completed, so no branch ever fails.

## 5
### Choose 3: a complete arrangement [1, 2, 3]

The last element, **3**, is chosen. `current = [1, 2, 3]`, and `len(current) == len(nums)`.

```
used = [T, T, T]
current = [1, 2, 3]
→ the base case: record a copy and return
found = ['123']
```

The picture shows all three dimmed, the stack reading `1, 2, 3`, and `found` now holding `123`. The caption: *"A complete ordering: record it."*

### The base case

```python
if len(current) == len(nums):
    result.append(current[:])
    return
```

This is our first recorded answer, and it happens at a **leaf**, unlike the subsets lesson, where we recorded at every node. The `return` is important: without it, the code would carry on into the loop, find every element used, do nothing and fall out, which is harmless but wasteful. It's good habit to return right after recording.

### The copy again

`current[:]` copies the list. The same warning as before: `current` is edited in place for the rest of the search. If we stored `current` itself, then by the end, all six entries in the result would be the same empty list.

```python
result.append(current)       # BUG: six references to one list → six empty lists at the end
result.append(current[:])    # right: a snapshot
result.append(list(current)) # also right
```

### Unwinding

After recording, the function returns. Its caller (the frame that chose 3) un-chooses:

```
current.pop()          current = [1, 2]
used[2] = False        used = [T, T, F]
```

The caller's loop (for the third seat) has no more indices, so it ends and returns. The frame for seat 2 then un-chooses the 2:

```
current.pop()          current = [1]
used[1] = False        used = [T, F, F]
```

and its loop continues with `i = 2`: the element 3, giving `[1, 3]`. That's the next step.

### Partial work shared

Notice something efficient: `[1,2,3]` and `[1,3,2]` share the prefix `[1]`, and the code builds that prefix **once**. Rather than constructing each of the six arrangements from scratch, the tree shares prefixes. The cost of a leaf is therefore mostly the copy (O(n)), not rebuilding.

### Trace table

```
 step │ action               │ current   │ used       │ found
──────┼──────────────────────┼───────────┼────────────┼───────────
  4   │ choose 2             │ [1, 2]    │ T T F      │ —
  5   │ choose 3, a leaf     │ [1, 2, 3] │ T T T      │ 123
```

### Reading the diagram

All three numbers are dimmed, the stack reads `1, 2, 3`, and `found` holds one entry: `123`. **The first permutation is done.** Predict the path to the second: which two un-chooses happen, and which element does the search try next at the second seat?

### What an interviewer will push on

*"What happens if you append `current` instead of a copy?"* "Every result entry would be the same list object, which the search keeps modifying, so the final result would be six identical empty lists. A snapshot, `current[:]`, fixes it."

> **New words**
> - **Base case:** the condition where recursion stops and an answer is recorded.
> - **Shared prefix:** the common start of several arrangements, built once.

### Check yourself

**1. At which nodes does the permutation code record an answer?**
Only at leaves, when the length of `current` equals n.

**2. What does the caller do right after the leaf returns?**
It pops the last element and clears its used flag.

## 6
### Back up, choose 3 second: [1, 3]

After undoing the 3 and the 2, `current = [1]` and `used = [T, F, F]`. The loop for the second seat continues with `i = 2`: the element **3**.

```
used[2] = True         used = [T, F, T]
current.append(3)      current = [1, 3]
backtrack()
```

The picture shows 1 and 3 dimmed, the stack reading `1, 3`, and `found` still `123`.

### Seat 2 now holds 3

Seat 2 first tried 2 (giving `[1,2,3]`). Now it tries 3, giving `[1,3,?]`. **Only 2 is free for the last seat.** The next step records `[1,3,2]`.

### The loop picks up where it left off

Each frame's `for i in range(n)` loop retains its place while its child frames run. The frame for seat 2 had `i = 1` (element 2) when it recursed. After the child returned and we un-chose, it increments to `i = 2`. That is the mechanism: **the call stack stores the loop positions**, so we never need to remember by hand where we were.

### The un-choose must be exact

Between the leaf and this step, the state went:

```
[1,2,3] / TTT   →  pop, clear 3's flag  →  [1,2] / TTF
                →  pop, clear 2's flag  →  [1]   / TFF
                →  choose 3             →  [1,3] / TFT
```

At each moment, `used` matches the elements of `current` exactly. A **debugging assertion** that can save an hour:

```python
assert sum(used) == len(current)
```

Put it at the top of `backtrack`. If you forget to clear a flag, the assertion fails at once, near the cause.

### A thought on recursion depth

The recursion is n levels deep at most, so no stack-overflow worries for the small n that factorial growth permits. (By n = 12, there are 479 million permutations, so depth is never the constraint; time is.)

### Trace table

```
 step │ action               │ current   │ used       │ found
──────┼──────────────────────┼───────────┼────────────┼───────────
  5   │ choose 3, a leaf     │ [1, 2, 3] │ T T T      │ 123
  6   │ undo×2, choose 3     │ [1, 3]    │ T F T      │ 123
```

### Reading the diagram

The numbers 1 and 3 are dimmed, and 2 is plain. The stack reads `1, 3`. **The middle element is the only one free.** Predict the next arrangement and the line it adds to `found`.

### What an interviewer will push on

*"How do you debug a backtracking solution that returns wrong results?"* "I check the invariant that the shared state matches the path: for permutations, that the number of used flags equals the length of the current list. I also print the state on entering and leaving each call to spot a missing undo."

> **New words**
> - **Assertion:** a check in code that stops the program if a condition is false, to catch bugs early.

### Check yourself

**1. After undoing both choices, which seat does the loop advance and to which element?**
The second seat, from element 2 to element 3.

**2. What condition links `used` and `current`?**
The count of True flags equals the length of the current list.

## 7
### The second leaf: [1, 3, 2]

With `current = [1, 3]`, only element 2 is free. It's chosen, and the length reaches 3.

```
used = [T, T, T]
current = [1, 3, 2]
found = ['123', '132']
```

The picture shows all three dimmed, the stack reading `1, 3, 2`, and `found` holding two entries.

### Everything starting with 1 is finished

Both arrangements that begin with 1 are done: `123` and `132`. That's 2! = 2, as predicted. The frame for seat 1 will now pop the 1 and try its next index.

```
subtree of 1:   123, 132       (2 leaves)  ← done
subtree of 2:   ...            (2 leaves)
subtree of 3:   ...            (2 leaves)
```

One third of the work is done, and the pattern is clear. The next two top-level branches are mirror images, with different elements.

### The rhythm of backtracking

If you watch the stack `current`, it grows and shrinks like breathing:

```
[]  [1]  [1,2]  [1,2,3]  [1,2]  [1]  [1,3]  [1,3,2]  [1,3]  [1]  []  [2] ...
```

Each growth is a **choose**, each shrink an **un-choose**. A full run of permutations of 3 has 6 leaves. Depth 1 has 3 nodes, depth 2 has 6 and depth 3 has 6, so there are 15 nodes below the root, and therefore 15 pushes and 15 pops.

```
nodes below the root:   3 + 6 + 6 = 15
pushes:                 15
pops:                   15
```

### The "next permutation" alternative

There's an in-place algorithm that produces the permutations in order without recursion: **next permutation**. Given an arrangement, it computes the next one in lexicographic order:

1. Find the rightmost position `i` where `nums[i] < nums[i+1]`
2. Find the rightmost `j > i` with `nums[j] > nums[i]` and swap them
3. Reverse the part after `i`

Starting from the sorted array and repeating until no `i` exists enumerates all n! permutations in O(1) amortised space. It's a separate classic problem ("Next Permutation") and is worth practising; for "list them all", backtracking is easier to explain.

### Trace table

```
 step │ action               │ current   │ used       │ found
──────┼──────────────────────┼───────────┼────────────┼───────────────
  6   │ undo×2, choose 3     │ [1, 3]    │ T F T      │ 123
  7   │ choose 2, a leaf     │ [1, 3, 2] │ T T T      │ 123, 132
```

### Reading the diagram

All three numbers are dimmed, the stack reads `1, 3, 2`, and `found` has two entries. **Both permutations beginning with 1 are recorded.** Predict what the root's loop does next: which index, and what will be the next recorded arrangement?

### What an interviewer will push on

*"Is there a way to produce permutations without recursion?"* "Yes: the next-permutation algorithm. Starting from the sorted order, repeatedly find the rightmost ascent, swap with the next larger element to its right, and reverse the suffix. It steps through all n! in lexicographic order using O(1) extra space."

> **New words**
> - **Next permutation:** the next arrangement in dictionary order.
> - **Ascent:** a position where an element is smaller than the one after it.

### Check yourself

**1. How many permutations start with a given first element, for n = 3?**
2! = 2.

**2. How many tree nodes (excluding the root) does the permutation tree of 3 elements have?**
15: 3 at depth 1, 6 at depth 2 and 6 at depth 3.

## 8
### The root moves on: choose 2 first

The frame for seat 1 pops the 1 (clearing its flag), and its loop advances to `i = 1`, the element **2**.

```
used = [F, T, F]
current = [2]
```

The picture shows 2 dimmed and the stack reading `2`. `found` still holds `123, 132`.

### A fresh set of options

Now the available elements are **1 and 3**. Everything beneath `[2]` is a new subtree:

```
          [2]
         /   \
      [2,1]  [2,3]
        │      │
    [2,1,3]  [2,3,1]
```

Two leaves again: `213` and `231`. Notice that the element 1, which was a "first seat" before, is now free for later seats. That's the difference from subsets: 1 isn't gone forever.

### Symmetry

The tree beneath `[2]` has the same shape as the one beneath `[1]`, with different labels. In general, the subtrees under each top-level choice are structurally identical: each is a permutation tree of the remaining n − 1 elements. That suggests the recurrence for the number of leaves:

```
P(n) = n · P(n − 1),   P(0) = 1
P(3) = 3 · 2 · 1 = 6
```

That is the factorial definition, and it mirrors the code: n choices at the top, each followed by the same problem with one fewer element.

### Time per level, a closer look

At depth d the code is called `n · (n−1) · ... · (n−d+1)` times (once per partial arrangement of length d), and each call's loop scans n indices. Summing across depths:

```
depth 0:  1 call   × n scans
depth 1:  n calls  × n scans
depth 2:  n(n-1) calls × n scans
...
depth n:  n! calls × (base case, copy of n)
```

The last level dominates, giving O(n · n!). We can't go below n! since that's the number of answers, and n × n! is only a factor n above it.

### Trace table

```
 step │ action               │ current   │ used       │ found
──────┼──────────────────────┼───────────┼────────────┼───────────────
  7   │ choose 2, a leaf     │ [1, 3, 2] │ T T T      │ 123, 132
  8   │ undo all, choose 2   │ [2]       │ F T F      │ 123, 132
```

### Reading the diagram

Only 2 is dimmed; 1 and 3 are plain again. The stack reads `2`, and `found` is unchanged. **Element 1 is available again**, in contrast to the subsets lesson. Predict the next element tried at seat 2, and which arrangement it leads to.

### What an interviewer will push on

*"Give a recurrence for the number of permutations."* "P(n) = n · P(n − 1) with P(0) = 1: choose any of n elements for the first seat, then arrange the remaining n − 1. That gives n!."

> **New words**
> - **Recurrence:** a formula defining a count in terms of smaller cases.

### Check yourself

**1. After popping 1 and choosing 2, which elements are free?**
1 and 3.

**2. Why is the permutation tree under each first choice the same shape?**
Each is a permutation tree for the remaining n − 1 elements.

## 9
### Seat 2 tries 1: [2, 1]

Inside the call with `current = [2]`, the loop's first free index is `i = 0`, the element **1**.

```
used = [T, T, F]
current = [2, 1]
```

The picture shows 1 and 2 dimmed and the stack reading `2, 1`.

### Lexicographic order, visible

The loop tries index 0 before index 2, so under `[2]` the arrangement starting `[2,1,...]` comes before `[2,3,...]`. That's what keeps the final list in dictionary order:

```
123  132  213  231  312  321
```

Because indices are tried in increasing order and the input is sorted, each new arrangement is the next in dictionary order.

### What is different from the first branch

Here the order the elements go in is `2, 1`: **a smaller element after a larger one.** In the first branch (under 1), the elements were always ascending first. In terms of the "next permutation" idea, we've reached arrangements that contain a descent. Nothing special happens in the code, though: the same loop, the same skip of used indices. A good sign that the template is general.

### The count of calls so far

```
calls to backtrack():   1 (root) + 3 (seat 1) + ... 
```

Let's count the nodes visited up to now (steps 2-9): root; [1], [1,2], [1,2,3]; [1,3], [1,3,2]; [2]; [2,1]. That's 8 nodes entered. The whole tree has 1 + 15 = 16 nodes, so we're halfway.

### Using a set to remember what is free

For larger inputs (still small n), some people keep a list of **remaining** elements and pass slices:

```python
def permutations_slices(nums):
    if not nums:
        return [[]]
    result = []
    for i in range(len(nums)):
        rest = nums[:i] + nums[i+1:]
        for p in permutations_slices(rest):
            result.append([nums[i]] + p)
    return result
```

It's very short and readable, and builds new lists at each level (so there's no undo needed), at the cost of extra copying: O(n²) work per level. For interviews where n ≤ 8, it's acceptable, and a good way to show the recursive structure ("pick the first element, permute the rest"). The shared-state backtracking version is the one that scales better and generalises to pruning.

### Trace table

```
 step │ action               │ current   │ used       │ found
──────┼──────────────────────┼───────────┼────────────┼───────────────
  8   │ undo all, choose 2   │ [2]       │ F T F      │ 123, 132
  9   │ choose 1             │ [2, 1]    │ T T F      │ 123, 132
```

### Reading the diagram

Both 1 and 2 are dimmed, with 3 plain. The stack reads `2, 1`. **Only the element 3 is free.** Predict the arrangement that comes next and the new entry in `found`.

### What an interviewer will push on

*"Write permutations recursively without a shared mutable list."* "Pick each element as the head and recursively permute the rest, prepending the head to every result. It's simple but copies lists at each level, so it's slower than backtracking with shared state, though the output is the same."

> **New words**
> - **Descent:** a position where an element is larger than the one after it.

### Check yourself

**1. Why is `[2,1,...]` produced before `[2,3,...]`?**
The loop tries indices in increasing order, and 1 comes before 3.

**2. What is the trade-off of the slicing version?**
It's simpler but copies lists at each level, so it does more work than the shared-state version.

## 10
### The third leaf: [2, 1, 3]

With `current = [2, 1]`, the only free element is 3.

```
used = [T, T, T]
current = [2, 1, 3]
found = ['123', '132', '213']
```

The picture shows all three dimmed, the stack reading `2, 1, 3`, and `found` with three entries.

### Half the answers

Three of six are done. A neat check on progress: after finishing all leaves under `[1]` (2) and the first leaf under `[2]`, the count is 3. The remaining three are `231`, `312` and `321`.

### Duplicates in the *result*, a quick test

A useful self-test for any permutation generator: **the results must be distinct and n! in number.** In Python:

```python
res = permutations([1, 2, 3])
assert len(res) == 6
assert len({tuple(p) for p in res}) == 6          # all different
assert all(sorted(p) == [1, 2, 3] for p in res)   # each uses every element once
```

Three lines to catch a missing undo, a missing copy or a repeated branch. A **property test** like this beats writing the six expected lists by hand, and scales to any n.

### Where permutations show up

| Problem | Note |
|---|---|
| Permutations, Permutations II | The basic form, and with duplicates |
| Next Permutation | The iterative, in-place cousin |
| Permutation in String | A sliding-window problem, not enumeration |
| Letter Case Permutation | Each letter: lower or upper |
| Permutation Sequence | The kth permutation, by factorial arithmetic: don't enumerate |
| Beautiful Arrangement | Permutations with a rule: prune hard |
| Travelling salesman (small n) | Permutations of cities, with pruning, or DP over bitmasks |

The **kth permutation** problem deserves a mention. Rather than generating all n!, you can work out the kth directly: with n = 4, k = 9 (zero-based 8): the first element is index `8 // 3! = 1` of the sorted list, then the remainder `8 % 3! = 2`, and so on. It's O(n²) rather than O(n!), a good example of "don't enumerate if you can compute".

### Trace table

```
 step │ action               │ current   │ used       │ found
──────┼──────────────────────┼───────────┼────────────┼──────────────────
  9   │ choose 1             │ [2, 1]    │ T T F      │ 123, 132
 10   │ choose 3, a leaf     │ [2, 1, 3] │ T T T      │ 123, 132, 213
```

### Reading the diagram

All numbers are dimmed, the stack reads `2, 1, 3`, and `found` has three entries: `123`, `132`, `213`. **Half of the permutations exist.** Predict the next two arrangements and in which order they will be recorded.

### What an interviewer will push on

*"Find the kth permutation of 1..n."* "Don't enumerate. At each position, divide k − 1 by the factorial of the remaining count to find which remaining element goes there, and take the remainder for the next position. That's O(n²)."

*"How would you test your permutation generator?"* "Check the result has n! entries, that they're all distinct, and that each is a rearrangement of the input. That catches missing copies, missing undos and repeated branches."

> **New words**
> - **Property test:** a test of general properties of the output instead of specific expected values.

### Check yourself

**1. How many permutations have been found after this step?**
Three.

**2. How does the kth permutation avoid enumeration?**
It computes each position by dividing by factorials, picking the remaining element at that index.

## 11
### Seat 2 tries 3: [2, 3]

The frame for seat 2 undoes the 3 and the 1, then its loop continues to the element **3**.

```
used = [F, T, T]
current = [2, 3]
```

The picture shows 2 and 3 dimmed, the stack reading `2, 3`, and `found` unchanged with three entries.

### One free element again

With `[2, 3]` chosen, only 1 remains. The next leaf is `[2, 3, 1]`.

### A note on the amount of undoing

Moving from the leaf `[2,1,3]` to the node `[2,3]` took: pop 3, pop 1, push 3. Moving between neighbouring nodes always costs some pops and pushes, depending on how far up the shared prefix lies. Averaged across the whole tree, each node costs O(1) pushes/pops amortised, because the tree has a number of edges equal to its nodes minus one, and each edge is traversed down once and up once.

```
edges traversed: 2 per edge (down and up)
total moves:     2 × (nodes − 1)      →  amortised O(1) per node
```

### Memory and generators

For n = 10, the full result list would hold 3.6 million lists of 10 numbers: hundreds of megabytes. If the problem only asks you to **process** each permutation (test it, count it, find the best), don't store them all. Use a **generator**:

```python
def permutations_gen(nums):
    current = []
    used = [False] * len(nums)
    def backtrack():
        if len(current) == len(nums):
            yield current[:]
            return
        for i in range(len(nums)):
            if used[i]:
                continue
            used[i] = True
            current.append(nums[i])
            yield from backtrack()
            current.pop()
            used[i] = False
    yield from backtrack()

best = max(permutations_gen(items), key=score)
```

It produces one permutation at a time and holds O(n) memory. The standard library's `itertools.permutations` does this, in C, which is the right choice in real code; in an interview, you're expected to write the backtracking yourself.

### Trace table

```
 step │ action               │ current   │ used       │ found
──────┼──────────────────────┼───────────┼────────────┼──────────────────
 10   │ choose 3, a leaf     │ [2, 1, 3] │ T T T      │ 123, 132, 213
 11   │ undo×2, choose 3     │ [2, 3]    │ F T T      │ 123, 132, 213
```

### Reading the diagram

2 and 3 are dimmed, with 1 plain. The stack reads `2, 3`. **The first element is free for the last seat.** Predict the arrangement that will be recorded next.

### What an interviewer will push on

*"The result list would be huge. What do you do?"* "If I only need to process each permutation, I'd yield them one at a time from a generator, so memory stays O(n) instead of O(n·n!). In production I'd use `itertools.permutations`."

> **New words**
> - **Generator:** a function that produces results one at a time with `yield` instead of building a full list.

### Check yourself

**1. Why is the amortised cost of moving between nodes O(1)?**
Each tree edge is traversed once downward and once upward, so total moves are about twice the number of nodes.

**2. How do you avoid holding all permutations in memory?**
Use a generator that yields each one as it's completed.

## 12
### The remaining leaves: [2,3,1], then 3 first

The next steps follow the same pattern. The picture for this step shows the arrangement **[2, 3, 1]** completed, with all three dimmed and `found` holding four entries: `123, 132, 213, 231`. The caption again: *"A complete ordering: record it."*

### The rest of the run

After `[2,3,1]`, the frame for seat 1 pops the 2 and advances to the element 3. Under `[3]`:

```
[3,1] → [3,1,2]       found: 312
[3,2] → [3,2,1]       found: 321
```

The final `found` list:

```
123  132  213  231  312  321      six arrangements, in dictionary order
```

### The full complexity story

```
answers                 n! = 6
time                    O(n · n!)       the loop scans n indices at each of the n! leaves' ancestors, plus a copy of n per leaf
extra space             O(n)            recursion depth, current, used  (not counting the output)
output space            O(n · n!)
```

For n = 8: 40,320 permutations × 8 = 322,560 numbers in the output. For n = 10: 36 million. So this is how far enumeration goes in practice.

### Subsets, combinations and permutations side by side

| | Subsets | Combinations (k) | Permutations |
|---|---|---|---|
| Order matters? | No | No | **Yes** |
| Items per answer | any | exactly k | all n |
| Count | 2ⁿ | C(n, k) | n! |
| Loop range | `start..n` | `start..n` | `0..n` (skip used) |
| Recurse with | `i + 1` | `i + 1` | nothing (or `used`) |
| Record when | every node | length == k | length == n |
| State to undo | the list | the list | the list **and** `used` |

Learn the **table**, not three separate programs: one template with three small switches.

### Typical pitfalls

| Pitfall | Effect |
|---|---|
| `result.append(current)` with no copy | Every result is the same (empty) list |
| Forgetting `used[i] = False` | Only the first permutation is found |
| Using `start` in a permutation loop | Misses arrangements like `[2,1,3]` |
| Using `i + 1` where the choice is repeatable | Misses repeated picks (combination sum) |
| Duplicates not handled | Repeated results when the input has equal values |
| Enumerating when a formula exists | A timeout (kth permutation, counting) |

### The whole answer, in one minute

> "Permutations are arrangements where order matters, so there are n! of them. I'd use backtracking with a shared current list and a used array. At each position I try every unused element, mark it used, append it, recurse, then pop it and clear the flag. When the list has n elements, I record a copy. There's no start index, since any unused element can come next, and nothing to prune unless the problem adds a rule, in which case I'd check it as I add each element and abandon the branch early. Time is O(n·n!), space O(n) beyond the output. For duplicates I'd sort and skip an element equal to its unused predecessor, and for the kth permutation I'd compute it with factorials instead of enumerating."

### Reading the diagram

All three numbers are dimmed, the stack reads `2, 3, 1`, and `found` holds four entries. **Four of the six arrangements exist; the last two begin with 3.** Say what the final `found` array will contain, in order, and how many pushes the search made in total.

### What an interviewer will push on

*"What is the time complexity of generating all permutations?"* "O(n·n!): there are n! leaves, each needs an O(n) copy, and the internal work is of the same order. The space beyond the output is O(n)."

*"Compare subsets, combinations and permutations."* "All use the choose-explore-un-choose template. Subsets record at every node and use a start index to go forward only. Combinations do the same but record at size k. Permutations drop the start index, track used elements, and record only at full length."

> **New words**
> - **Template:** a reusable code skeleton adapted to many problems.

### Check yourself

**1. What are the six permutations of [1,2,3], in the order our code produces them?**
123, 132, 213, 231, 312, 321.

**2. Which single change turns the combinations code into the permutations code?**
Remove the start index so any unused element may be chosen, and track which elements are used (restoring that on undo).

**3. When should you not enumerate permutations at all?**
When the question asks for a count or the kth one, which can be computed with factorial arithmetic, or when n is large.
