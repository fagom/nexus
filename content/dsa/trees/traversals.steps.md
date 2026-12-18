## 1
### A family tree, not a list

A list is a single line of people: one in front of the next. A **tree** is more like a family chart. One person sits at the top, with children below, and each of those children may have children of their own. Nobody has two parents on the chart, and nothing loops back to an ancestor.

A **binary tree** adds one rule: **each node has at most two children**, called *left* and *right*. Our running example has seven nodes:

```
            4
          /   \
         2     6
        / \   / \
       1   3 5   7
```

Some words you'll use constantly:

| Word | Meaning | In this tree |
|---|---|---|
| **Root** | The top node, with no parent | 4 |
| **Leaf** | A node with no children | 1, 3, 5, 7 |
| **Parent / child** | A node and the nodes directly below it | 2 is the parent of 1 and 3 |
| **Subtree** | A node together with everything below it | the subtree at 2 is {2, 1, 3} |
| **Depth** | Steps from the root down to a node | 4 is depth 0, 2 is depth 1, 1 is depth 2 |
| **Height** | Steps from a node down to its deepest leaf | height of the whole tree is 2 |

In code, a node is a small object, much like a linked list node, but with two pointers:

```python
class TreeNode:
    def __init__(self, val, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right
```

### What does "walk the tree" mean?

For a list the answer is obvious: start at the head and follow `next`. A tree has no single "next". At the root there are two ways to go. To **traverse** a tree means to visit every node exactly once, in some **order**, and the interesting part is that there are several sensible orders.

Think of a museum with a main hall, and a left wing and right wing, each with their own rooms. A guard on a tour has to decide: *do I check the main hall first, then the wings? Or the left wing, then the hall, then the right?* Those are different tours, and each suits a different job.

### The depth-first idea

All three orders in this lesson are **depth-first**: go as deep as you can down one side before coming back up and trying the other. It is natural to express with **recursion**, from the recursion lesson: "to walk the tree, walk the left subtree, walk the right subtree." The only thing that varies is **where you look at the node itself**:

```
pre-order   NODE, left, right      "look at it first, then explore"
in-order    left, NODE, right      "left side, then it, then the right side"
post-order  left, right, NODE      "explore everything below it, then look at it"
```

The names tell you where the node sits relative to its children: **pre**fix (before), **in**fix (between) and **post**fix (after).

### The three functions

```python
def preorder(node, out):
    if not node:
        return
    out.append(node.val)          # visit the node
    preorder(node.left, out)
    preorder(node.right, out)

def inorder(node, out):
    if not node:
        return
    inorder(node.left, out)
    out.append(node.val)          # visit the node
    inorder(node.right, out)

def postorder(node, out):
    if not node:
        return
    postorder(node.left, out)
    postorder(node.right, out)
    out.append(node.val)          # visit the node
```

They are the same function with one line moved. That is the whole lesson in six lines, and the rest is learning to *see* what each order does and when it is useful.

### The base case

`if not node: return` is the recursion's stopping rule: an **empty subtree** (a missing child, which is `None`) has nothing to visit. Every leaf calls the function twice on `None`, and both calls end at once. This also handles an empty tree for free.

### The results on our tree

```
pre-order    4 2 1 3 6 5 7
in-order     1 2 3 4 5 6 7
post-order   1 3 2 5 7 6 4
```

We will build each of these one node at a time. Before the next step, try writing pre-order yourself: begin at 4, go left as far as possible, and note each node as you first arrive at it.

### The cost

```
every node is visited once, doing O(1) work       →  time O(n)

space: the recursion goes as deep as the tree is tall
       balanced tree:           height ≈ log₂ n    →  O(log n)
       lopsided (a long chain): height = n         →  O(n)
```

So the space is **O(h)**, where h is the height, not O(n). It's a common thing to say wrongly in interviews.

### Reading the diagram

The picture draws the seven-node tree, with the root 4 at the top. It is drawn from a list of values, `[4, 2, 6, 1, 3, 5, 7]`, read level by level: the root, then the two nodes below it, then the four below those. Nothing is highlighted yet. Before the next step, predict the first three nodes of a pre-order walk.

### What an interviewer will push on

*"What is the difference between the three depth-first orders?"* "They differ only in when the node is handled relative to its two subtrees: before them (pre-order), between them (in-order) or after them (post-order). All visit every node once, so O(n) time and O(h) space."

*"What is the space complexity of a recursive traversal?"* "O(h), the height of the tree, for the call stack. It is O(log n) for a balanced tree and O(n) for a chain."

> **New words**
> - **Tree / binary tree:** a branching structure with a root, where each node has at most two children.
> - **Root, leaf, subtree:** the top node, a node with no children, and a node together with all its descendants.
> - **Traversal:** visiting every node of a structure once, in some order.
> - **Depth-first:** going as deep as possible down one branch before backing up.
> - **Height (h):** the number of steps from the root to the deepest leaf.

### Check yourself

**1. How many leaves does our tree have, and which?**
Four: 1, 3, 5 and 7.

**2. Why is the space cost O(h) and not O(1) for a recursive traversal?**
Each pending call waits on the call stack, so the stack grows as deep as the tree's height.

## 2
### Pre-order: the node first

**Pre-order** handles the node **before** either child. Rule: *visit the node, then walk the left subtree, then walk the right subtree.* The frame for this step shows the beginning of a walk, with 4, 2 and 1 already visited.

### Following the calls

Let me write out exactly what the computer does. Indentation shows how deep the calls are:

```
preorder(4)           visit 4        out = [4]
  preorder(2)         visit 2        out = [4, 2]
    preorder(1)       visit 1        out = [4, 2, 1]
      preorder(None)  return
      preorder(None)  return
    ← back in preorder(2): the left subtree is done, now its right
    preorder(3)       visit 3        out = [4, 2, 1, 3]
      ...
```

The first three nodes visited are **4, then 2, then 1**: straight down the left edge of the tree. That's what *depth-first* means: dive left until you cannot go further, and only then think about the right.

### Why we visit 4 first

The moment we enter a call, the first thing the code does is record the node. We do this **before** looking at either child. So the parent always appears in the output before everything beneath it. In `[4, 2, 1, ...]`, the 4 precedes all of its descendants, and the 2 precedes 1 and 3.

### What pre-order is for

Because a parent always comes before its descendants, the pre-order list is like a **recipe to rebuild the tree**: read the root, then everything that belongs to the left side, then everything that belongs to the right.

- **Copying a tree**: create the node first, then copy its children and attach them
- **Serialising a tree** to save or send it: write the root, then the left, then the right. Mark missing children with a special token, like `#`, so the shape can be recovered
- **Printing a directory tree** with folders before their contents, like the `tree` command
- **Evaluating a prefix expression**, like `+ 3 * 4 2`

Serialising our tree, with `#` for an empty child:

```
4 2 1 # # 3 # # 6 5 # # 7 # #
```

Read it back in the same order and you reconstruct the exact tree. That is how Leetcode's "serialize and deserialize a binary tree" is solved.

### The path and the stack

At the moment of visiting 1, the pending calls are `preorder(4)`, `preorder(2)` and `preorder(1)`: the **path from the root down to the current node.** Remember that: the recursion stack always equals the path from the root to the node we're at. We will use that idea again in the tree-DP lesson, where the answer builds along the way back up.

### The iterative version

Recursion uses the computer's call stack. For a very deep tree, say a chain of a hundred thousand nodes, Python's recursion limit would stop us. The cure, as in the stack lesson, is **your own stack**:

```python
def preorder_iter(root):
    out, stack = [], [root] if root else []
    while stack:
        node = stack.pop()
        out.append(node.val)
        if node.right:
            stack.append(node.right)     # right first...
        if node.left:
            stack.append(node.left)      # ...so the left is popped first
    return out
```

**Why push the right child before the left?** A stack gives back the last thing pushed first. We want to visit the left subtree first, so it must go on top.

Trace on our tree:

```
stack [4]            pop 4, push 6 then 2     out [4]          stack [6, 2]
pop 2, push 3 then 1                          out [4, 2]       stack [6, 3, 1]
pop 1 (a leaf)                                out [4, 2, 1]    stack [6, 3]
```

After three pops the output is `[4, 2, 1]`, exactly what the picture shows.

### Trace table

```
 call              │ action │ visit order so far
───────────────────┼────────┼───────────────────
 preorder(4)       │ visit  │ 4
 preorder(2)       │ visit  │ 4 2
 preorder(1)       │ visit  │ 4 2 1
```

### Reading the diagram

The tree has three nodes tinted found: 4 at the top, 2 below it and 1 at the bottom left, and the node 3 is tinted active (it is next). Below the tree, an array titled *visit order* reads 4, 2, 1. **The visited nodes form a path down the left side.** Predict the next four nodes in the visit order before the next step.

### What an interviewer will push on

*"Serialise a binary tree."* "Pre-order, writing a marker for each empty child. The root comes first, followed by the entire left subtree, then the right, so reading the same stream in the same order rebuilds the tree uniquely."

*"Write pre-order without recursion."* "Use a stack. Pop a node, record it, push the right child then the left, so the left is popped next."

> **New words**
> - **Pre-order:** node, then left subtree, then right subtree.
> - **Serialise:** turn a structure into a flat sequence that can be stored or sent.
> - **Sentinel / marker:** a special value, like `#`, standing for an empty child.

### Check yourself

**1. What is the pre-order of a tree whose root is 1, with left child 2 and right child 3?**
`1, 2, 3`.

**2. In the iterative version, why is the right child pushed before the left?**
A stack returns the most recently pushed item first, and the left child must be visited first.

## 3
### Pre-order, completed

Pre-order finishes the left subtree, then the right: **4, 2, 1, 3, 6, 5, 7.** Every node has been visited exactly once.

### The whole call tree

Writing every call out in full for seven nodes is long, but it is worth doing once to see the shape. Each node is visited the moment its call begins:

```
preorder(4)                 visit 4
├─ preorder(2)              visit 2
│  ├─ preorder(1)           visit 1
│  └─ preorder(3)           visit 3
└─ preorder(6)              visit 6
   ├─ preorder(5)           visit 5
   └─ preorder(7)           visit 7
```

Reading the output from the top of this list down gives `4 2 1 3 6 5 7`. In other words, **pre-order is the order of the lines when you print the call tree**: parents first, siblings left to right. That is why it matches how you would draw an indented outline of the tree.

### A trick for reading orders off a drawing

You don't need to run the code to find the three orders. A neat paper method: **draw a dot on each node** and trace a line around the whole tree, hugging its outline, starting at the left of the root and walking counter-clockwise.

```
        4
      /   \
     2     6
    / \   / \
   1   3 5   7

dot on the LEFT of each node  →  pre-order  (you meet the left dot first)
dot BELOW each node           →  in-order
dot on the RIGHT of each node →  post-order (you meet the right dot last)
```

Walk around the outline and read off the nodes in the order you meet the dots. It's an easy way to check an answer on a whiteboard.

### Memory: the path versus the output

At any moment, the recursion stack holds the **path** from the root to the current node, at most h entries. The output holds all the nodes visited so far. The first is the working memory, the second is the result. If the question only asks you to *count* or *sum*, you don't need the output list at all, and the space is just O(h).

### Where is the code that decides the order?

Look back at the recursive function:

```python
def preorder(node, out):
    if not node:
        return
    out.append(node.val)       # ← this one line decides pre-order
    preorder(node.left, out)
    preorder(node.right, out)
```

Move that line one place down and you have in-order. Move it to the end and you have post-order. **The position of a single line is the only difference**, and interviewers like to ask you to transform one traversal into another for exactly this reason.

### Using pre-order to find a path

A task that uses pre-order's "parent first" property: print every **root-to-leaf path**.

```python
def paths(node, path, out):
    if not node:
        return
    path.append(node.val)
    if not node.left and not node.right:      # a leaf: the path is complete
        out.append(path[:])                   # copy it
    paths(node.left, path, out)
    paths(node.right, path, out)
    path.pop()                                # undo: back out of this node
```

For our tree: `[4,2,1]`, `[4,2,3]`, `[4,6,5]`, `[4,6,7]`. The `path.pop()` at the end is the **backtracking** step (you will meet it in the backtracking module): after exploring a node's subtrees, take the node off the path.

### Trace table

```
 call              │ visit order so far
───────────────────┼────────────────────
 preorder(4)       │ 4
 preorder(2)       │ 4 2
 preorder(1)       │ 4 2 1
 preorder(3)       │ 4 2 1 3
 preorder(6)       │ 4 2 1 3 6
 preorder(5)       │ 4 2 1 3 6 5
 preorder(7)       │ 4 2 1 3 6 5 7
```

### Reading the diagram

All seven nodes are now tinted found except the last one, 7, which is active. The array below reads **4, 2, 1, 3, 6, 5, 7**: the root first, then the whole left side, then the whole right side. Notice that 6, the right child of the root, appears **after** every node of the left subtree. Check that no node appears before its parent.

### What an interviewer will push on

*"Print all root-to-leaf paths."* "A pre-order walk that keeps the current path in a list. I append the node on entering, record a copy when I reach a leaf, and pop the node on the way out so the path is right for the next branch."

> **New words**
> - **Root-to-leaf path:** the sequence of nodes from the root down to a leaf.
> - **Backtracking:** undoing the last choice when leaving it, to try another.

### Check yourself

**1. Which comes first in pre-order, node 6 or node 3, and why?**
Node 3, because it belongs to the left subtree of 4, which is walked completely before the right subtree.

**2. Why must `path[:]` be copied before it's stored?**
The same list is modified as the walk continues. Without a copy, every stored path would end up pointing at the same changing list.

## 4
### In-order: the node in the middle

**In-order** handles the node **between** its two subtrees: *walk the left, visit the node, walk the right.* The frame for this step shows the start, with 1, 2 and 3 visited.

### Following the calls

```
inorder(4)
  inorder(2)
    inorder(1)
      inorder(None)           nothing on the left
      visit 1                 out = [1]
      inorder(None)           nothing on the right
    visit 2                   out = [1, 2]      ← only after the whole left subtree
    inorder(3)
      inorder(None)
      visit 3                 out = [1, 2, 3]
      inorder(None)
  visit 4 ...                 (not yet)
```

The first node *recorded* is **1**, even though we *entered* 4 first. In-order has to dive all the way down the left edge before recording anything. Then it records 1, comes back up and records 2 (its parent), then goes right to 3.

### Why the output is sorted for this tree

Look at the tree, and the three recorded values 1, 2, 3 in order. For a **binary search tree** (a tree where every left descendant of a node is smaller, and every right descendant larger), in-order produces the values **in sorted order**. Our tree is one: 1 < 2 < 3 < 4 < 5 < 6 < 7, with smaller values to the left.

The reasoning is neat: at each node, everything in the left subtree is smaller, so it comes out first. Then the node itself. Then everything in the right subtree, all larger. Applied at every level, the result is fully sorted.

```
at node 4:   [ everything < 4 ]  4  [ everything > 4 ]
at node 2:   [ 1 ] 2 [ 3 ]
combined:    1 2 3 4 5 6 7
```

This is why the BST lesson comes next, and why "the k-th smallest in a BST" is solved by in-order.

### The iterative version

An in-order walk with an explicit stack is the trickiest of the three, so it is worth learning once:

```python
def inorder_iter(root):
    out, stack, cur = [], [], root
    while cur or stack:
        while cur:                  # go as far left as possible
            stack.append(cur)
            cur = cur.left
        cur = stack.pop()           # the leftmost unvisited node
        out.append(cur.val)         # visit it
        cur = cur.right             # then handle its right subtree
    return out
```

The inner `while` dives left, remembering every node passed on the way. Popping gives the most recent one, which we visit, and then we turn to its right child and repeat the dive.

Trace on our tree:

```
cur=4: push 4, cur=2: push 2, cur=1: push 1, cur=None   stack [4,2,1]
pop 1, visit 1, cur=1.right=None                        out [1]
pop 2, visit 2, cur=3                                   out [1,2]
cur=3: push 3, cur=None   pop 3, visit 3, cur=None      out [1,2,3]
```

### A very useful use: the iterator

An in-order stack can be paused. A **BST iterator** gives `next()` returning the next smallest value, with O(h) memory and amortised O(1) time per call:

```python
class BSTIterator:
    def __init__(self, root):
        self.stack = []
        self._push_left(root)

    def _push_left(self, node):
        while node:
            self.stack.append(node)
            node = node.left

    def next(self):
        node = self.stack.pop()
        self._push_left(node.right)
        return node.val
```

It never builds the whole sorted list, only the current left spine. That is how the problem "BST iterator" is asked.

### Trace table

```
 step           │ stack      │ visit order so far
────────────────┼────────────┼───────────────────
 dive left      │ 4, 2, 1    │ —
 pop and visit  │ 4, 2       │ 1
 pop and visit  │ 4          │ 1 2
 go right, dive │ 4, 3       │ 1 2
 pop and visit  │ 4          │ 1 2 3
```

### Reading the diagram

Nodes 1, 2 and 3 are tinted found, with 3 active (just visited), and the array reads **1, 2, 3**. **They come out in ascending order, left to right across the bottom of the tree**, before the root 4 has been recorded at all. Predict the full output: where does 4 land, and what comes after it?

### What an interviewer will push on

*"What does in-order give for a binary search tree?"* "The values in sorted order, since at every node the left subtree is smaller, the node comes next, and the right subtree is larger."

*"Implement an iterator over a BST."* "Keep a stack holding the left spine. `next` pops the top, pushes the left spine of its right child, and returns the value. That's O(h) memory and amortised O(1) per call."

> **New words**
> - **In-order:** left subtree, then the node, then the right subtree.
> - **Binary search tree (BST):** a binary tree where left descendants are smaller and right descendants larger than each node.
> - **Left spine:** the chain of left children from a node down.

### Check yourself

**1. Why is the first value recorded by in-order 1, not 4?**
The walk goes left before recording, so it dives to the leftmost leaf first.

**2. What does the stack hold at any moment in the iterative in-order walk?**
The ancestors of the current position whose own value and right subtree are still to be handled.

## 5
### In-order, completed

The full in-order walk gives **1, 2, 3, 4, 5, 6, 7**, sorted, as predicted.

### The shape of the call tree

```
inorder(4)
├─ inorder(2)
│  ├─ inorder(1)  →  visit 1
│  ├─ visit 2
│  └─ inorder(3)  →  visit 3
├─ visit 4
└─ inorder(6)
   ├─ inorder(5)  →  visit 5
   ├─ visit 6
   └─ inorder(7)  →  visit 7
```

The visits happen in order down the page as we read between the children: `1 2 3 4 5 6 7`. Where pre-order recorded a node as soon as it entered it, in-order records **after the left subtree and before the right**.

### The paper trick, again

Use the outline-tracing method from the previous step, and mark the dot **below** each node. Walking around the outline counter-clockwise, you meet the dots in the order of the in-order sequence. For a quick check on a whiteboard, project each node straight down onto a horizontal line: **the left-to-right order of the projections is the in-order.** Try it with our tree: 1, 2, 3, 4, 5, 6, 7 in a row, because it is a perfectly balanced BST.

### The k-th smallest

If a tree is a BST, the k-th smallest value is the k-th node visited in in-order. We do not need to finish the walk:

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

For `k = 3` on our tree: visit 1 (k=2), visit 2 (k=1), visit 3 (k=0) → return 3. It stopped after three visits, which is O(h + k), without exploring the rest of the tree.

### Validating a BST with in-order

A neat property: **a tree is a valid BST exactly when its in-order is strictly increasing.** So you can check validity by walking in-order and verifying that each value is greater than the previous one:

```python
def is_bst(root):
    prev = None
    stack, cur = [], root
    while cur or stack:
        while cur:
            stack.append(cur); cur = cur.left
        cur = stack.pop()
        if prev is not None and cur.val <= prev:
            return False
        prev = cur.val
        cur = cur.right
    return True
```

The next lesson shows the other method, passing bounds down the tree, which is the one interviewers expect first.

### When in-order is the wrong choice

For a tree that is *not* a BST, in-order has no special meaning, just another order. Don't expect sorted output. In an **expression tree**, however, in-order gives the ordinary notation people write:

```
        *
       / \
      +   4
     / \
    2   3

in-order:   2 + 3 * 4     (add brackets for correctness: (2 + 3) * 4)
pre-order:  * + 2 3 4     (prefix notation)
post-order: 2 3 + 4 *     (postfix notation, as in the stack lesson's RPN)
```

The three orders correspond to prefix, infix and postfix notation. The expression tree for `(2 + 3) * 4` is how a compiler represents a formula, and post-order is the order a stack machine evaluates it.

### Trace table

```
 step           │ visit order so far
────────────────┼───────────────────
 ...            │ 1 2 3
 visit 4        │ 1 2 3 4
 visit 5        │ 1 2 3 4 5
 visit 6        │ 1 2 3 4 5 6
 visit 7        │ 1 2 3 4 5 6 7
```

### Reading the diagram

All of the tree is tinted found apart from 7, active, and the array reads **1, 2, 3, 4, 5, 6, 7**, strictly increasing. The root, 4, was recorded in the middle, after the left subtree and before the right. If this tree had been a *non*-search tree, the output would not be sorted, and that is exactly how you can tell a BST from the output alone.

### What an interviewer will push on

*"Find the k-th smallest element in a BST."* "In-order walk, stopping after k visits: O(h + k) time. If the tree is queried often and modified, I can store the size of each subtree in the nodes and descend directly in O(h)."

*"How would you check that a tree is a BST using traversal?"* "Walk it in-order and verify the values are strictly increasing. Equivalently, pass lower and upper bounds down."

> **New words**
> - **Expression tree:** a tree whose leaves are values and whose inner nodes are operators.
> - **Prefix / infix / postfix:** operator before, between or after its operands.

### Check yourself

**1. What does in-order of the expression tree for `2 + 3 * 4` look like in postfix terms?**
The postfix (post-order) form is `2 3 4 * +`, which is a different traversal of the same tree.

**2. Why does in-order of a valid BST have to be strictly increasing?**
At each node the left subtree is all smaller and the right subtree is all larger, so the combined order left, node, right is ascending at every level.

## 6
### Post-order: the node last

**Post-order** handles the node **after** both of its subtrees: *walk the left, walk the right, then visit the node.* The frame for this step shows the first three visits, 1, 3, 2.

### Following the calls

```
postorder(4)
  postorder(2)
    postorder(1)
      postorder(None)
      postorder(None)
      visit 1               out = [1]        a leaf: nothing to wait for
    postorder(3)
      postorder(None)
      postorder(None)
      visit 3               out = [1, 3]
    visit 2                 out = [1, 3, 2]  ← only after BOTH children
  postorder(6) ...
```

Look at the order **1, 3, 2.** The node 2 is recorded *after* both of its children. In pre-order it came before them and in in-order between them. Here it waits until everything below it is done.

### Why this matters: a node is handled only when its children are known

That is the key property. When we visit a node in post-order, **both subtrees have already been fully processed.** So we can use the *results* from the children to work out the answer for this node. This is exactly what we need for any question of the form "tell me something about this subtree":

- **The height** of a node = 1 + the larger of its children's heights. We can only compute it once the children's heights are known
- **The size** of a subtree = 1 + left size + right size
- **Does the subtree contain a value?**
- **Delete a tree**: free the children before the parent, or you lose the pointers to them (the same lesson as linked-list reversal: don't cut the link before you've finished with what's behind it)
- **Compute the size of a folder**: the sizes of its contents come first

```python
def height(node):
    if not node:
        return 0
    left = height(node.left)         # children first
    right = height(node.right)
    return 1 + max(left, right)      # then this node
```

This is post-order wearing a disguise: the work happens *after* the two recursive calls. The tree-DP lesson later in this module is built on that idea.

### Folders and files, in plain terms

Imagine you want the total size of a folder in your laptop. You can't know it until you know the sizes of every subfolder. So you go to the subfolders first, get their sizes, add the files in this folder, and report upward. That is post-order: **children before parent**.

```
photos/                  = 20 MB (files) + trips + family
  trips/   = 300 MB
  family/  = 150 MB
total = 470 MB    only knowable after trips and family are known
```

### The iterative version

Post-order is the awkward one with a stack, since the node must wait for both children. A tidy trick: do **node, right, left** (a mirrored pre-order) and **reverse** the result.

```python
def postorder_iter(root):
    out, stack = [], [root] if root else []
    while stack:
        node = stack.pop()
        out.append(node.val)
        if node.left:
            stack.append(node.left)
        if node.right:
            stack.append(node.right)
    return out[::-1]
```

On our tree, the mirrored pre-order is `4 6 7 5 2 3 1`. Reversed, it's `1 3 2 5 7 6 4`: exactly post-order. It's short and correct, though it doesn't process nodes in real time, so for tasks that need the answer incrementally, use the recursion.

### Trace table

```
 call              │ visit order so far
───────────────────┼────────────────────
 postorder(1)      │ 1
 postorder(3)      │ 1 3
 postorder(2)      │ 1 3 2
```

### Reading the diagram

Nodes 1, 3 and 2 are tinted found, with node 2 shown as active, and the array reads **1, 3, 2.** Unlike the other two walks, the first thing recorded is a leaf, and a parent always appears right after its children. The root 4 is still waiting. Predict what the last element of the full post-order will be.

### What an interviewer will push on

*"When would you choose post-order?"* "When a node's answer depends on its children's answers: height, size, balance checks, subtree sums, diameter, or deleting a tree. The children are finished before the node is handled."

*"Post-order iteratively?"* "Run a mirrored pre-order, node then right then left, and reverse the output. Or use a stack with a marker that says whether a node's children have been handled."

> **New words**
> - **Post-order:** left subtree, right subtree, then the node.
> - **Bottom-up:** computing from the leaves toward the root.

### Check yourself

**1. In post-order of this tree, which node is recorded last?**
The root, 4.

**2. Why can the height of a node be computed in post-order but not in pre-order?**
Height needs the children's heights, which in pre-order haven't been computed when the node is first visited.

## 7
### Post-order, completed

The full walk: **1, 3, 2, 5, 7, 6, 4.** The root comes last, and each parent follows its two children.

### The whole call tree

```
postorder(4)
├─ postorder(2)
│  ├─ postorder(1)  →  visit 1
│  ├─ postorder(3)  →  visit 3
│  └─ visit 2
├─ postorder(6)
│  ├─ postorder(5)  →  visit 5
│  ├─ postorder(7)  →  visit 7
│  └─ visit 6
└─ visit 4
```

Reading the visits down the page gives `1 3 2 5 7 6 4`. The pattern: **left subtree's nodes, right subtree's nodes, then the node.** Applied at every level.

### The three orders side by side

```
tree:
            4
          /   \
         2     6
        / \   / \
       1   3 5   7

pre-order   4 2 1 3 6 5 7     root first
in-order    1 2 3 4 5 6 7     root in the middle
post-order  1 3 2 5 7 6 4     root last
```

Where does the root, 4, land in each? First, fourth (the middle) and last. **That is a good way to recognise an order from a list:** look at where the root sits.

### Rebuilding a tree from two orders

Two orders together identify a tree uniquely (when values are distinct). A classic problem: given pre-order and in-order, rebuild the tree.

```
pre-order:  4 2 1 3 6 5 7
in-order:   1 2 3 4 5 6 7
```

- The first item of pre-order, **4**, is the root
- Find 4 in the in-order list: everything to its left, `1 2 3`, is the left subtree, and everything to its right, `5 6 7`, is the right subtree
- The next three in pre-order, `2 1 3`, are the pre-order of the left subtree. Repeat

```python
def build(preorder, inorder):
    pos = {v: i for i, v in enumerate(inorder)}
    it = iter(preorder)
    def make(lo, hi):                # a slice of the in-order list
        if lo > hi:
            return None
        root = TreeNode(next(it))
        mid = pos[root.val]
        root.left = make(lo, mid - 1)
        root.right = make(mid + 1, hi)
        return root
    return make(0, len(inorder) - 1)
```

The dictionary `pos` avoids searching the in-order list repeatedly, making the build O(n). The same idea works with post-order and in-order, taking the **last** item of post-order as the root and building the right subtree first. **Pre-order and post-order alone are not enough** for a general tree, since they can't tell a lone left child from a lone right child.

### Which order for which job

| Job | Order | Why |
|---|---|---|
| Copy or serialise a tree | Pre-order | The parent exists before its children are attached |
| Sorted output of a BST, k-th smallest, validate a BST | In-order | Sorted by construction |
| Height, size, diameter, subtree sums, delete a tree | Post-order | The node needs its children's results |
| Level by level, nearest leaf | None of these: level-order (next lesson) | Needs a queue, not recursion |
| Evaluate an expression tree | Post-order | Operands before the operator |

### The cost, for all three

```
time    O(n)    each node visited once, a constant amount of work
space   O(h)    recursion stack (or explicit stack)
        h = log n for a balanced tree,  h = n for a chain
```

A chain deserves a thought: the tree where every node has only a left child, like a linked list, has height n. A recursive traversal then uses n stack frames, and may exceed Python's default limit of about 1,000 frames. For input that could be a chain, use the iterative form, or raise the limit.

### Morris traversal, to mention

There is a clever technique that walks a tree in O(1) space by temporarily rewiring the tree's own empty child pointers to point back up to ancestors, and restoring them afterwards. It's called **Morris traversal**. It's rarely asked in interviews, but saying "there is an O(1)-space method that threads the tree temporarily" shows depth if the interviewer pushes on space.

### The whole answer, in one minute

> "There are three depth-first orders, and they differ only in when the node is handled relative to its subtrees. Pre-order handles it first, which suits copying and serialising. In-order handles it between the subtrees, which gives sorted output for a binary search tree. Post-order handles it last, so both children are finished before the node, which suits height, size and any subtree computation. All three visit each node once, O(n) time, and use O(h) stack space, which is O(log n) when balanced and O(n) for a chain, where I would switch to an explicit stack."

### Reading the diagram

The final frame: only the root, 4, is active and every other node is tinted found. The array reads **1, 3, 2, 5, 7, 6, 4.** The root arrives last, **after everything in both subtrees.** Compare the three result arrays from this lesson and, without running anything, say which one would be produced by a walk that records a node when leaving it for the last time.

### What an interviewer will push on

*"Rebuild a binary tree from pre-order and in-order."* "The first pre-order item is the root. Its position in the in-order list splits the left and right subtrees, and the counts tell me how many pre-order items belong to each. I recurse, using a dictionary of in-order positions so it stays O(n)."

*"Why can't pre-order and post-order alone rebuild a tree?"* "They don't say which side a single child is on. A root with only a left child and a root with only a right child have the same pre-order and the same post-order."

> **New words**
> - **Morris traversal:** a way to walk a tree in O(1) space by temporarily rewiring empty child pointers.
> - **Recursion limit:** the maximum call depth Python allows before raising an error.

### Check yourself

**1. In `[4, 2, 1, 3, 6, 5, 7]` (pre-order) and `[1, 2, 3, 4, 5, 6, 7]` (in-order), what is the left subtree's in-order?**
`[1, 2, 3]`, the part of the in-order list before the root 4.

**2. Where does the root appear in each of the three orders?**
First in pre-order, in the middle in in-order, and last in post-order.

**3. When would you avoid a recursive traversal?**
When the tree could be very deep, such as a long chain, because the call stack would exceed the recursion limit. An explicit stack avoids that.
