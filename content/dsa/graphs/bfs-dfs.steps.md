## 1
### A map of towns and roads

Look at a road map of six towns in Karnataka. Each town is a dot, and each road between two towns is a line joining them. You can drive from Bengaluru to Mysuru, from Mysuru to Hassan, and so on, but not every town has a direct road to every other. Typical questions on such a map:

- Can I get from town A to town F at all?
- What is the **fewest roads** I must take to get there?
- Which towns form a group that is cut off from the others?

A map like this is a **graph**: a set of **nodes** (also called vertices), the dots, and a set of **edges**, the lines between them. Graphs model road networks, friendships on a social app, web pages linking to each other, courses and their prerequisites, and cells in a game grid. They're the most general structure in this track: lists and trees are just special graphs.

Our example has six nodes and six edges:

```
         B ─────── D
       /             \
     A                 F
       \             /
         C ─────── E
```

The edges are A–B, A–C, B–D, C–E, D–F and E–F. They are **undirected**: a road works both ways. (A **directed** graph has one-way edges, drawn with arrows. Dependencies and web links are directed.)

### How do we store a graph?

The usual choice is an **adjacency list**: for each node, the list of its neighbours.

```python
graph = {
    "A": ["B", "C"],
    "B": ["A", "D"],
    "C": ["A", "E"],
    "D": ["B", "F"],
    "E": ["C", "F"],
    "F": ["D", "E"],
}
```

Each undirected edge appears twice, once in each endpoint's list. The space is O(V + E), where V is the number of nodes and E the number of edges. The other choice, an **adjacency matrix** (a V × V table of yes/no), costs O(V²) space and only wins when the graph is very dense.

### How is a graph different from a tree?

In a tree, there is exactly one way from the root to any node, and no loops. So a traversal can never meet the same node twice. A graph is different in two ways:

- A node can be reached by **several routes**. In our graph, F can be reached through B and D, or through C and E
- It can contain **cycles**: A → B → D → F → E → C → A is a loop

A tree walk that doesn't remember where it has been would, in a graph, go round the loop forever, or count the same node many times. The fix is simple and it is the central idea of this lesson:

> **Keep a `visited` set. Mark a node the first time you discover it, and never process it again.**

The caption says it exactly: *mark nodes when you first discover them.* Not when you finish with them: when you first *see* them. The next steps show why that timing matters.

### Two ways to explore

Both visit every node reachable from the start, each once. They differ in the order:

| | **BFS** (breadth-first) | **DFS** (depth-first) |
|---|---|---|
| Idea | Explore everything close first, then farther | Follow one path as deep as it goes, then back up |
| Uses a | **Queue** (first in, first out) | **Stack** (last in, first out), or recursion |
| Finds | **Shortest path** by number of edges | Structure: components, cycles, ordering |
| Analogy | A ripple spreading out from a stone dropped in water | A person exploring a cave with one rope |

You have met both on trees: BFS was the level-order traversal, and DFS gave pre-order, in-order and post-order. On a graph they're the same algorithms, plus the `visited` set.

### The cost

```
every node is visited once                       →  O(V)
every edge is looked at once from each end       →  O(E)

time    O(V + E)
space   O(V)       the visited set, plus the queue or stack
```

### Reading the diagram

The picture shows the six nodes, A to F, and the six lines between them, laid out left to right with A on the left and F on the right. Nothing is marked yet. **Notice there are two separate routes from A to F**: through B and D, and through C and E. Both are three edges long. Predict the shortest distance from A to F in edges, and say which two nodes will be at distance 1 from A.

### What an interviewer will push on

*"How would you represent a graph?"* "An adjacency list: a map from each node to its neighbours. It takes O(V + E) space and lets me iterate a node's neighbours in time proportional to their number. A matrix is O(V²) and only suits dense graphs."

*"How does graph search differ from tree search?"* "A node can be reached by several routes and the graph can have cycles, so I need a visited set to avoid repeated work and infinite loops."

> **New words**
> - **Graph:** a set of nodes joined by edges.
> - **Node (vertex) / edge:** a point, and a connection between two points.
> - **Undirected / directed:** edges that work in both directions, or in one only.
> - **Adjacency list:** storing, for each node, the list of its neighbours.
> - **Cycle:** a path that returns to its starting node.
> - **Visited set:** the collection of nodes already discovered.

### Check yourself

**1. What is the adjacency list entry for node D?**
`["B", "F"]`.

**2. Why would BFS or DFS loop forever on a graph with a cycle, without a visited set?**
They would keep following the loop's edges, rediscovering the same nodes again and again.

## 2
### BFS: start at A

BFS spreads out like a ripple. We start at **A**, mark it with distance **0**, and put it in a queue.

### The state at the start

```
queue:     [A]
visited:   {A}
distance:  A = 0
```

### The first round

Take A from the front of the queue. Look at its neighbours, B and C. Neither has been seen. For each one:

```
mark it visited
set its distance to (A's distance) + 1 = 1
add it to the back of the queue
```

```
queue:     [B, C]
visited:   {A, B, C}
distance:  A = 0, B = 1, C = 1
```

The picture shows A as the active node, B and C tinted blue (discovered, waiting in the queue), and the numbers `0`, `1`, `1` as small labels beside the nodes.

### The code

```python
from collections import deque

def bfs(graph, start):
    dist = {start: 0}
    q = deque([start])
    while q:
        node = q.popleft()
        for nb in graph[node]:
            if nb not in dist:           # not seen yet
                dist[nb] = dist[node] + 1
                q.append(nb)
    return dist
```

The `dist` dictionary doubles as the visited set: a node is in `dist` exactly when it has been discovered. That saves a separate set.

### Why mark when you discover, not when you pop

This is the point of the caption on a later step, and the subtlest part of BFS. There are two places you could mark a node as visited:

```
when it is ADDED to the queue    (what we do)
when it is REMOVED from the queue
```

Suppose we waited until removal. Then both B and C, when they are processed, would look at their neighbour D... wait, here is a clearer case. After removing A, the queue is `[B, C]`. Imagine a graph where both B and C are connected to D. When B is processed, it adds D. When C is processed, D is **not yet marked** (D hasn't been removed yet), so C adds D *again*:

```
queue:  [D, D]      ← the same node, twice
```

D is then processed twice, and everything beyond it is processed twice, and the work can grow explosively in a dense graph. Marking at discovery stops this: when C looks at D, it is already marked, so it's skipped.

```python
# the buggy pattern
node = q.popleft()
if node in visited: continue       # a late check
visited.add(node)
...
```

It does give the right answer (with the skip check) but it lets the queue grow with duplicates: up to E entries instead of V. The discover-time marking keeps the queue at most V long.

### Distances come for free

Look at the numbers. Every node gets its distance **at the moment it's discovered**: its parent's distance plus one. And because of the queue's order, **the first time a node is discovered is by a shortest route**. We never need to update it later. This is the property we will prove in a later step.

### The picture so far

```
distance 0:   A
distance 1:   B  C           ← both discovered by A
```

### Trace table

```
 step │ remove │ discovers │ queue after │ distances
──────┼────────┼───────────┼─────────────┼──────────────────────
  1   │   A    │ B, C      │ [B, C]      │ A0 B1 C1
```

### Reading the diagram

A is tinted active, with B and C tinted blue and small labels `0`, `1` and `1` beside A, B and C. The other three nodes, D, E and F, are plain: not yet discovered. **The ripple has spread one ring out.** Predict which node will be discovered when B is processed, and what distance it will get.

### What an interviewer will push on

*"When do you mark a node as visited in BFS, and why?"* "When it's first discovered, as I add it to the queue. If I waited until I remove it, the same node could be queued by several neighbours, wasting work and bloating the queue."

> **New words**
> - **Discover:** see a node for the first time, via an edge from a node being processed.
> - **Frontier:** the nodes discovered but not yet processed, held in the queue.

### Check yourself

**1. After processing A, what is in the queue and what are the distances?**
The queue is `[B, C]`, and the distances are A = 0, B = 1, C = 1.

**2. What goes wrong if the same node can be queued twice?**
It is processed twice, and everything it discovers may be queued twice too, which wastes time and memory.

## 3
### BFS: visit B

The queue is `[B, C]`. We take **B** from the front.

### The state before

```
queue:     [B, C]
distance:  A0 B1 C1
```

### The round

B's neighbours are A and D.

```
A:  already in dist  →  skip     (the way we came from)
D:  not seen         →  dist[D] = dist[B] + 1 = 2,  add to the queue
```

```
queue:     [C, D]
distance:  A0 B1 C1 D2
```

The picture shows A tinted done (finished), B active, C and D tinted blue (waiting), and the label `2` beside D.

### The queue's order is the key

Look at the queue: **C comes before D.** C is at distance 1, D at distance 2. The queue holds nodes in order of their distance, and **the front is always the closest remaining node.**

```
queue:  [C(1), D(2)]       processed in this order
```

This is not an accident, and the caption on the following step explains why: the queue never holds more than two adjacent distance values at once. All the distance-1 nodes were added before any distance-2 node (since they were added while processing A, and A was processed first). So they sit ahead of all distance-2 nodes, and are processed first. Each distance-1 node adds distance-2 nodes at the back. So the order of distances in the queue is always non-decreasing: `1, 1, 2, 2, 2, 3, ...`.

### A neighbour that goes back

When we processed B, one of its neighbours was A, the node we came from. In an undirected graph, every edge works both ways, so the node you arrived from is always among the neighbours. The visited check handles it: `A in dist`, skip. Without the check, B would add A back, and A would add B back, forever.

```
B's neighbours: [A, D]
   A  ← skip (visited)
   D  ← new
```

This is also where many bugs hide: forgetting that a graph's neighbour lists include the parent.

### What if the graph is directed?

For a **directed** graph, the adjacency list holds only the outgoing edges. Then you wouldn't see A in B's list unless there was an edge B → A. The visited check is still needed, since other routes can lead to a visited node.

```python
directed = {"A": ["B", "C"], "B": ["D"], "C": ["E"], "D": ["F"], "E": ["F"], "F": []}
```

The `bfs` function is unchanged. Only the data differs.

### Trace table

```
 step │ remove │ discovers │ queue after │ distances
──────┼────────┼───────────┼─────────────┼──────────────────────
  1   │   A    │ B, C      │ [B, C]      │ A0 B1 C1
  2   │   B    │ D         │ [C, D]      │ A0 B1 C1 D2
```

### Reading the diagram

A is tinted done, B active, and C and D blue. The labels read `0`, `1`, `1`, `2` for A, B, C and D. **The queue has C ahead of D, in the order of distance.** Predict the next round: C's neighbours are A and E. Which is new, and what distance does it get?

### What an interviewer will push on

*"Why does BFS process nodes in order of distance?"* "The queue is first in, first out. All nodes at distance d are enqueued before any at distance d + 1, because they're enqueued while processing the distance d − 1 nodes, which come earlier. So the queue's distances never decrease."

> **New words**
> - **Parent:** the node from which a node was discovered.

### Check yourself

**1. When processing B, why is A skipped?**
It has already been discovered, so it's in the visited set.

**2. What is the order of distances in the queue as BFS proceeds?**
Non-decreasing: all of one distance, then the next, never going back.

## 4
### BFS: visit C

The queue is `[C, D]`. We take **C**.

### The round

C's neighbours are A and E.

```
A:  already seen  →  skip
E:  not seen      →  dist[E] = dist[C] + 1 = 2,  add to the queue
```

```
queue:     [D, E]
distance:  A0 B1 C1 D2 E2
```

Now **both** of the distance-1 nodes (B and C) have been processed, and the queue holds exactly the distance-2 nodes: D and E.

### The ring has completed

```
ring 0:  A
ring 1:  B, C         (done)
ring 2:  D, E         (the queue)
ring 3:  F            (not yet seen)
```

BFS has finished the ring at distance 1 and is about to start on the ring at distance 2. This is precisely the **level-order** idea from the trees module: the queue holds a level at a time. In a graph the "levels" are the distances from the start.

### Why this finds shortest paths

Here is the proof, in a few lines. Claim: **the first time BFS discovers a node, it has found a shortest path to it.**

Suppose node X has true shortest distance d. Then some neighbour Y of X has shortest distance d − 1. By induction, Y is discovered with distance d − 1 and is processed before any node at distance d. When Y is processed, it looks at X: if X hasn't been discovered, X gets distance d. Could X have been discovered earlier, with a *larger* distance? Only if a node at distance ≥ d had been processed before Y, but nodes are processed in non-decreasing order of distance, so no. So X is discovered with exactly distance d.

For the practical version: **BFS = shortest path in an unweighted graph.** It's the first tool to reach for when a problem says "minimum number of steps/moves/hops."

### Where the shortest path itself is

The distance is one number. To recover the path, store each node's **parent** when it's discovered, and walk backwards from the target:

```python
def shortest_path(graph, start, goal):
    parent = {start: None}
    q = deque([start])
    while q:
        node = q.popleft()
        if node == goal:
            break
        for nb in graph[node]:
            if nb not in parent:
                parent[nb] = node
                q.append(nb)
    if goal not in parent:
        return None
    path = []
    while goal is not None:
        path.append(goal)
        goal = parent[goal]
    return path[::-1]
```

For A to F: the parents are B→A, C→A, D→B, E→C, F→D (D comes first in the queue), so the path is `A, B, D, F`, with length 3.

### Grids are graphs

A very common interview shape: a **grid** of cells, where each cell connects to its four neighbours (up, down, left, right). You don't build a list. The neighbours are computed from coordinates:

```python
def shortest_in_grid(grid, start, goal):
    rows, cols = len(grid), len(grid[0])
    q = deque([(start, 0)])
    seen = {start}
    while q:
        (r, c), d = q.popleft()
        if (r, c) == goal:
            return d
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if (0 <= nr < rows and 0 <= nc < cols
                    and grid[nr][nc] == 0 and (nr, nc) not in seen):
                seen.add((nr, nc))
                q.append(((nr, nc), d + 1))
    return -1
```

Here `0` is open and `1` is a wall. This is "shortest path in a maze," "rotting oranges," "walls and gates," and half a dozen other famous problems. The graph is implicit: the nodes are cells, the edges are adjacent open cells.

### Trace table

```
 step │ remove │ discovers │ queue after │ distances
──────┼────────┼───────────┼─────────────┼───────────────────────
  1   │   A    │ B, C      │ [B, C]      │ A0 B1 C1
  2   │   B    │ D         │ [C, D]      │ A0 B1 C1 D2
  3   │   C    │ E         │ [D, E]      │ A0 B1 C1 D2 E2
```

### Reading the diagram

A, B and C are tinted done, with C active; D and E are tinted blue, and the labels read `0 1 1 2 2`. **All of ring 1 is finished, and ring 2 is waiting in the queue.** F is still plain. Predict the distance F will get, and which of D and E will discover it first.

### What an interviewer will push on

*"Why does BFS give shortest paths in an unweighted graph?"* "It processes nodes in non-decreasing order of distance, so the first time it reaches a node is along a route with the fewest edges. A node at distance d is discovered from a neighbour at distance d − 1, which is processed before anything at distance d."

*"Find the shortest path in a maze."* "BFS over the grid cells, with the four neighbours computed from coordinates, a visited set and a distance counter. It's O(rows × cols)."

> **New words**
> - **Ring (level):** all nodes at the same distance from the start.
> - **Implicit graph:** a graph whose edges are computed on demand, such as a grid.

### Check yourself

**1. What is the shortest path from A to E?**
`A, C, E`, two edges.

**2. How do you recover the path itself, not only its length?**
Record each node's parent when it is discovered, then walk back from the goal to the start and reverse.

## 5
### BFS: visit D

The queue is `[D, E]`. We take **D**, the first node at distance 2.

### The round

D's neighbours are B and F.

```
B:  already seen   →  skip
F:  not seen       →  dist[F] = dist[D] + 1 = 3,  add to the queue
```

```
queue:     [E, F]
distance:  A0 B1 C1 D2 E2 F3
```

**F is discovered, at distance 3,** by way of D. (E is also adjacent to F, but E hasn't been processed yet.)

### F could have come from E

F has two neighbours at distance 2: D and E. Whichever is processed first discovers it. The queue order, D then E, means D gets there first, so F's parent is D, and the path is `A → B → D → F`. If E had been ahead of D in the queue, the path would be `A → C → E → F`. **Both are shortest**, and BFS returns one of them. If a problem asks for *all* shortest paths, you'd store a list of parents for each node and keep every one that gives the same distance.

### What is in the queue: two adjacent distances

```
queue:   [E(2), F(3)]
```

The queue holds nodes at distances 2 and 3 and no others. This is the "never more than two adjacent distance values at once" statement from the lesson. It follows from the order: while processing nodes at distance d, we add nodes at distance d + 1; and the queue contains only the not-yet-processed distance-d nodes ahead of the d + 1 nodes. So its contents always sit in a window of two consecutive distances.

### The memory used

The queue's size is bounded by the **widest ring**, not the total node count. For a graph that's long and thin, the queue stays small. For a graph that fans out wildly (a social network, with each person having hundreds of friends), a ring can contain a huge fraction of the nodes, so BFS may need a lot of memory. DFS, by contrast, holds only the current path.

```
BFS memory:  O(widest ring)   up to O(V)
DFS memory:  O(longest path)  up to O(V), but usually smaller
```

A frequent interview follow-up for "degrees of separation" is **bidirectional BFS**: run a BFS from both the start and the goal at once, and stop when they meet. If each node has b neighbours and the distance is d, plain BFS explores about bᵈ nodes while bidirectional explores about 2·b^(d/2), an enormous saving.

### Trace table

```
 step │ remove │ discovers │ queue after │ distances
──────┼────────┼───────────┼─────────────┼───────────────────────────
  1   │   A    │ B, C      │ [B, C]      │ A0 B1 C1
  2   │   B    │ D         │ [C, D]      │ A0 B1 C1 D2
  3   │   C    │ E         │ [D, E]      │ A0 B1 C1 D2 E2
  4   │   D    │ F         │ [E, F]      │ A0 B1 C1 D2 E2 F3
```

### Reading the diagram

D is the active node, with E and F tinted blue, and the new label `3` beside F. A, B and C are tinted done. **Every node has now been discovered**, but E and F are still waiting to be processed. Say why the search still isn't over, and what the remaining two rounds will find.

### What an interviewer will push on

*"What is bidirectional BFS and when is it useful?"* "Search from both the start and the goal at the same time and stop when the frontiers meet. With branching factor b and distance d, it explores about 2·b^(d/2) nodes instead of b^d, which helps a lot on wide graphs like social networks."

*"How much memory does BFS need?"* "Up to the width of the widest ring, which can be most of the graph. DFS needs only the length of the current path."

> **New words**
> - **Bidirectional search:** searching from both ends and meeting in the middle.
> - **Branching factor:** the typical number of neighbours per node.

### Check yourself

**1. Why does F's parent come out as D and not E?**
D is ahead of E in the queue, so it is processed first and discovers F first.

**2. Which structure uses less memory on a very wide graph, BFS or DFS?**
DFS, because it holds only the current path, while BFS holds a whole ring.

## 6
### BFS: visit E

The queue is `[E, F]`. We take **E**.

### The round

E's neighbours are C and F.

```
C:  already seen   →  skip
F:  already seen   →  skip     (discovered earlier, by D)
```

Nothing new is discovered:

```
queue:     [F]
distance:  A0 B1 C1 D2 E2 F3        (unchanged)
```

### An edge that doesn't help

The edge E–F was **looked at**, and found to lead to a node we already have. It cannot give F a shorter distance: F is at 3, and E is at 2, so going through E would also give 3. **A non-tree edge**: it's part of the graph, but not of the BFS tree (the tree formed by parent links). Such edges are exactly the ones that make cycles.

```
BFS tree edges:      A–B, A–C, B–D, C–E, D–F      (5 edges: V − 1)
non-tree edge:       E–F                           (closes the cycle)
```

A tree on six nodes has five edges. We have six edges, so there's exactly one extra, and it's this one. Counting edges against nodes is a quick test for cycles in an undirected, connected graph: **E ≥ V means there's a cycle.**

### Cost accounting

So far we have processed 5 of 6 nodes, and looked at these edges:

```
A: A–B, A–C
B: B–A, B–D
C: C–A, C–E
D: D–B, D–F
E: E–C, E–F
```

Ten looks for six undirected edges: each edge seen from both ends. That's the "every edge looked at from both ends" from the full analysis: the total number of looks is the sum of the neighbour-list lengths, which is **2E**. The total BFS work is therefore O(V) for nodes plus O(E) for edges.

### When the graph is not connected

BFS from A reaches only the nodes in A's **connected component**: the set of nodes reachable from A. If the graph had a seventh node G with no roads to the others, BFS from A would never touch G. To cover everything, restart from each unvisited node:

```python
def count_components(graph):
    seen, count = set(), 0
    for start in graph:
        if start in seen:
            continue
        count += 1
        q = deque([start])
        seen.add(start)
        while q:
            node = q.popleft()
            for nb in graph[node]:
                if nb not in seen:
                    seen.add(nb)
                    q.append(nb)
    return count
```

Each restart finds one new component. This solves "number of islands", "number of provinces", "friend circles" and "is the graph connected" (count == 1). With a grid, the same loop runs over the cells.

### Trace table

```
 step │ remove │ discovers │ queue after │ note
──────┼────────┼───────────┼─────────────┼───────────────────────
  3   │   C    │ E         │ [D, E]      │
  4   │   D    │ F         │ [E, F]      │
  5   │   E    │ —         │ [F]         │ E–F leads to a seen node
```

### Reading the diagram

E is the active node, F is blue, and everything else is done. **There are no new labels**: the numbers are as they were. The search discovered nothing new in this round. Predict the next round, for F: its neighbours are D and E. What will be discovered?

### What an interviewer will push on

*"How do you count the connected components of a graph?"* "Loop over all nodes, and each time I meet one that isn't visited, I start a BFS or DFS from it and count one component. Every node is visited once, so O(V + E)."

*"How can edge count tell you about cycles?"* "A connected undirected graph with V nodes and exactly V − 1 edges is a tree. Any more edges means at least one cycle."

> **New words**
> - **Connected component:** a maximal set of nodes that can all reach each other.
> - **Non-tree edge:** an edge leading to an already-discovered node.

### Check yourself

**1. How many edges does a tree on 6 nodes have, and how many extra does our graph have?**
A tree has 5. Our graph has 6, so one extra edge, the one that closes the cycle.

**2. How do you cover a graph that has several components?**
Start a fresh search from every unvisited node, counting each start as a new component.

## 7
### BFS: visit F, and the end

The queue is `[F]`. We take **F**, the last node.

### The round

F's neighbours are D and E, both already seen. Nothing is discovered. The queue is now empty.

```
queue:     []
```

An empty queue ends the loop. The final distances:

```
A = 0     B = 1     C = 1     D = 2     E = 2     F = 3
```

### The full run

```
 step │ remove │ discovers │ queue after │ distances so far
──────┼────────┼───────────┼─────────────┼──────────────────────────
  1   │   A    │ B, C      │ [B, C]      │ A0 B1 C1
  2   │   B    │ D         │ [C, D]      │ A0 B1 C1 D2
  3   │   C    │ E         │ [D, E]      │ A0 B1 C1 D2 E2
  4   │   D    │ F         │ [E, F]      │ A0 B1 C1 D2 E2 F3
  5   │   E    │ —         │ [F]         │ (same)
  6   │   F    │ —         │ []          │ (same)
```

Six removals for six nodes: **every node was enqueued once.**

### Counting the work

```
nodes removed:   6  = V
edge looks:      12 = 2E          (each of the 6 edges seen from both ends)
```

So the loop body ran six times, and the inner `for` ran a total of twelve times. Time is O(V + E) = O(6 + 6).

### The finished code

```python
from collections import deque

def bfs(graph, start):
    dist = {start: 0}
    q = deque([start])
    while q:
        node = q.popleft()
        for nb in graph[node]:
            if nb not in dist:
                dist[nb] = dist[node] + 1
                q.append(nb)
    return dist

bfs(graph, "A")
# {'A': 0, 'B': 1, 'C': 1, 'D': 2, 'E': 2, 'F': 3}
```

### What to say about it

A good explanation of BFS in an interview takes about twenty seconds and covers these points:

1. A **queue** holds the discovered but unprocessed nodes
2. Mark a node **when it is first discovered**
3. Nodes are processed in order of distance, so each is **reached by a shortest path**
4. Time **O(V + E)**, space **O(V)**

### Common bugs

| Bug | Symptom |
|---|---|
| Using a list and `pop(0)` for the queue | O(n) per removal: the search becomes quadratic |
| Marking at removal instead of at discovery | Duplicates in the queue, slower, or wrong distances in weighted variants |
| Forgetting to mark the start | The start gets rediscovered via a neighbour |
| Not handling disconnected graphs | Nodes in other components are never reached |
| Assuming a `graph[node]` exists for every node | `KeyError` for nodes with no entries; use `graph.get(node, [])` |

### BFS beyond shortest paths

| Problem | The BFS twist |
|---|---|
| **Word ladder** | Nodes are words, edges connect words that differ by one letter |
| **Rotting oranges** | Start BFS from all rotten oranges at once (a multi-source start) |
| **Open the lock** | Nodes are 4-digit states, edges are one-wheel turns |
| **0–1 BFS** | A deque, with 0-cost edges added at the front |
| **Shortest path in a binary matrix** | Eight neighbours instead of four |

Starting from many sources at once is a neat trick: put them **all** in the queue at distance 0. The ripples spread from all of them together, and each cell gets the distance to its *nearest* source.

### Reading the diagram

F is the active node and all five others are tinted done. The labels read `0 1 1 2 2 3`. **The queue is empty and the search is over.** Compare the labels with the ring picture from step 4: ring 0, ring 1, ring 2, ring 3. Say which node would have a different distance if the edge B–D were removed.

### What an interviewer will push on

*"What is the complexity of BFS?"* "O(V + E) time, since each node is enqueued once and each edge is examined once from each end, and O(V) space for the visited set and queue."

*"Why shouldn't you use a list with `pop(0)` as the queue?"* "`pop(0)` shifts every remaining element and costs O(n), so the search would become quadratic. A `deque` pops from the left in O(1)."

> **New words**
> - **Multi-source BFS:** starting a BFS with several nodes in the queue at once.

### Check yourself

**1. What are the BFS distances from A, in order A to F?**
0, 1, 1, 2, 2, 3.

**2. If B–D were removed, which distance changes?**
D would be reached via C, E and F: A–C–E–F–D, so D's distance becomes 4, and F's becomes 3 (through E).

## 8
### DFS: go deep from A

Now the other search. Where BFS spreads out in rings, **DFS** picks one road and follows it **as far as it goes**, only backing up when it hits a dead end. Think of exploring a cave with a rope: you go down one tunnel to its end, then return along the rope to the last fork and try another.

### Starting at A

```
visit A, mark it
A's neighbours: B, C.  Choose one and go deep before trying the other.
```

The picture shows a **stack** beside the graph, holding `C` and `B`, with B on top. In this explicit-stack version, visiting A pushes its unvisited neighbours, and the one on top is the one explored next. C waits underneath.

### The recursive form

DFS is most natural as a recursive function, with the call stack as the stack:

```python
def dfs(graph, node, seen, order):
    seen.add(node)
    order.append(node)
    for nb in graph[node]:
        if nb not in seen:
            dfs(graph, nb, seen, order)

seen, order = set(), []
dfs(graph, "A", seen, order)
```

"Visit a node, then for each unvisited neighbour, do the same." The recursion *is* the exploring with a rope: each call remembers where it was in its neighbour list, and returning from a call is the step back along the rope.

### The explicit-stack form

```python
def dfs_iter(graph, start):
    seen, order = set(), []
    stack = [start]
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        order.append(node)
        for nb in reversed(graph[node]):
            if nb not in seen:
                stack.append(nb)
    return order
```

Two details. The `reversed` makes the first neighbour be popped first, so the order matches the recursive version. And the `if node in seen: continue` appears because, **unlike BFS, in this version we mark at removal, not at discovery**: a node can be pushed more than once before it's first popped. The stack may then hold duplicates, which are skipped when they come off. That's fine, and it's how the usual iterative DFS is written.

### DFS versus BFS: what's the difference in the code?

Take the BFS function and replace the queue by a stack. That's it:

```
BFS:   q.popleft()   ← oldest first    →  rings of equal distance
DFS:   stack.pop()   ← newest first    →  one path as far as possible
```

Everything else, the visited set and the neighbour loop, is the same. The data structure alone decides the order of exploration.

### What DFS is good for

DFS **does not compute shortest distances**. Its strength is the *structure* of the graph, because at any moment its stack/recursion holds the current **path** from the start:

- **Cycle detection**: an edge back to a node on the current path is a cycle
- **Connected components** (as BFS can)
- **Topological ordering** (the next lesson)
- **Strongly connected components**, **bridges**, **articulation points**
- **Exhaustive search with backtracking**: all paths, all permutations, mazes, Sudoku (the backtracking module)
- **Detecting whether a path exists** at all, which is simpler than finding the shortest

### The cost

```
every node once, every edge once from each end       →  O(V + E)
recursion depth / stack: up to the longest path      →  O(V) worst case
```

### Reading the diagram

A is the active node, the other five are plain, and a stack beside the graph holds `C` and `B`. **The stack shows what is waiting**, with B on top: the next node explored. Predict the path DFS will take: from B, which neighbour comes next, and where will C finally be visited?

### What an interviewer will push on

*"How do BFS and DFS differ in code?"* "Only in the data structure: BFS uses a queue, so it explores the oldest discovered node first, level by level. DFS uses a stack or recursion, so it explores the newest first, following one path deeply. The visited set and neighbour loop are identical."

*"When would you choose DFS?"* "When the question is about the graph's structure rather than distances: cycles, components, ordering, or exhaustive search with backtracking."

> **New words**
> - **DFS (depth-first search):** exploring one path as deep as possible before backing up.
> - **Stack:** a last-in, first-out collection.
> - **Backtracking:** returning to the last fork to try another choice.

### Check yourself

**1. What single change turns the BFS function into a DFS function?**
Replace the queue (`popleft`) by a stack (`pop`).

**2. Why is the visited check done at removal in the iterative DFS?**
A node can be pushed several times before it is first popped, so duplicates are skipped when they come off the stack.

## 9
### DFS: to B

From A, the search takes the top of the stack, **B**, and goes there.

### The state

```
path so far:   A → B
stack:         [C, D]        (C waiting from A; D newly pushed by B)
```

B's neighbours are A and D. A is already seen. D is new, so it is pushed on top of C. **C is still waiting for its turn**, underneath D, which will be explored first.

### The waiting list is a to-do list

Each item on the stack is an unexplored alternative: *"come back and try this later."* C was an alternative from A. D is the newest alternative, from B. DFS always takes the **newest** (top), which is why it dives deeper, and only returns to C after exhausting everything reachable via D.

```
stack (bottom → top):   C      D
                        ↑      ↑
                 try last   try next
```

In the recursive version this to-do list is hidden in the call stack: the frame for `dfs(A)` is paused at the loop over A's neighbours, with C still to come.

### The memory is the path

The recursion at this point has two frames: `dfs(A)` and `dfs(B)`. Each frame remembers its position in the neighbour loop. The depth of the recursion equals the length of the current path. **That is what DFS's memory is: the path from the start to the current node** (plus the visited set).

```
BFS stores the frontier: potentially a whole ring
DFS stores the path:     typically much shorter in a wide graph
```

### Detecting a cycle in an undirected graph

Because DFS knows the current path, it can spot a cycle: **an edge to an already-visited node that is not the parent** means a loop.

```python
def has_cycle_undirected(graph):
    seen = set()
    def dfs(node, parent):
        seen.add(node)
        for nb in graph[node]:
            if nb == parent:
                continue                    # the edge we came along
            if nb in seen or dfs(nb, node):
                return True
        return False
    return any(dfs(n, None) for n in graph if n not in seen)
```

In our graph, DFS from A would eventually reach F, then E, and E's neighbour C is already seen and not E's parent... wait, E's parent is F in this ordering, and C is seen: a cycle. ✓ The `parent` check is vital. Without it, every edge would appear to be a cycle, since each neighbour list contains the node we came from.

### Trace table

```
 step │ visit │ discovers │ stack after (top at right)
──────┼───────┼───────────┼───────────────────────────
  1   │   A   │ B, C      │ [C, B]
  2   │   B   │ D         │ [C, D]
```

### Reading the diagram

A is tinted found (visited), B is active, and the stack beside the graph reads `C, D`. **C has been waiting since the first step**, and a new node D sits on top of it. Predict the next move: which node will be explored, and what will be pushed?

### What an interviewer will push on

*"What does the DFS recursion stack represent?"* "The path from the start to the current node. Each frame is paused partway through its neighbour list, so the depth of recursion is the path length, and returning is backing up along the path."

*"How do you detect a cycle in an undirected graph?"* "Run DFS tracking each node's parent. If a neighbour is already visited and isn't the parent, there's a cycle."

> **New words**
> - **Parent (in DFS):** the node from which the current node was reached.
> - **Call frame:** the record of one active function call.

### Check yourself

**1. Which node is explored before C, and why?**
D, because it's newer on the stack, and DFS always takes the newest.

**2. Why must a cycle check ignore the parent?**
Every node's neighbour list contains the node it came from, which would otherwise look like a loop of length two.

## 10
### DFS: to D

The top of the stack is **D.** We go there.

### The state

```
path so far:   A → B → D
stack:         [C, F]        (C from A; F newly pushed by D)
```

D's neighbours are B (seen) and F (new). F is pushed on top.

### Three deep

The path is three nodes long: A, B, D. We are following a single branch down the graph, with C still pending far below. This is the typical shape of DFS: **a long thin path first.** On a graph with a long chain, DFS dives to the end of it quickly, while BFS would sweep across the whole width.

### Three states for a directed graph

In an **undirected** graph, "seen" or "not seen" is enough. In a **directed** graph, DFS needs three states per node to detect a cycle correctly:

```
UNSEEN       never visited
ON PATH      visited and still being explored (an ancestor in the recursion)
FINISHED     visited and completely explored
```

A cycle exists exactly when an edge leads to a node that is **on the current path**: an edge back to an ancestor. An edge to a **finished** node is harmless: it's a second route to somewhere already explored, not a loop.

```python
def has_cycle_directed(graph):
    UNSEEN, ON_PATH, DONE = 0, 1, 2
    state = {n: UNSEEN for n in graph}
    def dfs(node):
        state[node] = ON_PATH
        for nb in graph[node]:
            if state[nb] == ON_PATH:
                return True            # back to an ancestor
            if state[nb] == UNSEEN and dfs(nb):
                return True
        state[node] = DONE
        return False
    return any(state[n] == UNSEEN and dfs(n) for n in graph)
```

If we only had "seen / not seen", a directed graph such as `A → B, A → C, B → D, C → D` (a diamond) would look like it has a cycle when DFS reaches D a second time, though it doesn't. The three states tell apart "I'm in the middle of exploring this" from "I've finished with this."

This is the same idea used by **topological sort** in the next lesson.

### Reading a path in the call stack

At this moment the recursive DFS has three frames:

```
dfs(A)   paused after choosing B, will resume to try C
  dfs(B) paused after choosing D
    dfs(D) running, about to choose F
```

Printing the call stack would show you the path. That's why, in many problems, **DFS is used when the path itself matters**: a path with a given sum, all paths from A to F, the longest path in a DAG.

### Trace table

```
 step │ visit │ discovers │ stack after (top at right)
──────┼───────┼───────────┼───────────────────────────
  1   │   A   │ B, C      │ [C, B]
  2   │   B   │ D         │ [C, D]
  3   │   D   │ F         │ [C, F]
```

### Reading the diagram

A and B are tinted found, D is active, and the stack reads `C, F`. **The path A–B–D is three nodes long, and the stack still remembers C at the bottom.** Predict what happens at F: its neighbours are D and E. Which is new, and what gets pushed?

### What an interviewer will push on

*"How do you detect a cycle in a directed graph?"* "DFS with three states: unseen, on the current path and finished. An edge to a node that is on the current path is a back edge, which means a cycle. An edge to a finished node is harmless."

*"Why isn't a simple visited set enough for directed cycle detection?"* "A node can be reachable by two different routes without any cycle, as in a diamond. I need to distinguish a node still being explored, an ancestor, from one already finished."

> **New words**
> - **Back edge:** an edge from a node to one of its ancestors in the DFS path.
> - **DAG:** a directed acyclic graph, one with directed edges and no cycles.

### Check yourself

**1. What is the DFS path at this step?**
A → B → D.

**2. In a directed graph, is an edge to a finished node a cycle?**
No. It's another route to something already fully explored, not a loop back to an ancestor.

## 11
### DFS: to F, and onwards

The top of the stack is **F.** We go there.

### The state

```
path so far:   A → B → D → F
stack:         [C, E]        (C from A; E newly pushed by F)
```

F's neighbours are D (seen) and E (new). E is pushed. The path is now four nodes long.

### The rest of the walk

From F, the search continues to **E**, then E's neighbour **C**, which finishes the graph:

```
visit F    path A B D F        stack [C, E]
visit E    path A B D F E      E's neighbours: C (new), F (seen)  →  push C   stack [C, C]
visit C    path A B D F E C    C's neighbours: A, E both seen     →  stack [C]
pop C: already seen, skip.  Stack empty. Done.
```

The full DFS order is **A, B, D, F, E, C.** Compare with BFS: A, B, C, D, E, F. Both visit all six nodes. They differ in order, and that order reveals different things. The BFS order is by distance, the DFS order follows one path to its end.

### A depth tree

DFS also defines a tree, by recording each node's parent:

```
A ─ B ─ D ─ F ─ E ─ C        a single long chain
```

A graph where BFS gives a short bushy tree can give a DFS tree that is a long chain. That's why DFS depth can reach V, and why recursion depth matters.

### Recursion limits in Python

Python's default recursion limit is about 1,000 frames. A DFS over a grid of a thousand by a thousand cells, or a linked chain of ten thousand nodes, goes deeper than that and raises `RecursionError`. Three remedies, in order of preference:

1. **An explicit stack**, as in the iterative version above. No limit except memory
2. **BFS**, if the problem allows (when order doesn't matter)
3. `sys.setrecursionlimit(...)`: this raises the number but can crash the interpreter with a real stack overflow on very deep recursion. A last resort

The caption says it directly: *for large grids or long chains use an explicit stack, a change worth mentioning before the interviewer asks about very big inputs.*

### Choosing between them

```
need the shortest path (unweighted)?             →  BFS
need all paths, or a path with some property?    →  DFS (backtracking)
need cycles, components, ordering, structure?    →  DFS (BFS works for components)
graph is very wide?                              →  DFS uses less memory
graph is very deep, or recursion could overflow? →  BFS or iterative DFS
just "is X reachable from Y?"                    →  either
```

### Flood fill and islands

The most common grid use of DFS: **count the islands** in a map where `1` is land and `0` is water. For every unvisited land cell, run a DFS that marks all connected land, and count each start:

```python
def num_islands(grid):
    rows, cols = len(grid), len(grid[0])
    def sink(r, c):
        if not (0 <= r < rows and 0 <= c < cols) or grid[r][c] != "1":
            return
        grid[r][c] = "0"                  # mark visited by overwriting
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            sink(r + dr, c + dc)
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "1":
                count += 1
                sink(r, c)
    return count
```

This is the grid version of "count the connected components". Marking by overwriting the grid saves a visited set, at the cost of modifying the input.

### The whole answer, in one minute

> "A graph can reach a node by many routes and can have cycles, so any search keeps a visited set. BFS uses a queue and explores in rings of equal distance, so the first time it reaches a node is by a shortest path in an unweighted graph. DFS uses a stack or recursion and follows one path deep before backing up, so it suits structure: cycles, components, ordering, exhaustive search. Both run in O(V + E) time and O(V) space. BFS holds a whole ring, DFS holds the current path. For very deep inputs I'd use an explicit stack to avoid Python's recursion limit."

### Reading the diagram

A, B and D are tinted found, and F is active, and **the stack holds `C` and `E`.** The path from A is four nodes long, and C has been waiting since the very first step. The picture ends here, but the search doesn't: the next nodes are E and then C. Say the final DFS order, and which node DFS visits last, though it was one of A's first neighbours.

### What an interviewer will push on

*"Count the islands in a grid."* "Scan the cells. For each unvisited land cell, run a DFS or BFS that marks the whole connected piece, and add one to the count. It's O(rows × cols), since each cell is visited a constant number of times."

*"What would you do if the DFS could be very deep?"* "Use an explicit stack so Python's recursion limit doesn't apply, or switch to BFS if the order isn't important."

> **New words**
> - **Flood fill:** marking every cell connected to a starting cell.
> - **RecursionError:** Python's error when the call depth exceeds its limit.

### Check yourself

**1. What is the full DFS order from A, and the full BFS order?**
DFS gives A, B, D, F, E, C. BFS gives A, B, C, D, E, F.

**2. For counting islands in a large grid, what is a safe way to avoid recursion trouble?**
Use an explicit stack (or BFS) to flood each island, so the depth of the search isn't limited by the interpreter.

**3. Which algorithm would you use to find the fewest edges between two users in a social network?**
BFS, since it reaches each node by a shortest path, and bidirectional BFS if the network is large.
