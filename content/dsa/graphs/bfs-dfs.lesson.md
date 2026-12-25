---
title: Ripples and tunnels
level: beginner
minutes: 12
summary: "Two ways to explore a map: like a ripple in all directions at once, or down one road to the end and then back. Many tasks are graphs in disguise, and one of these two solves them."
outcomes:
  - Store a graph, and see one in a grid or a word puzzle
  - Write both searches, with remembering who's been visited
  - Decide which one you need
  - Start from several places at once
key_points:
  - Remember who's been visited, or you'll go round in circles.
  - Breadth-first finds the way with the fewest steps.
  - Mark when discovering, not only when taking out.
  - Every node once, every edge once. O(V + E).
  - A node can be more than a place. For example place and remaining fuel.
references:
  - {kind: article, title: "Introduction to the A* Algorithm", url: "https://www.redblobgames.com/pathfinding/a-star/introduction.html", source: Red Blob Games, minutes: 25, why: "The best interactive explanation of searching in graphs that there is. Begins with breadth-first."}
  - {kind: article, title: "Grids and Graphs", url: "https://www.redblobgames.com/pathfinding/grids/graphs.html", source: Red Blob Games, minutes: 8, why: "How a grid becomes a graph, without storing any edges."}
  - {kind: course, title: "Flood Fill", url: "https://usaco.guide/silver/flood-fill", source: USACO Guide, minutes: 25, why: "Exercises on areas in grids."}
  - {kind: article, title: "Breadth First Search", url: "https://cp-algorithms.com/graph/breadth-first-search.html", source: CP-Algorithms, minutes: 12, why: "With many applications, for example edges that cost 0 or 1."}
interview:
  - q: BFS or DFS?
    level: beginner
    a: "If the fewest steps are wanted and all edges count the same, BFS, since it reaches everything in order of distance. If I only want to know whether something's reachable, or how many connected parts there are, both work, and I take what's shorter to write. For cycles, topological order and trying out paths, DFS. For memory I think about whether the graph is wide or deep."
  - q: Rotting oranges. Why do you put all the rotten ones into the queue at the beginning?
    level: intermediate
    a: "Because they all start at the same time. It's as if there were an imaginary node that's connected to all of them. BFS then spreads out from all of them at once, and each fresh one is reached first by the nearest rotten one. If I started a separate BFS from each, it would be k times as expensive, and I'd have to take the minimum. At the end I check whether any fresh one is left, then the answer is minus one."
---
Six towns, some roads between them. In code: for each town a list of its neighbours.

```python
graph = {"A": ["B", "C"], "B": ["A", "D"], "C": ["A", "E"],
         "D": ["B", "F"], "E": ["C", "F"], "F": ["D", "E"]}
```

That's a **graph**: nodes and edges. How do you get from A to F, and how many roads does it take at least?

Compared with a tree there's one new problem: **you can go round in circles**. From A to B, from B back to A … So you need a list of who's already been visited. If you forget it, the program never ends.

## The ripple

Throw a stone in at A. First the wave reaches everyone one road away, then two, then three.

:::slides
title: Breadth-first from A
frames:
  - {title: "A: distance 0", step: 2, text: "Into the queue."}
  - {title: "B taken out", step: 3, text: "From B, D is new: distance 2."}
  - {title: "C taken out", step: 4, text: "From C, E is new: distance 2."}
  - {title: "D taken out", step: 5, text: "F is new: distance 3."}
  - {title: "E taken out", step: 6, text: "F has been discovered already. Nobody's entered twice."}
:::

```python
from collections import deque

def distances(graph, start):
    dist, q = {start: 0}, deque([start])
    while q:
        node = q.popleft()
        for nb in graph[node]:
            if nb not in dist:                 # new?
                dist[nb] = dist[node] + 1      # mark at once
                q.append(nb)
    return dist
```

`dist` is distance and "already visited" in one.

**Why's the distance the smallest?** Because the queue takes everyone with distance 1 out before the first with distance 2. When a node's discovered for the first time, there was no shorter way.

:::note
kind: warning
title: Mark when discovering
text: "If you only mark when **taking out**, a node ends up in the queue several times, once for each neighbour. The result's still right, but the queue can get enormous. In an interview this is the most frequent reason for \"time limit exceeded\"."
:::

## The tunnel

Depth-first follows **one** road to the end. When it can't go on, back to the last fork.

:::slides
title: Depth-first from A
frames:
  - {title: "A", step: 8, text: "Take the first neighbour …"}
  - {title: "B", step: 9, text: "… and from there on straight away …"}
  - {title: "D", step: 10, text: "… and on …"}
  - {title: "F", step: 11, text: "… until it doesn't go any further. Only then back. **C comes last, although it's right next to A.**"}
:::

```python
def reachable(graph, start):
    seen = set()
    def go(node):
        seen.add(node)
        for nb in graph[node]:
            if nb not in seen:
                go(nb)
    go(start)
    return seen
```

Both visit each node once and look at each edge (from both ends): **O(V + E)**.

:::quiz
questions:
  - q: "In the first code you replace the queue with a stack (`q.pop()` instead of `popleft()`). What do you get?"
    options: ["A depth-first search. Everything's reached, but the distances are no longer the smallest", "The same", "An error", "Dijkstra"]
    answer: 1
    why: "Queue = ripple, stack = tunnel. One single line makes the difference."
  - q: "How do you find all **connected** groups of a graph?"
    options: ["One search from any node", "Not possible", "Sort", "Go through all nodes, and start a new search from each one that hasn't been visited. Count the starts"]
    answer: 4
    why: "Altogether still O(V + E), because each is visited only once overall."
:::

## Everything's a graph

The hard part is often recognising the graph.

:::compare
title: What's a node, what's an edge?
tabs:
  - label: Grid
    text: |
      Node = cell, edges = up, down, left, right. You don't need to store them, you calculate them.

      *How many islands?* = how many connected groups of land.

      ```python
      def islands(g):
          def sink(r, c):
              if 0 <= r < len(g) and 0 <= c < len(g[0]) and g[r][c] == "1":
                  g[r][c] = "0"
                  for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                      sink(r + dr, c + dc)
          n = 0
          for r in range(len(g)):
              for c in range(len(g[0])):
                  if g[r][c] == "1":
                      n += 1
                      sink(r, c)
          return n
      ```
  - label: Words
    text: |
      From *cold* to *warm*, one letter at a time, always a real word.

      Node = word. Edge = differs in one letter. Fewest steps → breadth-first.
  - label: States
    text: |
      Two jugs, 3 and 5 litres. How do you measure 4?

      Node = (contents 1, contents 2). Edge = fill, empty, pour. **The graph's never written down**, you create neighbours as needed.
  - label: Place plus something
    text: |
      Shortest way through a maze, and you may break through **one** wall.

      Node = (cell, wall already used?). Being in the same place with and without the joker is something different.
:::

## Several at once

Rotten oranges infect their neighbours every minute. When are all rotten?

Don't search from each one separately. Put **all the rotten ones into the queue at the beginning**. Then several ripples spread out at the same time, and every cell's reached by the nearest.

:::order
prompt: "Breadth-first from several places."
items:
  - "Put all starting points into the queue with distance 0"
  - "Mark them all as visited"
  - "Normal breadth-first search"
  - "The largest distance is the time until the last"
  - "Check whether somebody was never reached"
why: "The same costs as from one single start. Think of an invisible node that's connected to all the starts. That also helps with \"distance of every cell to the nearest hospital\"."
:::

:::sort
prompt: Which one?
buckets: [Breadth-first, Depth-first, Either]
items:
  - {text: "Fewest train changes from A to B", into: Breadth-first, why: "Fewest steps."}
  - {text: "Is there any connection at all?", into: Either, why: "Only reachability."}
  - {text: "Are there circular dependencies?", into: Depth-first, why: "You notice when you come across a node that's still on your current path."}
  - {text: "Cheapest route, roads with different prices", into: Breadth-first, why: "Its extension: Dijkstra, a breadth-first with a heap instead of a queue. Plain BFS would be wrong."}
:::

:::video
youtube_id: pV2kpPD66nE
title: "NUMBER OF ISLANDS - Leetcode 200 - Python"
channel: NeetCode
minutes: 11
why: "A grid as a graph, with breadth-first and depth-first."
:::

:::think
prompt: |
  A social network with 500 million people, each with 300 friends. "Over how many people do A and B know each other?" (Usually 4 to 6.) Why does breadth-first from A fail, and what helps?
answer: |
  The wave grows by up to ×300 with each step: 300, 90,000, 27 million, and with step 4 practically everyone. To find someone 5 steps away, you'd visit almost the entire network.

  **From both sides:** one wave from A, one from B, always extending the smaller. When they touch, the distance is the sum.

  With distance 4: instead of 300⁴ = 8 billion, two times 300² = **180,000**. That's the difference between impossible and a fraction of a second.

  It works because friendship goes both ways. With "follows", you'd need the reverse edges from B's side.

  Other practical things:

  - People with millions of contacts blow up any wave. Often they're left out or treated last.
  - The friends lie on many servers. So every step is one bundled request to all of them, not one per person.
  - Few people are interested in the exact number for 6. "More than 3" is enough, so stop after 3 steps. That's two half-waves, and quite cheap.
:::
