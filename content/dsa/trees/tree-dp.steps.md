## 1
### Questions about a branch

A company's org chart is a tree: the CEO at the top, managers beneath, teams beneath them. Questions that come up:

- *How many people work under this manager?*
- *How many levels deep is this team's reporting chain?*
- *What's the longest chain of command between any two people in the company?*
- *Which team has the highest total salary?*

Each question is about **a subtree**: a node together with everything below it. And each has a pleasing property: **the answer for a node can be worked out from the answers for its children.** The headcount under a manager is 1 (the manager) plus the headcounts under each direct report. You don't re-count everyone: you ask each child "how many are under you?" and add.

That is the idea behind **tree dynamic programming**, or "recursion on trees": solve small subtrees first, and combine their results upward.

### Our tree

```
              5
            /   \
           4     8
          /     / \
        11     13   4
       /  \
      7    2
```

The picture lists its values level by level: `[5, 4, 8, 11, None, 13, 4, 7, 2]`. The `None` marks a missing child: node 4 on the left has a child 11 but no right child. Our question for this lesson:

> **How tall is each node?** (The height of a node is the number of nodes on the longest path from it down to a leaf.)

### The shape of the answer

Say you stand at node 11. Its children are 7 and 2, both leaves. If you knew the heights of those two, you could tell the height at 11:

```
height(11) = 1 + max(height(7), height(2))
```

The "1 +" counts node 11 itself. The `max` picks the taller child, since the longest downward path goes through the taller of the two.

### The recursion

```python
def height(node):
    if not node:
        return 0                          # an empty subtree has height 0
    left = height(node.left)
    right = height(node.right)
    return 1 + max(left, right)
```

Three parts, and almost every tree DP problem has them:

1. **A base case** for an empty subtree: `0` here
2. **Recursive calls** on the children, which return their answers
3. **A combine step** that builds this node's answer from the children's

### Why a missing child counts as 0

The caption in this lesson says: *"1 + the taller child (0 for a missing child)."* A node with no children, a leaf, has height 1: `1 + max(0, 0)`. A node with one child, such as 4 on the left of the root, has height `1 + max(height(11), 0)`: the missing right child contributes 0 and simply loses the `max`. Defining the empty tree as **0** is what lets the same formula work on leaves and on nodes with one child with no special cases.

### The order of work is post-order

To compute `height(node)`, we first need `height(left)` and `height(right)`. So the function finishes the **children first, then the node**: that's the **post-order** traversal from the first lesson of this module. Any answer that depends on children's answers is a post-order walk.

```
leaves are done first  →  their parents  →  their parents  →  the root last
```

### The cost

```
each node is visited once; the combine step is O(1)

time    O(n)
space   O(h)      the recursion stack
```

There is no repeated work, unlike the overlapping calls of the Fibonacci example. In a tree, subtrees don't overlap, so no memoisation is needed.

### Reading the diagram

The tree is drawn with its nine slots, level by level, and one of them, the right child of 4, is empty. No heights are shown yet. In the next steps, a small label such as `h=1` will appear beside each node as it is finished, **starting from the bottom**. Predict which node gets its label first, and which gets it last.

### What an interviewer will push on

*"Compute the height of a binary tree."* "Recursively: an empty tree has height 0, and otherwise the height is 1 plus the larger of the two children's heights. It's post-order, since a node needs its children's results. O(n) time and O(h) space."

*"What is the difference between height and depth?"* "Depth is the distance from the root down to a node. Height is the distance from a node down to its deepest leaf. Depth is measured top-down, and height bottom-up."

> **New words**
> - **Tree DP / recursion on trees:** building each node's answer from its children's answers.
> - **Base case:** the answer for the smallest possible input, here an empty subtree.
> - **Combine step:** the line that builds a node's answer from its children's.
> - **Memoisation:** caching results of calls to avoid recomputing them.

### Check yourself

**1. What is the height of a leaf, and of an empty tree?**
A leaf has height 1 and an empty tree has height 0.

**2. Why does the height function need no memoisation?**
Each subtree is solved exactly once, since subtrees of a tree don't overlap.

## 2
### The first node done: 7

The function dives down from the root: 5, then 4, then 11, then 7. At **node 7**, a leaf, the first result appears.

### The call

```
height(7):
    left  = height(None)  = 0
    right = height(None)  = 0
    return 1 + max(0, 0)  = 1
```

**`h(7) = 1`.**

### The stack at this moment

The recursion has gone down the left edge, and the pending calls are:

```
height(5)     waiting for its left child
  height(4)   waiting for its left child
    height(11)   waiting for its left child
      height(7)  ← running now, about to return 1
```

Four calls are stacked. Every one of them is **waiting** for 7's answer, or for something that depends on it. This is the call stack = the path from the root to the current node, as noted in the traversal lesson.

### What the leaves tell us

The base case for *None* (0) is what makes the leaf formula work. If we instead said "a leaf has height 0" (counting edges), the formula would become `1 + max(left, right)` with the base case of `-1` for empty. Both conventions exist:

| Convention | Empty tree | Leaf | Formula |
|---|---|---|---|
| Height in **nodes** (this lesson) | 0 | 1 | `1 + max(l, r)` |
| Height in **edges** | −1 | 0 | `1 + max(l, r)` |

The formula is the same. Only the base case shifts the numbers by one. **Check which one the problem uses**, since "maximum depth of a binary tree" (LeetCode 104) counts nodes, and many textbooks count edges.

### A bottom-up picture

Think of heights as water rising from the leaves. Every leaf starts at 1. A node's height is one more than its tallest child. The values spread upward, level by level, as each node learns its children's heights.

```
level 3 (leaves):    7:1    2:1
level 2:             11: ?
level 1:             4:  ?
level 0:             5:  ?
```

The label `h=1` appears next to node 7 in the picture, since it is the first finished.

### Doing it without recursion

You can compute heights **iteratively** by processing nodes level by level in reverse (a BFS from the last level back to the first), or with the BFS round count we saw in the level-order lesson. For heights of *all* nodes, post-order with an explicit stack works too. But the recursion is the shortest, and unless the tree can be a very deep chain, it's what to write.

### Trace table

```
 finished │ left h │ right h │ result
──────────┼────────┼─────────┼────────
 node 7   │   0    │    0    │ h = 1
```

### Reading the diagram

Node 7, at the bottom left, is tinted active, and beside it appears the note `h=1`. It is the first label in the tree. **Everything above it is waiting.** Predict which node is finished next: it will be the sibling of 7 in the same parent.

### What an interviewer will push on

*"Do you count height in nodes or edges?"* "I'd confirm with the interviewer. In nodes, an empty tree is 0 and a leaf is 1. In edges, an empty tree is −1 and a leaf is 0. The recursion is the same and only the base case shifts."

> **New words**
> - **Call stack:** the list of function calls that have started and not yet returned.

### Check yourself

**1. What does `height(None)` return in the nodes convention, and what would it return in the edges convention?**
0 in nodes, and −1 in edges.

**2. How many calls are waiting on the stack when node 7 is evaluated?**
Four: the calls for 5, 4, 11 and 7 itself.

## 3
### The sibling: 2

After 7 returns, the call at node 11 moves on to its **right** child, node 2, another leaf.

### The call

```
height(2):
    left  = height(None) = 0
    right = height(None) = 0
    return 1 + 0 = 1
```

**`h(2) = 1`.**

### The state of the tree

```
              5
            /   \
           4     8
          /     / \
        11     13   4
       /  \
     7:1   2:1
```

Two labels, both 1. The parent 11 now has **both** of its children's answers and can compute its own.

### Why order of calls matters

The code evaluates `left = height(node.left)` first, then `right = height(node.right)`. So the leftmost leaf finishes first. If you swapped the two lines, the rightmost would finish first. For height it makes **no difference to the result**, only to the order in which labels appear. For some problems, such as ones that must visit the left side first, the order matters. Always note which side your code visits first.

### Siblings are independent

Computing `height(2)` does not depend on `height(7)` in any way: they are different subtrees. This independence is what makes tree problems parallel-friendly. In a distributed system, each subtree could be processed on a different machine, and the results combined at the parent. It's how MapReduce-style jobs treat hierarchical data.

### A third kind of question: sums

The same structure computes totals. *What is the sum of all values in each subtree?*

```python
def subtree_sum(node):
    if not node:
        return 0
    return node.val + subtree_sum(node.left) + subtree_sum(node.right)
```

For node 11: `11 + 7 + 2 = 20`. For node 4: `4 + 20 + 0 = 24`. The only change from height: the combine step adds instead of taking `max`.

| Question | Base case | Combine |
|---|---|---|
| Height | 0 | `1 + max(l, r)` |
| Size (node count) | 0 | `1 + l + r` |
| Sum of values | 0 | `val + l + r` |
| Does it contain a value x? | False | `val == x or l or r` |
| Is it a leaf? | | `not left and not right` |
| Number of leaves | 0 | `1 if leaf else l + r` |

Switching problem is just switching the base case and the combine line.

### Trace table

```
 finished │ left h │ right h │ result
──────────┼────────┼─────────┼────────
 node 7   │   0    │    0    │ h = 1
 node 2   │   0    │    0    │ h = 1
```

### Reading the diagram

Nodes 7 and 2 are both labelled `h=1`, and node 2 is the one currently tinted active. **Both children of 11 are now known.** The only thing left for 11 is the combine step. Predict its value before the next step: `1 + max(1, 1)`.

### What an interviewer will push on

*"Count the nodes in a binary tree."* "The size of a node is 1 plus the sizes of its two subtrees, and an empty tree is 0. It's the same post-order shape as height, with addition instead of max."

> **New words**
> - **Independent subproblems:** pieces whose answers don't depend on each other, so they can be solved separately.

### Check yourself

**1. What is the sum of the subtree rooted at 8 in our tree?**
8 + 13 + 4 = 25.

**2. Which line of the height function changes to make it count nodes?**
The combine line: `1 + max(left, right)` becomes `1 + left + right`.

## 4
### Combining at 11

Both children of 11 are done: `h(7) = 1`, `h(2) = 1`. Now node 11 itself.

### The call finishes

```
height(11):
    left  = 1       (from node 7)
    right = 1       (from node 2)
    return 1 + max(1, 1) = 2
```

**`h(11) = 2`.**

### What "2" means

The longest downward path from 11 is `11 → 7` (or `11 → 2`): two nodes. Each of the children has height 1, and 11 adds one on top.

### Equal children

When both children have the same height, it doesn't matter which `max` picks: the answer is the same. The interesting case is when they differ, and for that we need a node with unequal subtrees. Our next one will be 4.

### The picture of the waves

The labels so far:

```
          5
        /   \
       4     8
      /     / \
   11:2   13   4
   /  \
 7:1  2:1
```

Heights rise by one as you go up a chain. The labels fill from the bottom: first the leaves (1), then their parent (2). The root's label is the last one to appear, **since a post-order walk finishes the root last.**

### Balanced trees and the check

A common question: *"is this tree height-balanced?"* A tree is balanced if, **at every node**, the heights of its two subtrees differ by at most 1. That needs the **heights** of children, computed bottom-up, and a comparison at every node. We can do both in one pass by returning a sentinel such as `-1` to signal "unbalanced somewhere below":

```python
def is_balanced(root):
    def h(node):
        if not node:
            return 0
        l = h(node.left)
        if l == -1:
            return -1
        r = h(node.right)
        if r == -1 or abs(l - r) > 1:
            return -1
        return 1 + max(l, r)
    return h(root) != -1
```

If any subtree is unbalanced, `-1` bubbles up and stops further work. A tempting simpler version calls `height()` separately at every node, which is O(n²) in the worst case, as each call recomputes heights below. The combined version is O(n).

This is an important idea, and a taste of the next steps: **one function can return a number that carries an extra signal**, here `-1` for "failed". Later we'll separate "what I return" from "what I record."

### Trace table

```
 finished │ left h │ right h │ result
──────────┼────────┼─────────┼────────
 node 7   │   0    │    0    │ h = 1
 node 2   │   0    │    0    │ h = 1
 node 11  │   1    │    1    │ h = 2
```

### Reading the diagram

Node 11 is tinted active and shows `h=2`, while 7 and 2 below it show `h=1`. **A label has appeared one level above its children.** The pattern now is clear: each label equals one more than the larger of the two below. Predict the next label to appear, which is for node 4, its parent, and predict its value.

### What an interviewer will push on

*"Check whether a binary tree is height-balanced in O(n)."* "Compute heights bottom-up, and return a sentinel such as −1 if a subtree is unbalanced or a child already reported failure. Each node is visited once. Calling a separate height function at every node would repeat work and be O(n²) on a skewed tree."

> **New words**
> - **Height-balanced:** at every node, the two subtrees' heights differ by at most one.
> - **Sentinel value:** a special return value, like −1, signalling a failure.

### Check yourself

**1. What is the height of node 11 and why?**
2: it has two leaf children of height 1, and it adds itself.

**2. Why is the one-pass balance check O(n) while the naive one is O(n²)?**
The naive one recomputes heights from scratch at every node. The one-pass version computes each height once and passes it up.

## 5
### Node 4: a missing child

Now the parent of 11, the node **4** on the left. It has one child (11) and **no right child.**

### The call

```
height(4):
    left  = height(11) = 2
    right = height(None) = 0           ← the missing child
    return 1 + max(2, 0) = 3
```

**`h(4) = 3`.**

### The missing child

This is the first node with unequal children, and also the first with a missing one. The formula doesn't need to know. The `None` child returns 0 from the base case, so `max(2, 0)` picks the real child. **Treating "nothing" as zero** is the trick that avoids a pile of `if node.left` and `if node.right` checks.

Compare with code that checks explicitly:

```python
def height_ugly(node):
    if not node.left and not node.right:
        return 1
    if not node.left:
        return 1 + height_ugly(node.right)
    if not node.right:
        return 1 + height_ugly(node.left)
    return 1 + max(height_ugly(node.left), height_ugly(node.right))
```

Four cases instead of one, and it crashes if the whole tree is `None`. The base-case-on-None version handles all four situations and the empty tree.

### Why `max` and not `+`

At node 4, the height is 3: the path `4 → 11 → 7`. It does **not** add the left and right heights (that would give 2 + 0 + 1 = 3, coincidentally equal here, but wrong in general). Height is the length of the **longest single downward path**, so we take the taller side only. At a node with two children of heights 3 and 2, the height is 1 + 3 = 4, not 1 + 5 = 6.

Keep this in mind for the next-but-one steps: the *sum* of the two sides is something else, the **longest path passing through the node**, which will matter for the diameter.

### What the picture is telling you

```
                5
              /   \
          4:3      8
          /       / \
      11:2      13   4
      /  \
   7:1   2:1
```

The left side of the root is a tall, thin branch: 3 levels deep under 4. The right side is going to be shallower and bushier. When the root combines them, the taller one wins.

### Trace table

```
 finished │ left h │ right h │ result
──────────┼────────┼─────────┼────────
 node 7   │   0    │    0    │ h = 1
 node 2   │   0    │    0    │ h = 1
 node 11  │   1    │    1    │ h = 2
 node 4   │   2    │    0    │ h = 3
```

### The cost so far

Four nodes processed out of nine, each in O(1). Nothing was recomputed. The total will be nine O(1) combine steps.

### Reading the diagram

Node 4 is tinted active and shows `h=3`, the largest label so far. Below it, the labels 2, 1, 1. **The right slot under node 4 is empty**, and it contributed 0. Check the label by finding the longest downward path from 4 yourself, and counting the nodes on it.

### What an interviewer will push on

*"Why doesn't a missing child need special handling?"* "The base case returns 0 for an empty subtree, so `max(left, 0)` already picks the real child. That gives one formula for leaves, nodes with one child and nodes with two."

> **New words**
> - **Skewed (lopsided):** a tree with one branch much deeper than the other.

### Check yourself

**1. What is `h(4)` if its only child had height 5?**
6.

**2. Why is the height `1 + max(left, right)` and not `1 + left + right`?**
Height is the longest single downward path, so only the taller side counts.

## 6
### The right side begins: 13

The walk now leaves the left branch and goes to the root's right child, 8, and its left child **13**, a leaf.

### The call

```
height(13):
    left = 0,  right = 0
    return 1
```

**`h(13) = 1`.**

### Where the call stack is

After finishing the whole left subtree of the root (4 and everything below), `height(5)` is still waiting. It called `height(4)`, which returned 3, and it is now making its second call, `height(8)`, which itself begins with `height(13)`:

```
height(5)      has left = 3, waiting for right
  height(8)    waiting for its left child
    height(13) ← running now
```

Three calls on the stack. Compare with a few steps ago, when four were stacked at node 7. The stack grows and shrinks as the walk goes down and back up. **Its maximum depth is the height of the tree**: 4 here, at node 7 or 2.

### The stack stays small relative to the tree

Nine nodes in total, but at most four calls waiting at any moment. That is the O(h) space claim in action. For a balanced tree of a million nodes, the stack never exceeds about 20 frames.

### A thought on parallelism

At this moment, the left half of the tree is finished: its answer is `h(4) = 3`. That result is stored in the stack frame of `height(5)`. The left half could have been computed on a different machine or thread, with only the number 3 sent back. **Only the answer for a subtree matters to its parent, never its internal details.** This is the "optimal substructure" property: a node's answer depends only on its children's answers, never on how they were computed.

### The distinction to hold on to

What the parent needs from a child can be **less** than everything the child computes. For height, the child tells the parent a single number: its height. In the diameter problem later in this lesson, the child returns height but also *records* a second value on the side. Planting that idea early: **what a child returns to its parent** and **what the child computes and keeps** are not always the same.

### Trace table

```
 finished │ left h │ right h │ result
──────────┼────────┼─────────┼────────
 node 7   │   0    │    0    │ h = 1
 node 2   │   0    │    0    │ h = 1
 node 11  │   1    │    1    │ h = 2
 node 4   │   2    │    0    │ h = 3
 node 13  │   0    │    0    │ h = 1
```

### Reading the diagram

Node 13, in the lower middle of the tree, is tinted active with `h=1`. The labels already on the left side, 1, 1, 2 and 3, **stay in place**: they are finished and will not change. The right half has only begun. Predict the next two nodes to be finished: its sibling, and then their parent.

### What an interviewer will push on

*"How much memory does the recursion use at its peak?"* "One frame per node on the current root-to-node path, so the height of the tree. In our example that's four frames at most, out of nine nodes."

> **New words**
> - **Optimal substructure:** the property that a problem's answer can be built from answers to smaller versions of the same problem.

### Check yourself

**1. How many calls are stacked while node 13 is running?**
Three: 5, 8 and 13.

**2. What does the parent of a subtree need from it, for the height problem?**
Only one number: the subtree's height.

## 7
### The sibling: the other 4

The right child of 8 is another node with the value **4**, a leaf. (Two different nodes can hold the same value. Heights depend on the position in the tree, not on the number stored.)

### The call

```
height(4)   [the one under 8]:
    left = 0, right = 0
    return 1
```

**`h = 1`.** The label appears at index 6 in the picture.

### The same value twice

Node 4 appears twice in our tree: once on the left (height 3) and once here (height 1). In the diagram, the two have different labels because the **nodes** are different objects in different positions. This is a reminder to think in terms of nodes and not values, especially in problems like *"find the subtree that appears twice"*, where you compare shapes and values together.

```python
# a tempting bug: using values as dictionary keys for per-node data
height_of = {}
height_of[node.val] = h        # ✗ two nodes with value 4 overwrite each other
height_of[node] = h            # ✓ key on the node itself
```

### Symmetric result

Both children of 8 are leaves with height 1. Their parent can now be computed. The tree under 8 is the right-hand mirror of what we did under 11: two leaf children, then a parent.

```
       8
      / \
   13:1  4:1
```

### How many nodes remain

Done: 7, 2, 11, 4 (left), 13, 4 (right). Remaining: 8 and 5. Two more combine steps.

### Counting leaves, nodes and levels at once

A single traversal can answer several questions. Because each node's answer comes up through the recursion, you can return a tuple:

```python
def summarise(node):
    if not node:
        return 0, 0, 0              # height, size, leaves
    lh, ls, ll = summarise(node.left)
    rh, rs, rl = summarise(node.right)
    leaf = 1 if not node.left and not node.right else 0
    return 1 + max(lh, rh), 1 + ls + rs, leaf + ll + rl

summarise(tree)    # (4, 9 - 1 = 8?)
```

Count our tree: the values `[5, 4, 8, 11, None, 13, 4, 7, 2]` have **eight real nodes** (the `None` is a gap, not a node). So the call returns `(4, 8, 4)`: height 4, size 8, with 4 leaves (7, 2, 13 and the second 4). Returning a tuple is a clean way of answering many questions in one pass.

### Trace table

```
 finished │ left h │ right h │ result
──────────┼────────┼─────────┼────────
 node 7   │   0    │    0    │ h = 1
 node 2   │   0    │    0    │ h = 1
 node 11  │   1    │    1    │ h = 2
 node 4   │   2    │    0    │ h = 3
 node 13  │   0    │    0    │ h = 1
 node 4'  │   0    │    0    │ h = 1
```

### Reading the diagram

The lower right node, 4, is tinted active and labelled `h=1`, as is 13 beside it. **Two leaves under 8, both with height 1.** Both children of 8 are known, which means 8 can be computed next. Predict its label.

### What an interviewer will push on

*"Why key a dictionary by node and not by value?"* "Different nodes can hold equal values, and a value-keyed dictionary would mix up their data. Keying by the node object, or its identity, keeps them separate."

> **New words**
> - **Tuple return:** returning several results at once from a recursive function.

### Check yourself

**1. How many leaves does our tree have?**
Four: 7, 2, 13 and the second 4.

**2. Why can the same value appear with different heights?**
Height belongs to a position in the tree, not to the number stored there.

## 8
### Combining at 8

Both children of 8 are leaves of height 1.

### The call

```
height(8):
    left  = 1       (13)
    right = 1       (4)
    return 1 + max(1, 1) = 2
```

**`h(8) = 2`.**

### The tree so far

```
              5
            /   \
         4:3     8:2
         /      /  \
      11:2   13:1  4:1
      /  \
   7:1   2:1
```

Every node except the root has a label. The root needs just two: its left answer (3) and its right (2).

### Why we never look inside again

Notice that to finish node 5, **we won't re-enter** any of the labelled nodes. Their results are in hand. That is the efficiency of the method: each node is entered once, its answer computed once, and passed up. Compare with the naive plan "to find the height of the root, find the longest path by listing every root-to-leaf path and counting". That repeats the shared top parts of every path.

```
naive: list paths  5-4-11-7, 5-4-11-2, 5-8-13, 5-8-4  →  re-walks 5, 4, 11, ...
tree DP: each node once
```

### The idea of "answers flow upward"

A way to hold the pattern in mind: information flows **up** the tree. Leaves know their answers at once. Each parent waits for its children, combines them, and hands the result on. The root's answer is the answer to the whole problem.

```
leaves ──▶ parents ──▶ grandparents ──▶ root
  1          2            3              4
```

There are also problems where information flows **down**, such as passing the allowed range in the BST validation. And some do both. A useful question for any tree problem: *which way does the information travel?*

| Direction | Example | Carried by |
|---|---|---|
| **Up** (children → parent) | Height, size, sum, diameter | Return values |
| **Down** (parent → children) | BST bounds, path sum so far, depth | Function arguments |
| Both | Count nodes equal to their ancestor's maximum | Arguments down, return values up |

### Path sum, a "down" example

*"Is there a root-to-leaf path whose values add up to 22?"* Pass the remaining target **down**:

```python
def has_path_sum(node, target):
    if not node:
        return False
    target -= node.val
    if not node.left and not node.right:
        return target == 0
    return (has_path_sum(node.left, target) or
            has_path_sum(node.right, target))

# our tree, target 22:  5 + 4 + 11 + 2 = 22  →  True
```

The path 5 → 4 → 11 → 2 sums to 22. The answer is a yes/no that flows up as `or`, while the shrinking target flows down.

### Trace table

```
 finished │ left h │ right h │ result
──────────┼────────┼─────────┼────────
 node 13  │   0    │    0    │ h = 1
 node 4'  │   0    │    0    │ h = 1
 node 8   │   1    │    1    │ h = 2
```

### Reading the diagram

Node 8, in the right half, is tinted active and shows `h=2`, with its two leaf labels below. The left half's top label, `h=3` at node 4, is still there. **Only the root remains unlabelled.** Say what it will be before the next step: the taller of 3 and 2, plus one.

### What an interviewer will push on

*"Does information in a tree problem flow up or down?"* "Either or both. Heights, sizes and sums flow up as return values. Bounds, remaining targets and depths flow down as arguments. Naming the direction tells me what the function signature and return value should be."

*"Has a root-to-leaf path with a given sum?"* "Pass the remaining target down, subtracting each node's value, and at a leaf check whether it reached zero. Return true if either side finds one."

> **New words**
> - **Information flow:** which direction a value travels in the recursion, down as arguments or up as returns.

### Check yourself

**1. Which direction does the allowed range flow in BST validation?**
Down, as arguments to the recursive calls.

**2. In `has_path_sum`, why is the check done at a leaf and not at any node?**
The problem asks about root-to-leaf paths, so only a complete path ending at a leaf counts.

## 9
### The root: height 4

The last node: **5**, the root. Its left child 4 has height 3, its right child 8 has height 2.

### The call

```
height(5):
    left  = 3        (node 4, the tall branch)
    right = 2        (node 8)
    return 1 + max(3, 2) = 4
```

**`h(5) = 4`.** The tree has four levels (counting nodes).

### The complete labelling

```
                5:4
              /     \
          4:3         8:2
          /          /   \
      11:2        13:1    4:1
      /  \
   7:1    2:1
```

In order of completion: 7, 2, 11, 4, 13, 4, 8, 5 — the **post-order** of the tree. The picture's labels appear in exactly that order, and the root's is last. That's the post-order property in action: every node waits for both subtrees.

### What the 4 means

The longest root-to-leaf path is `5 → 4 → 11 → 7` (or `→ 2`): **four nodes.** The taller side decided the answer, and the shorter side (`8`, with height 2) did not matter to the root's height. But it may matter for the next question.

### The whole thing in one function

```python
def height(node):
    if not node:
        return 0
    return 1 + max(height(node.left), height(node.right))
```

Two lines. The recursion does the rest. This is one of the shortest non-trivial functions you will write, and a model for many longer ones.

### The cost

```
time    O(n)   nine calls that did work, plus ten that hit None (n + 1 empty children)
space   O(h)   at most four frames deep
```

Eight real nodes have, together, `n + 1 = 9` empty slots hanging below them, each a call that returns 0 immediately. So the total calls are `2n + 1 = 17`. A useful fact: a binary tree with n nodes has exactly n + 1 empty child positions.

### Setting up the last step

We computed height. But here is a question where height isn't enough: **what is the longest path between any two nodes**, not necessarily through the root? This is the **diameter**. A path can go down one side and up the other. For the root, the longest path through it would use both children: `3 + 2 = 5` edges, or 6 nodes: `7 → 11 → 4 → 5 → 8 → 13`.

The height function returns one number per node. The diameter needs a second number, the best "turn here" path, **while still returning the height** to the parent. That's the final step.

### Trace table

```
 finished │ left h │ right h │ result
──────────┼────────┼─────────┼────────
 node 7   │   0    │    0    │ h = 1
 node 2   │   0    │    0    │ h = 1
 node 11  │   1    │    1    │ h = 2
 node 4   │   2    │    0    │ h = 3
 node 13  │   0    │    0    │ h = 1
 node 4'  │   0    │    0    │ h = 1
 node 8   │   1    │    1    │ h = 2
 node 5   │   3    │    2    │ h = 4
```

### Reading the diagram

Node 5 at the top is tinted active, with `h=4`, and every node in the tree now carries a label. **The labels increase as you climb**: 1 at the leaves, 4 at the root. The tall left branch is clearly the deeper one. Count the edges on the longest path through the root: the left height plus the right height. That number is the next step's answer.

### What an interviewer will push on

*"How many recursive calls does the height function make on a tree with n nodes?"* "2n + 1: one for each node and one for each of its n + 1 empty child positions. The work is O(n)."

> **New words**
> - **Diameter:** the length of the longest path between any two nodes, which need not pass through the root.

### Check yourself

**1. In what order were the labels completed, and what is that traversal called?**
7, 2, 11, 4, 13, 4, 8, 5, which is post-order.

**2. How many empty child positions does a tree with n nodes have?**
n + 1.

## 10
### Return one thing, record another

The height of a node is what its **parent** needs to know. But the **diameter** question, the longest path between any two nodes, needs something that isn't the parent's business.

### What the longest path looks like

Any path between two nodes goes **up** from one, turns at some node (the highest point of the path), and goes **down** to the other. For that turning node, the longest such path is:

```
longest path turning at node = (height of left side) + (height of right side)
```

Taking heights in nodes minus one for the edge count: for node 5, the left side has height 3 and the right 2, so the path through 5 has `3 + 2 = 5` edges.

```
          5
        /   \
       4     8
      /     / \
    11    13   4
   /  \
  7    2

path:  7 → 11 → 4 → 5 → 8 → 13       5 edges, 6 nodes
```

The picture highlights a path of this kind: nodes 7, 11, 4, 5, 8 and a leaf 4 on the right (index 6), which is the same length as ending at 13, since both leaves of 8 have height 1.

### The best path doesn't have to go through the root

For some trees, the longest path lies entirely inside a subtree: a very deep left branch with a thin right side. So we must consider the turn at **every** node, and keep the largest.

### Two different jobs for one function

At each node, we have two things to do:

1. **Return** to the parent: the node's **height** (the parent needs it to compute its own height)
2. **Record**, on the side: `left + right`, the longest path **turning here**, if it beats the best so far

These are different numbers with different purposes. The height travels **up** the recursion as the return value. The best diameter is stored in a variable outside the recursion.

```python
def diameter(root):
    best = 0
    def height(node):
        nonlocal best
        if not node:
            return 0
        left = height(node.left)
        right = height(node.right)
        best = max(best, left + right)     # record: the path turning at this node
        return 1 + max(left, right)        # return: the height, for the parent
    height(root)
    return best

# our tree → 5
```

### The most common mistake

Returning the diameter-at-this-node up to the parent, instead of the height. Then the parent adds a *path* (which can bend) to another path, creating a shape that isn't a valid path (a path can bend only once). The caption puts it plainly:

> **Say what the function returns and what it records. It is the whole idea.**

If an interviewer asks "what does your recursive function return?" and you can say "the height of the subtree, while updating the global best with `left + right`," you've shown you understand the problem.

### Why `left + right` and why `1 + max`

```
returned:  1 + max(left, right)    a single downward path: can extend upward
recorded:  left + right            a bent path through here: cannot extend further
```

A path that has already turned at this node can't continue upward and still be a simple path. So only the single-sided height goes up.

### The trace on our tree

```
 node │ left │ right │ recorded (left + right) │ best so far │ returned
──────┼──────┼───────┼─────────────────────────┼─────────────┼─────────
  7   │  0   │   0   │ 0                       │ 0           │ 1
  2   │  0   │   0   │ 0                       │ 0           │ 1
 11   │  1   │   1   │ 2                       │ 2           │ 2
  4   │  2   │   0   │ 2                       │ 2           │ 3
 13   │  0   │   0   │ 0                       │ 2           │ 1
  4'  │  0   │   0   │ 0                       │ 2           │ 1
  8   │  1   │   1   │ 2                       │ 2           │ 2
  5   │  3   │   2   │ 5                       │ 5           │ 4
```

The best is **5 edges**, found at the root. Notice nodes 11, 4 and 8 each recorded 2, and none beat it.

### The same pattern, three more problems

| Problem | Returns to the parent | Records on the side |
|---|---|---|
| **Diameter** | Height | `left + right` |
| **Maximum path sum** (values can be negative) | Best downward sum, floored at 0 | `val + left + right` |
| **Longest same-value path** | Longest downward run of equal values | The two runs joined at this node |
| **Binary tree cameras** | A state (covered, has camera, needs cover) | Number of cameras so far |
| **House robber III** | A pair: best with / without robbing this node | (none: the pair is returned) |

For the **maximum path sum** on our tree, the best path is `7 + 11 + 4 + 5 + 8 + 13 = 48`. Each node returns the best *downward* sum (so a parent can extend it), and records the best *bent* sum through itself:

```python
def max_path_sum(root):
    best = float("-inf")
    def down(node):
        nonlocal best
        if not node:
            return 0
        left = max(down(node.left), 0)         # ignore negative branches
        right = max(down(node.right), 0)
        best = max(best, node.val + left + right)
        return node.val + max(left, right)
    down(root)
    return best
```

The `max(..., 0)` drops a branch that would reduce the total. Same skeleton as the diameter, with sums in place of counts.

### The whole answer, in one minute

> "These are post-order problems: each node's answer is built from its children's. For height, an empty tree is 0 and a node is 1 plus the taller child. For the diameter, the longest path bends at some node, and at that node it has length left height plus right height. So the function returns the height, which the parent needs, and records `left + right` into a running best on the side. Returning the bent path instead would let a parent extend a path that has already turned. Each node is visited once, so O(n) time and O(h) space."

### Reading the diagram

The tree carries all eight labels, and six nodes are highlighted: 7, 11, 4, 5, 8 and the 4 on the right: **the longest path.** It climbs from the deepest leaf on the left, turns at the root and descends the right side. Its length is the sum of the two heights at the turning node. Say which node it turns at, and which two numbers are added.

### What an interviewer will push on

*"Find the diameter of a binary tree."* "A post-order recursion that returns each node's height and, as a side effect, updates a global maximum with left height plus right height, the longest path bending at that node. The answer is that maximum. It's O(n)."

*"Find the maximum path sum, where values can be negative."* "The same shape: each node returns its best downward sum, ignoring negative branches by flooring them at zero, and records `val + left + right` as a candidate for the global best."

> **New words**
> - **Turning node:** the highest node of a path, where it changes from going up to going down.
> - **Nonlocal:** a Python keyword letting an inner function update a variable of the enclosing function.
> - **Return versus record:** what a call passes to its parent versus what it keeps on the side.

### Check yourself

**1. What is the diameter of our tree in edges, and at which node does the longest path turn?**
5 edges, turning at the root, 5, with left height 3 and right height 2.

**2. Why must the function return the height and not the bent path?**
A bent path has already turned and cannot be extended upward by the parent, so passing it up would produce an invalid path.

**3. What changes between the diameter and the maximum path sum?**
The combine arithmetic: sums of values instead of counts of edges, with negative branches dropped. The returned-versus-recorded structure is identical.
