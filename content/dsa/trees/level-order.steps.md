## 1
### Floor by floor

The depth-first walks of the last lesson are like exploring a building by taking one staircase all the way down, then coming back up and trying another. Sometimes you would rather inspect **one floor at a time**: everything on the ground floor, then everything on the first floor, then the second. Fire inspectors, lift engineers and delivery staff think this way.

For trees, that is **level-order traversal**, or **breadth-first search** (BFS): visit the root, then all its children, then all its grandchildren, and so on. The tree from before:

```
level 0:            4
                  /   \
level 1:         2     6
                / \   / \
level 2:       1   3 5   7
```

reads, level by level, as `[4]`, `[2, 6]`, `[1, 3, 5, 7]`.

### Why recursion isn't the natural tool

Depth-first recursion goes down a branch to its end. To go **across** a level, you need to remember the nodes at the current level and, as you pass through them, collect their children for the next one. Something has to hold "who's waiting to be visited", in the order they were found. The earliest found should be handled earliest. That is a **queue**: first in, first out, from the previous module.

```
queue = [4]                       the root is waiting

take 4 → add its children         queue = [2, 6]
take 2 → add its children         queue = [6, 1, 3]
take 6 → add its children         queue = [1, 3, 5, 7]
take 1, 3, 5, 7 → no children     queue = []
```

The queue's order comes out as 4, 2, 6, 1, 3, 5, 7: exactly level by level, left to right. A stack would have given depth-first order, a queue gives breadth-first. **It is the single difference between DFS and BFS.**

### The basic loop

```python
from collections import deque

def bfs(root):
    if not root:
        return []
    out, q = [], deque([root])
    while q:
        node = q.popleft()
        out.append(node.val)
        if node.left:
            q.append(node.left)
        if node.right:
            q.append(node.right)
    return out

# [4, 2, 6, 1, 3, 5, 7]
```

`deque` is used because `popleft()` is O(1). A list's `pop(0)` is O(n) and would make the whole traversal quadratic.

### But we usually want the levels separated

The loop above produces a flat list. Most problems want `[[4], [2, 6], [1, 3, 5, 7]]`: a list per level. The loop doesn't know where one level ends and the next begins, because the queue holds nodes from two levels at once:

```
queue after taking 4:   [2, 6]          all of level 1
queue after taking 2:   [6, 1, 3]       a mix: the end of level 1, the start of level 2
```

### The trick: count the level's size first

At the start of each round, the queue contains **exactly one whole level**, and nothing else. So **read its length** before the round begins: that many nodes belong to this level. Process exactly that many, and whatever has been added in the meantime belongs to the next level.

```python
def level_order(root):
    if not root:
        return []
    out, q = [], deque([root])
    while q:
        level = []
        for _ in range(len(q)):          # fix the count BEFORE adding children
            node = q.popleft()
            level.append(node.val)
            if node.left:
                q.append(node.left)
            if node.right:
                q.append(node.right)
        out.append(level)
    return out
```

The `range(len(q))` is evaluated **once**, at the start of the `for` loop. Even as the queue grows with children during the loop, the loop runs the original number of times. If you wrote `while len(q) > 0` inside, you would mix levels.

### The cost

```
every node is added once and removed once, constant work each  →  O(n) time

space: the queue holds at most one level (plus the next one's start)
       the widest level of a balanced tree is about n/2        →  O(n)
       a chain has width 1                                      →  O(1)
```

Notice the contrast with depth-first: DFS needs O(h) space, which is small for a balanced tree, and BFS needs O(width), which is large for a balanced tree. For a very wide tree BFS is memory-heavy, and for a very deep one DFS is. A good thing to be able to say.

### Reading the diagram

The picture draws the seven-node tree and, below it, a **queue** holding a single item, 4: the root, waiting. Nothing has been visited yet. The queue is the key to everything in this lesson. Before the next step, say what the queue will contain after the first round.

### What an interviewer will push on

*"Traverse a binary tree level by level."* "Breadth-first search with a queue. At the start of each round the queue holds exactly one level, so I read its length, process that many nodes, and add their children for the next round."

*"Why a queue and not a stack?"* "I need to handle nodes in the order they were discovered, so that everything at one depth is done before anything deeper. That's first in, first out."

> **New words**
> - **Level-order / breadth-first search (BFS):** visiting nodes in order of depth, one level at a time.
> - **Queue:** a first-in, first-out collection.
> - **Width:** the number of nodes at a level.

### Check yourself

**1. What are the levels of the tree `1 → (2, 3)`, where 2 has a child 4?**
`[1]`, `[2, 3]`, `[4]`.

**2. Why is `range(len(q))` written before the loop body modifies the queue?**
The count is fixed when the loop starts, so nodes added during the round are left for the next round and levels stay separate.

## 2
### Round one: the root

The queue is `[4]`. Its length is 1, so **this level has one node.**

### The state before

```
queue = [4]
levels = []
```

### The round

```
len(q) = 1                    →  process 1 node

take 4                        queue = []
  level = [4]
  4.left  = 2  →  add        queue = [2]
  4.right = 6  →  add        queue = [2, 6]

levels = [[4]]
```

### After the round

```
queue  = [2, 6]
levels = [[4]]
```

The frame for this step shows exactly that: the root tinted active, a queue holding `2, 6`, and one row in the levels array, `[4]`.

### The principle: read the length first

The caption says: *read the queue length first: exactly that many nodes belong to this level.* Let me show why it is true, by induction:

- At the start, the queue holds only the root: one whole level (level 0)
- If the queue holds exactly level `d` at the start of a round, then processing that many nodes removes all of level `d` and adds all of its children, which is level `d + 1` and nothing else
- So the queue holds exactly level `d + 1` at the start of the next round

At every round start, **the queue is a whole level.** The count of nodes in the queue is the size of the level.

### What the queue does while it works

Picture the queue as a conveyor belt with two ends. Nodes leave from the front. Their children join at the back. A round takes exactly the nodes that were on the belt when it began, so the newcomers at the back wait for the next round.

```
front ◀─────────────────────── back
 [4]                                     round 1 begins: one on the belt
 [ ]      ← 4 leaves
 [2][6]   ← its two children arrive      round 2 will have two
```

### The same level, tracked a second way

Instead of counting, some programmers push `(node, depth)` pairs, and group by depth afterwards:

```python
def level_order_depths(root):
    out, q = [], deque([(root, 0)]) if root else deque()
    while q:
        node, d = q.popleft()
        if d == len(out):
            out.append([])
        out[d].append(node.val)
        if node.left:  q.append((node.left, d + 1))
        if node.right: q.append((node.right, d + 1))
    return out
```

It works and is useful when the depth itself is needed. The length-counting version is shorter and is the usual one.

### An alternative: two lists instead of a queue

Another common form uses two plain lists, the current level and the next:

```python
def level_order_lists(root):
    out, level = [], [root] if root else []
    while level:
        out.append([n.val for n in level])
        level = [c for n in level for c in (n.left, n.right) if c]
    return out
```

It is compact and avoids `deque`. Each round builds the next level from the current one. The memory is similar, and for an interview the queue version is more recognisable.

### Trace table

```
 round │ queue before │ len │ taken │ children added │ level      │ queue after
───────┼──────────────┼─────┼───────┼────────────────┼────────────┼────────────
   1   │ [4]          │  1  │  4    │ 2, 6           │ [4]        │ [2, 6]
```

### Reading the diagram

Node 4, at the top of the tree, is tinted active. The queue now shows 2 and 6, and the levels row reads `[4]`. **The queue holds exactly the next level, and nothing else.** Predict the next round: how many nodes will it process, and what will the queue contain afterwards?

### What an interviewer will push on

*"Why is the queue exactly one level at the start of each round?"* "By induction: it starts as the root, and a round removes the whole current level and adds precisely that level's children, which is the next level."

> **New words**
> - **Induction:** proving a claim by showing it holds at the start and that each step keeps it true.

### Check yourself

**1. What would the levels row look like if you forgot to fix the count first and used `while q` inside the round?**
All the nodes would land in a single list, with levels mixed together.

**2. How many nodes does round 2 process?**
Two, the length of the queue `[2, 6]`.

## 3
### Round two: two nodes

The queue is `[2, 6]`: length 2, so **this level has two nodes.**

### The state before

```
queue  = [2, 6]
levels = [[4]]
```

### The round

```
len(q) = 2   →  process 2 nodes

take 2                         queue = [6]
  level = [2]
  2.left  = 1  →  add         queue = [6, 1]
  2.right = 3  →  add         queue = [6, 1, 3]

take 6                         queue = [1, 3]
  level = [2, 6]
  6.left  = 5  →  add         queue = [1, 3, 5]
  6.right = 7  →  add         queue = [1, 3, 5, 7]

levels = [[4], [2, 6]]
```

### After the round

```
queue  = [1, 3, 5, 7]
levels = [[4], [2, 6]]
```

The tree picture has node 4 tinted done and nodes 2 and 6 both active, and the queue reads `1, 3, 5, 7`.

### The queue was a mix during the round, and that's fine

In the middle of the round, the queue read `[6, 1, 3]`: the last node of level 1 (6) at the front, and the first two of level 2 (1, 3) behind it. The queue mixed two levels for a moment. But we **only took two nodes**, because we'd counted two at the start. The mixing never confuses us.

```
queue [6, 1, 3]
       └┬┘ └─┬─┘
   level 1   level 2
   (still to  (already added)
   process)
```

### Order within a level

The nodes come out **left to right**, because we always add the left child before the right and the queue preserves order. The result `[2, 6]` has 2 (the left) before 6 (the right), and the next level has 1 and 3 (children of 2) before 5 and 7 (children of 6). If you add right before left, you get right-to-left order, which is what the **zigzag** variant exploits.

### The zigzag variant

*"Return the levels in zigzag order: left to right on the first level, right to left on the second, and so on."* We don't change how we traverse. We only **reverse every other level**:

```python
def zigzag(root):
    out, q, left_to_right = [], deque([root]) if root else deque(), True
    while q:
        level = []
        for _ in range(len(q)):
            node = q.popleft()
            level.append(node.val)
            if node.left:  q.append(node.left)
            if node.right: q.append(node.right)
        out.append(level if left_to_right else level[::-1])
        left_to_right = not left_to_right
    return out

# [[4], [6, 2], [1, 3, 5, 7]]
```

The first level is `[4]`, the second `[2, 6]` reversed to `[6, 2]`, and the third `[1, 3, 5, 7]` as it is.

### Trace table

```
 round │ queue before │ len │ taken │ children added │ level      │ queue after
───────┼──────────────┼─────┼───────┼────────────────┼────────────┼───────────────
   1   │ [4]          │  1  │  4    │ 2, 6           │ [4]        │ [2, 6]
   2   │ [2, 6]       │  2  │  2, 6 │ 1, 3, 5, 7     │ [2, 6]     │ [1, 3, 5, 7]
```

### The width grows

The queue's length per round is 1, 2, 4: **it doubles** at each level of a perfect tree. At level `d`, there are 2ᵈ nodes. The widest level of a perfect tree holds about half of all nodes. That is where BFS's O(n) space comes from: the bottom level alone is n/2 of the total.

```
perfect tree of height 10:   2¹¹ − 1 = 2,047 nodes
bottom level:                1,024 nodes   about half
```

### Reading the diagram

Node 4 is tinted done (finished), nodes 2 and 6 are tinted active, and the levels array holds `[4]` and `[2, 6]`. The queue has four nodes, the next entire level. **Each completed level moves from the queue into the levels array.** Predict the last round: how many nodes will it process, and what will the queue contain at the end?

### What an interviewer will push on

*"Zigzag level-order traversal."* "The same BFS, with a flag that flips each level. On the levels that go right to left I reverse the list for that level before storing it. It stays O(n)."

*"What is the space cost of BFS on a perfect binary tree?"* "About n/2, for the bottom level, so O(n). That's more than depth-first, which needs only the height."

> **New words**
> - **Zigzag order:** alternating left-to-right and right-to-left by level.
> - **Perfect tree:** a tree in which every level is completely filled.

### Check yourself

**1. How many nodes are in level `d` of a perfect binary tree?**
2ᵈ.

**2. Why doesn't the mixed queue `[6, 1, 3]` cause trouble in round 2?**
Only the original two nodes are taken from it, by the fixed count. The rest are for the next round.

## 4
### Round three: the leaves

The queue is `[1, 3, 5, 7]`: length 4, so **this level has four nodes**, and they are all **leaves.**

### The state before

```
queue  = [1, 3, 5, 7]
levels = [[4], [2, 6]]
```

### The round

```
len(q) = 4   →  process 4 nodes

take 1:  no children      queue = [3, 5, 7]
take 3:  no children      queue = [5, 7]
take 5:  no children      queue = [7]
take 7:  no children      queue = []

levels = [[4], [2, 6], [1, 3, 5, 7]]
```

### After the round

```
queue  = []
```

The queue is empty, so the loop condition `while q` is false and the traversal ends. The answer is `[[4], [2, 6], [1, 3, 5, 7]]`.

### The loop ends by itself

Nothing in the code says "stop after level 3". The loop stops because **the leaves added no new children**, so the queue ran dry. For any tree, BFS ends when the deepest level has been processed and produced no more work. That is the same ending the recursion has when every call reaches `None`.

### The full trace

```
 round │ queue before     │ len │ level        │ queue after
───────┼──────────────────┼─────┼──────────────┼───────────────
   1   │ [4]              │  1  │ [4]          │ [2, 6]
   2   │ [2, 6]           │  2  │ [2, 6]       │ [1, 3, 5, 7]
   3   │ [1, 3, 5, 7]     │  4  │ [1,3,5,7]    │ []
```

Three rounds for a tree of height 2. **The number of rounds is the height plus one.** That's a handy fact: BFS tells you the height of a tree for free, as `len(levels) − 1`.

### Using BFS for the maximum depth

```python
def max_depth(root):
    depth, q = 0, deque([root]) if root else deque()
    while q:
        depth += 1
        for _ in range(len(q)):
            node = q.popleft()
            if node.left:  q.append(node.left)
            if node.right: q.append(node.right)
    return depth

max_depth(tree)      # 3 levels
```

The recursive depth-first version is shorter (`1 + max(depth(left), depth(right))`), but the BFS one has the advantage of using no recursion.

### BFS and shortest paths

There is a reason BFS matters beyond trees. Because it explores **in order of distance**, the first time it reaches a node, it has found the **shortest path** (in number of edges) from the start. That is the foundation of shortest-path solutions in unweighted graphs, such as the minimum number of moves in a puzzle, or the fewest hops between two users in a social network. The graph module builds on this lesson directly.

```
distance 0:  the root
distance 1:  the children
distance 2:  the grandchildren
 ...
```

The levels *are* the distances from the root.

### Memory of the visited levels

We stored every level in `levels`, which costs O(n) in total. If you only need to process each level and move on (say, find the sum of each level), you can discard each level after use, and the memory is just the queue:

```python
def level_sums(root):
    sums, q = [], deque([root]) if root else deque()
    while q:
        total = 0
        for _ in range(len(q)):
            node = q.popleft()
            total += node.val
            if node.left:  q.append(node.left)
            if node.right: q.append(node.right)
        sums.append(total)
    return sums

# [4, 8, 16]
```

### Reading the diagram

Nodes 1, 3, 5 and 7, the four leaves, are tinted active, with 4, 2 and 6 all done. The queue is empty and the levels array holds three rows: `[4]`, `[2, 6]` and `[1, 3, 5, 7]`. **The empty queue is what ends the loop.** Say how many rounds this took, and how that relates to the height of the tree.

### What an interviewer will push on

*"How does BFS give the height of a tree?"* "The number of rounds equals the height plus one, because each round handles one level. Counting rounds gives the depth without recursion."

*"Why does BFS find shortest paths in an unweighted graph?"* "It visits nodes in order of their distance from the start, so the first time a node is reached is by a shortest route."

> **New words**
> - **Shortest path (unweighted):** the route with the fewest edges.
> - **Level sum:** the total of values at one depth.

### Check yourself

**1. If a tree has height 5 (levels 0 to 5), how many rounds does BFS run?**
Six, one per level.

**2. What makes the BFS loop stop?**
The queue becoming empty, which happens when the last level's nodes add no children.

## 5
### One loop, many questions

The level-order loop you just built is a **template.** Most BFS questions about trees are this same loop, with a different thing recorded per level, or with an early exit.

### The loop with a slot to fill

```python
def bfs_template(root):
    q = deque([root]) if root else deque()
    while q:
        size = len(q)
        for i in range(size):
            node = q.popleft()
            # ── do something with node, and with i == 0 or i == size − 1 ──
            if node.left:  q.append(node.left)
            if node.right: q.append(node.right)
        # ── do something with the whole level ──
```

Look at three famous questions on our tree:

### 1. The right-side view

*"Imagine standing on the right of the tree. Which nodes can you see?"* At each level, the **last** node (rightmost) hides the others. So record the last node per level:

```python
def right_view(root):
    out, q = [], deque([root]) if root else deque()
    while q:
        size = len(q)
        for i in range(size):
            node = q.popleft()
            if i == size - 1:
                out.append(node.val)       # the last one of this level
            if node.left:  q.append(node.left)
            if node.right: q.append(node.right)
    return out

# [4, 6, 7]
```

Those are exactly the three nodes the picture shades: 4, 6 and 7. Note this is not just "follow right children": a tree whose right branch ends early can still show a left node at a lower level, which only the level-based version handles.

### 2. The minimum depth

*"How many steps to the nearest leaf?"* The nearest leaf is on the **shallowest** level that has one. BFS reaches shallow levels first, so it can **stop at the first leaf it sees**:

```python
def min_depth(root):
    if not root:
        return 0
    q, depth = deque([root]), 0
    while q:
        depth += 1
        for _ in range(len(q)):
            node = q.popleft()
            if not node.left and not node.right:
                return depth               # the nearest leaf: stop now
            if node.left:  q.append(node.left)
            if node.right: q.append(node.right)
```

Depth-first search would have to explore the whole tree to be sure no shallower leaf exists. BFS can quit as soon as it finds one. In a tree with one very deep branch and a leaf at depth 2, BFS looks at a few nodes while DFS may traverse thousands. This is why the caption says BFS stops early at the **nearest** leaf.

### 3. Zigzag

The version from before: reverse alternate levels.

### More uses of the same loop

| Question | What to record or change |
|---|---|
| Average of each level | The sum of the level divided by `size` |
| Largest value in each row | The max over the level |
| Left-side view | The first node (`i == 0`) |
| Connect each node to the next on its level | Link each node to the one after it in the loop |
| Is the tree complete? | Once a missing child is seen, every later node must be a leaf |
| Width of the tree | The largest `size` seen |
| Serialise by levels | Write `None` for missing children |
| Cousins in a binary tree | Same depth and different parents |

### When to choose BFS and when DFS

| Choose BFS when | Choose DFS when |
|---|---|
| The answer is about **levels** or **distance from the root** | The answer is about **paths** or a **whole subtree** |
| You want the **nearest** match (shortest path, nearest leaf) | You want to **explore every option** (all paths, backtracking) |
| The tree is deep but not wide | The tree is wide but not deep (BFS holds a whole level) |
| | The answer is built from the children's answers (tree DP) |

### The whole answer, in one minute

> "Level-order traversal is breadth-first search with a queue. At the start of each round the queue holds exactly one level, so I read its length, process that many nodes, and add their children for the next round. It runs in O(n) time with O(width) space. The same loop answers the right-side view by recording the last node per level, zigzag by reversing alternate levels, and minimum depth by returning at the first leaf, which gives the nearest one without exploring the whole tree."

### Reading the diagram

The tree is drawn with only 4, 6 and 7 tinted found: **the right-side view**, one node per level, the last at each. The picture has no queue now: the loop has been reduced to the one thing each level contributes. Say what the left-side view would highlight, and what the picture would look like for a tree whose root has only a left child.

### What an interviewer will push on

*"Find the right-side view of a binary tree."* "BFS by level, recording the last node of each level. That's O(n) time. A depth-first alternative visits right before left and records the first node reached at each new depth."

*"Why is BFS better for the minimum depth?"* "It explores the shallowest levels first, so I can return at the first leaf I meet. DFS has to visit the whole tree to be sure there isn't a shallower leaf elsewhere."

> **New words**
> - **Right-side view:** the rightmost node at each level, as seen from the right.
> - **Minimum depth:** the number of levels from the root to the nearest leaf.
> - **Complete tree:** a tree filled level by level, left to right, with no gaps except possibly at the end.

### Check yourself

**1. In the tree `1 → (2, 3)` where 2 has a right child 4, what is the right-side view?**
`[1, 3, 4]`. Level 2 has only the node 4, so it shows even though it is on the left branch.

**2. Which traversal can stop early when looking for the nearest leaf, and why?**
BFS, because it visits shallower nodes before deeper ones, so the first leaf found is the nearest.

**3. How do you make this loop find the left-side view?**
Record the first node of each level, where `i == 0`, instead of the last.
