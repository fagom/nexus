## 1
### The hospital waiting room

In the casualty ward of a hospital in Chennai, patients do not get treated in the order they arrive. A person with a broken finger who came first waits while someone with chest pain, who came later, is taken straight in. The ward needs one thing, again and again: **"who is the most urgent person right now?"** New patients keep arriving, and each time someone is treated, the next most urgent must be found immediately.

That is a **priority queue**: a collection where you can add items at any time, and always remove the one with the **highest priority** (here, we will say the **smallest** number). A normal queue serves by arrival time. A priority queue serves by importance.

### The obvious ways, and what they cost

Say there are n waiting patients, each with an urgency number (smaller is more urgent).

| Approach | Add a patient | Find most urgent | Remove most urgent |
|---|---|---|---|
| Unsorted list | O(1) append | O(n) scan | O(n) scan and delete |
| Sorted list | O(n) shift to insert | O(1) first element | O(n) shift (or O(1) from the end) |
| **Heap** | **O(log n)** | **O(1)** | **O(log n)** |

Each simple list is fast at one job and slow at the other. If patients arrive and leave all day, one of those jobs is done n times, and the cost piles up. A **heap** is a structure that is fairly quick at everything: O(log n) for adding and removing, O(1) to peek at the winner. For a million patients, log₂ is about 20: twenty steps instead of a million.

### What a heap is

A heap does **not** keep everything sorted. That is why it's cheap. It keeps just enough order to know who's first:

> **Min-heap rule: every parent is less than or equal to its children.**

Here is a small one:

```
        1
      /   \
     3     2
    / \
   7   4
```

Check it: 1 ≤ 3 and 1 ≤ 2. Then 3 ≤ 7 and 3 ≤ 4. Every parent is no larger than its children, so **the smallest value in the whole tree must be the root.** (Follow any chain of parents upward from any node and the values only get smaller.)

Notice what the rule does *not* say: it says nothing about the relationship between 3 and 2, which are in different branches, or between 7 and 2. Only the root is guaranteed to be the minimum. The rest is only **partially ordered**. That looseness is the secret of the speed.

### A tree stored in an array

The picture shows the heap twice: as a tree, and as the array `[1, 3, 2, 7, 4]`. These are the *same thing*. A heap is a **complete** binary tree, one filled level by level from left to right with no gaps, and a complete tree can be flattened into an array with no wasted space and no pointers. The position in the array gives the structure:

```
index:   0   1   2   3   4
value:   1   3   2   7   4

for the node at index i:
    left child   =  2i + 1
    right child  =  2i + 2
    parent       =  (i − 1) // 2
```

Check with the picture. Node at index 1 (value 3): children at 3 and 4 (values 7 and 4) ✓. Node at index 2 (value 2): children at 5 and 6, which don't exist. Parent of index 4: `(4 − 1) // 2 = 1` ✓ (value 3).

This is the same layout the tree lessons used to draw trees from lists, but now it's the real storage. No node objects, no pointers: a flat array is faster, more compact and friendlier to the CPU's cache.

### Python's `heapq`

Python gives you a min-heap on a plain list:

```python
import heapq

h = []
heapq.heappush(h, 5)
heapq.heappush(h, 3)
heapq.heappush(h, 8)
h[0]                      # 3, the minimum, peeked in O(1)
heapq.heappop(h)          # 3, removed in O(log n)
```

`heapq` has **no max-heap**. The standard trick is to store the negative: push `-x`, and negate what you pop. We will use that in the last lesson of this module.

### What we will build

By hand, step by step, you will see the two moves that make a heap work:

- **Push**: put the new item at the end, then **sift it up** while it's smaller than its parent
- **Pop**: take the root, put the last item in its place, then **sift it down** toward its smaller child

Both follow one path between the root and a leaf: at most the height of the tree, which is log₂ n.

### Reading the diagram

The heap `[1, 3, 2, 7, 4]` is drawn twice: as a tree above and as an array below. **They show the same data**, and the picture of the array is where the formulas `2i + 1` and `2i + 2` come from. Take the 3 in the tree: find it at index 1 in the array, then find its two children at indexes 3 and 4. Say why the 7 and the 4 are allowed to be larger than the 2, which sits in a different branch.

### What an interviewer will push on

*"What is a heap and how is it stored?"* "A complete binary tree in which each parent is no larger than its children, for a min-heap. Because it's complete, it fits in an array with the children of index i at 2i + 1 and 2i + 2. The root is the minimum, and the rest is only partially ordered."

*"Why is a heap better than a sorted list for a priority queue?"* "A sorted list makes each insert O(n) because of shifting. A heap keeps just enough order to find the minimum, so both insert and remove cost O(log n)."

> **New words**
> - **Priority queue:** a collection that always gives back the highest-priority item.
> - **Heap:** a complete binary tree where each parent is no larger (min-heap) or no smaller (max-heap) than its children.
> - **Complete tree:** filled level by level, left to right, with no gaps.
> - **Partially ordered:** having only some of the order relationships guaranteed.

### Check yourself

**1. In the array `[2, 5, 4, 9, 6]`, which indexes are the children of index 1, and is this a valid min-heap?**
Indexes 3 and 4, holding 9 and 6. It is valid: 2 ≤ 5, 2 ≤ 4, 5 ≤ 9 and 5 ≤ 6.

**2. Which element of a min-heap is guaranteed to be the smallest, and which is not guaranteed to be second smallest?**
The root is the smallest. The second smallest is one of the root's two children, but which one isn't fixed, and the others have no guaranteed order.

## 2
### Push the first item: 5

We start with an empty heap and add **5**. This is the smallest case, with nothing to compare.

### The move

```
heap = []                 →     heap = [5]
```

The new item goes to the **end of the array**, which here is index 0, the root. With no parent, there is nothing to sift. Done.

```
tree:         5
array:      [ 5 ]
```

### The general plan for a push

All pushes follow three moves, and we will meet each in the coming steps:

```
1. APPEND the new value at the end of the array     (the next free slot in the tree)
2. COMPARE it with its parent at (i − 1) // 2
3. if it is smaller, SWAP them, and repeat from the new position
   if not, stop
```

Step 1 keeps the tree **complete**: the new node goes into the next free spot, scanning level by level from left to right, so the shape is always right. Steps 2 and 3 **restore the ordering** rule, which the new node might have broken.

### Why append at the end

The shape matters as much as the order. A heap must be complete, with no gaps, so that it fits in an array. The only place to add a node and keep the shape complete is the **next free slot**, which is the end of the array. This costs O(1) amortised.

The new value might be too small for that slot (smaller than its parent). Then the ordering rule is broken at one place, and the sift-up fixes it by moving the value upward until the rule holds again.

### The invariants

A heap keeps two properties at all times, apart from the instant between append and sift:

> **Shape:** the tree is complete: the array has no gaps.
> **Order:** every parent is at most as large as its children.

Push restores both: appending keeps the shape, and sifting restores the order.

### Writing it

Here is the whole push in code, which we will see in action over the next steps:

```python
def push(heap, x):
    heap.append(x)
    i = len(heap) - 1
    while i > 0:
        parent = (i - 1) // 2
        if heap[i] >= heap[parent]:
            break
        heap[i], heap[parent] = heap[parent], heap[i]
        i = parent
```

`heap[i] >= heap[parent]` is the stopping condition: the new value is no smaller than its parent, so the order is right.

### Trace table

```
 push │ array after append │ sift swaps │ array after
──────┼────────────────────┼────────────┼────────────
  5   │ [5]                │ none       │ [5]
```

### Reading the diagram

A one-node tree and a one-element array, both with the single cell tinted active: the 5, just placed. **There is no structure to speak of yet.** Before the next step, predict what happens when 3 is added: where does it land in the array, and where in the tree?

### What an interviewer will push on

*"Where does a new element go when you push it onto a heap?"* "At the end of the array, which is the next free slot of the complete tree. That keeps the shape valid. Then I sift it up until its parent is no larger."

> **New words**
> - **Sift up (bubble up, heapify-up):** moving a node upward by swaps until it is no smaller than its parent.
> - **Amortised O(1):** constant on average over many operations, even if an occasional one is slower.

### Check yourself

**1. After pushing 5 and then 9 onto an empty min-heap, what is the array?**
`[5, 9]`. The 9 is appended at index 1, and its parent 5 is smaller, so nothing swaps.

**2. Why must a new item be appended at the end and not placed in the root?**
Appending at the end keeps the tree complete. Placing it elsewhere would leave gaps or break the shape.

## 3
### Push 3: appended below the 5

Now add **3**. It goes to the next free slot: index 1, the left child of the root.

### The move

```
heap = [5]    →    append 3    →    heap = [5, 3]
```

```
tree:         5
             /
            3        ← new, at index 1

array:      [ 5, 3 ]
              0  1
```

### The problem

The rule says a parent must be no larger than its children. Here the parent is 5 and the child is 3. **5 ≤ 3 is false.** The heap order is broken, at exactly one place: between the new node and its parent.

### Finding the parent

The parent of index 1 is `(1 − 1) // 2 = 0`. So we compare `heap[1] = 3` with `heap[0] = 5`.

```
3 < 5   →   the child is smaller than its parent   →   swap
```

The caption says: *"Then sift it up while it is smaller than its parent."* The next frame performs the swap. For now, notice that the problem is **local**: only one pair is out of order. Everywhere else the rule still holds, which is why a short repair is enough.

### Why only one place can be wrong

Before we pushed, the heap was valid. Adding a node at the bottom adds exactly one new parent–child relationship: between the new node and its parent. All other relationships are unchanged. So the only possible violation is this one. After fixing it, the **grandparent** relationship might break, since the new value moves up. Hence the loop: fix, then check the next pair up.

```
before:  ... grandparent ≤ parent ≤ (nothing)
append:  ... grandparent ≤ parent  >?  new
```

### A tempting wrong idea

*"Why not insert the new item at the root, compare downward?"* Because the root is the smallest of everything, a new item smaller than the root *would* belong at the root, but a larger item belongs somewhere unknown, which would need a search through the tree. Starting from the bottom and moving up, we know exactly where to look: only along **one** path, the chain of ancestors. This is why push is O(log n) and not O(n).

### The path of ancestors

For a node at index `i`, its ancestors are found by repeatedly taking `(i − 1) // 2`:

```
index 10 → 4 → 1 → 0       a chain of 4 nodes
index  7 → 3 → 1 → 0
```

In a tree of 1,000,000 nodes, the chain from any leaf to the root has about 20 nodes. That's the maximum number of swaps for a push.

### Trace table

```
 push │ array after append │ parent │ compare   │ action
──────┼────────────────────┼────────┼───────────┼────────
  3   │ [5, 3]             │ 5      │ 3 < 5     │ swap
```

### Reading the diagram

The tree shows 5 at the top with 3 hanging below it on the left, **the 3 tinted active**, and the array shows `[5, 3]`, again with the 3 highlighted. The tree *looks wrong* to the eye: the smaller number is below the larger one. Say which two cells will swap, and what the array will read after.

### What an interviewer will push on

*"Why can only one parent–child relationship be broken after an append?"* "The tree was valid before, and adding a leaf creates exactly one new parent–child pair. Everything else is unchanged, so I only need to repair upward along that node's ancestors."

> **New words**
> - **Violation:** a place where the heap order rule is broken.
> - **Ancestors:** a node's parent, its parent's parent, and so on up to the root.

### Check yourself

**1. What is the parent index of index 6?**
`(6 − 1) // 2 = 2`.

**2. Why is the repair of a push confined to one root-to-leaf path?**
Only the new node's relationship with its parent can be broken at first, and fixing that can only affect that node's ancestors.

## 4
### The swap

3 is smaller than its parent 5, so they **trade places.**

### The move

```
before:        5                 after:        3
              /                               /
             3  (index 1)                    5   (index 1)

array:  [5, 3]                   array:  [3, 5]
```

```python
heap[1], heap[0] = heap[0], heap[1]
i = 0
```

The 3 is now at the root, index 0.

### The loop stops

After the swap, `i = 0`, and the loop condition `while i > 0` ends. A root has no parent, so there's nothing left to compare. **The heap is valid:** 3 ≤ 5. The picture marks the 3 at the root as found.

```
tree:         3
             /
            5

array:      [ 3, 5 ]
```

### Why swapping is correct

Why is it safe to swap the child with the parent? Consider the cases. Let `p` be the parent and `c` the child, with `c < p`.

- After the swap, `c` is above `p`, and `c < p`, so *this pair* is fixed
- `c` was already smaller than its old sibling subtree? Not necessarily known... but wait: the new `c` is now the parent of `p` and of `p`'s **other child** (the sibling of `c`). The sibling `s` satisfied `p ≤ s` before. And `c < p ≤ s`, so `c ≤ s`. ✓
- `p` moves down to where `c` was. `c` was a leaf (new), so `p` has no children there to worry about

So swapping a smaller child with its parent never breaks the relationship with the sibling. The only new question is c's relationship with *its new parent*, which is the grandparent, hence the loop.

### At most one swap per level

The caption states: *"At most one swap per level: O(log n)."* Each iteration moves the new value up exactly one level. It can't move up more than the height of the tree, h ≈ log₂ n. So a push costs at most log₂ n swaps, each O(1). The comparison that stops the loop costs one more.

```
n = 1,000            h = 10     ≤ 10 swaps
n = 1,000,000        h = 20     ≤ 20 swaps
n = 1,000,000,000    h = 30     ≤ 30 swaps
```

A billion items, thirty swaps. That is the power of a logarithm.

### The average case is even better

For random data the new element usually stays near the bottom. In a heap about half the nodes are leaves, so a random new value is larger than its parent about half the time, stopping at once. On average a push does **about 2 comparisons**, which is why heaps are fast in practice, not just on paper. The worst case, an ever-smaller sequence of pushes, costs log n each.

### Trace table

```
 push │ array after append │ compare │ swap │ array after
──────┼────────────────────┼─────────┼──────┼────────────
  5   │ [5]                │ —       │ —    │ [5]
  3   │ [5, 3]             │ 3 < 5   │ yes  │ [3, 5]
```

### Reading the diagram

The tree now shows 3 at the root with 5 below it, and the cell at index 0, the 3, is tinted found. The array reads `[3, 5]`. **The smaller value has floated to the top**, as the name "sift up" suggests. Predict what happens when 8 is pushed next: where does it go and does it need to swap?

### What an interviewer will push on

*"Why is the push O(log n)?"* "Each swap moves the new element up one level, and a complete tree with n nodes has about log₂ n levels. Each swap and comparison is O(1)."

*"What's the average cost of a push for random data?"* "About a constant: since half of the nodes are leaves, a random new item usually stops after a comparison or two."

> **New words**
> - **Floats up:** moves toward the root by repeated swaps with its parent.

### Check yourself

**1. After the swap, what is the array and what is at the root?**
`[3, 5]`, with 3 at the root.

**2. In the worst case, how many swaps can a push on a heap of 1,000,000 items cost?**
About 20, the number of levels.

## 5
### Push 8: nothing to fix

Add **8.** It lands at index 2, the right child of the root.

### The move

```
heap = [3, 5]    →    append 8    →    heap = [3, 5, 8]
```

```
tree:         3
            /   \
           5     8        ← new, at index 2

array:      [ 3, 5, 8 ]
```

### The check

The parent of index 2 is `(2 − 1) // 2 = 0`, the root, holding 3.

```
8 ≥ 3   →   the child is not smaller than its parent   →   stop
```

**No swap.** The loop breaks immediately, and the heap is valid:

```
3 ≤ 5   ✓
3 ≤ 8   ✓
```

### Note: 5 and 8 are not ordered

The heap now holds 3, 5 and 8, and **5 happens to be less than 8.** That was luck. If we had pushed 4 instead, the array would be `[3, 5, 4]`, a perfectly valid heap in which the left child is *larger* than the right. A heap does not order siblings. It's only a **partial order**, which is exactly why it's cheaper to maintain than a fully sorted list.

```
valid:    [3, 5, 4]       3 ≤ 5, 3 ≤ 4      siblings out of order, and that's fine
valid:    [3, 4, 5]
```

Two different arrays, both valid heaps of the same three numbers. A heap isn't unique for a given set of values.

### How much work did this save?

In a sorted list, inserting 8 would have meant finding where it goes and shifting. Here: one append and one comparison. Because many new values land harmlessly at the bottom, the typical push is almost free.

### Heaps and sorting

If you push all n items and pop them all one by one, you get them in sorted order: **heap sort.** n pushes and n pops, each O(log n), total O(n log n):

```python
def heap_sort(items):
    h = []
    for x in items:
        heapq.heappush(h, x)
    return [heapq.heappop(h) for _ in range(len(h))]

heap_sort([5, 3, 8, 1])      # [1, 3, 5, 8]
```

It's a slightly slower in practice than quicksort but with a guaranteed O(n log n) worst case and O(1) extra space if done in place.

### Building a heap in one shot

If you have all the values at the start, pushing them one by one costs O(n log n). There is a faster way, **heapify**, which turns an arbitrary array into a heap in **O(n)**:

```python
data = [9, 4, 7, 1, 3]
heapq.heapify(data)         # in place, O(n)
# data is now a valid heap, e.g. [1, 3, 7, 4, 9]
```

It works by sifting down every non-leaf node, starting from the last one and going back to the root. Most nodes are near the bottom and move little, which makes the sum linear, not n log n. This O(n) fact is a favourite follow-up question.

### Trace table

```
 push │ array after append │ compare │ swap │ array after
──────┼────────────────────┼─────────┼──────┼────────────
  5   │ [5]                │ —       │ —    │ [5]
  3   │ [5, 3]             │ 3 < 5   │ yes  │ [3, 5]
  8   │ [3, 5, 8]          │ 8 ≥ 3   │ no   │ [3, 5, 8]
```

### Reading the diagram

The three-node tree has 3 at the root, 5 on the left and **8 on the right, tinted active**. The array reads `[3, 5, 8]`, sorted by luck. This push needed no repairs, which is the common case. Predict the next push, a 1: it goes to index 3. Whose child is it, and will it need to swap?

### What an interviewer will push on

*"How fast can you build a heap from n items?"* "In O(n) with heapify: sift down each non-leaf node starting from the last one. Pushing n items one at a time costs O(n log n)."

*"Is a heap's array unique for a set of values?"* "No. Siblings aren't ordered, so many arrangements are valid heaps of the same values."

> **New words**
> - **Heap sort:** sorting by pushing everything into a heap and popping it all out.
> - **Heapify:** converting an arbitrary array into a heap in place in O(n).

### Check yourself

**1. After pushing 4 onto `[3, 5, 8]`, what is the array?**
`[3, 5, 8, 4]`, then 4 is compared with its parent at index 1, which is 5: 4 < 5 so they swap, giving `[3, 4, 8, 5]`.

**2. Why is heapify O(n) and not O(n log n)?**
Most nodes are near the bottom and sift only a short way, so the total number of swaps over all nodes adds up to a linear amount.

## 6
### Push 1: the new minimum

Add **1.** It lands at index 3, below the 5 (the left child of index 1).

### The move

```
heap = [3, 5, 8]    →    append 1    →    heap = [3, 5, 8, 1]
```

```
tree:          3
             /   \
            5     8
           /
          1          ← new, at index 3

array:      [ 3, 5, 8, 1 ]
```

### The problem

The parent of index 3 is `(3 − 1) // 2 = 1`, which holds 5. Compare: 1 < 5, so the order is broken. Worse, **1 is smaller than the root too**, so it will have to climb all the way to the top.

### The path

The chain of ancestors of index 3 is:

```
index 3 (value 1)  →  index 1 (value 5)  →  index 0 (value 3)
```

The new 1 will have to pass through both of them. That's two swaps, the maximum for a heap this size (height 2).

### Why a new minimum is the worst case

A value smaller than everything in the heap must end at the root, so it climbs through **every level.** That's the worst-case push, costing exactly h swaps. Pushing values in descending order, 10, 9, 8, 7, … forces this every time, so n pushes cost n log n comparisons. Pushing in ascending order, on the other hand, costs only one comparison per push (each new value is larger than its parent).

```
descending pushes: every push climbs to the root    →  O(n log n) total
ascending pushes:  every push stops at once          →  O(n) total
```

This is a rare case where input order matters for a heap's running time, though the worst case is always bounded by O(log n) per push.

### Two views of the same position

Look at the picture's tree and array together. The new 1 is the **last** cell of the array, and in the tree it is the bottom-left leaf. The array always grows on the right, the tree always grows at the bottom-left-to-right frontier. That correspondence is what keeps the shape complete.

```
level 0:   [3]
level 1:   [5] [8]
level 2:   [1]          ← the next free slots go right: index 4, 5, 6
```

### Trace table

```
 push │ array after append │ compare │ swap │ array after
──────┼────────────────────┼─────────┼──────┼─────────────
  5   │ [5]                │ —       │ —    │ [5]
  3   │ [5, 3]             │ 3 < 5   │ yes  │ [3, 5]
  8   │ [3, 5, 8]          │ 8 ≥ 3   │ no   │ [3, 5, 8]
  1   │ [3, 5, 8, 1]       │ 1 < 5   │ yes  │ next frame
```

### Reading the diagram

The new 1 is at the bottom left of the tree, tinted active, and the last cell of the array. **It is smaller than both of the nodes above it.** Before the next step, trace its path to the top: first swap with which node, and then with which?

### What an interviewer will push on

*"What is the worst case for a push?"* "A value smaller than everything already present, which climbs from the bottom to the root: h swaps, so O(log n)."

> **New words**
> - **Frontier:** the next free slot in the level-by-level order.

### Check yourself

**1. What are the ancestors of index 5?**
Index 2, then index 0.

**2. Which input order is cheapest for a min-heap and which is the most expensive?**
Ascending is cheapest (every new value is larger than its parent) and descending is the most expensive (every new value climbs to the root).

## 7
### First swap: 1 moves up

The 1 is smaller than its parent 5. Swap them.

### The move

```
before:          3                after:          3
               /   \                           /   \
              5     8                         1     8
             /                               /
            1                               5

array: [3, 5, 8, 1]              array: [3, 1, 8, 5]
```

```python
heap[3], heap[1] = heap[1], heap[3]
i = 1
```

The 5 drops down to index 3 and the 1 rises to index 1.

### Is the heap valid now?

Check the whole tree, in its new arrangement:

```
3 ≤ 1 ?   NO      the root vs its left child: still broken
3 ≤ 8     yes
1 ≤ 5     yes     the new pair is fine
```

One violation remains: **3 > 1**. The 1 moved up one level, but its new parent, 3, is larger. So the loop continues: `i = 1`, the parent is `(1 − 1) // 2 = 0`, compare again.

### The subtle thing: the demoted node is safe

Check the 5, which has just moved down to index 3. It is a leaf now, with no children, so nothing below it can be wrong. And relative to its new parent 1, it is larger: 1 ≤ 5. ✓ What about the sibling relationships? The 5 has no sibling at index 4 yet. So the swap is **safe for the demoted node.**

The only potential violation travels upward with the rising value, and that's why one pass of the loop, comparing only with the parent each time, is enough.

### Why the other branch is untouched

The branch under 8 was not touched by any of this. The swap only changed indexes 1 and 3. Nodes 2 (value 8) and its descendants are completely unaffected, and the relationship 3 ≤ 8 still holds. **A push only ever changes nodes on one root-to-leaf path**, the chain of ancestors.

```
changed:   index 3, index 1  (so far), and soon index 0
unchanged: index 2 and everything under it
```

### The invariant, in a form that helps prove correctness

> At the start of each loop pass, every parent–child relationship in the heap holds **except possibly between `i` and its parent.** Also, the value at `i` is no larger than its children (if any).

At the start of the second pass: `i = 1`, the only broken pair is `(0, 1)`: 3 vs 1. And the value at index 1, which is 1, is no larger than its child at index 3, which holds 5. ✓ This condition lets us prove that when the loop ends, the whole heap is valid.

### Trace table

```
 push │ array after append │ compare │ swap │ array after
──────┼────────────────────┼─────────┼──────┼─────────────
  1   │ [3, 5, 8, 1]       │ 1 < 5   │ yes  │ [3, 1, 8, 5]
```

### Reading the diagram

The 1 is now at index 1, the left child of the root, tinted found in both the tree and the array. The 5 has moved to the bottom. The array reads `[3, 1, 8, 5]`. **The root is still 3, which is larger than 1**, so the picture is not yet a valid heap. Say what the next swap will be.

### What an interviewer will push on

*"After one swap, how do you know the demoted parent doesn't violate the order?"* "It was a parent of the old position, and anything beneath it was already at least as large as it. It moves into the slot of a leaf (or a node whose subtree it already beats), and its new parent is the smaller value that moved up."

> **New words**
> - **Demoted:** moved down a level by a swap.

### Check yourself

**1. After the first swap, which pair of nodes violates the heap order?**
The root, 3, and its left child, 1: the parent is larger than the child.

**2. Which parts of the tree are never touched by a push?**
Everything not on the path from the new node up to the root.

## 8
### Second swap: 1 reaches the root

The 1 at index 1 is smaller than its parent, 3, at index 0. One more swap.

### The move

```
before:          3                after:          1
               /   \                           /   \
              1     8                         3     8
             /                               /
            5                               5

array: [3, 1, 8, 5]              array: [1, 3, 8, 5]
```

```python
heap[1], heap[0] = heap[0], heap[1]
i = 0
```

Now `i = 0`. The loop condition `while i > 0` fails, and we stop.

### Checking the final heap

```
1 ≤ 3   ✓
1 ≤ 8   ✓
3 ≤ 5   ✓
```

All the relationships hold. The heap is `[1, 3, 8, 5]` and its minimum, **1, is at the root.** The array is not sorted (8 comes before 5), but it is a valid heap.

### Compare the array with the sorted version

```
heap array:   [1, 3, 8, 5]
sorted:       [1, 3, 5, 8]
```

The heap has the smallest in the right place, and the rest partly ordered. That is all it promises, and all it needs.

### Counting the work for the whole build

Four pushes so far, with these costs:

```
push 5:  0 swaps
push 3:  1 swap
push 8:  0 swaps
push 1:  2 swaps
total:   3 swaps and about 7 comparisons
```

A sorted insertion would have shifted elements at each step. Here the total was a handful of swaps.

### Using the heap as a min-tracker

At any moment, `heap[0]` is the smallest value seen so far among those still in it. That's why heaps track "the current minimum" through a stream of inserts and removals. Imagine servers reporting latency readings: push each reading and `heap[0]` is always the lowest.

A **running minimum** that never removes things is much simpler (just a variable). The heap earns its place when you also **remove the minimum**: the next minimum is then immediately available.

### Max-heaps by negation

Python's `heapq` only offers a min-heap. For a max-heap, store negatives:

```python
mx = []
for x in [5, 3, 8, 1]:
    heapq.heappush(mx, -x)

-mx[0]                   # 8, the maximum
-heapq.heappop(mx)       # 8
```

The smallest negative is the largest original. It's a trick worth remembering. In Java, you'd use `new PriorityQueue<>(Collections.reverseOrder())`. For tuples such as `(priority, item)`, negate only the priority.

### Trace table

```
 push │ array after append │ compare       │ swaps │ array after
──────┼────────────────────┼───────────────┼───────┼─────────────
  5   │ [5]                │ —             │ 0     │ [5]
  3   │ [5, 3]             │ 3 < 5         │ 1     │ [3, 5]
  8   │ [3, 5, 8]          │ 8 ≥ 3         │ 0     │ [3, 5, 8]
  1   │ [3, 5, 8, 1]       │ 1 < 5, 1 < 3  │ 2     │ [1, 3, 8, 5]
```

### Reading the diagram

The 1 is now at the root, tinted found in both the tree and the array, and the array reads `[1, 3, 8, 5]`. The picture matches the first rule of a heap: the top is the smallest. **Four values were added and the minimum is at the root without ever sorting.** Predict what pop will do: it removes the root, so which value fills the gap?

### What an interviewer will push on

*"How do you get a max-heap in Python?"* "Push negated values into `heapq` and negate what comes out, since it's min-heap only. With tuples I negate the priority."

> **New words**
> - **Running minimum:** the smallest value seen so far, here read at the heap's root.

### Check yourself

**1. After pushing 5, 3, 8, 1 into a min-heap, what is the array?**
`[1, 3, 8, 5]`.

**2. How many swaps did pushing 1 cost, and why?**
Two, since it was the new minimum and climbed through both ancestors up to the root.

## 9
### Pop the minimum

Now remove the smallest item: **1**, at the root. The picture shows the heap in the middle of the operation, as `[5, 3, 8]`.

### The problem with a hole at the root

Removing the root leaves a gap at index 0. We cannot just shift everything up, since that would cost O(n) and break the shape. The trick:

```
1. take the root's value (the answer: 1)
2. move the LAST element of the array into the root's place
3. shrink the array by one
4. SIFT DOWN the new root until the order is restored
```

Taking the last element keeps the shape complete: removing from the end of the array is O(1) and removes exactly the right node of the tree. We've just put a possibly-wrong value at the top.

### The state

```
before:     [1, 3, 8, 5]
move last (5) to the root, drop the last cell:
            [5, 3, 8]
```

```
tree:         5
            /   \
           3     8
```

The root is 5, which is larger than its child 3. **The order is broken at the root.** The frame shows exactly this: the tree `[5, 3, 8]` with the root tinted active.

### Sift down

The 5 must go down. Which way? It must swap with its **smaller child**:

```
children of the root:  3 (index 1) and 8 (index 2)
smaller child:         3
5 > 3   →   swap with the 3
```

```
after:        3
            /   \
           5     8        array [3, 5, 8]
```

Now check 5's position at index 1: its children would be at indexes 3 and 4, which don't exist (the array has three elements). It is a leaf, so we stop. The heap is valid: 3 ≤ 5 and 3 ≤ 8.

### Why the smaller child, not either

This is the key subtlety. Suppose we swapped 5 with the **larger** child, 8:

```
        8
      /   \
     3     5       ✗  8 > 3: the parent is larger than a child
```

The 8 would be the parent of 3, which breaks the rule. By choosing the **smaller** child, the one moving up is smaller than its sibling too, so the new parent ≤ both children. The smaller child is the only safe choice.

### The code

```python
def pop(heap):
    top = heap[0]
    last = heap.pop()
    if heap:
        heap[0] = last
        i, n = 0, len(heap)
        while True:
            l, r = 2 * i + 1, 2 * i + 2
            smallest = i
            if l < n and heap[l] < heap[smallest]:
                smallest = l
            if r < n and heap[r] < heap[smallest]:
                smallest = r
            if smallest == i:
                break
            heap[i], heap[smallest] = heap[smallest], heap[i]
            i = smallest
    return top
```

At each level it finds the smallest among the node and its two children. If the node is the smallest, we stop. Otherwise it swaps with the smaller child and continues down. The bounds checks `l < n` handle nodes with 0 or 1 children.

### The cost

Sift-down follows one path from the root to a leaf, again at most h = log₂ n steps. Each step does two comparisons and one swap. So **pop is O(log n)**, and peeking at `heap[0]` is O(1).

### A summary of the operations

| Operation | How | Cost |
|---|---|---|
| Peek the minimum | read `heap[0]` | O(1) |
| Push | append, sift up | O(log n) |
| Pop the minimum | move the last to the root, sift down | O(log n) |
| Build from n items | heapify | O(n) |
| Search for an arbitrary value | scan | O(n) (a heap isn't a search structure) |
| Remove an arbitrary value | find, then replace and sift | O(n) to find, O(log n) to fix |

The last two are heap weaknesses. If you need to look up or delete by value often, use a hash map next to the heap, or a balanced BST.

### Where heaps are used

- **Operating system schedulers**: the next process to run
- **Dijkstra's shortest path algorithm**: the next closest node (a lesson later in this track)
- **Event-driven simulations**: the next event by time
- **Merge k sorted lists**: the smallest of the k fronts, from the linked-list lessons
- **Top-k problems and running medians**: the next two lessons

### The whole answer, in one minute

> "A heap is a complete binary tree stored in an array, where each parent is no larger than its children, so the minimum is at the root. To push, I append at the end and sift up, swapping with the parent while it's smaller. To pop, I take the root, move the last element into its place and sift down, always swapping with the smaller child. Both follow a single root-to-leaf path, so O(log n), and peeking is O(1). Building from n items takes O(n) with heapify. In Python, `heapq` is a min-heap, and I negate values for a max-heap."

### Reading the diagram

The tree shows `5, 3, 8` with the root, 5, tinted active: **the last element has been moved up to the root, and the heap order is broken there.** Sift-down is about to compare 5 with its two children, 3 and 8, and pick the smaller. Say which child it chooses, and what the final array reads.

### What an interviewer will push on

*"How does pop work, and why swap with the smaller child?"* "Move the last element to the root and sift it down. At each level I swap with the smaller of its two children, because then the value moving up is no larger than its sibling, so the parent still satisfies the rule for both. Choosing the larger child would break the order."

*"What does a heap not do well?"* "Searching for an arbitrary value or deleting by value: those are O(n) since the order is only partial. For those I'd pair the heap with a hash map or use a balanced tree."

> **New words**
> - **Sift down (heapify-down):** moving a node down by swapping with its smaller child until it is no larger than both children.
> - **Pop:** remove and return the root.

### Check yourself

**1. After popping from `[1, 3, 8, 5]`, what is the array?**
`[3, 5, 8]`. The 5 moves to the root, swaps with the smaller child 3, and stops as a leaf.

**2. Why is the last element chosen to fill the root's gap?**
Removing it from the end of the array is O(1) and keeps the tree complete.

**3. What is the cost of looking at the minimum without removing it?**
O(1), by reading the first element of the array.
