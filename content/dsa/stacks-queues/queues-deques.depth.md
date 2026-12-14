## Real costs and memory

Removing from the front of an ordinary array is linear; use a ring buffer or deque. A fixed ring buffer never allocates, which suits latency-sensitive code. Unbounded queues are memory leaks under overload.

## Where it is used

Task queues, network buffers, breadth-first search and sliding-window maximums in monitoring.

## A worked example

Shortest number of steps through a grid with walls:

```python
from collections import deque

def steps(grid, start, goal):
    queue, seen = deque([(start, 0)]), {start}
    while queue:
        (r, c), d = queue.popleft()
        if (r, c) == goal:
            return d
        for nr, nc in ((r+1,c), (r-1,c), (r,c+1), (r,c-1)):
            if (0 <= nr < len(grid) and 0 <= nc < len(grid[0])
                    and grid[nr][nc] != "#" and (nr, nc) not in seen):
                seen.add((nr, nc))
                queue.append(((nr, nc), d + 1))
    return -1
```

A queue serves items in arrival order, so all cells one step away are handled before any cell two steps away. The first time the goal comes out, the distance is the smallest possible.

A deque allows adding and removing at both ends in O(1). That supports a sliding-window maximum, and the 0–1 search, where a free move goes to the front and a costly one to the back.

## Common mistakes

- Using a list with `pop(0)`, which shifts every element.
- Marking cells as seen when removed, so the same cell is queued many times.
- Forgetting the bounds check, which in Python wraps around with negative indexes rather than failing.
- Losing the level: either store the distance or process the queue one level at a time.

## What interviewers probe

Know the structures behind it: a linked list of blocks or a circular array with head and tail indexes. Be able to design a circular queue of fixed size, and say how you tell full from empty, usually with a count or one unused slot. You may be asked for a stack built from queues, or a rate limiter that keeps timestamps in a deque and drops the expired ones.

In systems, a queue between producers and consumers absorbs bursts. Say what happens when it fills: block, drop or reject. An unbounded queue only moves the failure to memory.

## Check yourself

**Why does breadth-first search not work with different edge costs?** Arrival order no longer matches distance order. Use Dijkstra's algorithm with a priority queue.

**What is the memory cost?** Up to the width of the widest level, which for a grid is proportional to its perimeter-sized frontier and at most the number of cells.

## Practice problems

1. **Number of recent calls.** Append the timestamp and pop from the front while it is older than the window.
2. **Binary tree level order.** Read the queue length before processing a level.
3. **Rotting oranges.** Start with every rotten orange queued, so all spread at the same time, and count the rounds.
4. **Shortest path in a binary matrix.** Breadth-first search with eight neighbours.
5. **Open the lock.** Each state has eight neighbours, one wheel turned up or down; forbidden states are treated as already seen.
6. **Design a circular queue.** A fixed array, a head index and a size; the tail is `(head + size) % capacity`.
7. **Shortest subarray with sum at least k** with negative values. A deque of prefix indexes with increasing sums; harder than it looks.

For search problems, define the state precisely before coding. If the state is only the position but the rules also depend on keys held or walls broken, the visited set will cut off valid paths. Include everything that affects what can happen next.

Test a start that equals the goal, an unreachable goal and a grid of one cell. Count how often each state can enter the queue: it should be once. That gives the cost directly as states plus transitions, and it is the quickest way to show an interviewer that the search terminates.

## Before you move on

Say what one entry in the queue means and when a state is marked as seen. Those two decisions settle both correctness and cost.

## In one minute

First in, first out gives shortest paths in unweighted graphs. Mark states when you add them.
