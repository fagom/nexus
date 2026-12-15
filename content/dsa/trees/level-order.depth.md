## Real costs and memory

The queue can hold a whole level, about half the nodes of a balanced tree.

## Where it is used

Shortest distance in hierarchies, organisation or comment trees by depth, and crawling by hops with a limit.

## A worked example

```python
from collections import deque

def levels(root):
    out, queue = [], deque([root] if root else [])
    while queue:
        level = []
        for _ in range(len(queue)):
            node = queue.popleft()
            level.append(node.val)
            if node.left: queue.append(node.left)
            if node.right: queue.append(node.right)
        out.append(level)
    return out
```

Reading `len(queue)` before the inner loop is the whole trick: at that moment the queue holds exactly one level, and the children added during the loop belong to the next. For the tree 4; 2, 6; 1, 3, 5, 7 the result is `[[4], [2, 6], [1, 3, 5, 7]]`.

Small changes answer a family of questions. The last value of each level is the right side view. The average, maximum or sum per level is one line. Zigzag order reverses every second list. The minimum depth is the first level where a leaf appears, and breadth-first search finds it without exploring the rest, which depth-first search cannot do.

## Common mistakes

- Using a list and `pop(0)`.
- Pushing `None` children and then failing on them.
- Losing the boundary between levels by reading the queue length inside the loop.
- Not handling an empty tree.
- For minimum depth, counting a missing child as a leaf.

## What interviewers probe

Compare memory: breadth-first holds up to the widest level, about n/2 for a full tree, while depth-first holds the height, about log n. So for a wide, shallow tree depth-first is lighter, and for finding the nearest match breadth-first is quicker. A depth-first solution that appends to `out[depth]` produces the same grouping and is worth mentioning.

The follow-up of linking each node to its right neighbour in constant extra space uses the links already made on one level to walk it while wiring the next.

Serialising a tree level by level, with markers for missing children, is how many judges describe their inputs, so be able to build a tree from that form.

## Check yourself

**Why is the width of the last level of a full tree about half of all nodes?** Each level holds as many nodes as all the levels above it plus one.

**How does this differ on a general graph?** A graph can reach a node twice, so you must keep a visited set; a tree cannot.

## Practice problems

1. **Level order traversal** as a list of lists.
2. **Right side view.** The last node of each level.
3. **Zigzag order.** Reverse alternate levels after collecting them.
4. **Minimum depth.** Return at the first leaf reached.
5. **Largest value in each row.**
6. **Connect next pointers** in a perfect tree using the links of the level above: for each parent, link its left child to its right, and its right child to the next parent's left.
7. **Maximum width,** counting gaps. Give each node a position, children at `2p` and `2p + 1`, and take last minus first plus one per level.
8. **All nodes at distance k from a target.** Record each node's parent, then breadth-first search outwards from the target in three directions.

The last problem shows that a tree becomes an ordinary graph once you can move to the parent, and then a visited set is needed again.

Test an empty tree, a single node and a lopsided tree. In the width problem, positions can grow very large in deep trees; subtracting the first position of each level keeps them small in fixed-width languages.

State O(n) time and O(w) memory, where w is the widest level, and compare with the O(h) of a depth-first solution when the interviewer asks which you would pick.

## Before you move on

Trace the queue's contents level by level for a three-level tree, and point to the moment where the size is read. If you can say why it must be read before the children are added, the pattern is yours, and most of its variations are one line.

## In one minute

Use a queue, and read its size before each level so that you know where the level ends. Memory is the widest level.
