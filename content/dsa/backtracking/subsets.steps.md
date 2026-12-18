## 1
### Packing for a trip: every item is in or out

You are packing a small bag for a weekend trip from Hyderabad to Hampi. You have three things on the bed: a **book**, a **camera** and a **torch**. Which combinations could you pack? You could take nothing. You could take only the book. Only the camera. Book and camera. And so on. Writing down every possible bag is the problem this lesson solves.

For each item you make one yes-or-no decision: **in the bag, or out.** Three items, two choices each:

```
2 × 2 × 2 = 8 possible bags
```

In maths each possible bag is called a **subset** of the three items, and the complete list of all of them is the **power set**. Our example uses the numbers `[1, 2, 3]` in place of the book, camera and torch. The eight subsets are:

```
[]   [1]   [2]   [3]   [1,2]   [1,3]   [2,3]   [1,2,3]
```

Notice that `[]`, the empty bag, counts. And order does not matter: `[1,2]` and `[2,1]` are the same bag, so we list it once.

### Why is this a "backtracking" problem?

We want a method that works for any number of items, not just three. Writing eight lines by hand is fine, but a list of 20 items has over a million subsets. We need a systematic procedure that never misses one and never lists one twice.

**Backtracking** is that procedure. It is a way of exploring a tree of decisions by trial and undo. The recipe has three beats, repeated over and over:

```
1. CHOOSE   make one decision (put this item in the bag)
2. EXPLORE  keep deciding from there (recurse)
3. UN-CHOOSE  take that decision back (remove the item) and try the next option
```

The third beat is what gives the technique its name. After exploring everything that follows from one choice, we **back up** to the point where we made it, undo it, and try something else. Think of a person walking through a maze with a ball of thread: when they hit a dead end they wind the thread back to the last fork and try another path.

### The two slightly different ways to see the tree

There are two common ways to draw the decisions:

- **In/out per item.** For item 1: in or out. For item 2: in or out. For item 3: in or out. The tree has 2³ = 8 leaves, each a complete bag
- **Pick the next item.** Start with an empty bag. At each step, choose **which later item to add next**. Every node of the tree is itself a valid bag

Our lesson uses the second one, because it fits a short and elegant piece of code. The caption says: *"Backtracking walks a decision tree: choose, explore, then undo the choice."* In this tree, **each node is one subset**, so we write down (record) the current bag at every node, not just at the leaves.

### The code

```python
def subsets(nums):
    result = []
    current = []

    def backtrack(start):
        result.append(current[:])          # record the current bag (a copy!)
        for i in range(start, len(nums)):
            current.append(nums[i])        # 1. choose
            backtrack(i + 1)               # 2. explore
            current.pop()                  # 3. un-choose

    backtrack(0)
    return result

subsets([1, 2, 3])
# [[], [1], [1,2], [1,2,3], [1,3], [2], [2,3], [3]]
```

Read it slowly, because every backtracking problem in this module is a variation on it.

- `current` is the bag we are building. It is shared by all the recursive calls and edited in place
- `start` says **which items are still allowed**: only those at index `start` or later. That is how we avoid listing `[1,2]` and `[2,1]` both. Once you have moved past an item, you may never go back and add it
- `result.append(current[:])` records a **copy** of the bag. The `[:]` is vital: without it, we would store the same list object many times, and as `current` keeps changing, all the stored entries would change along with it, ending up as empty lists at the end
- The loop is the "pick the next item" decision: for each allowed item, choose it, explore, un-choose

### The two arrays in the picture

The picture shows the input `[1, 2, 3]` as an array, and beside it a **stack** called *current*, currently empty. The stack is the bag we are building: pushing is "choose", popping is "un-choose". That is exactly how the code behaves (`append` and `pop` on a list act as a stack).

### How big is the answer?

```
number of subsets          2ⁿ
average size of a subset   about n / 2
time (copying each out)    O(n · 2ⁿ)
extra space (the stack)    O(n)         the recursion depth, not counting the output
```

For n = 20 that is a million subsets and tens of millions of operations: fine. For n = 40 it's a trillion subsets, hopeless. So subsets problems always have small n in an interview, often n ≤ 15 or so. If you see n up to 10⁵, it is not a subsets problem.

### Reading the diagram

You see the array `1 2 3` and, to its right, an empty stack titled `current`. Nothing is chosen yet. **The empty stack is the first subset**: the empty bag, which the next step records. Before moving on, predict what the first three recorded subsets will be, in the order the code above produces them.

### What an interviewer will push on

*"Generate all subsets of an array."* "Backtracking over a start index: record the current subset at every node, then for each later element, add it, recurse from the next index, and remove it. There are 2ⁿ subsets, so it is O(n·2ⁿ) time including copying."

*"Why copy the list when you record it?"* "`current` is one list that is mutated throughout. Storing a reference would make every recorded entry change as the search continues. Storing `current[:]` takes a snapshot."

> **New words**
> - **Subset:** a selection of some (possibly none or all) of the items, order ignored.
> - **Power set:** the set of all subsets.
> - **Backtracking:** exploring a tree of choices by choosing, exploring, and undoing.
> - **Decision tree:** a tree where each branch is one choice.
> - **Choose / explore / un-choose:** the three beats of the backtracking template.

### Check yourself

**1. How many subsets does a list of 4 distinct items have?**
2⁴ = 16, including the empty one and the full one.

**2. What does the `start` parameter prevent?**
Listing the same bag in different orders, since once an item is passed, it can never be added later.

## 2
### Record the empty bag

We call `backtrack(0)`. The very first thing it does is **record** the current bag. The current bag is empty.

```
current = []
result  = [ [] ]
```

### What the picture shows

Three arrays and a stack:

```
input:     1  2  3          with a pointer "start" at index 0
current:   (empty stack)
subsets:   [ [] ]
```

The caption: *"Each node of the tree is one subset."* The root of the decision tree is the empty bag, and we wrote it down immediately, before choosing anything.

### The tree being walked

Here is the whole decision tree for `[1, 2, 3]`, which the next eight steps walk through:

```
                       []
            ┌──────────┼──────────┐
           [1]        [2]        [3]
         ┌──┴──┐       │
      [1,2] [1,3]    [2,3]
        │
    [1,2,3]
```

Each box is a subset, and each is recorded exactly once, at the moment the search arrives at it. Children of a node add one **later** item (by index) to its bag: `[1]` can grow into `[1,2]` and `[1,3]` but never `[1,0]`-style earlier items. This is what `start` enforces.

### Why a node's children are "later items only"

Consider `[1]`. Its children are the bags `[1,2]` and `[1,3]`: items after 1. Consider `[2]`. Its only child is `[2,3]`. Notice `[2,1]` is never generated, and that is right because it is the same bag as `[1,2]`. So every distinct bag appears exactly **once** in the tree, and the tree has exactly 2ⁿ nodes. Count them: `[]`, 3 singles, 3 pairs, 1 triple = 8. ✓

The start index at the root is 0, so all three items are allowed. In the picture, the pointer `start` sits on index 0 (the item 1).

### A trace table to keep as we go

We will fill this table in, one row per step:

```
 step │ action                    │ current    │ recorded so far
──────┼───────────────────────────┼────────────┼─────────────────────
  2   │ arrive at the root        │ []         │ []
```

### Where the pointer lives

The `start` pointer in the picture points to the first item the **next** choice may use. At the root it is 0. After choosing item `nums[i]`, the recursive call gets `i + 1`, so the pointer moves past it. In the picture of the next step you will see `start` move to index 1.

### Reading the diagram

The array `1 2 3` has a pointer marked `start` over the first element. The `current` stack is empty, and the `subsets` array has one entry: `[]`. **We are at the root of the tree and have recorded it.** Predict which subset the next step records, and what `start` will be then.

### What an interviewer will push on

*"Does the empty set count?"* "Yes: it's a subset of every set, so it's one of the 2ⁿ results. Recording at every node of the tree, including the root, includes it naturally."

> **New words**
> - **Root of the tree:** the starting node, here the empty bag.
> - **Pointer / start index:** the position from which later choices may be drawn.

### Check yourself

**1. What is recorded first, and why?**
The empty subset, because the code records the current bag on entering the function before choosing anything.

**2. How many nodes does the full tree have for 3 items?**
Eight, one per subset.

## 3
### Choose 1, record [1]

The loop at the root starts with `i = 0`, the item **1**.

```
choose:    current.append(1)       current = [1]
explore:   backtrack(1)            start becomes 1
```

The first thing the new call does is record:

```
result = [ [], [1] ]
```

The picture shows item 1 tinted *found* (chosen), the `start` pointer now over index 1, `current` holding `1`, and `subsets` with two entries.

### Where recursion is now

The call stack of the program:

```
backtrack(0)     paused in its loop at i = 0   (has chosen 1)
  backtrack(1)   just recorded [1], about to loop from index 1
```

Each paused frame remembers its loop variable. This matters a great deal: **when we return into backtrack(0), its loop will carry on with i = 1**, trying item 2 as the first choice. That's how the other branches get visited without any explicit bookkeeping.

### Reading the code line by line, with the state

```python
def backtrack(start):                  # start = 1
    result.append(current[:])          # records [1]
    for i in range(start, len(nums)):  # i = 1, 2
        current.append(nums[i])
        backtrack(i + 1)
        current.pop()
```

At this point `backtrack(1)` is about to start its loop with `i = 1`, which is item 2. It will make `current = [1, 2]`, the next step.

### Why this ordering of the output?

The result so far is `[], [1]`. The recording happens **on the way in** (before the loop), so a bag is recorded before any of its extensions. This is called **pre-order**: parent before children. The final list reads, in order:

```
[], [1], [1,2], [1,2,3], [1,3], [2], [2,3], [3]
```

That's a depth-first walk of the tree: `[]`, down to `[1]`, down to `[1,2]`, down to `[1,2,3]`, back up, over to `[1,3]`, back up to the top, over to `[2]`, and so on. A different order (for example, sorted by size) would need a different method, but the contents are the same.

### Common mistake: recording at the leaves only

Many beginners record only when `start == len(nums)`, as if the leaves were the answers. For **permutations** that is right (a complete arrangement is a leaf). For **subsets**, every node is an answer, because a bag is valid at any size. Recording only at the leaves would give just `[1,2,3]`, `[1,3]`, `[2,3]`, `[3]` and miss the others.

### Trace table

```
 step │ action                    │ current    │ recorded so far
──────┼───────────────────────────┼────────────┼─────────────────────
  2   │ arrive at the root        │ []         │ []
  3   │ choose 1                  │ [1]        │ [], [1]
```

### Reading the diagram

Item 1 is tinted found. The `start` pointer has moved to index 1, so item 2 and item 3 are the ones still allowed. The stack `current` shows `1`, and `subsets` shows two entries. **The choose beat has happened, and we recorded the new node.** Predict the next choice from here, and whether anything gets undone yet.

### What an interviewer will push on

*"Where in the function do you record the answer, and why there?"* "At the top, before the loop, because in a subsets problem every partial selection is itself a valid answer. For permutations, I'd record only when the selection is complete."

> **New words**
> - **Pre-order:** handling a node before its children.
> - **Call stack:** the record of paused function calls, which remembers where each is in its loop.

### Check yourself

**1. After choosing 1, what is `start` for the recursive call?**
1: the index after item 1, so only items 2 and 3 are allowed next.

**2. Why is each frame's loop variable important?**
When the recursion returns, the paused frame resumes its loop at the next value, which is how sibling branches are visited.

## 4
### Choose 2, record [1, 2]

We are inside `backtrack(1)`, with `current = [1]`. Its loop starts at `i = 1`, the item **2**.

```
choose:    current.append(2)       current = [1, 2]
explore:   backtrack(2)            start becomes 2
record:    result = [ [], [1], [1,2] ]
```

The picture shows items 1 and 2 tinted found, the pointer over index 2, `current` holding `1, 2`, and three subsets recorded.

### The depth

The recursion is now two levels deep (beyond the root):

```
backtrack(0)     chose 1   (loop at i = 0)
  backtrack(1)   chose 2   (loop at i = 1)
    backtrack(2) recording [1, 2]; loop will start at index 2
```

The depth equals the size of the current bag. The deepest the recursion ever goes is n (when every item is chosen), and that gives the O(n) extra space.

### Reading the stack as the bag

At any moment, the stack titled `current` shows exactly the choices made along the path from the root: `1` then `2`. **The path from the root to a node is the bag.** This is why the stack picture is such a good way to follow backtracking: it is a live view of the path.

### Why we go "deeper first"

At the root we could have recorded all three singletons first and then the pairs (a breadth-first order, by size). Backtracking instead goes **depth-first**: it follows one path all the way to the end before trying another. The reasons:

- **Memory.** Depth-first needs only the current path (n items). Breadth-first would need to hold a whole level, up to C(n, n/2) bags at once, which grows exponentially
- **The undo trick.** Because we use **one** shared `current` list, we can only be on one path at a time. Un-choosing is a cheap `pop()`
- **Simplicity.** The recursion handles the bookkeeping for us

The cost is that the output order is depth-first. If a problem needs the subsets sorted by size, sort afterwards (or do iterative-deepening: one pass per size).

### An alternative: the iterative doubling method

A neat non-recursive way to get the same eight bags: start with `[[]]`, and for each item, **copy every existing bag and add the item to the copy**:

```python
def subsets_iter(nums):
    result = [[]]
    for x in nums:
        result += [bag + [x] for bag in result]
    return result

# after 1:   [], [1]
# after 2:   [], [1], [2], [1,2]
# after 3:   [], [1], [2], [1,2], [3], [1,3], [2,3], [1,2,3]
```

Each item doubles the list: the "in/out" view of the tree. It is shorter, and handy to know. The backtracking template is still the one to master, because it extends to problems with constraints (combination sum, duplicates, pruning), where the doubling method has no place to put a rule.

### Trace table

```
 step │ action                    │ current    │ recorded so far
──────┼───────────────────────────┼────────────┼─────────────────────
  2   │ arrive at the root        │ []         │ []
  3   │ choose 1                  │ [1]        │ [], [1]
  4   │ choose 2                  │ [1, 2]     │ [], [1], [1,2]
```

### Reading the diagram

Items 1 and 2 are tinted found, the `start` pointer sits over item 3, and `current` reads `1, 2`. Three subsets have been recorded. **The path from the root has two decisions in it.** Predict the next move: only item 3 is allowed. What gets recorded, and then what happens when that node has nothing further to add?

### What an interviewer will push on

*"Why is backtracking depth-first, and what does that buy you?"* "It keeps only one path in memory, O(n), and lets me use a single shared list, undone with a cheap pop. Breadth-first would need to hold whole levels, which grow exponentially."

*"Is there a non-recursive way to generate subsets?"* "Yes: start with the empty list of bags and, for each item, append a copy of every existing bag with the item added, doubling the list each time. It's O(n·2ⁿ) too, but it can't easily express constraints, which is why backtracking is the general tool."

> **New words**
> - **Depth-first:** following one path to its end before trying alternatives.
> - **Iterative doubling:** building subsets by copying and extending the existing list for each item.

### Check yourself

**1. What does the stack titled `current` represent at any instant?**
The path of choices from the root to the current node, which is the current bag.

**2. Why is depth-first backtracking memory-friendly?**
It holds only the current path, at most n items, rather than a whole level of the tree.

## 5
### Choose 3, record [1, 2, 3]

Inside `backtrack(2)`, with `current = [1, 2]`. The loop starts at `i = 2`, the item **3**.

```
choose:    current.append(3)       current = [1, 2, 3]
explore:   backtrack(3)            start becomes 3
record:    result = [ [], [1], [1,2], [1,2,3] ]
```

The picture shows all three items tinted found, **no** `start` pointer (it has run off the end of the array), `current` holding `1, 2, 3`, and four subsets recorded.

### A leaf

`backtrack(3)` has `start = 3 = len(nums)`. Its loop is `for i in range(3, 3)`, which is **empty**. So it records `[1, 2, 3]` and has nothing to explore: it returns straight away. This is a **leaf**, the end of a branch.

```
backtrack(3):
    record [1, 2, 3]
    for i in range(3, 3):   # nothing
    return
```

The base case is hidden in the loop. There is no explicit `if start == len(nums): return`. When `start` reaches the end, the loop simply doesn't run. That's an elegant property of the template, and one reason to prefer it.

### What happens next: backing up

Control returns to `backtrack(2)`, which is paused just after the call. Now comes the third beat, **un-choose**:

```python
for i in range(start, len(nums)):
    current.append(nums[i])
    backtrack(i + 1)          # ← returns here
    current.pop()             # ← removes the 3:  current = [1, 2]
```

`current.pop()` removes the 3, so `current` is `[1, 2]` again. The loop in `backtrack(2)` then continues with `i = 3`, but `range(2, 3)` has no more items, so it ends, and `backtrack(2)` returns to `backtrack(1)`. Then `backtrack(1)` pops the 2, making `current = [1]`, and tries `i = 2` (the item 3). That is the next step.

### Why un-choose is essential

Imagine we forgot the `pop()`. After finishing `[1, 2, 3]`, `current` would still be `[1, 2, 3]`. Then going to item 3 from `[1]` would give `[1, 2, 3, 3]`. The un-choose restores the state exactly as it was before the choose, so that **each branch starts from the same clean state as its siblings**. This invariant is the heart of backtracking:

> **Whatever you change before the recursive call, you must restore after it.**

This applies to anything you mutate: a list you append to, a set you add to, a counter you increment, a cell you mark visited. Bugs in backtracking are nearly always a missing or misplaced undo.

### Trace table

```
 step │ action                    │ current    │ recorded so far
──────┼───────────────────────────┼────────────┼───────────────────────────
  3   │ choose 1                  │ [1]        │ [], [1]
  4   │ choose 2                  │ [1, 2]     │ [], [1], [1,2]
  5   │ choose 3 (a leaf)         │ [1, 2, 3]  │ [], [1], [1,2], [1,2,3]
```

### Reading the diagram

All three items are tinted found, there is no `start` pointer, and the stack holds `1, 2, 3`. **This is the first leaf of the tree**: nothing is left to add. Predict what the code does next: which un-choose, which item gets popped, and which new branch it opens when it returns to the frame that chose 1.

### What an interviewer will push on

*"Where is the base case of your subsets recursion?"* "It's implicit: when `start` equals the length, the loop range is empty, so the function records the subset and returns. There's no separate base-case check."

*"Why is the pop necessary?"* "It restores the shared state so the next sibling branch starts clean. Without it, choices would accumulate across branches."

> **New words**
> - **Leaf:** a node of the tree with nothing further to explore.
> - **Invariant:** a condition that stays true, here that state is restored after each recursive call.

### Check yourself

**1. Why does `backtrack(3)` do nothing after recording?**
`start` equals the length, so `range(3, 3)` is empty and the loop body never runs.

**2. What rule must hold for anything you mutate before the recursive call?**
You must restore it after the call, so siblings see the same state.

## 6
### Back up, choose 3 after 1: record [1, 3]

We have un-chosen 3 and then un-chosen 2. Back in `backtrack(1)` (where `current = [1]`), its loop moves on to `i = 2`, the item **3**.

```
current = [1]                      after the two pops
choose:    current.append(3)       current = [1, 3]
explore:   backtrack(3)
record:    result = [ [], [1], [1,2], [1,2,3], [1,3] ]
```

The picture shows items 1 and 3 tinted found and item 2 plain (not in the bag), with no pointer, `current` reading `1, 3`, and five subsets recorded.

### What got skipped, and why that is right

The bag is `[1, 3]`, and item 2 is **left out**. This is a case the doubling method also generates, and it's the "out" side of the in/out decision for item 2. In the backtracking tree it appears as a **sibling** of `[1, 2]`: both are children of `[1]`.

```
                [1]
              /     \
          [1,2]     [1,3]
             │
         [1,2,3]
```

From `[1]`, the loop tried item 2 first (and everything beneath it), then item 3. Each child is a distinct way to extend `[1]`.

### The state after un-choosing

Let's trace the pops carefully, because this is where confusion lives:

```
current = [1, 2, 3]   →  pop (returning from backtrack(3))   →  [1, 2]
current = [1, 2]      →  pop (the loop of backtrack(2) ends,
                              returns to backtrack(1), which pops its 2) →  [1]
current = [1]         →  loop continues with i = 2: append 3          →  [1, 3]
```

At every moment, `current` equals the path from the root to wherever the search is. When it climbs back, the path shortens by popping; when it descends, it grows by pushing.

### Walking the whole tree: a count of work

```
nodes visited:   8     (one per subset)
appends:         7     (one per non-root node)
pops:            7
copies made:     8     (one snapshot per node, each O(size))
```

Each non-root node is entered once and left once. The total work is dominated by the copying, which is why the time is O(n·2ⁿ) rather than O(2ⁿ).

### Trace table

```
 step │ action                    │ current    │ recorded so far
──────┼───────────────────────────┼────────────┼────────────────────────────────
  5   │ choose 3 (a leaf)         │ [1, 2, 3]  │ [], [1], [1,2], [1,2,3]
  6   │ undo 3, undo 2, choose 3  │ [1, 3]     │ ... , [1,3]
```

### Reading the diagram

Items 1 and 3 are tinted found, and item 2 is plain. The stack reads `1, 3`. Five subsets are recorded, the newest being `[1, 3]`. **Everything beneath `[1]` has now been explored.** Predict what happens next: the frame that chose 1 has finished its loop. What does it do, and what will `current` look like afterwards?

### What an interviewer will push on

*"Walk me through what happens between recording [1,2,3] and recording [1,3]."* "Returning from the leaf, the frame that chose 3 pops it, giving [1,2]. That frame's loop ends, so it returns, and the frame that chose 2 pops it, giving [1]. That frame's loop continues to the next item, 3, appends it giving [1,3] and recurses, which records it."

> **New words**
> - **Sibling:** another child of the same parent node in the tree.
> - **Snapshot:** a copy of the current state at one moment.

### Check yourself

**1. What is `current` immediately after both pops, before choosing 3?**
`[1]`.

**2. Why is the time O(n·2ⁿ) and not O(2ⁿ)?**
There are 2ⁿ nodes, and each records a copy of a bag of size up to n.

## 7
### Back to the root, choose 2: record [2]

`backtrack(1)` has finished its loop (it tried items 2 and 3). It returns to `backtrack(0)`, which un-chooses the 1: `current = []`. The root's loop now moves to `i = 1`, the item **2**.

```
choose:    current.append(2)       current = [2]
explore:   backtrack(2)            start becomes 2
record:    result = [ [], [1], [1,2], [1,2,3], [1,3], [2] ]
```

The picture shows only item 2 tinted found, the `start` pointer over index 2, `current` reading `2`, and six subsets recorded.

### 1 is gone from now on

Every bag from here on is built from items **2 and 3 only**. We have already produced every bag that includes item 1: `[1]`, `[1,2]`, `[1,2,3]`, `[1,3]`. That is exactly half of the answers (4 of 8), and the other half, the ones without 1, are all that remain: `[]` (already recorded), `[2]`, `[2,3]`, `[3]`.

```
bags with 1:     [1]  [1,2]  [1,2,3]  [1,3]        4 (the whole left subtree)
bags without 1:  []   [2]  [2,3]  [3]              4
```

This halving is the "in/out" structure again: **the first item is either in (everything we did first) or out (everything now).** Each of the two halves is a smaller subsets problem on the remaining items: the same problem with n − 1 items. That's the recursive structure.

### Why no `[2, 1]`?

Because the start index is now 2, item 1 (index 0) is no longer available. A bag containing 1 and 2 was already recorded as `[1, 2]`. Without the `start` index, we'd produce duplicates such as `[2,1]` and `[3,1]`; the result would be the permutations as well, with n! times too much. **The start index is what makes the result sets rather than sequences.** In the next lesson, dropping it is exactly what gives permutations.

### Handling duplicates in the input

What if the input is `[1, 2, 2]`? Then `[1, 2]` appears twice (using either 2), and we'd list duplicates. The standard fix has two parts:

1. **Sort** the input so equal items sit together
2. **Skip an item if it equals the previous item and the previous one wasn't chosen at this level**

```python
def subsets_with_dup(nums):
    nums.sort()
    result, current = [], []
    def backtrack(start):
        result.append(current[:])
        for i in range(start, len(nums)):
            if i > start and nums[i] == nums[i - 1]:
                continue                          # skip a repeat at this level
            current.append(nums[i])
            backtrack(i + 1)
            current.pop()
    backtrack(0)
    return result

subsets_with_dup([1, 2, 2])
# [[], [1], [1,2], [1,2,2], [2], [2,2]]
```

The condition `i > start` is the subtle part: it says "not the first choice at this level". Within one loop, once we've tried the first 2 (and everything beneath it), trying the second 2 as a sibling would produce the same bags again, so skip it. But the second 2 can still be chosen **deeper**, after the first 2 (that's `[2,2]`), because there `i == start`.

### Trace table

```
 step │ action                    │ current    │ recorded so far
──────┼───────────────────────────┼────────────┼────────────────────────────────
  6   │ undo 3, undo 2, choose 3  │ [1, 3]     │ ... , [1,3]
  7   │ undo 1, choose 2          │ [2]        │ ... , [2]
```

### Reading the diagram

Only item 2 is tinted found, the `start` pointer is over item 3, and the stack holds `2`. Six subsets are recorded. **The whole branch beginning with 1 is done.** Predict the two bags that remain in the `[2]` branch's subtree and in the `[3]` branch, and the order they will be recorded.

### What an interviewer will push on

*"Subsets II: the input has duplicates. How do you avoid duplicate subsets?"* "Sort the array, then in the loop skip an element when it equals the previous one and `i > start`. That keeps one representative of equal siblings, while still letting a duplicate be used deeper in the same path."

*"What does the start index do?"* "It restricts choices to later items, so each set is generated once in a canonical order. Without it I'd generate every ordering of each subset."

> **New words**
> - **Canonical order:** one agreed order in which each set is written, so it appears once.
> - **Duplicate skipping:** ignoring a repeated value among siblings to avoid repeated results.

### Check yourself

**1. Which bags are produced after the branch for item 1 finishes?**
Those without item 1: `[2]`, `[2,3]` and `[3]` (and the empty one, already recorded).

**2. In subsets with duplicates, why is the condition `i > start` and not `i > 0`?**
`i > start` skips repeats among siblings only. A duplicate deeper in a path has `i == start` and must still be allowed, to build `[2, 2]`.

## 8
### Choose 3 after 2: record [2, 3]

Inside `backtrack(2)`, with `current = [2]`. The loop starts at `i = 2`, the item **3**.

```
choose:    current.append(3)       current = [2, 3]
explore:   backtrack(3)            a leaf
record:    result = [ [], [1], [1,2], [1,2,3], [1,3], [2], [2,3] ]
```

The picture shows items 2 and 3 tinted found, item 1 plain, and the stack reading `2, 3`. Seven subsets recorded.

### Back at a leaf

`backtrack(3)` records `[2, 3]` and returns at once (empty loop). The frame that chose 3 pops it: `current = [2]`. That frame's loop is finished, so it returns to the root, which pops the 2: `current = []`. The root's loop moves on to `i = 2`: the item 3.

### The tree is nearly done

```
                       []
            ┌──────────┼──────────┐
           [1]        [2]        [3]
         ┌──┴──┐       │
      [1,2] [1,3]    [2,3]
        │
    [1,2,3]
```

Recorded: `[]`, `[1]`, `[1,2]`, `[1,2,3]`, `[1,3]`, `[2]`, `[2,3]`. One left: `[3]`.

### Counting at each depth

The tree is not symmetric, because of the "later items only" rule. The number of nodes at each depth is a **binomial coefficient**, "n choose k":

```
depth 0:  C(3,0) = 1     []
depth 1:  C(3,1) = 3     [1] [2] [3]
depth 2:  C(3,2) = 3     [1,2] [1,3] [2,3]
depth 3:  C(3,3) = 1     [1,2,3]
          total 8 = 2³
```

This identity (the binomial coefficients of a row add up to 2ⁿ) is what makes the count come out. And it points to a close sibling problem: **combinations**. If an interviewer asks for all bags of **exactly k** items, it's the same code with one change: record only at depth k, and stop going deeper once the bag has k items.

```python
def combinations(n, k):
    result, current = [], []
    def backtrack(start):
        if len(current) == k:
            result.append(current[:])
            return                          # no need to go deeper
        for i in range(start, n + 1):
            current.append(i)
            backtrack(i + 1)
            current.pop()
    backtrack(1)
    return result

combinations(4, 2)
# [[1,2], [1,3], [1,4], [2,3], [2,4], [3,4]]
```

### A first pruning idea

For combinations there's a cheap pruning: if there are not enough items left to reach size k, stop trying. In the loop, `i` need not go beyond `n − (k − len(current)) + 1`. For `n = 4, k = 2` with an empty bag, `i` stops at 3, because starting at 4 would leave no room for a second item. This avoids dead branches, a taste of the much heavier pruning in the constraint-search lesson.

### Trace table

```
 step │ action                    │ current    │ recorded so far
──────┼───────────────────────────┼────────────┼────────────────────────────────
  7   │ undo 1, choose 2          │ [2]        │ ... , [2]
  8   │ choose 3                  │ [2, 3]     │ ... , [2], [2,3]
```

### Reading the diagram

Items 2 and 3 are tinted found, item 1 is plain, and the stack reads `2, 3`. Seven subsets are recorded, and the list is nearly complete. **A leaf has been reached again.** Predict the last bag and say what the root's loop will do after it.

### What an interviewer will push on

*"Generate all combinations of k numbers from 1 to n."* "The same template: record only when the bag has k elements, and stop recursing there. I can prune by not starting a choice if too few items remain to fill the bag."

> **New words**
> - **Combination:** a selection of exactly k items, order ignored.
> - **Binomial coefficient C(n, k):** the number of ways to choose k items from n.
> - **Pruning:** cutting off branches that cannot lead to a valid answer.

### Check yourself

**1. How many subsets of [1,2,3] have exactly 2 items?**
C(3,2) = 3: `[1,2]`, `[1,3]`, `[2,3]`.

**2. What change turns the subsets code into the combinations code?**
Record only when the bag reaches size k, and stop recursing at that point.

## 9
### The last branch: record [3]

The root's loop reaches `i = 2`, the item **3**.

```
current = []                       after the pops
choose:    current.append(3)       current = [3]
explore:   backtrack(3)            a leaf: loop range(3,3) is empty
record:    result = [ [], [1], [1,2], [1,2,3], [1,3], [2], [2,3], [3] ]
```

The picture shows only item 3 tinted found, and the stack reading `3`. All **eight** subsets are now in the list.

### The finish

`backtrack(3)` returns; the root pops the 3: `current = []`. The root's loop (`i` from 0 to 2) is exhausted, so `backtrack(0)` returns. The top-level call is done.

```
call stack:   (empty)
current:      []      ← exactly as we started
result:       the 8 subsets
```

### The state returned to normal

Check the invariant: `current` is `[]` again, as at the start. Every append was matched by exactly one pop: 7 and 7. That's a quick sanity test for any backtracking code: **at the end, the shared state must equal the starting state.** If a debug print shows a leftover item, an undo is missing.

### The full trace

```
 step │ action                    │ current    │ recorded
──────┼───────────────────────────┼────────────┼────────────────────
  2   │ root                      │ []         │ []
  3   │ choose 1                  │ [1]        │ [1]
  4   │ choose 2                  │ [1, 2]     │ [1,2]
  5   │ choose 3                  │ [1, 2, 3]  │ [1,2,3]
  6   │ undo×2, choose 3          │ [1, 3]     │ [1,3]
  7   │ undo×2, choose 2          │ [2]        │ [2]
  8   │ choose 3                  │ [2, 3]     │ [2,3]
  9   │ undo×2, choose 3          │ [3]        │ [3]
```

Eight rows for eight subsets, in the depth-first order.

### The bitmask view

There's one more way to see the 2ⁿ subsets, handy for small n. Think of n bits, one per item, where bit i says whether item i is in:

```
mask  bits   subset
000   ---    []
001   --3    [3]
010   -2-    [2]
011   -23    [2,3]
100   1--    [1]
101   1-3    [1,3]
110   12-    [1,2]
111   123    [1,2,3]
```

Counting from 0 to 2ⁿ − 1 enumerates all subsets, with no recursion:

```python
def subsets_bitmask(nums):
    n = len(nums)
    return [[nums[i] for i in range(n) if mask >> i & 1]
            for mask in range(1 << n)]
```

It is compact and clearly shows 2ⁿ. It's also the base of **bitmask dynamic programming** (the tries-and-bits module, and DP for problems like the travelling salesman on small n). Backtracking remains the tool when you need to prune.

### Where subsets problems appear

| Problem | The twist |
|---|---|
| Subsets, Subsets II | Plain, or with duplicates |
| Combinations | Record at exactly k items |
| Combination Sum | Items reusable: recurse with `i` instead of `i + 1`, and prune by the running total |
| Combination Sum II | Each used once, with duplicates |
| Palindrome Partitioning | Choose where to cut the string |
| Letter Combinations of a Phone Number | One choice per digit |
| Generate Parentheses | Pick open or close, with rules |

All follow the same three beats; only the loop's range, the record condition and the pruning rules change.

### Reading the diagram

Item 3 alone is tinted found, and the stack holds `3`. The `subsets` array shows eight entries. **The last bag is recorded, and the search is about to end.** Check the list against the 2ⁿ rule, and say what the stack will look like in the final step.

### What an interviewer will push on

*"What invariant makes backtracking correct?"* "Each recursive call must leave the shared state exactly as it found it. Every choice is paired with an undo, so sibling branches start from the same state, and at the end the state equals the initial state."

*"Is there a way to generate subsets without recursion?"* "Yes: iterate a bitmask from 0 to 2ⁿ − 1 and take the items whose bits are set. It's the same count, and it's the foundation for bitmask DP."

> **New words**
> - **Bitmask:** an integer whose bits represent in-or-out for each item.
> - **Bitmask DP:** dynamic programming whose state is a subset stored as a bitmask.

### Check yourself

**1. What should `current` equal after the whole search finishes?**
The empty list, as at the start.

**2. How does a bitmask enumerate all subsets?**
Each integer from 0 to 2ⁿ − 1 has n bits, and a set bit means the corresponding item is in the subset.

## 10
### The total: 8 subsets, 2ⁿ

The search is over. The result has **eight** subsets:

```
[], [1], [1,2], [1,2,3], [1,3], [2], [2,3], [3]
```

That is 2³. The picture shows only this final list. The caption: *"Time O(n·2ⁿ): the output itself is that large."*

### Why you cannot do better

The **answer itself** contains 2ⁿ subsets, with a total of n·2ⁿ⁻¹ items (each of the n elements appears in half of the subsets). Any algorithm must at least write that much out, so **O(n·2ⁿ) is optimal**. Compare with other lessons, where we reduce a slow solution to a faster one: here, the work is the output. Nothing cleverer exists.

```
total items across all subsets = n · 2^(n−1)
for n = 3:  3 × 4 = 12     check: 0 + 1+1+1 + 2+2+2 + 3 = 12 ✓
```

### How to explain the complexity

> "There are 2ⁿ subsets, since each element is in or out. Recording each costs O(size), at most n, so total time is O(n·2ⁿ). Space beyond the output is the recursion depth, O(n)."

If asked about space including the output, it is also O(n·2ⁿ).

### When n is too big

If an interviewer gives n = 30, a billion subsets will not be listed. A problem like that is not asking you to enumerate. The signals:

- *"Count the subsets with sum k"*: dynamic programming (a knapsack-style table), not enumeration
- *"Is there any subset with sum k?"*: DP, or meet-in-the-middle, which splits the list in two halves of 15 and combines, for 2·2¹⁵ work in place of 2³⁰
- *"The largest subset with property X"*: DP or a greedy rule

Enumeration is the last resort, for when you must **produce** the subsets, or when n is tiny.

### The template to remember

```python
def solve(...):
    result, current = [], []

    def backtrack(start):
        if <record condition>:
            result.append(current[:])           # a copy
        for i in range(start, len(items)):
            if <prune condition>:
                continue
            current.append(items[i])            # choose
            backtrack(i + 1)                    # explore
            current.pop()                       # un-choose

    backtrack(0)
    return result
```

Four questions fit any variation:
1. **What is a choice?** (an item, a letter, a cell)
2. **When is the selection complete / recorded?** (at every node, at size k, at the end)
3. **What may I not choose?** (earlier items, used items, rule violations)
4. **What do I change and restore?** (the list, a running total, a marked cell)

### The whole answer, in one minute

> "A subset is an in-or-out decision per element, so there are 2ⁿ of them. I'd use backtracking: keep a shared current list and a start index. On entering each call, record a copy of the current list, since every partial selection is a valid subset. Then for each index from start, append the element, recurse from the next index and pop it. The start index stops me listing the same set in different orders. The time is O(n·2ⁿ), which is optimal because the output itself has that size, and the extra space is O(n). For duplicates I'd sort and skip an equal element among siblings, and for combinations I'd record only at size k."

### Reading the diagram

The picture shows only the final `subsets` array with its eight entries, in the order they were found. **The stack is gone** because the search has ended. Count the entries, then group them by size (1, 3, 3, 1) and say what that grouping is called.

### What an interviewer will push on

*"What is the time and space complexity of generating all subsets?"* "O(n·2ⁿ) time, because there are 2ⁿ subsets and each takes up to O(n) to copy, and O(n) auxiliary space for the recursion, not counting the output."

*"What if n is 40?"* "Then I can't enumerate. If the question is a count or an existence test, I'd use DP, or meet-in-the-middle splitting into two halves of 20, which turns 2⁴⁰ into about 2·2²⁰."

> **New words**
> - **Meet in the middle:** splitting a problem into two halves, solving each and combining, to turn 2ⁿ into about 2^(n/2).
> - **Output-sensitive:** a cost determined by the size of the output.

### Check yourself

**1. How many items appear in total across all the subsets of a 3-item list?**
12, which is n · 2ⁿ⁻¹ = 3 × 4.

**2. Name the four questions that adapt the template to a new problem.**
What is a choice, when is a selection recorded, what may not be chosen, and what is changed and restored.

**3. When should you switch from enumeration to DP?**
When the question asks for a count, existence or optimum over subsets, and n is too large to list 2ⁿ of them.
