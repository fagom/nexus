## 1
### The fastest route is not the fewest roads

You want to travel from town **A** to town **F**. The BFS from the earlier lesson would tell you the route with the **fewest roads**. But roads have different lengths: one is 1 km of tarred highway, another is 7 km of a rough mountain track. What you want is the route with the **smallest total distance** (or time, or toll, or cost).

Here is our map, with the length of each road written on it:

```
              4              1
        A ─────────── B ─────────── D
        │            /│            │ \
       1│          2/ │            2│  \5
        │          /  │             │   \
        C ────────      ─────────── E ─── F
           \________7_______/         1
```

The roads (undirected, with their lengths): A–B 4, A–C 1, C–B 2, B–D 1, C–E 7, D–E 2, D–F 5, E–F 1.

Try a few routes by hand from A to F:

```
A → B → D → F        4 + 1 + 5 = 10
A → C → B → D → F    1 + 2 + 1 + 5 = 9
A → C → B → D → E → F    1 + 2 + 1 + 2 + 1 = 7     ← the best
A → C → E → F        1 + 7 + 1 = 9
```

The route with the **fewest roads** (A → B → D → F, three roads) is actually 10 long, while the best, with five roads, is 7. Counting edges is the wrong measure: **we need weighted shortest paths.**

### Why BFS fails here

BFS assumes every edge costs the same, so the first time it reaches a node is by the cheapest route. With different weights, the first route found may not be the cheapest. BFS would reach F through D after three roads, and call it done, missing the shorter total.

### The idea behind Dijkstra's algorithm

The method, by Edsger Dijkstra, keeps **a tentative distance for every node**, which is the best-known distance from the start. At the beginning, A is 0 and all others are ∞ (unknown). Then it repeats:

```
1. Among the nodes not yet SETTLED, pick the one with the smallest tentative distance.
2. Declare it SETTLED: its distance is now final.
3. For each of its neighbours, see if going through this node gives a shorter route.
   If so, update the neighbour's tentative distance.
```

The picture shows the start: A is `0`, and every other node is `∞`.

### Why can we trust a settled distance?

This is the heart of the algorithm, and it's the part to be able to say in an interview. Suppose X is the unsettled node with the smallest tentative distance, say 3. Could there be a shorter route to X that we haven't discovered? Any such route would have to leave the settled region through some other unsettled node Y, whose tentative distance is **at least 3** (X was the smallest). Going through Y and on to X would cost at least 3 plus something non-negative, so it can't beat 3. **So X's distance is final.** The key assumption: edge weights are **not negative**. We'll see later what breaks if they are.

The caption says it precisely: *"Its distance is final: any other route would go through something at least as far."*

### The data structure: a min-heap

Step 1, "pick the unsettled node with the smallest tentative distance," is a perfect job for a **min-heap**, from the previous module. We keep `(distance, node)` pairs in the heap, always popping the smallest.

```python
import heapq

def dijkstra(graph, start):
    dist = {start: 0}
    heap = [(0, start)]
    while heap:
        d, node = heapq.heappop(heap)
        if d > dist.get(node, float("inf")):
            continue                              # a stale entry: skip
        for nb, w in graph[node]:
            nd = d + w
            if nd < dist.get(nb, float("inf")):
                dist[nb] = nd
                heapq.heappush(heap, (nd, nb))
    return dist
```

Here `graph[node]` is a list of `(neighbour, weight)` pairs. There is no `decrease-key` operation in Python's heap, so when a node's distance improves we **push a second entry** and ignore old ones when they pop. That's what the `if d > dist[node]: continue` line is for.

### The cost

```
each edge can cause one push                          →  O(E) pushes
each push and pop costs O(log heap size) = O(log E)

time    O((V + E) log V)     (log E and log V are the same up to a constant)
space   O(V + E)
```

### Reading the diagram

The picture has six nodes with a **weight written on each road**, and a label under each node: A shows `0`, the rest `∞`. **Every road has a number now**, not just a line. Before the next step, work out the best distance to every node yourself, so you can check the algorithm's labels against it.

### What an interviewer will push on

*"Find the shortest path in a graph with positive edge weights."* "Dijkstra's algorithm. Keep a tentative distance for each node, and a min-heap of nodes keyed by distance. Repeatedly settle the nearest unsettled node, then relax its edges: if going through it improves a neighbour's distance, update and push. It's O((V + E) log V)."

*"Why doesn't BFS work on weighted graphs?"* "BFS minimises the number of edges, not their total weight. A path with more but lighter edges can be cheaper."

> **New words**
> - **Weighted graph:** a graph whose edges carry a cost, such as distance or time.
> - **Tentative distance:** the best distance found so far, which may still improve.
> - **Settled:** having a final, proven shortest distance.
> - **Relax an edge:** check whether a path through it improves a neighbour's distance, and update if so.
> - **Dijkstra's algorithm:** shortest paths from a start node when all weights are non-negative.

### Check yourself

**1. In our graph, what is the cost of A → B → D → F?**
4 + 1 + 5 = 10.

**2. Why is the fewest-edges path not always the cheapest?**
Edges differ in cost, so a route with more edges can still have a smaller total.

## 2
### Settle A

The smallest tentative distance among unsettled nodes is **A at 0.** (Everything else is ∞.) We settle it.

### The state before

```
distance:   A = 0   B = ∞   C = ∞   D = ∞   E = ∞   F = ∞
heap:       [(0, A)]
```

### Settle and relax

A's distance, 0, is final: it's the start. Now look at A's roads:

```
A–B (4):   0 + 4 = 4   <  ∞   →  B = 4,  push (4, B)
A–C (1):   0 + 1 = 1   <  ∞   →  C = 1,  push (1, C)
```

```
distance:   A = 0   B = 4   C = 1   D = ∞   E = ∞   F = ∞
heap:       [(1, C), (4, B)]
```

The picture shows A active, the two roads out of A highlighted, and the labels `0, 4, 1, ∞, ∞, ∞`. The caption: *"Improved: B=4, C=1."*

### What "relaxing" means

To **relax** an edge `(u, v)` with weight `w` is to ask: *"is the route to v through u shorter than the best route to v I know?"*

```
if dist[u] + w < dist[v]:
    dist[v] = dist[u] + w
```

The name comes from the idea of a tightened string being loosened: the estimate for v was too high, and the new route relaxes it down. Every shortest-path algorithm is built from this one operation. Dijkstra and Bellman-Ford differ only in **the order** in which they relax.

### The heap contents

```
(1, C) is on top: the smallest
(4, B) below it
```

The next node to settle is C, not B, even though B was discovered at the same time. **The heap puts the nearest first**, and that is the whole point of using it.

### Why we don't settle B now

B has a tentative 4, but C has 1, and C is nearer. Is B's 4 trustworthy? Not yet: a route through C might be shorter (A → C → B costs 1 + 2 = 3, which beats 4). If we had settled B at 4 now, we'd have been wrong. That is why we always take the **smallest** tentative distance: any node with a larger tentative value might still be improved by a route through the nodes we haven't settled yet.

### Trace table

```
 step │ settle  │ relax                    │ distances after
──────┼─────────┼──────────────────────────┼─────────────────────────────
  1   │ A (0)   │ B: ∞→4,  C: ∞→1          │ A0 B4 C1 D∞ E∞ F∞
```

### Reading the diagram

A is tinted active, and its two roads, to B and C, are tinted found. The labels read `0`, `4`, `1`, `∞`, `∞`, `∞`. **Only the neighbours of A have finite distances so far.** Predict which node is settled next, and say why it isn't B even though B is also a neighbour of A.

### What an interviewer will push on

*"What does relaxing an edge mean?"* "Checking whether reaching the neighbour through the current node is cheaper than the best known distance, and if so, updating it. Shortest-path algorithms differ in the order they relax edges."

> **New words**
> - **Relaxation:** lowering a distance estimate when a better route is found.

### Check yourself

**1. After settling A, what are the tentative distances of B and C?**
B = 4 and C = 1.

**2. Why is C settled before B?**
C has the smaller tentative distance, and the heap always yields the nearest unsettled node.

## 3
### Settle C: the route through C beats the direct one

The heap's smallest is **(1, C)**. We settle C at distance **1.**

### The state before

```
distance:   A = 0   B = 4   C = 1   D = ∞   E = ∞   F = ∞
heap:       [(1, C), (4, B)]
```

### Settle and relax

C's roads are to A, to B (weight 2) and to E (weight 7):

```
C–A (1):   1 + 1 = 2   vs A = 0   no improvement  (A is settled)
C–B (2):   1 + 2 = 3   <  4   →  B = 3,  push (3, B)       ← an improvement
C–E (7):   1 + 7 = 8   <  ∞   →  E = 8,  push (8, E)
```

```
distance:   A = 0   B = 3   C = 1   D = ∞   E = 8   F = ∞
heap:       [(3, B), (4, B), (8, E)]
```

The caption: *"Improved: B=3, E=8."*

### B got better

B was 4, via the direct road from A. Through C it's 3: A → C → B = 1 + 2. **The detour through C is cheaper than the direct road.** This is why BFS's idea of "the first time we reach it" fails: B was reached first via the direct road, and that was not the best. The heap lets us come back and improve.

### The stale entry

The heap now contains **two entries for B**: `(3, B)` and the old `(4, B)`. Python's `heapq` has no way to change an entry in place. We leave the old one and rely on the check when it pops:

```python
d, node = heapq.heappop(heap)
if d > dist[node]:
    continue            # (4, B) comes out after B is settled at 3: skip it
```

The stale entry is harmless: it will pop later, find `4 > 3`, and be ignored. The cost is a slightly larger heap: at most one entry per edge relaxation, so O(E) entries. A heap with a real `decrease-key` (such as a Fibonacci heap) gets O((V log V) + E) but is complicated, and rarely worth it in practice.

### E got a poor estimate

E is now 8, via the long 7-km road from C. We'll see it improve later, through D. **A tentative distance is only an upper bound until the node is settled.** That's why we don't announce E's distance until it's popped.

### The picture's colours

C is active (just settled), A is tinted found (settled earlier). The tentative nodes are not yet coloured. The labels `0, 3, 1, ∞, 8, ∞` show the current estimates.

### Trace table

```
 step │ settle  │ relax                    │ distances after
──────┼─────────┼──────────────────────────┼─────────────────────────────
  1   │ A (0)   │ B: ∞→4,  C: ∞→1          │ A0 B4 C1 D∞ E∞ F∞
  2   │ C (1)   │ B: 4→3,  E: ∞→8          │ A0 B3 C1 D∞ E8 F∞
```

### Reading the diagram

C is tinted active, A is tinted found, and the labels read `0, 3, 1, ∞, 8, ∞`. **B's label changed from 4 to 3**: the improvement. E, the far end of the long road, now has a (poor) estimate of 8. Predict which node is settled next, and what it will improve.

### What an interviewer will push on

*"Python's heapq has no decrease-key. How do you handle improved distances?"* "I push a new entry with the better distance, and when popping, skip any entry whose distance is larger than the current best for that node. The heap holds at most one entry per relaxation, so the total cost stays O((V + E) log V)."

> **New words**
> - **Stale entry:** a heap entry left behind after the node's distance improved.
> - **Lazy deletion:** leaving stale entries and ignoring them when they surface.

### Check yourself

**1. After settling C, why is B's distance 3 and not 4?**
The route A → C → B costs 1 + 2 = 3, which beats the direct road of 4.

**2. What happens to the old heap entry `(4, B)`?**
It stays until it pops, where the check `d > dist[B]` finds it stale and skips it.

## 4
### Settle B

The heap's smallest is **(3, B).** Settle B at distance **3.**

### The state before

```
distance:   A = 0   B = 3   C = 1   D = ∞   E = 8   F = ∞
heap:       [(3, B), (4, B), (8, E)]
```

### Settle and relax

B's roads are to A (4), to C (2) and to D (1):

```
B–A:   3 + 4 = 7  vs 0    no (A is settled)
B–C:   3 + 2 = 5  vs 1    no (C is settled)
B–D (1):  3 + 1 = 4  <  ∞   →  D = 4,  push (4, D)
```

```
distance:   A = 0   B = 3   C = 1   D = 4   E = 8   F = ∞
heap:       [(4, B), (4, D), (8, E)]
```

The caption: *"Improved: D=4."*

### The stale entry appears

The heap now has `(4, B)` on top, the old entry for B. When it pops, it's skipped, because B is already settled at 3. The next real node to settle is D.

### The settled region grows

```
settled:     A (0), C (1), B (3)
frontier:    D (4), E (8)     tentative
unseen:      F
```

The **settled region** is like a ripple spreading out from A in order of true distance: 0, then 1, then 3, then next. Dijkstra is, in this view, **BFS for weighted graphs**: BFS spreads by number of edges, Dijkstra spreads by total distance. If all the weights were equal, Dijkstra would behave exactly like BFS, with the heap acting as a queue.

```
BFS:       queue,     expands by number of edges
Dijkstra:  min-heap,  expands by total distance
```

### Why correct: the invariant

> **When a node is settled, its distance is the true shortest distance, and all nodes settled so far are at least as close as every unsettled node.**

Each settle takes the smallest tentative value, so the settled distances come out in non-decreasing order: 0, 1, 3, 4, 6, 7. That sorted sequence is a useful check: if a trace of Dijkstra ever produces a decreasing sequence of settled distances, there's a bug (or a negative edge).

### Trace table

```
 step │ settle  │ relax                    │ distances after
──────┼─────────┼──────────────────────────┼─────────────────────────────
  1   │ A (0)   │ B: ∞→4,  C: ∞→1          │ A0 B4 C1 D∞ E∞ F∞
  2   │ C (1)   │ B: 4→3,  E: ∞→8          │ A0 B3 C1 D∞ E8 F∞
  3   │ B (3)   │ D: ∞→4                   │ A0 B3 C1 D4 E8 F∞
```

### Reading the diagram

B is tinted active, with A and C tinted found. D's label has changed from `∞` to `4`. **The settled nodes are A, C and B, in distance order 0, 1, 3.** Predict D's relaxations: its roads go to B, E and F. What will E and F become?

### What an interviewer will push on

*"What's the relationship between Dijkstra and BFS?"* "Dijkstra generalises BFS to weighted edges: it expands nodes in order of total distance using a min-heap, where BFS expands in order of edge count using a queue. With equal weights they behave the same."

*"What sequence do the settled distances form?"* "A non-decreasing one, since each step settles the smallest tentative distance. A decrease would indicate a bug or a negative edge."

> **New words**
> - **Settled region:** the set of nodes whose distances are final.
> - **Frontier:** nodes with tentative distances adjacent to the settled region.

### Check yourself

**1. After settling B, what is D's tentative distance and how did it arise?**
4, from B (3) plus the road B–D (1).

**2. What order do the settled distances arrive in?**
Non-decreasing: 0, 1, 3, 4, and so on.

## 5
### Settle D: E and F get estimates

The smallest is **(4, D).** (The stale `(4, B)` pops first and is skipped.) Settle D at distance **4.**

### The state before

```
distance:   A = 0   B = 3   C = 1   D = 4   E = 8   F = ∞
```

### Settle and relax

D's roads: to B (1), to E (2), to F (5).

```
D–B:   4 + 1 = 5  vs 3     no
D–E (2):  4 + 2 = 6  <  8   →  E = 6,   push (6, E)      ← improvement over 8
D–F (5):  4 + 5 = 9  <  ∞   →  F = 9,   push (9, F)
```

```
distance:   A = 0   B = 3   C = 1   D = 4   E = 6   F = 9
heap:       [(6, E), (8, E), (9, F)]
```

The caption: *"Improved: E=6, F=9."*

### E: 8 became 6

E's earlier estimate came from the 7-km road out of C (1 + 7 = 8). Through D it's `4 + 2 = 6`. **The route A → C → B → D → E is shorter than the direct road from C**, though it uses more roads. The old `(8, E)` stays in the heap as stale.

### F: the first estimate is poor

F = 9, via D's road of 5. We know there's a better route through E (via the 1-km road E–F), but E isn't settled yet, so we don't know that. This is how Dijkstra works: **estimates only ever go down, and become final when settled.**

```
F:  ∞  →  9   →  7   (next two steps)
```

### Greedy, and why greedy is right here

Dijkstra is a **greedy** algorithm: at each step it commits to the locally best choice (settle the nearest). Greedy algorithms are often wrong, but this one is right because of the property proven in step 1: **with non-negative weights, a node's nearest-unsettled status means nothing else can improve it.** We'll look at what breaks when that property fails, in the last step.

### Counting how many pushes so far

```
pushes:  (0,A) (4,B) (1,C) (3,B) (8,E) (4,D) (6,E) (9,F)    8 pushes
```

Each successful relaxation pushed one entry. The number of pushes is at most the number of edges, doubled for undirected edges. So the heap never exceeds O(E) entries, and the total work is O(E log E) = O(E log V).

### Trace table

```
 step │ settle  │ relax                    │ distances after
──────┼─────────┼──────────────────────────┼─────────────────────────────
  2   │ C (1)   │ B: 4→3,  E: ∞→8          │ A0 B3 C1 D∞ E8 F∞
  3   │ B (3)   │ D: ∞→4                   │ A0 B3 C1 D4 E8 F∞
  4   │ D (4)   │ E: 8→6,  F: ∞→9          │ A0 B3 C1 D4 E6 F9
```

### Reading the diagram

D is tinted active, with A, C and B tinted found. The labels read **`0, 3, 1, 4, 6, 9`.** Only F has the worst estimate left, 9, and E has been improved from 8 to 6. Predict the next step: E is the next to settle. What will it do to F?

### What an interviewer will push on

*"Is Dijkstra greedy? Why is greedy correct here?"* "Yes: each step settles the nearest unsettled node. It's correct because, with non-negative weights, any other route to that node must pass through an unsettled node at least as far, so it can't be shorter."

> **New words**
> - **Greedy algorithm:** one that makes the locally best choice at each step and never reconsiders.

### Check yourself

**1. How did E's estimate change and why?**
It dropped from 8 to 6, since the route through D (4 + 2) is cheaper than the long road from C (1 + 7).

**2. Why can F's estimate of 9 still improve?**
F isn't settled yet, and a route through E might be shorter.

## 6
### Settle E: F improves to 7

The smallest real entry is **(6, E).** (The stale `(8, E)` will be skipped later.) Settle E at distance **6.**

### The state before

```
distance:   A = 0   B = 3   C = 1   D = 4   E = 6   F = 9
```

### Settle and relax

E's roads: to C (7), to D (2), to F (1).

```
E–C:   6 + 7 = 13  vs 1    no
E–D:   6 + 2 = 8   vs 4    no
E–F (1):  6 + 1 = 7  <  9   →  F = 7,   push (7, F)       ← improvement
```

```
distance:   A = 0   B = 3   C = 1   D = 4   E = 6   F = 7
heap:       [(7, F), (8, E), (9, F)]
```

The caption: *"Improved: F=7."*

### The best route to F

F is now **7**, via E: A → C → B → D → E → F, that is 1 + 2 + 1 + 2 + 1 = 7. It matches the best of our hand-tried routes. The two stale entries, `(8, E)` and `(9, F)`, will be skipped as they pop.

### Recovering the path itself

The distances alone don't say *which* route. To reconstruct it, store a **parent** pointer when an improvement is made:

```python
def dijkstra_path(graph, start, goal):
    dist = {start: 0}
    parent = {start: None}
    heap = [(0, start)]
    while heap:
        d, node = heapq.heappop(heap)
        if d > dist[node]:
            continue
        if node == goal:
            break                                # can stop: it's settled
        for nb, w in graph[node]:
            nd = d + w
            if nd < dist.get(nb, float("inf")):
                dist[nb] = nd
                parent[nb] = node
                heapq.heappush(heap, (nd, nb))
    path = []
    while goal is not None:
        path.append(goal)
        goal = parent.get(goal)
    return dist.get(path[0]), path[::-1]
```

For our graph the parents at the end are: B ← C, C ← A, D ← B, E ← D, F ← E. Walking back from F: F, E, D, B, C, A. Reversed: `A → C → B → D → E → F`.

### Stopping early

If you only want the distance to **one** target, stop as soon as that target is popped (settled). Everything else is irrelevant. For a goal that's near the start this can save most of the work. That version is the basis for **A\***, which adds a heuristic estimate of the remaining distance to the goal, to steer the search toward it. A* is what map applications and game characters use.

### The cost of a pop

When E is popped, we scan its neighbours: three of them. The cost of a settle is the number of roads out of that node, plus the heap operations for improvements. Summed over all nodes, that's O(E) relaxations, each potentially costing O(log E) for a heap push.

### Trace table

```
 step │ settle  │ relax                    │ distances after
──────┼─────────┼──────────────────────────┼─────────────────────────────
  3   │ B (3)   │ D: ∞→4                   │ A0 B3 C1 D4 E8 F∞
  4   │ D (4)   │ E: 8→6,  F: ∞→9          │ A0 B3 C1 D4 E6 F9
  5   │ E (6)   │ F: 9→7                   │ A0 B3 C1 D4 E6 F7
```

### Reading the diagram

E is tinted active, with the settled A, C, B and D tinted found. The labels now read **`0, 3, 1, 4, 6, 7`**: F dropped from 9 to 7. Only F is left. Say what F's settling will do to its neighbours, and whether any further improvement is possible.

### What an interviewer will push on

*"How do you get the actual path and not just the distance?"* "Record each node's parent whenever its distance improves, then walk back from the target through the parents and reverse."

*"What's the connection with A*?"* "A* is Dijkstra with a heuristic: it orders the heap by distance so far plus an estimate of the distance remaining, which steers the search toward the goal. With a heuristic of zero it is Dijkstra."

> **New words**
> - **Parent pointer:** the node from which a node's best distance was found.
> - **A\* (A-star):** a goal-directed variant of Dijkstra that uses a heuristic.
> - **Heuristic:** an estimate of the remaining cost to the goal.

### Check yourself

**1. How was F's distance improved from 9 to 7?**
Through E: 6 + 1 = 7, which beats the road from D (4 + 5 = 9).

**2. When can you stop Dijkstra early?**
As soon as the target node is popped from the heap, since its distance is then final.

## 7
### Settle F: the end

The smallest real entry is **(7, F).** Settle F at distance **7.**

### The state

```
distance:   A = 0   B = 3   C = 1   D = 4   E = 6   F = 7
```

F's roads go to D (5) and E (1):

```
F–D:   7 + 5 = 12  vs 4    no
F–E:   7 + 1 = 8   vs 6    no
```

**No neighbour improves.** The remaining heap entries are stale (`(8, E)`, `(9, F)`) and are skipped as they pop. The heap empties, and the algorithm ends.

### The settling order and distances

```
 order │ node │ distance
───────┼──────┼─────────
   1   │  A   │   0
   2   │  C   │   1
   3   │  B   │   3
   4   │  D   │   4
   5   │  E   │   6
   6   │  F   │   7
```

The distances are in non-decreasing order, as promised: 0, 1, 3, 4, 6, 7.

### The answer

The shortest distance from A to F is **7**, and the full table is:

```
A 0,  B 3,  C 1,  D 4,  E 6,  F 7
```

Compared with BFS, which would have said F is three roads away through D, with a cost of 10, the weighted version found a cheaper route of five roads.

### The cost, finally

```
Every node is settled once.
Every edge is relaxed at most twice (once from each end, if undirected).
Every successful relaxation pushes once; each push and pop costs O(log E).

time    O((V + E) log V)
space   O(V + E)
```

For a road map of a million junctions and 3 million road segments, that's about 4 million × 20 = 80 million steps: a fraction of a second. This is the algorithm inside most navigation software (with speed-ups on top).

### Why negative edges break it

Consider a tiny graph with a negative edge:

```
A ──(2)──▶ B
A ──(3)──▶ C
C ──(−2)─▶ B
```

Dijkstra settles B at 2 (the nearest), and fixes it. But the route A → C → B costs `3 − 2 = 1`, which is shorter. B was settled too early, **based on the assumption that any other route would be at least as long**, and a negative edge shatters that assumption: going through a farther node C can make the total *smaller*.

```
settled B = 2   (wrong: the true answer is 1)
```

The algorithm doesn't notice, and returns a wrong answer without any warning. With negative weights you need a different algorithm.

### Bellman-Ford: when edges can be negative

**Bellman-Ford** relaxes **every edge**, repeatedly, V − 1 times:

```python
def bellman_ford(n, edges, start):          # edges are (u, v, w)
    dist = [float("inf")] * n
    dist[start] = 0
    for _ in range(n - 1):
        for u, v, w in edges:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
    for u, v, w in edges:                    # one more round: any improvement?
        if dist[u] + w < dist[v]:
            return None                      # a negative cycle
    return dist
```

Why V − 1 rounds? A shortest path has at most V − 1 edges, and each round fixes at least one more edge along every shortest path. If a further round **still** improves something, there's a **negative cycle**, a loop whose total weight is negative, so no shortest path exists (you could loop forever and keep reducing the cost). Currency arbitrage detection is exactly this problem.

### Choosing the algorithm

| Situation | Algorithm | Time |
|---|---|---|
| Unweighted (or all equal) | BFS | O(V + E) |
| Weights 0 or 1 only | 0–1 BFS (deque) | O(V + E) |
| Non-negative weights | **Dijkstra** | O((V + E) log V) |
| Negative weights, no negative cycle | Bellman-Ford | O(V · E) |
| Negative cycles must be detected | Bellman-Ford | O(V · E) |
| All pairs of nodes | Floyd–Warshall | O(V³) |
| A DAG, with any weights | Topological order + relax | O(V + E) |
| One goal, with a good estimate | A* | depends on the heuristic |

### Typical interview problems

- **Network Delay Time**: how long until a signal reaches every node? The answer is the maximum Dijkstra distance
- **Cheapest Flights Within K Stops**: Bellman-Ford with a limit on rounds, or a BFS with a stop count
- **Path with Minimum Effort** (grids): Dijkstra where the "distance" is the largest single step along the path
- **Swim in Rising Water**: the same idea, with maximum in place of sum
- **Path With Maximum Probability**: Dijkstra with a max-heap and multiplication

### The whole answer, in one minute

> "BFS counts edges, but with weighted edges I need the smallest total cost, and for non-negative weights that is Dijkstra's algorithm. I keep a tentative distance per node and a min-heap of (distance, node). I repeatedly pop the nearest unsettled node, whose distance is then final, since any other route would pass through something at least as far, and relax its edges, pushing improved neighbours. Python's heap has no decrease-key, so I push duplicates and skip stale entries. The cost is O((V + E) log V). It fails with negative edges, because a node can be settled too early, and then I use Bellman-Ford in O(V·E), which also detects negative cycles."

### Reading the diagram

F is tinted active, the other five tinted found, and the labels read **`0, 3, 1, 4, 6, 7`**: the final shortest distances from A. Every node has a number, and none is `∞`. Compare with the first frame, where only A had a number. Say which node's label changed the most times during the run, and by how much.

### What an interviewer will push on

*"Why does Dijkstra fail with negative edge weights, and what do you use instead?"* "It settles a node when it's the nearest, assuming any other route is at least as long. A negative edge can make a longer-looking route cheaper, so the settled value may be wrong. Bellman-Ford relaxes all edges V − 1 times and handles negatives, detecting negative cycles with one extra pass."

*"What's the complexity of Dijkstra with a binary heap?"* "O((V + E) log V): each edge may push one heap entry costing O(log V), and each node is settled once."

> **New words**
> - **Negative cycle:** a loop whose total weight is negative, making shortest paths undefined.
> - **Bellman-Ford:** a shortest-path algorithm that tolerates negative weights, in O(V·E).
> - **Floyd–Warshall:** an all-pairs shortest-path algorithm, in O(V³).
> - **0–1 BFS:** BFS with a deque, for graphs whose weights are 0 or 1.

### Check yourself

**1. What is the shortest distance from A to each node, in order A to F?**
0, 3, 1, 4, 6, 7.

**2. Why does a negative edge break Dijkstra's correctness?**
A node may be settled as the nearest, but a route through a farther node and then a negative edge could be cheaper, which the algorithm never revisits.

**3. Which algorithm handles a graph with weights that are only 0 or 1 in linear time?**
0–1 BFS, which uses a deque, putting 0-weight neighbours at the front and 1-weight neighbours at the back.
