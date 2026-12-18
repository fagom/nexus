## 1
### Getting dressed in the right order

You can't put on your shoes before your socks, or your shirt before your vest. Some things **must** come before others, and many others have no relation at all (your watch can go on any time). If you wrote down all the rules, "socks before shoes", "trousers before belt", "belt before holster", you would have a list of **dependencies**. A valid plan for getting dressed is any order that never breaks a rule.

The same shape appears all over software:

- **Courses and prerequisites**: you must take Algebra before Calculus
- **Build systems**: compile a library before the program that uses it (Make, Bazel, Gradle)
- **Package managers**: install a package's dependencies first
- **Spreadsheets**: compute a cell after the cells its formula refers to
- **Data pipelines**: run the job that produces a table before the job that reads it (Airflow, dbt)

### As a graph

Draw each task as a node, and draw an arrow **A → B** when "A must happen before B." This is a **directed graph**. Here is our example, six tasks:

```
        ┌──▶ B ──┐
        │        ▼
        A        D ──▶ F
        │        ▲      ▲
        └──▶ C ──┘      │
              └──▶ E ───┘
```

The arrows: A→B, A→C, B→D, C→D, C→E, D→F, E→F. Reading it: A must come first. B and C need A. D needs both B and C. E needs C. F needs both D and E.

### What we want: a topological order

A **topological order** (or topological sort) is a line-up of all the nodes in which **every arrow points forward**: for each edge X → Y, X appears before Y. For our graph, one valid order is:

```
A, B, C, D, E, F
```

Check every arrow: A before B ✓, A before C ✓, B before D ✓, C before D ✓, C before E ✓, D before F ✓, E before F ✓. Another valid order: `A, C, E, B, D, F`. There may be many. The order isn't unique, because B and C (and others) are not constrained relative to each other.

### When is it impossible?

If the arrows form a **cycle**, no valid order exists. If A needs B, B needs C and C needs A, then none of them can go first. A graph that can be ordered is a **DAG**: a **directed acyclic graph**. So topological sort has a second job: **tell us whether there is a cycle.** In course scheduling it's the famous "can you finish all courses?" question.

### The idea: count what each node is waiting for

Look at the numbers in the picture: A has `0`, B has `1`, C has `1`, D has `2`, E has `1`, F has `2`. Each number is the node's **in-degree**: how many arrows point *into* it, which is how many prerequisites it is still waiting for.

```
A: 0   no prerequisites: ready to go
B: 1   waits for A
C: 1   waits for A
D: 2   waits for B and C
E: 1   waits for C
F: 2   waits for D and E
```

A node with a count of **0** is ready: nothing blocks it. The method, known as **Kahn's algorithm**:

```
1. put every node with count 0 into a queue
2. repeat while the queue isn't empty:
     take a node, add it to the output order
     for each node it points to, subtract 1 from that node's count
     if a count reaches 0, that node is now ready: add it to the queue
3. if the output has fewer nodes than the graph, there was a cycle
```

It's like a project manager who hands out any job that has no unfinished prerequisites, and as each job finishes, checks which other jobs have just become unblocked.

### The code

```python
from collections import deque

def topo_sort(graph):
    indeg = {n: 0 for n in graph}
    for n in graph:
        for m in graph[n]:
            indeg[m] += 1
    q = deque(n for n in graph if indeg[n] == 0)
    order = []
    while q:
        node = q.popleft()
        order.append(node)
        for m in graph[node]:
            indeg[m] -= 1
            if indeg[m] == 0:
                q.append(m)
    return order if len(order) == len(graph) else None   # None means a cycle

graph = {"A": ["B", "C"], "B": ["D"], "C": ["D", "E"],
         "D": ["F"], "E": ["F"], "F": []}
topo_sort(graph)      # ['A', 'B', 'C', 'D', 'E', 'F']
```

### The cost

```
count the in-degrees: look at every edge once        O(E)
each node enters and leaves the queue once           O(V)
each edge is "removed" once, when its source is taken  O(E)

time    O(V + E)
space   O(V)
```

### Reading the diagram

Six nodes, A to F, with **arrows** between them (this graph is directed), and a small number beside each: `0, 1, 1, 2, 1, 2`. Those numbers are the counts of unfinished prerequisites. **Only A shows a 0**, so it's the only node that can go first. Before the next step, say which two nodes will become ready once A is done.

### What an interviewer will push on

*"What is a topological sort and when does it exist?"* "A line-up of the nodes of a directed graph in which every edge points forward. It exists exactly when the graph has no directed cycle, that is, when it's a DAG."

*"Describe Kahn's algorithm."* "Compute each node's in-degree and queue the ones with zero. Repeatedly remove a node, append it to the order, and decrement the in-degree of its neighbours, queueing any that reach zero. If the order ends up shorter than the number of nodes, there's a cycle. It's O(V + E)."

> **New words**
> - **Topological order:** an ordering of nodes in which every edge goes from earlier to later.
> - **DAG:** a directed acyclic graph.
> - **In-degree:** the number of edges pointing into a node.
> - **Kahn's algorithm:** topological sorting by repeatedly removing nodes with in-degree zero.
> - **Prerequisite:** a node that must come before another.

### Check yourself

**1. What is the in-degree of F in our graph?**
2, from D and E.

**2. Is `A, C, E, B, D, F` a valid topological order of our graph?**
Yes. Every edge points forward: A→C, A→B, C→E, C→D, B→D, D→F and E→F all go left to right.

## 2
### Take A

The queue starts with every node whose count is 0. Only **A** qualifies.

### The state before

```
counts:   A0  B1  C1  D2  E1  F2
queue:    [A]
order:    []
```

### The round

Take A from the queue. Add it to the order. A has two outgoing edges, to B and C: A is finished, so each of them has one fewer prerequisite.

```
order:    [A]
B: 1 → 0     ready!
C: 1 → 0     ready!
```

```
counts:   A0  B0  C0  D2  E1  F2
queue:    [B, C]
```

The picture shows A active, and the labels now read `0 0 0 2 1 2`. The caption says: *"Decrease its neighbours' counts. Now ready: B, C."*

### What "removing" means

We don't actually delete A from the graph. We **pretend** it's gone by subtracting 1 from the in-degree of every node it points to. A node whose count falls to 0 has no remaining unfinished prerequisites, as all of its predecessors are in the output already.

```
count of a node = (number of its prerequisites) − (those already done)
```

It's like crossing items off a checklist: when A is ticked off, everything that depended only on A is unlocked.

### Why we need the counts

Without counts, to decide whether a node is ready, we'd have to check each of its prerequisites for completion: a scan of the list each time. With a running count, readiness is a single comparison with zero. The counts turn the dependency check into O(1), and the total work across the algorithm is O(E): each edge is decremented exactly once.

### The queue is the set of ready tasks

At any moment, **the queue holds every task that could be done right now.** Any of them can go next, in any order. That's the room for choice: B and C are independent of each other, so either could go first.

```
ready now:  B and C  →  free to take in either order
```

If you have several workers (or servers), the whole queue can be done **in parallel**. That is how a build system speeds up: it runs every ready task at the same time.

### Trace table

```
 step │ take │ order    │ counts decreased  │ newly ready │ queue after
──────┼──────┼──────────┼───────────────────┼─────────────┼────────────
  1   │  A   │ A        │ B 1→0, C 1→0      │ B, C        │ [B, C]
```

### Reading the diagram

A is tinted active. The numbers read **0, 0, 0, 2, 1, 2**: A, B and C are at zero, and D, E and F still wait. B and C are now ready. Predict what taking B will change: which node does it point to, and what will that node's count become?

### What an interviewer will push on

*"Why keep counts instead of checking prerequisites each time?"* "A running in-degree makes the readiness test O(1), and each edge is decremented once, so the whole algorithm is O(V + E). Re-checking prerequisites would repeat work."

> **New words**
> - **Ready:** having no unfinished prerequisites; in-degree zero.

### Check yourself

**1. After taking A, which nodes become ready?**
B and C, since each had only A as a prerequisite.

**2. What does the queue hold at any moment?**
All the tasks whose prerequisites are done, so any of them could be done next.

## 3
### Take B

The queue is `[B, C]`. We take **B.**

### The round

```
order:    [A, B]
```

B points only to D. D had a count of 2, waiting for B and C. B is done, so:

```
D: 2 → 1     (still waiting for C)
```

```
counts:   A0  B0  C0  D1  E1  F2
queue:    [C]
```

**Nothing new is ready.** D's count is 1, not 0.

### One down, one to go

D needs two prerequisites, B and C. We have satisfied one. It must wait for the other. The caption says: *"Nothing new is ready."* This is the join: **a node with several prerequisites is ready only after the last of them is done.**

```
D waits for:   B ✓    C ·      →  count 1
```

That's why counts are the right tool. They're a countdown that reaches zero exactly when the last prerequisite finishes, whichever order the prerequisites came in.

### Order of the queue

The queue is `[C]`: only C. B's removal has added nothing. Had B pointed to a node waiting only for B, that node would have joined the queue behind C.

### What if the order of nodes changes?

The output depends on the order in which ready nodes are taken. Using a queue (first in, first out), we get one order. A stack would give a different, equally valid order. A **min-heap** would give the **smallest-named** node first at each step, which yields the lexicographically smallest topological order, a common variant ("alien dictionary", "course schedule with ties"):

```python
import heapq

def smallest_order(graph):
    indeg = {n: 0 for n in graph}
    for n in graph:
        for m in graph[n]:
            indeg[m] += 1
    heap = [n for n in graph if indeg[n] == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        node = heapq.heappop(heap)
        order.append(node)
        for m in graph[node]:
            indeg[m] -= 1
            if indeg[m] == 0:
                heapq.heappush(heap, m)
    return order
```

The complexity becomes O((V + E) log V), because of the heap.

### Trace table

```
 step │ take │ order    │ counts decreased  │ newly ready │ queue after
──────┼──────┼──────────┼───────────────────┼─────────────┼────────────
  1   │  A   │ A        │ B 1→0, C 1→0      │ B, C        │ [B, C]
  2   │  B   │ A B      │ D 2→1             │ none        │ [C]
```

### Reading the diagram

B is tinted active, with A tinted found. The numbers now read **0, 0, 0, 1, 1, 2**: D has dropped from 2 to 1. D is *almost* ready, but it's waiting on C. Say why D is not yet in the queue, and which task will release it.

### What an interviewer will push on

*"How would you get the lexicographically smallest topological order?"* "Replace the queue with a min-heap, so among all the ready nodes I always take the smallest. The cost becomes O((V + E) log V)."

> **New words**
> - **Join:** a node with several prerequisites that must all finish first.
> - **Lexicographic order:** dictionary order.

### Check yourself

**1. After taking B, what is D's count and why isn't D ready?**
1. It's still waiting for C.

**2. What replaces the queue to get the smallest valid order at every step?**
A min-heap of the ready nodes.

## 4
### Take C

The queue is `[C]`. We take **C**, the last node of the first layer.

### The round

```
order:    [A, B, C]
```

C points to D and E:

```
D: 1 → 0     ready!
E: 1 → 0     ready!
```

```
counts:   A0  B0  C0  D0  E0  F2
queue:    [D, E]
```

The caption: *"Decrease its neighbours' counts. Now ready: D, E."* The labels read `0 0 0 0 0 2`. Only F is still waiting.

### C unlocked two things

C was the last obstacle for D, and the only obstacle for E. Both are free at once. This is the opposite of the join: a **fork**, where one task enables several.

```
         ┌─▶ D
   C ───┤
         └─▶ E
```

### Layers

Look at the pattern of what has been ready together:

```
layer 1:   A            (no prerequisites)
layer 2:   B, C         (need only A)
layer 3:   D, E         (need B/C)
layer 4:   F            (needs D and E)
```

The nodes in one layer can all be done **at the same time**, since none depends on another in its layer. The number of layers is the **length of the longest chain of dependencies**, and it is the minimum number of rounds needed if you have unlimited workers. This is the idea behind "parallel courses": *what's the minimum number of semesters to finish all the courses, if you can take any number at once?*

```python
def min_layers(graph):
    indeg = {n: 0 for n in graph}
    for n in graph:
        for m in graph[n]:
            indeg[m] += 1
    layer = [n for n in graph if indeg[n] == 0]
    layers = 0
    done = 0
    while layer:
        layers += 1
        nxt = []
        for node in layer:
            done += 1
            for m in graph[node]:
                indeg[m] -= 1
                if indeg[m] == 0:
                    nxt.append(m)
        layer = nxt
    return layers if done == len(graph) else -1

# our graph → 4
```

It is the same level-by-level pattern as the BFS and the level-order traversal: process the whole queue as one round. For our graph the answer is 4.

### Which node is on the critical path?

The longest chain here is `A → B → D → F` (or via C): four nodes. The **critical path** is the chain that determines the total time. Delaying anything on it delays the whole project; delaying something off it (like E, which has slack) might not. Project-planning tools compute exactly this.

### Trace table

```
 step │ take │ order    │ counts decreased  │ newly ready │ queue after
──────┼──────┼──────────┼───────────────────┼─────────────┼────────────
  1   │  A   │ A        │ B 1→0, C 1→0      │ B, C        │ [B, C]
  2   │  B   │ A B      │ D 2→1             │ none        │ [C]
  3   │  C   │ A B C    │ D 1→0, E 1→0      │ D, E        │ [D, E]
```

### Reading the diagram

C is active. A and B are tinted found. The counts read **0, 0, 0, 0, 0, 2.** Only F is waiting, and it waits for both D and E. Predict what taking D will do to F's count, and whether F will then be ready.

### What an interviewer will push on

*"What is the minimum number of semesters to finish all courses?"* "Run Kahn's algorithm by layers. Each layer is the set of courses that become available together, and the number of layers is the length of the longest prerequisite chain. If some courses are never reached, there's a cycle and the answer is −1."

> **New words**
> - **Fork:** one task unlocking several others.
> - **Critical path:** the longest chain of dependencies, which sets the minimum total time.
> - **Layer:** a set of tasks that can be done at the same time.

### Check yourself

**1. How many layers does our graph have?**
Four: A; B and C; D and E; F.

**2. What does the number of layers tell you?**
The length of the longest dependency chain, which is the minimum number of rounds with unlimited parallelism.

## 5
### Take D

The queue is `[D, E]`. We take **D.**

### The round

```
order:    [A, B, C, D]
```

D points to F:

```
F: 2 → 1     (still waiting for E)
```

```
counts:   A0  B0  C0  D0  E0  F1
queue:    [E]
```

**Nothing new is ready:** F still waits for E.

### A second join

F is another join, like D was: it needs both D and E. D is done, so F's count drops from 2 to 1.

### Counting the work again

We have processed four of six nodes. The edges whose sources have been taken: A→B, A→C, B→D, C→D, C→E, D→F: six of the seven edges, each decremented exactly once. The seventh, E→F, will be handled when E is taken.

```
each edge is processed exactly once: when its source node is taken
```

That's why the time is O(V + E): the inner loop's total across the whole algorithm is the number of edges.

### Detecting trouble early

Imagine the input has a cycle somewhere, say `D → A`. Then A's count would have been 1, not 0, from the start. A would never enter the queue, and neither would anything depending on it. The queue would run empty early. The result: `len(order) < len(graph)`. **No explicit cycle search is needed.** The cycle makes itself known by leaving nodes unprocessed.

### The DFS-based alternative

There is another famous way to get a topological order, using DFS. Run a depth-first search, and **add each node to a list when it finishes** (after exploring all its descendants). Then reverse the list:

```python
def topo_dfs(graph):
    seen, order = set(), []
    def dfs(n):
        seen.add(n)
        for m in graph[n]:
            if m not in seen:
                dfs(m)
        order.append(n)            # finished: all its dependents are already placed
    for n in graph:
        if n not in seen:
            dfs(n)
    return order[::-1]

topo_dfs(graph)     # e.g. ['A', 'C', 'E', 'B', 'D', 'F']
```

Why does it work? A node finishes only after everything it points to has finished, so in the finishing order, a node always comes **after** its dependents. Reversing puts it before them. To detect cycles with this method, add the three-state check from the previous lesson. In practice, Kahn's algorithm is easier to reason about and to explain, so it's the first choice in interviews.

| | Kahn's (BFS) | DFS-based |
|---|---|---|
| Idea | Remove nodes with no prerequisites | Order by finishing time, reversed |
| Cycle detection | Output shorter than V | Needs a three-state check |
| Gives layers easily | Yes | No |
| Recursion needed | No | Yes (or explicit stack) |

### Trace table

```
 step │ take │ order    │ counts decreased  │ newly ready │ queue after
──────┼──────┼──────────┼───────────────────┼─────────────┼────────────
  3   │  C   │ A B C    │ D 1→0, E 1→0      │ D, E        │ [D, E]
  4   │  D   │ A B C D  │ F 2→1             │ none        │ [E]
```

### Reading the diagram

D is active, A, B and C are tinted found, and the labels read **0, 0, 0, 0, 0, 1.** F's number has dropped to 1: it needs only E now. The queue holds just E. Predict the final two rounds.

### What an interviewer will push on

*"How does the DFS method produce a topological order?"* "Record each node when its DFS finishes, which happens after everything it points to has finished, and reverse that list. Every node then appears before the nodes it depends on... that is, before its dependents. To catch cycles I'd add a visiting state."

> **New words**
> - **Finishing order:** the order in which DFS calls complete.

### Check yourself

**1. After taking D, what is the queue and F's count?**
The queue is `[E]`, and F's count is 1.

**2. How does Kahn's algorithm reveal a cycle without searching for one?**
Nodes on a cycle never reach in-degree zero, so they're never queued, and the output ends up shorter than the number of nodes.

## 6
### Take E

The queue is `[E]`. We take **E.**

### The round

```
order:    [A, B, C, D, E]
```

E points to F:

```
F: 1 → 0     ready!
```

```
counts:   all zero
queue:    [F]
```

The caption: *"Decrease its neighbours' counts. Now ready: F."* Every label is `0`.

### F released

F had two prerequisites. D finished first (step 5), and now E, the last one. The countdown reached zero, so F joins the queue. **F is released by whichever of its two prerequisites happens to finish last.** Here that was E. In another valid order, D might have gone last.

### Why this order out of many?

Our order so far: `A, B, C, D, E`. A queue (FIFO) processed B before C, and D before E, since that was the order in which they entered. It's valid, and one of several valid orders. The ready set was at times `{B, C}` and `{D, E}`, and either member could have gone first. For two ready pairs there are four valid orders in total:

```
A B C D E F
A B C E D F
A C B D E F
A C B E D F        (plus others where E is placed between, like A C E B D F)
```

If the problem needs a **specific** order (smallest first, or by priority), use a heap in place of the queue. If it needs *any* valid order, as most do, the plain queue is fine.

### Checking the order

Quick check of the output so far, `A B C D E`, against the edges that involve only these nodes:

```
A→B: A at 0, B at 1  ✓
A→C: A at 0, C at 2  ✓
B→D: B at 1, D at 3  ✓
C→D: C at 2, D at 3  ✓
C→E: C at 2, E at 4  ✓
```

A **validity checker** is a handy test, and short:

```python
def is_valid_order(graph, order):
    pos = {n: i for i, n in enumerate(order)}
    return (len(pos) == len(graph) and
            all(pos[a] < pos[b] for a in graph for b in graph[a]))
```

Use it to test a topological sort on random DAGs: generate a DAG, sort it, check the order. A good way to catch bugs, since many orders are correct and you can't compare to a single expected answer.

### Trace table

```
 step │ take │ order      │ counts decreased  │ newly ready │ queue after
──────┼──────┼────────────┼───────────────────┼─────────────┼────────────
  4   │  D   │ A B C D    │ F 2→1             │ none        │ [E]
  5   │  E   │ A B C D E  │ F 1→0             │ F           │ [F]
```

### Reading the diagram

E is active, and every label shows `0`. **Everything has been released**, and F is the only node left in the queue. One more round remains. Predict what taking F will do: F points to nothing, so which counts change?

### What an interviewer will push on

*"The output of a topological sort isn't unique. How do you test it?"* "I write a checker that verifies every edge goes from an earlier to a later position, and that all nodes appear once. Then I test the sort on many random DAGs against that checker."

> **New words**
> - **Validity checker:** a function that tests a result against the problem's rules, useful when many answers are correct.

### Check yourself

**1. Why does F join the queue only now?**
It needs both D and E. D finished earlier, and E is the last prerequisite, so its count only now reaches zero.

**2. How do you test a function with many correct outputs?**
Write a checker for the rules, here that all edges go forward, and test against it on random inputs.

## 7
### Take F

The queue is `[F]`. We take **F**, the last node.

### The round

```
order:    [A, B, C, D, E, F]
```

F has no outgoing edges, so no counts change. The queue is empty. The loop ends.

### The result

```
order = [A, B, C, D, E, F]
len(order) = 6 = number of nodes   →   a valid topological order
```

The check at the end of the function:

```python
return order if len(order) == len(graph) else None
```

All six nodes were output. **No cycle.**

### The whole run

```
 step │ take │ order          │ counts decreased  │ newly ready │ queue after
──────┼──────┼────────────────┼───────────────────┼─────────────┼────────────
  1   │  A   │ A              │ B 1→0, C 1→0      │ B, C        │ [B, C]
  2   │  B   │ A B            │ D 2→1             │ none        │ [C]
  3   │  C   │ A B C          │ D 1→0, E 1→0      │ D, E        │ [D, E]
  4   │  D   │ A B C D        │ F 2→1             │ none        │ [E]
  5   │  E   │ A B C D E      │ F 1→0             │ F           │ [F]
  6   │  F   │ A B C D E F    │ —                 │ none        │ []
```

Six nodes taken, seven edges processed (each once), so O(V + E) = O(6 + 7).

### Course Schedule: the standard problem

*"There are n courses numbered 0 to n − 1, and prerequisite pairs `[a, b]` meaning you must take b before a. Can you finish all of them? In what order?"* This is precisely Kahn's algorithm:

```python
def find_order(n, prerequisites):
    graph = [[] for _ in range(n)]
    indeg = [0] * n
    for a, b in prerequisites:
        graph[b].append(a)          # b must come before a
        indeg[a] += 1
    q = deque(i for i in range(n) if indeg[i] == 0)
    order = []
    while q:
        c = q.popleft()
        order.append(c)
        for nxt in graph[c]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                q.append(nxt)
    return order if len(order) == n else []

find_order(4, [[1, 0], [2, 0], [3, 1], [3, 2]])     # [0, 1, 2, 3]
```

The edge direction is a common trip-up: the pair `[a, b]` means *b before a*, so the arrow goes **b → a**. Draw a tiny example before coding, to be sure.

### Other problems that are secretly topological sorts

| Problem | Nodes | Edges |
|---|---|---|
| Course schedule | Courses | prerequisite → course |
| Alien dictionary | Letters | If word 1 has letter x where word 2 has letter y at the first difference: x → y |
| Build order | Projects | dependency → project |
| Parallel courses | Courses | Same, and count layers |
| Sequence reconstruction | Numbers | consecutive items in each given sequence |
| Task scheduler with dependencies | Tasks | before → after |
| Longest path in a DAG | Any | Process in topological order and relax edges |

The last one is a bridge to dynamic programming: in a DAG, processing nodes in topological order lets you compute longest or shortest paths in O(V + E) with a simple DP.

### Reading the diagram

F is active, and every other node is tinted found. All the labels read `0`. **The queue is empty and the order has six entries.** Check the final order `A B C D E F` against the picture's arrows by hand, as in the validity checker, and say which edge was satisfied last.

### What an interviewer will push on

*"Course schedule: can all the courses be finished?"* "Build a graph with an edge from each prerequisite to its course, run Kahn's algorithm, and check whether all the courses were output. If not, a cycle blocks some courses. O(V + E)."

*"Alien dictionary."* "Compare adjacent words to find the first differing letter pair, which gives an edge between letters, then topologically sort the letters. If there's a cycle, the ordering is inconsistent. Also check the edge case where a longer word precedes its own prefix, which is invalid."

> **New words**
> - **Relax (an edge):** update a distance if a path through that edge is shorter.

### Check yourself

**1. In `find_order`, if the pair is `[1, 0]`, which direction is the edge?**
From 0 to 1, since course 0 must be taken before course 1.

**2. What does `len(order) < n` mean?**
At least one course is on or behind a cycle, so the prerequisites can't all be satisfied.

## 8
### When there is a cycle

Now suppose the dependencies contain a loop. Take just three of our tasks, and add the arrow **D → A**:

```
A ──▶ B ──▶ D
▲           │
└───────────┘
```

A needs D, D needs B, B needs A. **None can go first.**

### What the algorithm does

Compute the counts: A has one incoming arrow (from D), B has one (from A), D has one (from B). **Every count is 1.** There's no node with count 0, so the queue starts empty:

```
counts:   A1  B1  D1
queue:    []
order:    []
```

The loop never starts. The output has **0** nodes, shorter than 3. The function returns `None`. (In our six-node graph with this extra loop, the other nodes, C, E and F, would be output only if they don't depend on the cycle. Here C needs A, so C never becomes ready either, and neither do E, F.)

### How to read a short output

> **If some nodes never become ready, they are on a cycle or depend on one.**

The nodes missing from the output are exactly those that are stuck: on a cycle themselves, or downstream of one. The picture shows the three nodes A, B and D tinted red (bad): the cycle. Anything not output is trapped behind a loop.

```python
def stuck_nodes(graph):
    order = topo_sort_partial(graph)
    return [n for n in graph if n not in set(order)]
```

For a build system, this is the error message: *"circular dependency detected between A, B and D."* To print the actual cycle, run a DFS with the three-state check on the stuck nodes and report the back edge's path.

### Why a cycle is fatal

Is there any way to order A, B, D? Try each:

```
A first:  needs D before it. ✗
B first:  needs A before it. ✗
D first:  needs B before it. ✗
```

Each node is a prerequisite of another that's also a prerequisite of it. Any order must put one of them first, and that one has an unmet prerequisite. So it's genuinely impossible, not just a limitation of the algorithm.

### Complexity, finally

```
time    O(V + E)    in-degrees, each node queued once, each edge decremented once
space   O(V + E)    the graph itself; O(V) extra for counts, queue and order
```

### Real systems and cycles

- **Build tools** (Bazel, Gradle, Make) report a circular dependency and stop
- **Package managers** (npm, pip, apt) can have dependency cycles in practice. They resolve with extra rules, such as installing in groups, or report a conflict
- **Spreadsheets** show a "circular reference" warning
- **Databases** need ordered foreign-key creation, and a cycle forces you to add the constraint after both tables exist
- **Deadlock** detection in operating systems is cycle detection in a wait-for graph

The deadlock case is worth knowing: if process P1 waits for a resource held by P2, and P2 waits for one held by P1, that's a cycle, and nothing moves.

### The whole answer, in one minute

> "A topological order lists the nodes of a directed graph so every edge points forward, and it exists exactly when there's no cycle. Kahn's algorithm counts each node's incoming edges, queues the nodes with zero, and repeatedly takes one, appends it to the order and decrements its neighbours' counts, queueing any that reach zero. If the output has fewer nodes than the graph, there's a cycle. It's O(V + E). Processing the queue a layer at a time also gives the minimum number of rounds with unlimited parallelism, and replacing the queue with a heap gives the lexicographically smallest order."

### Reading the diagram

The picture shows only a three-node loop: A, B and D tinted red, with arrows A→B, B→D and D→A. **Every node has an arrow into it**, so none can start. The other three nodes are drawn but not part of the cycle. Say what the algorithm would output for just these three nodes, and what that tells you.

### What an interviewer will push on

*"How does topological sort detect a cycle?"* "Nodes on a cycle always have an incoming edge from another node on the cycle, so their in-degree never drops to zero. They're never queued, and the output has fewer nodes than the graph."

*"Where do cycles in dependency graphs show up in practice?"* "Circular imports and build dependencies, spreadsheet circular references, foreign-key ordering in databases and deadlocks, where processes wait on each other in a loop."

> **New words**
> - **Circular dependency:** items that depend on each other directly or through a chain.
> - **Deadlock:** a situation where processes each wait for another in a cycle, so none can proceed.
> - **Wait-for graph:** a graph of which process waits for which, used to detect deadlock.

### Check yourself

**1. In the three-node loop, what is the queue at the start and what does the function return?**
The queue is empty, since every node has in-degree 1, and the function returns `None`.

**2. Which nodes are missing from the output when the algorithm stops early?**
Those on a cycle, and those that depend on a node on a cycle.

**3. Which graph traversal pattern does Kahn's algorithm resemble, and which does the alternative method use?**
Kahn's is BFS-like, using a queue. The alternative uses DFS finishing order, reversed.
