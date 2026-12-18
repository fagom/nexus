## 1
### A phone book arranged as a tree

You have 1,000 contact cards, each with a number on it, and you want to find the one numbered 10 quickly. If the cards are in a random heap you must look at them one by one. If they are in a **sorted row** you can binary search, but then adding a new card means shuffling hundreds along to make space. A **binary search tree** (BST) tries to give you both: quick search and cheap inserts.

Here is the tree we will use:

```
            8
          /   \
         4     12
        / \    / \
       2   6  10  14
```

Every node holds a number and up to two children. The one rule that makes it a **search** tree:

> **For every node, all values in its left subtree are smaller, and all values in its right subtree are larger.**

Check it at the root, 8: the left subtree holds 4, 2, 6, all below 8. The right holds 12, 10, 14, all above 8. And it holds again inside each subtree: at 12, the left child 10 is smaller and the right child 14 larger.

### The rule is about whole subtrees

The caption makes a point that is the source of many wrong answers: the rule isn't just "left child < node < right child." It says **everything** in the left subtree is smaller than the node, not just the immediate child. Here's a tree that satisfies the weaker rule but breaks the real one:

```
        5
       / \
      1   6
         / \
        3   7
```

Each node is larger than its left child and smaller than its right: 1 < 5 < 6, and 3 < 6 < 7. But the **3 sits in the right subtree of 5**, and 3 < 5. If we search for 3, we'd go left at 5 (since 3 < 5), hit the node 1, and fail, though the 3 is in the tree. The structure is broken. We will see the check that catches this later in the lesson.

### The search

The rule tells you where to look. Compare the target to the current node:

```
target == node.val   →   found
target <  node.val   →   it can only be in the left subtree
target >  node.val   →   it can only be in the right subtree
```

At every step, you discard an entire subtree. That is binary search, drawn as a tree.

```python
def search(node, target):
    while node:
        if target == node.val:
            return node
        node = node.left if target < node.val else node.right
    return None
```

### Insert

Inserting is the same descent: follow the comparisons until you fall off the tree (reach `None`). That empty spot is where the new value belongs.

```python
def insert(node, val):
    if not node:
        return TreeNode(val)
    if val < node.val:
        node.left = insert(node.left, val)
    elif val > node.val:
        node.right = insert(node.right, val)
    return node
```

Inserting 9 in our tree: 9 > 8, go right to 12. 9 < 12, go left to 10. 9 < 10, go left: empty. Place 9 there. No existing node moves. That is why a BST beats a sorted array for inserts.

### The cost

Both search and insert walk **one path** from the root down, so they cost the **height** of the tree:

```
time    O(h)
```

For a balanced tree like ours, h ≈ log₂ n: with 1,000,000 nodes, about 20 steps. But h depends on the tree's shape, and step 7 shows how it can go wrong: h can be n.

### Compare the options

| Structure | Search | Insert | Sorted order | Notes |
|---|---|---|---|---|
| Unsorted array | O(n) | O(1) | needs a sort | |
| Sorted array | O(log n) | O(n) | already | shifting |
| Hash map | O(1) average | O(1) average | no order | no range queries |
| **BST (balanced)** | **O(log n)** | **O(log n)** | **in-order walk** | range queries, nearest value |
| BST (unbalanced) | O(n) worst | O(n) worst | in-order | the danger |

A hash map wins on plain lookups. A BST wins whenever you need **order**: the next larger key, the closest value, everything between 5 and 20, the k-th smallest.

### Reading the diagram

The picture shows the seven-node tree, with 8 at the top, and no highlight. As you look at it, check the rule at three nodes: 8, 4 and 12. For each, say which values are in its left and right subtrees and confirm the ordering. Then predict which way a search for 10 will turn at the root.

### What an interviewer will push on

*"What is the BST property?"* "For every node, all values in its left subtree are smaller and all in its right subtree are larger, so it's a statement about whole subtrees and not just the two children."

*"Why would you use a BST over a hash map?"* "When I need ordered operations: the successor, the closest value, range queries, or the k-th smallest. A hash map has no order."

> **New words**
> - **Binary search tree (BST):** a binary tree where each node's left subtree is smaller and right subtree larger.
> - **Successor:** the next larger value in the tree.
> - **Range query:** finding all values between two limits.

### Check yourself

**1. Is `5 → (3, 8)` where 3 has a right child 6 a valid BST?**
No. 6 is in the left subtree of 5 but larger than 5.

**2. How many comparisons does a search take in a balanced BST of 1,000,000 nodes?**
About 20, the height, since each comparison discards half of what remains.

## 2
### Looking for 10: at the root

We want the value **10**. We stand at the root, 8.

### The state before

```
            8   ← here
          /   \
         4     12
        / \    / \
       2   6  10  14
```

### The comparison

```
target 10  vs  node 8:   10 > 8   →   go right
```

Everything in the left subtree, 4, 2, 6, is smaller than 8, hence smaller than 10. **None of them can be 10.** We discard the whole left subtree, three nodes, without looking at them.

```
discarded:    4, 2, 6            (the entire left subtree)
still alive:  12, 10, 14         (the right subtree)
```

### What the discard is worth

Each comparison cuts out a **whole subtree**, not one element. In a balanced tree it's about half the remaining nodes. After one comparison here, we have three nodes left to consider out of seven.

```
nodes remaining:  7  →  3  →  1
                  root   12   10
```

That is the binary search halving, shown in the shape of the tree. **The tree is a pre-drawn map of all the binary searches you could ever do.** Every middle element is already the parent of the two halves.

### Why the descent is a straight line

Notice we are not recursing into both sides. The code `node = node.left if target < node.val else node.right` follows **one path**, a single line from the root toward a leaf. That is the difference from a traversal, which visits all nodes. A search visits at most h nodes.

```
traversal: visits all 7 nodes
search for 10: visits 3  (8, 12, 10)
```

### Iterative or recursive

The iterative `while` loop above uses O(1) memory. The recursive form is the same walk:

```python
def search_rec(node, target):
    if not node or node.val == target:
        return node
    if target < node.val:
        return search_rec(node.left, target)
    return search_rec(node.right, target)
```

It uses O(h) stack. Prefer the loop: it can't overflow on a deep tree.

### Trace table

```
 step │ at  │ compare    │ move
──────┼─────┼────────────┼───────────
  1   │  8  │ 10 > 8     │ go right
```

### The cost of one comparison

Each step is one comparison and one pointer move: O(1). The number of steps is at most the height. For our tree (height 2, so up to three nodes visited), a search for any value takes at most 3 comparisons.

### Reading the diagram

Node 8 at the root is tinted active, and nothing else is marked. The caption says *looking for 10: go right.* **The entire left side of the tree is now irrelevant.** Say aloud which node you will arrive at next, and which two nodes will be below it.

### What an interviewer will push on

*"What does one comparison in a BST do?"* "It discards an entire subtree: if the target is smaller than the node, nothing in the right subtree can match, and vice versa. In a balanced tree that halves the candidates."

> **New words**
> - **Descent:** following one path from the root downward.

### Check yourself

**1. Searching for 5 in the tree, which way is the first move?**
Left, since 5 < 8.

**2. How many nodes does the search for 10 skip entirely at the first step?**
Three: the nodes 4, 2 and 6 of the left subtree.

## 3
### At 12: go left

We moved right to 12. The target, 10, is **smaller**, so we turn left.

### The state before

```
            8   ← visited
          /   \
         4     12   ← here
        / \    / \
       2   6  10  14
```

### The comparison

```
target 10  vs  node 12:   10 < 12   →   go left
```

The right subtree of 12 holds 14. It is larger than 12, hence larger than 10, so it can't match. We discard it.

```
discarded:    14
still alive:  10             (the left child of 12)
```

### Notice the path

The path from the root is: **8 → 12 → 10.** First right, then left, then (we will see) found. The route bends. A BST search doesn't go "always left" or "always right": at each node it chooses by comparison. That is why the structure supports arbitrary targets.

### The lower bound of the tree, in disguise

If the target were **absent**, say 11, the walk would be 8 → 12 → 10 → (right of 10, empty). The point where we fall off is where 11 *would* be inserted. This is the BST version of the `lower_bound` idea from the binary search module: the last node visited tells you the **predecessor** or **successor** of a missing value.

```python
def floor(node, target):         # the largest value ≤ target
    best = None
    while node:
        if node.val == target:
            return node.val
        if node.val < target:
            best = node.val       # a candidate; look for a bigger one on the right
            node = node.right
        else:
            node = node.left
    return best

# floor(tree, 11) → 10
```

For 11: at 8, 8 < 11, so best = 8 and go right. At 12, 12 > 11, go left. At 10, 10 < 11, best = 10, go right: empty. Return 10. This "closest value" question is something only an ordered structure like a BST can answer in O(h); a hash map can't.

### Why this beats scanning

A sorted array also finds the floor in O(log n), but inserting a new value into an array costs O(n). In a BST both cost O(h). If your workload mixes lookups and insertions, a balanced BST is the better fit. This is why language libraries offer ordered maps: Java's `TreeMap`, C++'s `std::map`.

### The structure of the two subtrees

At 12 we now consider only the subtree rooted at 12: `{12, 10, 14}`. It is itself a BST, and the same rule applies inside. **A BST is recursive: every subtree is a BST.** This is why the code is so short: it is the same step repeated on a smaller tree.

```
BST at 8:   [ BST at 4 ]  8  [ BST at 12 ]
BST at 12:  [ BST at 10 ]  12  [ BST at 14 ]
```

### Trace table

```
 step │ at  │ compare    │ move
──────┼─────┼────────────┼───────────
  1   │  8  │ 10 > 8     │ go right
  2   │ 12  │ 10 < 12    │ go left
```

### Reading the diagram

Node 8 is tinted done (already passed) and node 12 is tinted active. The nodes 4, 2, 6 on the left and 14 on the right are not on the path. The next node is the left child of 12. Predict whether the next comparison will be larger, smaller or equal, and what the function will return.

### What an interviewer will push on

*"Find the largest value less than or equal to a target in a BST."* "Walk down from the root. When a node's value is at most the target, record it as a candidate and go right to look for a larger one. Otherwise go left. The last candidate is the floor. It's O(h)."

> **New words**
> - **Floor / ceiling:** the largest value at most, or the smallest value at least, a given target.
> - **Predecessor:** the next smaller value in the tree.

### Check yourself

**1. What is the path of a search for 11, and where would 11 be inserted?**
8 → 12 → 10, then fall off the right of 10. It would be inserted as the right child of 10.

**2. Why is every subtree of a BST also a BST?**
The ordering rule holds for each node's whole subtree, so it holds within any smaller subtree too.

## 4
### Found

At the node 10, the comparison is **equal**: `10 == 10`. The search ends and returns the node.

### The state

```
            8   ← visited
          /   \
         4     12   ← visited
        / \    / \
       2   6  10  14
              ↑ found
```

Three nodes visited: **8, 12, 10.** Total comparisons: 3.

### The whole search

```
 step │ at  │ compare     │ move
──────┼─────┼─────────────┼───────────
  1   │  8  │ 10 > 8      │ go right
  2   │ 12  │ 10 < 12     │ go left
  3   │ 10  │ 10 == 10    │ found
```

### Insertion and deletion

Search finds. Insert uses the same path to place a new value. **Deletion** is the tricky one, with three cases:

```
1. the node is a leaf              →  just remove it
2. the node has one child          →  replace it by that child
3. the node has two children       →  replace its value with its in-order
                                      successor (the smallest in the right subtree),
                                      then delete that successor
```

Take deleting 12 from our tree. It has two children (10 and 14). Its in-order successor is the smallest value in the right subtree: **14**. Copy 14 into the node, then delete the original 14 (a leaf):

```
before:                 after deleting 12:
        8                        8
      /   \                    /   \
     4     12                 4     14
    / \    / \               / \    /
   2   6  10  14            2   6  10
```

The ordering rule still holds: everything left of 14 (just 10) is smaller. The successor is chosen because it's the **next value in order**, so putting it in the removed spot keeps the sequence sorted.

```python
def delete(node, val):
    if not node:
        return None
    if val < node.val:
        node.left = delete(node.left, val)
    elif val > node.val:
        node.right = delete(node.right, val)
    else:
        if not node.left:
            return node.right
        if not node.right:
            return node.left
        succ = node.right
        while succ.left:
            succ = succ.left
        node.val = succ.val
        node.right = delete(node.right, succ.val)
    return node
```

Deletion is also O(h).

### Duplicates

What happens if the same value appears twice? There is no single rule, and interviewers like to ask. Common choices are:

- **Disallow duplicates** (a set): ignore an insert of an existing value
- **Count them**: store a count in each node
- **Put them on one side** consistently, such as "equal goes right" (and then the rule is `left < node ≤ right`)

Say which you pick, and keep it the same everywhere (search, insert, validate). A validator that assumes strict inequality will reject a tree built with "equal goes right".

### Searching for a missing value

When the target is absent, the loop ends at `None`. In `search`, that returns `None`. The path length is again at most h. So even a failed search is O(h).

```
search 9:   8 → 12 → 10 → (left of 10: empty)     not found, 3 comparisons
```

### Reading the diagram

Nodes 8 and 12 are tinted done, and node 10 is tinted found. The caption says it is found. **Three nodes were visited out of seven**, and the tree's other four were never touched. Imagine a tree of a million nodes: the same method touches about 20 of them.

### What an interviewer will push on

*"How do you delete a node with two children?"* "Replace its value with its in-order successor, the smallest value in its right subtree, then delete that successor from the right subtree, which is easier because it has no left child. Using the predecessor works equally well."

*"How do you handle duplicate keys?"* "I'd decide on a policy up front: disallow them, store a count, or put equal keys consistently on one side. The search, insert and validation must all use the same one."

> **New words**
> - **In-order successor:** the node with the next larger value, the minimum of the right subtree.
> - **Policy:** a consistent rule, here for how duplicates are treated.

### Check yourself

**1. When deleting a node with two children, why use its in-order successor?**
It is the next value in sorted order, so placing it there keeps every left value smaller and every right value larger.

**2. How many nodes did the search for 10 visit?**
Three: 8, 12 and 10.

## 5
### Checking that a tree really is a BST

Someone hands you a tree and says it's a BST. How do you check? The obvious idea: for every node, check that its left child is smaller and its right child larger. **That accepts invalid trees**, as the opening example showed. The failure is about *whole subtrees*.

### The wrong check

```python
def is_bst_wrong(node):
    if not node:
        return True
    if node.left and node.left.val >= node.val:
        return False
    if node.right and node.right.val <= node.val:
        return False
    return is_bst_wrong(node.left) and is_bst_wrong(node.right)
```

On the broken tree from step 1 (`5 → (1, 6 → (3, 7))`), this returns True: 1 < 5 < 6, and 3 < 6 < 7. But the 3 is on the wrong side of 5.

### The right idea: pass the allowed range down

Every node lives inside an **allowed open range** `(low, high)`, narrowed by the ancestors it passed:

- Going **left** from a node with value `v`: everything must be below `v`, so `high` becomes `v`
- Going **right**: everything must be above `v`, so `low` becomes `v`

Start with `(−∞, +∞)` at the root. The picture shows these ranges beside every node:

```
                8  (−∞, ∞)
              /   \
   (−∞, 8)  4       12  (8, ∞)
           / \      / \
 (−∞, 4) 2    6    10   14  (12, ∞)
           (4, 8) (8, 12)
```

Read the left child of 8: it must lie in `(−∞, 8)`. Its right child (6) lies in `(4, 8)`: above its parent 4 **and** still below the grandparent 8. The 8 is the bound that the weak check forgets. For the node 10: `(8, 12)`: bigger than 8 (an ancestor) and smaller than 12 (its parent).

### The code

```python
def is_bst(node, low=float("-inf"), high=float("inf")):
    if not node:
        return True
    if not (low < node.val < high):
        return False
    return (is_bst(node.left, low, node.val) and
            is_bst(node.right, node.val, high))
```

Every node is checked against its **full** allowed range. Run it on the broken tree:

```
5 (−∞, ∞)   ok
 left  1: range (−∞, 5)    1 is inside   ok
 right 6: range (5, ∞)     6 is inside   ok
   left  3: range (5, 6)   3 is NOT > 5  → False
```

The 3 inherits the lower bound 5 from the ancestor, and fails it. The weak check never carried that 5 down.

### The cost

```
every node is visited once, with one range check      →  time O(n)
recursion goes as deep as the tree                    →  space O(h)
```

### Two traps with the code

1. **Using `0` or `-1` as the initial bounds** instead of ±infinity. If a node's value is negative, or very large, the check wrongly fails. Use `float("-inf")` and `float("inf")`, or `None`
2. **Using `<=` when duplicates are not allowed**, or `<` when they are placed on one side. The strictness of the comparison must match the policy for duplicates

### A second method: in-order

As step 5 of the traversal lesson noted, in-order of a valid BST is strictly increasing. So you can check validity by walking in-order and confirming each value exceeds the last. Both methods are O(n). The bounds method is the one interviewers expect first, and the in-order method is a good alternative to mention.

### Trace table, for the valid tree

```
 node │ allowed range │ inside?
──────┼───────────────┼────────
  8   │ (−∞, ∞)       │ yes
  4   │ (−∞, 8)       │ yes
  2   │ (−∞, 4)       │ yes
  6   │ (4, 8)        │ yes
 12   │ (8, ∞)        │ yes
 10   │ (8, 12)       │ yes
 14   │ (12, ∞)       │ yes
```

### Reading the diagram

Beside each node in the picture is a small label: **its allowed range**, for example `(−∞,8)` beside 4, `(4,8)` beside 6 and `(8,12)` beside 10. These are not stored in the tree, only computed during the check and passed down. Look at the label next to the 6 and say why its upper bound is 8 and not 4: which ancestor imposed it?

### What an interviewer will push on

*"Validate a binary search tree."* "Pass an allowed open interval down the recursion. Going left sets the upper bound to the current value, and going right sets the lower bound. Each node must lie strictly inside its interval. Comparing only with the parent accepts invalid trees, because a node must also respect the bounds of its more distant ancestors."

> **New words**
> - **Allowed range (bounds):** the interval a node's value must lie in, set by its ancestors.
> - **Open interval:** a range that excludes its endpoints.

### Check yourself

**1. In the picture, what is the allowed range of node 10, and why?**
(8, 12). It is in the right subtree of 8, so above 8, and in the left subtree of 12, so below 12.

**2. Why is checking only the parent insufficient?**
A node must obey every ancestor's bound, and a parent-only check forgets the grandparents' constraints.

## 6
### In-order gives sorted values

Here is a payoff of the BST rule: **walk the tree in-order, and the values come out sorted.** From the traversal lesson: left subtree, node, right subtree.

### The first three

The picture shows the first three nodes of the walk, with `2, 4, 6` collected.

```
in-order walk:   visit 2   visit 4   visit 6   visit 8   visit 10   visit 12   visit 14
output:          2         2 4       2 4 6     ...
```

The walk dives left from 8 to 4 to 2, records 2 (the smallest value in the tree, the leftmost node), goes back up to record 4, then explores 4's right side and records 6.

### The k-th smallest

Since the walk emits values in ascending order, the **k-th node visited** is the k-th smallest:

```python
def kth_smallest(root, k):
    stack, cur = [], root
    while cur or stack:
        while cur:
            stack.append(cur)
            cur = cur.left
        cur = stack.pop()
        k -= 1
        if k == 0:
            return cur.val
        cur = cur.right
```

For `k = 3`: visit 2 (k becomes 2), 4 (k becomes 1), 6 (k becomes 0): return **6**. The walk stops after three visits, at cost O(h + k) and not O(n).

### A faster method for repeated queries

If the question *"what is the k-th smallest?"* is asked many times on a changing tree, store in each node **the size of its left subtree** (or the whole subtree). Then:

```
at a node with `left_size` nodes on its left:
   k ≤ left_size      →  the answer is in the left subtree
   k == left_size + 1 →  the answer is this node
   k >  left_size + 1 →  go right, looking for k − left_size − 1
```

That descends one path, in O(h), without a walk. It's the idea behind an *order-statistic tree*. It's worth mentioning in a follow-up: "I'd augment each node with its subtree size."

### More problems that lean on in-order

| Problem | The in-order idea |
|---|---|
| **Kth smallest** | Stop at the k-th visit |
| **Validate a BST** | The sequence must be strictly increasing |
| **Minimum difference between any two nodes** | The minimum is between **adjacent** values in sorted order, so compare each node with the previous one |
| **Two-sum in a BST** | In-order gives a sorted array: use two pointers, or two iterators (one ascending, one descending) |
| **Convert to a sorted linked list or array** | In-order is already sorted |
| **Recover a BST in which two nodes were swapped** | In-order shows two "dips" where it should rise: swap those nodes |
| **Range sum** | Skip subtrees that fall outside the range, using the BST rule |

The minimum-difference problem is a nice example:

```python
def min_diff(root):
    best, prev = float("inf"), None
    stack, cur = [], root
    while cur or stack:
        while cur:
            stack.append(cur); cur = cur.left
        cur = stack.pop()
        if prev is not None:
            best = min(best, cur.val - prev)
        prev = cur.val
        cur = cur.right
    return best

# our tree: 2,4,6,8,10,12,14  →  every gap is 2  →  2
```

Closest values in a BST must be neighbours in sorted order. So one in-order pass, comparing each value with the one before it, finds the answer in O(n).

### Pruning with the BST rule

For a **range query**, "sum of all values between 5 and 11", you need not visit every node. The BST rule lets you skip whole subtrees:

```python
def range_sum(node, lo, hi):
    if not node:
        return 0
    if node.val < lo:
        return range_sum(node.right, lo, hi)     # the left side is all smaller
    if node.val > hi:
        return range_sum(node.left, lo, hi)      # the right side is all larger
    return (node.val + range_sum(node.left, lo, hi)
                     + range_sum(node.right, lo, hi))

# range_sum(tree, 5, 11) → 6 + 8 + 10 = 24
```

This visits only nodes that may be in the range, in O(h + number of matches). A hash map would scan everything.

### Trace table

```
 visit │ node │ output so far
───────┼──────┼──────────────
   1   │  2   │ 2
   2   │  4   │ 2 4
   3   │  6   │ 2 4 6
```

### Reading the diagram

Nodes 2, 4 and 6 are tinted found: the left half of the tree, and below the tree a row titled *first three* reads `2, 4, 6`. **They appear in ascending order**, though the tree itself is drawn with 8 at the top. In-order flattens a tree into sorted order. Predict the next two values the walk will produce, and where the root 8 falls.

### What an interviewer will push on

*"Find the k-th smallest element in a BST."* "In-order traversal stops after k visits, at O(h + k). If queries repeat on a changing tree, I'd store each subtree's size in the nodes and descend by comparing k to the left size."

*"Why is the minimum difference between two nodes found between neighbours in in-order?"* "Sorted order places the closest values next to each other, so the minimum gap is between some pair of adjacent values."

> **New words**
> - **Order-statistic tree:** a BST whose nodes also store subtree sizes, so the k-th smallest is found in O(h).
> - **Pruning:** skipping parts of a search that cannot contain an answer.

### Check yourself

**1. What is the 5th smallest value in our tree?**
10. The in-order is 2, 4, 6, 8, 10, 12, 14.

**2. Why can `range_sum` skip the left subtree when `node.val < lo`?**
Everything in the left subtree is smaller than the node, hence below the range's lower limit.

## 7
### Why balance matters

Every BST promise in this lesson, search, insert, delete, in O(h), assumed that h is small. **Whether it is depends on the order values arrive in.**

### The worst case

Insert the values 1, 2, 3, 4 in sorted order into an empty BST:

```
insert 1:     1
insert 2:     1
               \
                2
insert 3:     1
               \
                2
                 \
                  3
insert 4:     1
               \
                2
                 \
                  3
                   \
                    4
```

Each new value is larger than everything so far, so it goes right of the last node. The result is a **chain**, which is a linked list wearing a tree costume. The picture shows this, with the nodes slanting off to the right. Its height is n.

```
balanced tree, 1,000,000 nodes:   h ≈ 20     search  ≈ 20 steps
chain,        1,000,000 nodes:    h = 1,000,000    search up to a million steps
```

The tree has lost all its advantages. And sorted input is exactly what real data often looks like: timestamps, auto-incrementing IDs, alphabetical names.

### Random order is usually fine

If values arrive in **random** order, the tree is on average balanced, with expected height about 2 log₂ n. So a plain BST is acceptable when inserts are shuffled, and treacherous when they are not. Not something you can count on.

### The remedy: self-balancing trees

A **self-balancing BST** adjusts its shape after inserts and deletes, using **rotations**, a local rearrangement of three nodes that keeps the in-order sequence intact while changing the height:

```
rotation to the left at 1:

   1                2
    \              / \
     2     →      1   3
      \
       3
```

The in-order of both trees is `1 2 3`. The shape went from a chain of height 2 to a bushy tree of height 1. A balancing tree applies such rotations whenever one side gets too tall.

| Tree | The rule it maintains | Height guarantee |
|---|---|---|
| **AVL tree** | Two subtrees' heights differ by at most 1 | ≤ 1.44 log₂ n, strictly balanced |
| **Red-black tree** | Colouring rules that bound the longest path to twice the shortest | ≤ 2 log₂ n, fewer rotations |
| **B-tree** | Many keys per node, all leaves at one depth | Very shallow, used in databases and file systems |
| **Treap, skip list** | Randomness gives balance on average | O(log n) expected |

All give **O(log n) search, insert and delete in the worst case**, which a plain BST cannot promise.

### Where you meet them

- **Java's `TreeMap` and `TreeSet`** are red-black trees
- **C++'s `std::map` and `std::set`** are usually red-black trees
- **Python and Go have no built-in balanced tree.** Python's usual workaround is a sorted list with `bisect` (O(n) inserts but fast in practice for moderate sizes), or the third-party `sortedcontainers` library
- **Database indexes** are typically B-trees or B+ trees, designed to read few disk pages per lookup
- **The Linux kernel** schedules processes and tracks memory areas with red-black trees

In an interview, you are rarely asked to code a red-black tree. You are asked to say **why** balance matters and **what** the library provides.

### The whole answer, in one minute

> "A binary search tree keeps every node's left subtree smaller and right subtree larger, so search, insert and delete follow one root-to-leaf path and cost O(h). To validate one I pass an allowed range down, since comparing only with the parent misses ancestor bounds. An in-order walk gives the values sorted, so the k-th smallest is the k-th visit. But if values arrive sorted the tree degenerates into a chain with h equal to n, so real systems use self-balancing trees such as red-black or AVL trees, which keep O(log n) in the worst case. Java's TreeMap is one; Python has none built in."

### How to choose in practice

```
need only lookups by key?               →  hash map
need order, ranges, floor/ceiling?      →  balanced BST (TreeMap, std::map)
data on disk, large?                    →  B-tree
mostly reads, rare writes?              →  a sorted array with binary search
Python and you need order?              →  sorted list + bisect, or sortedcontainers
```

### Reading the diagram

The picture shows the degenerate shape: values 1, 2, 3, 4 with each one hanging to the right of the last. There is empty space on the left at every level. **Everything slants one way, and the tree is as tall as it has nodes.** Compare it with the balanced seven-node tree of step 1, which holds nearly twice as many nodes in height 2 as this chain does in height 3.

### What an interviewer will push on

*"What happens to a BST if you insert sorted data?"* "It degenerates into a chain, each new value going to the right of the last, so the height is n and every operation is O(n). Self-balancing trees such as AVL and red-black trees use rotations to keep the height at O(log n)."

*"Does Python have a balanced BST?"* "Not in the standard library. For ordered data I'd use a sorted list with `bisect`, or `sortedcontainers.SortedList`, and in Java I'd use `TreeMap`."

> **New words**
> - **Degenerate tree:** a tree that has become a chain, so its height equals the number of nodes.
> - **Rotation:** a local rearrangement that changes a tree's shape while preserving its in-order.
> - **AVL / red-black tree:** self-balancing BSTs with different balance rules.
> - **B-tree:** a wide, shallow tree used in databases and file systems.

### Check yourself

**1. What is the height of a BST built by inserting 1, 2, 3, 4, 5 in that order?**
4 (five nodes in a chain), so searching for 5 takes five steps.

**2. Why do databases prefer B-trees to binary trees?**
Each node holds many keys and fills a disk page, so the tree is very shallow and a lookup reads very few pages.

**3. What does a rotation preserve, and what does it change?**
It preserves the in-order sequence of the values and changes the shape and height of the tree.
