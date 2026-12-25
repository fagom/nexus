---
title: Floor by floor
level: beginner
minutes: 9
summary: "Depth-first goes down one staircase to the end. Sometimes you'd rather check one floor after another. A queue does that, and one small number tells you where a floor ends."
outcomes:
  - Traverse a tree level by level
  - Separate the levels cleanly
  - Decide between breadth and depth
key_points:
  - A queue keeps the order. Children join at the back.
  - "The length of the queue at the beginning of a round = one level."
  - Whoever's found first is closest to the root. That's the strength of breadth-first.
  - "Memory: breadth-first needs the width of the tree, depth-first its height."
references:
  - {kind: docs, title: "VisuAlgo: Graph Traversal", url: "https://visualgo.net/en/dfsbfs", source: VisuAlgo, minutes: 10, why: "Shows breadth and depth side by side on the same graph."}
  - {kind: article, title: "Breadth First Search", url: "https://cp-algorithms.com/graph/breadth-first-search.html", source: CP-Algorithms, minutes: 12, why: "The same for graphs. A tree is only the simplest case."}
  - {kind: docs, title: "Python: collections.deque", url: "https://docs.python.org/3/library/collections.html", source: Python, minutes: 6, why: "The queue that you need here."}
interview:
  - q: Minimum depth of a tree. BFS or DFS?
    level: beginner
    a: "BFS, because it can stop at the first leaf. The first leaf it finds is the one nearest to the root. DFS has to look at the whole tree, since the shortest path could be at the very end. Both are O(n) in the worst case. If I do write it with DFS, I have to watch that a node with only one child isn't a leaf, the missing side mustn't count as depth zero."
  - q: What does BFS cost in memory, compared with DFS?
    level: intermediate
    a: "BFS holds one level, and in a full tree the lowest has half of all nodes, so O(n). DFS only holds the path from the root, so the height, with a balanced tree log n. With a chain it's exactly the other way round, BFS holds one and DFS n. For very wide trees I take DFS, for very deep ones BFS or a stack of my own."
---
A fire drill in an office building. You could go down one staircase to the cellar, back up and take the next one. Or you check **floor by floor**: first everyone on the top one, then everyone on the one below.

The second is **breadth-first search** (BFS). For depth-first you used a stack (or recursion, which is the same). Here you use a **queue**: whoever's discovered first gets their turn first.

:::slides
title: One round per floor
frames:
  - {title: "Round 1", step: 2, text: "In the queue is only the root. Take it out, put its children in."}
  - {title: "Round 2", step: 3, text: "There are now **two** in the queue. So this floor has two. Take out exactly two."}
  - {title: "Round 3", step: 4, text: "Four. They're leaves, nobody follows."}
:::

```python
from collections import deque

def levels(root):
    out, q = [], deque([root] if root else [])
    while q:
        level = []
        for _ in range(len(q)):            # exactly this floor
            node = q.popleft()
            level.append(node.val)
            if node.left:
                q.append(node.left)
            if node.right:
                q.append(node.right)
        out.append(level)
    return out
```

## The one important line

`for _ in range(len(q))`. At the beginning of a round, **exactly one level** is in the queue. During the round, the children join at the back. If you remember the number beforehand, you don't mix them up.

`range(len(q))` is calculated once, at the beginning. If you write `while q:` for the inner loop instead, all the floors run into one.

:::quiz
questions:
  - q: "You use `list.pop(0)` instead of `deque.popleft()`. What happens?"
    options: ["It crashes", "The order's wrong", "Nothing, it's the same", "The result is right, but each removal costs O(n), and with large trees it's O(n²)"]
    answer: 4
    why: "The lowest level of a full tree is half of all nodes. Moving hundreds of thousands each time hurts."
  - q: "What's in the queue at the beginning of round 3?"
    options: ["All the nodes so far", "Exactly the nodes of the third level", "Only the leaves", "The last node"]
    answer: 2
    why: "That's always true, and that's why the trick with the length works."
:::

## One frame, many questions

You only change what you remember per level:

:::cards
title: What do you change?
items:
  - {front: "The tree seen from the right", back: "The **last** of each level."}
  - {front: "Average per level", back: "Sum of the level divided by its length."}
  - {front: "Zigzag: once from the left, once from the right", back: "Turn every second level round when writing it down. Don't change the queue."}
  - {front: "Smallest depth", back: "Stop at the first node **without any children**. That's certainly the nearest leaf."}
:::

:::note
kind: warning
title: A trap with the smallest depth
text: "With recursion, `1 + min(left, right)` seems obvious. But if a node has only a right child, left is 0, and you'd say \"depth 1\". But this node isn't a leaf! If one side is missing, only the other counts. With BFS you don't have this problem."
:::

## Breadth or depth?

:::compare
title: What's being asked?
tabs:
  - label: Breadth
    text: |
      - something **near** the root: shortest, nearest, first
      - something **per level**

      Memory: the **widest** level. In a full tree with a million nodes, half a million.
  - label: Depth
    text: |
      - something about whole **paths** or **subtrees**: height, sum, path
      - you have to see everything anyway

      Memory: the **height**. In a balanced tree with a million nodes, 20.
:::

:::sort
prompt: Breadth or depth?
buckets: [Breadth, Depth]
items:
  - {text: "Fewest clicks from the home page to a certain page", into: Breadth, why: "The first time you find it is the shortest way."}
  - {text: "Is there a path from the root to a leaf with sum 22?", into: Depth, why: "It's about whole paths. Pass the rest down."}
  - {text: "Which level has the largest sum?", into: Breadth, why: "Per level."}
  - {text: "How many nodes are in each subtree?", into: Depth, why: "Post-order, children first."}
:::

Can you do levels with depth-first too? Yes: pass the depth down, and put each value in the list `out[depth]`. This works because in every level the left is visited before the right. A good answer to "can you also do it recursively?".

```python
def levels_dfs(node, d=0, out=None):
    out = [] if out is None else out
    if node:
        if d == len(out):
            out.append([])
        out[d].append(node.val)
        levels_dfs(node.left, d + 1, out)
        levels_dfs(node.right, d + 1, out)
    return out
```

:::order
prompt: "Level order for a tree whose nodes have any number of children (folders, for example)."
items:
  - "Root into the queue, if there is one"
  - "Remember the length of the queue"
  - "Take out that many, and append **all** children of each"
  - "Write down the level"
  - "Repeat until the queue is empty"
why: "Nothing's special about the two children. The same loop works for every tree, and with one addition (remember who's been visited) for every graph."
:::

:::video
youtube_id: 6ZnyEApgFYg
title: "Binary Tree Level Order Traversal - BFS - Leetcode 102"
channel: NeetCode
minutes: 9
why: "The queue drawn step by step, including the trick with the length."
:::

:::think
prompt: |
  Company chart: each person knows their direct reports. A message goes out from the top, and everyone passes it on to their people. Everyone needs a different length of time to pass it on (e.g. 5 minutes). When does the last person know? Is that still a level-order question?
answer: |
  With the **same** time for everyone: yes. Number of levels times the time.

  With **different** times, no: someone on level 2 under a slow boss may find out later than someone on level 5 under fast ones. Now it's about the **longest path**, and so a depth question.

  ```python
  def last_informed(boss, reports, minutes):
      def finish(p):
          below = [finish(r) for r in reports.get(p, [])]
          return minutes[p] + max(below) if below else 0
      return finish(boss)
  ```

  Whoever has nobody below them passes nothing on, so 0.

  Alternatively breadth-first, with each person taking their own time with them into the queue: `(person, knows since)`. Then the answer is the largest of all times. That works because in a tree there's **only one path** to each person.

  In a network with several paths, it would no longer be right. Then you'd need Dijkstra, which always takes the *earliest informed* next.
:::
