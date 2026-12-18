## 1
### Who belongs to the same group?

A WhatsApp group admin in Pune is merging contacts. Asha is in the same family group as Ravi. Ravi is in the same cricket group as Meena. So Asha and Meena are now **connected**, even though nobody ever linked them directly. New connections arrive all day ("Dev knows Ravi"), and between them, people keep asking one question: **"Are these two in the same circle?"**

This shape is everywhere:

- Social networks: *are these two accounts in the same friend circle?*
- **Networks and electricity**: *are these two computers connected, directly or through others?*
- **Image processing**: *which pixels belong to the same blob?*
- **Cycle detection while building a network**: *would adding this cable create a loop?* (Kruskal's minimum spanning tree algorithm is built on exactly this)
- **Percolation**, **accounts merging** (the LeetCode problem "Accounts Merge"), **number of provinces**

### Why not just use a graph search?

We learned BFS and DFS. To answer "are A and B connected?", run a search from A and see whether it reaches B. That works, and costs O(V + E) **per question**. If edges keep arriving and questions keep coming, say a million of each, re-searching every time is far too slow.

```
per question with BFS:   O(V + E)
a million questions on a million nodes:   about 10¹² operations
```

We want a structure that **absorbs new connections** and **answers connectivity questions**, both in nearly constant time. That's **union-find**, also called the **disjoint-set union** (DSU).

### The idea: every group has a leader

Each group, a **set**, picks one member as its **root** (leader). Everybody else in the group points to someone, directly or through a chain, who eventually leads up to the root. Two people are in the same group **exactly when they have the same root.**

We store this with a single array:

```
parent[i] = the person i points to  (a root points to itself)
```

At the start, nobody is connected to anybody. Each node is its own group of one, and its own root:

```
node:     0  1  2  3  4  5
parent:  [0, 1, 2, 3, 4, 5]
```

The picture shows this as six nodes with **no arrows between them**, and below it the array `[0, 1, 2, 3, 4, 5]` titled *parent*. The caption: *each node starts alone, its own parent. A set is identified by its root.*

### The two operations

```
find(x)       follow parent pointers from x until you reach a root; return it
union(a, b)   find the roots of a and b; if they differ, attach one root under the other
```

And "are a and b connected?" is simply `find(a) == find(b)`.

```python
class DSU:
    def __init__(self, n):
        self.parent = list(range(n))

    def find(self, x):
        while self.parent[x] != x:
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False            # already connected
        self.parent[rb] = ra        # hang b's root under a's root
        return True
```

`union` returns whether it actually merged two groups, which is useful for cycle detection.

### The danger: long chains

The simple version has a flaw. If we always attach in a bad order, the "tree" becomes a long chain:

```
union(0,1), union(1,2), union(2,3), ... attaching each new root under... 
parent chain:  5 → 4 → 3 → 2 → 1 → 0
```

Then `find(5)` walks five steps, and in general O(n). A million unions could make a chain a million long, and each find is slow again. Two small tricks, shown in the next steps, make the trees stay very flat:

1. **Union by size**: attach the smaller tree under the larger one
2. **Path compression**: while finding a root, make every node you pass point directly at it

With both, the cost per operation is **almost constant**: formally O(α(n)), where α is the inverse Ackermann function, which is at most 4 for any number that could ever be written in this universe. For practical purposes it's constant.

### The cost, in summary

```
naive:                          find O(n) worst case
union by size alone:            find O(log n)
path compression alone:         amortised O(log n)
both together:                  amortised O(α(n)) ≈ O(1)

space   O(n)    one array
```

### Reading the diagram

Six separate nodes, labelled 0 to 5, with no lines between them, and the array `parent = [0, 1, 2, 3, 4, 5]` below. **Every node is its own root.** Before the next step, predict the array after `union(0, 1)`: which entry changes, and to what?

### What an interviewer will push on

*"Design a structure that supports merging groups and checking whether two items are in the same group."* "Union-find: a parent array where each group is a tree with a root as its identifier. `find` follows parents to the root, and `union` links one root under the other. With union by size and path compression, both operations are almost O(1) amortised."

*"Why not run BFS for every query?"* "Each query would cost O(V + E). Union-find answers connectivity queries as edges arrive, in near-constant time per operation."

> **New words**
> - **Union-find / disjoint-set union (DSU):** a structure for merging groups and finding which group an item is in.
> - **Root (representative):** the member that identifies a group.
> - **Find / union:** looking up an item's group root, and merging two groups.
> - **Connected:** being in the same group.

### Check yourself

**1. At the start, what is `find(3)`?**
3, since every node is its own root.

**2. How do you test whether two nodes are connected?**
Compare their roots: they are connected exactly when `find(a) == find(b)`.

## 2
### Union 0 and 1

The first connection arrives: **0 and 1 are linked.**

### The steps

```
find(0) = 0       (0 is its own root)
find(1) = 1
the roots differ  →  merge:  attach root 1 under root 0
parent[1] = 0
```

```
node:     0  1  2  3  4  5
parent:  [0, 0, 2, 3, 4, 5]
```

The picture shows an arrow from 1 to 0, "1 points to its parent, 0", and both nodes are tinted active. The caption: *attach root 1 under root 0.*

### The trees

Each group is a small tree, and the roots are the leaders:

```
group {0, 1}:      0            groups {2}, {3}, {4}, {5}: still singletons
                   │
                   1
```

Notice the arrows go **up**, from child to parent, opposite to how we normally draw tree edges from a parent down to children. That's because each node stores *its parent*, not its children, and there is no way to ask "who are my children?" This is by design: the only question we ever need is "who is my leader?", and following parent pointers answers it.

### Why link the *roots*, not the nodes themselves

Suppose we're asked to union 1 and 3 later. We shouldn't just set `parent[1] = 3`: that would lose the existing link `1 → 0` and detach 1 from 0, breaking the group {0, 1}. Instead we link **roots**: find the root of each side and join those two. The whole group moves together, since every member's chain leads to its root.

```
wrong:   parent[a] = b          (breaks a's existing group)
right:   parent[find(a)] = find(b)     (joins the whole groups)
```

### Which root goes under which?

With roots 0 and 1, we attached 1 under 0. Both groups had size 1, a tie, and we chose to put the second under the first. With **union by size**, the rule is:

```
attach the root of the SMALLER group under the root of the LARGER one
(on a tie, either way)
```

Why? A node's depth increases by one only when its group's root is placed under another. If we always put the smaller group under the larger, a node's depth can increase only when its group **at least doubles** in size. A node can be in a group that doubles at most log₂ n times, so **no node ever gets deeper than log₂ n.** That's the guarantee: find is O(log n) even before path compression.

```python
class DSU:
    def __init__(self, n):
        self.parent = list(range(n))
        self.size = [1] * n

    def find(self, x):
        while self.parent[x] != x:
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra              # make ra the larger
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        return True
```

An alternative is **union by rank**, which uses the tree's height instead of its size. The result is the same asymptotically, and size has the bonus that `size[find(x)]` tells you how big x's group is.

### Trace table

```
 op        │ roots found │ action           │ parent array
───────────┼─────────────┼──────────────────┼────────────────────
 initial   │             │                  │ [0, 1, 2, 3, 4, 5]
 union 0,1 │ 0 and 1     │ attach 1 under 0 │ [0, 0, 2, 3, 4, 5]
```

### Reading the diagram

Nodes 0 and 1 are tinted active, an arrow now runs from 1 to 0, and the array reads **`[0, 0, 2, 3, 4, 5]`**: only the second entry changed. **One write per union.** Predict the array after `union(2, 3)`.

### What an interviewer will push on

*"Why do you attach roots and not the nodes themselves?"* "A node already belongs to a group through its parent chain. Linking the roots merges the two whole groups at once and leaves the existing structure intact. Setting a non-root's parent would pull it out of its old group."

*"What does union by size guarantee?"* "A node's depth increases only when its group's root is placed under a larger one, which at least doubles the group size, so the depth never exceeds log₂ n."

> **New words**
> - **Union by size / rank:** attaching the smaller (or shorter) tree under the larger one.
> - **Singleton:** a group with one member.

### Check yourself

**1. After `union(0, 1)`, what are `find(0)` and `find(1)`?**
Both are 0.

**2. Why does union by size bound the depth by log₂ n?**
A node gets deeper only when its tree is attached under a bigger one, and then its group at least doubles, which can happen at most log₂ n times.

## 3
### Union 2 and 3

Another pair: **2 and 3.**

### The steps

```
find(2) = 2,  find(3) = 3        the roots differ
sizes: 1 and 1 (a tie)
attach 3 under 2:    parent[3] = 2
```

```
node:     0  1  2  3  4  5
parent:  [0, 0, 2, 2, 4, 5]
```

The picture shows a second arrow, from 3 to 2. Now there are **two groups of two**:

```
    0        2
    │        │
    1        3        and singletons {4}, {5}
```

### The number of groups

We started with six groups. Each successful union **reduces the number of groups by one**:

```
start:       6 groups
union 0,1:   5 groups
union 2,3:   4 groups
```

Keeping a counter of groups is a nice cheap addition, and it directly answers "how many connected components?":

```python
class DSU:
    def __init__(self, n):
        self.parent = list(range(n))
        self.size = [1] * n
        self.count = n                  # number of groups

    def union(self, a, b):
        ...
        self.count -= 1                 # only on a successful merge
```

The problem "Number of Provinces" (given an adjacency matrix of cities, count the groups of connected cities) is union every connected pair, then return `count`. Compare with the BFS approach from the previous lesson: it runs a search from each unvisited node. Union-find gives the same answer in nearly the same time, and has the advantage that it works **online**, as edges arrive one by one.

### Online versus offline

**Offline** means you have all the data up front. **Online** means the data arrives over time and you must answer after each piece. BFS is natural offline: here's the complete graph, find the components. Union-find is natural online: here's a new edge, update the groups, and be ready for a query immediately. If edges are only ever *added* (never removed), union-find is ideal. If edges can be removed, it's much harder (there are offline tricks and more advanced structures).

### The trees stay shallow

At this point the deepest node has depth 1: nodes 1 and 3 each point straight at a root. Two more unions will build a depth-2 tree, which is the interesting case.

### Trace table

```
 op        │ roots found │ action           │ parent array         │ groups
───────────┼─────────────┼──────────────────┼──────────────────────┼───────
 initial   │             │                  │ [0, 1, 2, 3, 4, 5]   │ 6
 union 0,1 │ 0 and 1     │ attach 1 under 0 │ [0, 0, 2, 3, 4, 5]   │ 5
 union 2,3 │ 2 and 3     │ attach 3 under 2 │ [0, 0, 2, 2, 4, 5]   │ 4
```

### Reading the diagram

Nodes 2 and 3 are tinted active, with an arrow from 3 up to 2, and **two separate little trees now exist**: {0, 1} and {2, 3}. The array reads `[0, 0, 2, 2, 4, 5]`. Predict `union(1, 3)`: these are in different trees. What are their roots, and which gets attached to which?

### What an interviewer will push on

*"Count the connected components as edges arrive."* "Union-find with a counter that starts at n and decreases by one on every union that merges two different groups. It handles edges online, with near-constant cost per edge."

*"What does union-find not handle well?"* "Removing edges, i.e. splitting groups. It's designed for merging only. Deletions need offline techniques like processing the operations in reverse, or more complex structures."

> **New words**
> - **Online / offline:** data arriving over time, or all available at once.
> - **Component count:** the number of distinct groups.

### Check yourself

**1. After the first two unions, how many groups are there?**
Four: {0, 1}, {2, 3}, {4} and {5}.

**2. When does the group counter go down?**
Only when a union actually merges two different groups.

## 4
### Union 1 and 3: merging two bigger groups

Now **1 and 3**: a node from each of the two groups.

### The steps

```
find(1):  1 → 0.   root 0.
find(3):  3 → 2.   root 2.
the roots differ (0 and 2)  →  merge the groups
sizes: group of 0 has 2, group of 2 has 2  (a tie)
attach root 2 under root 0:   parent[2] = 0
```

```
node:     0  1  2  3  4  5
parent:  [0, 0, 0, 2, 4, 5]
```

The caption: *attach root 2 under root 0.* The picture shows the arrow from 2 to 0, and the nodes 1 and 3 are tinted active (the two we were asked to connect). Note that **we didn't touch nodes 1 or 3 at all**: we attached the **roots** 0 and 2, and the groups moved along.

### The tree now

```
        0
       / \
      1   2
          │
          3
```

Four nodes in one group, with root 0. Node 3 is at depth 2: its chain is `3 → 2 → 0`. Everyone else is at depth 0 or 1.

### Why 3 and 1 became connected

After this union, `find(1) = 0` and `find(3) = 0`: **the same root.** Asha (1) and Meena (3) were never directly linked, but the two groups were merged through the link between them. That's transitivity: *if A is connected to B and B to C, then A is connected to C.*

### The cost of that find

`find(3)` followed two pointers: 3 → 2 → 0. If we used the plain loop each time, the cost of a find is the node's depth. Here that's 2. That's cheap now, but in a long sequence of unions the depth can grow (up to log n with union by size). **Path compression** (the final step) makes repeated finds on the same nodes cheaper still: after one find(3), the path is flattened.

### Parents are not only "direct": the structure

An observation: the arrays' meaning is local. `parent[3] = 2` says "3's parent is 2", not "3 belongs to a group of 2". To learn 3's group, you must follow the chain. That's the extra work in `find`, in exchange for cheap unions (one write). It's a trade: **cheap unions, slightly more expensive finds**, balanced by compression.

```
alternative: store group[i] = the leader's id directly
  find:   O(1)
  union:  O(n)   must relabel every member of one group
```

This "quick-find" version is simpler but makes union expensive. The tree version balances the two.

### Trace table

```
 op        │ roots found │ action           │ parent array         │ groups
───────────┼─────────────┼──────────────────┼──────────────────────┼───────
 initial   │             │                  │ [0, 1, 2, 3, 4, 5]   │ 6
 union 0,1 │ 0 and 1     │ attach 1 under 0 │ [0, 0, 2, 3, 4, 5]   │ 5
 union 2,3 │ 2 and 3     │ attach 3 under 2 │ [0, 0, 2, 2, 4, 5]   │ 4
 union 1,3 │ 0 and 2     │ attach 2 under 0 │ [0, 0, 0, 2, 4, 5]   │ 3
```

### Reading the diagram

Nodes 1 and 3 are tinted active, with arrows 1→0, 2→0 and 3→2: **one tree of four nodes.** The array reads `[0, 0, 0, 2, 4, 5]`. Notice that node 3 still points at 2, not at 0: its chain has two links. Predict what a find on node 3 will do in the last step.

### What an interviewer will push on

*"After union(a, b), why are a and b connected even though you only changed one array entry?"* "That entry attaches one group's root under the other's root. Every member of both groups already leads to its root, so they all now lead to the same one."

*"What's the trade-off between quick-find and the tree version?"* "Quick-find stores each node's leader directly, so find is O(1), but union relabels a whole group in O(n). The tree version makes union O(1) after the finds, with find proportional to depth, which stays small with union by size and path compression."

> **New words**
> - **Transitivity:** if A relates to B and B to C, then A relates to C.
> - **Quick-find:** storing each node's group label directly.

### Check yourself

**1. After `union(1, 3)`, what is `find(3)`, and by which chain?**
0, via 3 → 2 → 0.

**2. Why does the union attach roots 0 and 2, and not nodes 1 and 3?**
Linking the roots merges both groups at once, and every member already leads to its own root.

## 5
### Union 4 and 5

A separate pair: **4 and 5**, both singletons.

### The steps

```
find(4) = 4,  find(5) = 5       the roots differ
sizes 1 and 1 (a tie)
attach 5 under 4:    parent[5] = 4
```

```
node:     0  1  2  3  4  5
parent:  [0, 0, 0, 2, 4, 4]
```

### The groups

```
        0               4
       / \              │
      1   2             5
          │
          3

group {0, 1, 2, 3}      group {4, 5}
```

Two groups remain: three unions have reduced six groups to two... let me recount: six singletons, then four successful unions (0,1), (2,3), (1,3), (4,5) gives 6 − 4 = **2 groups**. ✓

### Two components, no path between them

Any question across the groups gets "no": `find(0) = 0` and `find(4) = 4` differ. Those two components have no connection yet. If a later edge links, say, 3 and 5, then the groups merge. The size rule would attach the smaller (size 2, root 4) under the larger (size 4, root 0).

### Seeing the size arrays

With union by size, the `size` array records the group size at each **root** (the entries at non-roots are stale and ignored):

```
node:    0  1  2  3  4  5
size:   [4, 1, 2, 1, 2, 1]
```

Only entries at roots 0 and 4 are meaningful: `size[0] = 4` and `size[4] = 2`. The entries for the others are leftovers from when they were roots. This is a common source of confusion: **read size only through `find`**: `size[find(x)]`.

### Using union-find on grids

For a grid, treat each cell as a node numbered `r * cols + c`. Union adjacent land cells. Then:

- "Number of islands": the count of groups among land cells
- "Largest island": the maximum `size` among roots
- "Number of islands II" (cells turning to land one at a time): an **online** problem, a perfect fit

```python
def num_islands_online(rows, cols, positions):
    dsu_parent = {}
    count = 0
    def find(x):
        while dsu_parent[x] != x:
            dsu_parent[x] = dsu_parent[dsu_parent[x]]    # path halving
            x = dsu_parent[x]
        return x
    out = []
    for r, c in positions:
        i = r * cols + c
        if i in dsu_parent:
            out.append(count); continue
        dsu_parent[i] = i
        count += 1
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr, nc = r + dr, c + dc
            j = nr * cols + nc
            if 0 <= nr < rows and 0 <= nc < cols and j in dsu_parent:
                ra, rb = find(i), find(j)
                if ra != rb:
                    dsu_parent[ra] = rb
                    count -= 1
        out.append(count)
    return out
```

After each new land cell, the count of islands goes up by one and down by one for every neighbouring island it joins. Re-running BFS each time would be O(cells) per addition.

### Trace table

```
 op        │ roots found │ action           │ parent array         │ groups
───────────┼─────────────┼──────────────────┼──────────────────────┼───────
 union 2,3 │ 2 and 3     │ attach 3 under 2 │ [0, 0, 2, 2, 4, 5]   │ 4
 union 1,3 │ 0 and 2     │ attach 2 under 0 │ [0, 0, 0, 2, 4, 5]   │ 3
 union 4,5 │ 4 and 5     │ attach 5 under 4 │ [0, 0, 0, 2, 4, 4]   │ 2
```

### Reading the diagram

Nodes 4 and 5 are tinted active, with an arrow from 5 to 4. The picture has **two trees**: the four-node tree rooted at 0 and the two-node tree rooted at 4. The array reads `[0, 0, 0, 2, 4, 4]`. Say how many groups there are, and which single union would merge them all.

### What an interviewer will push on

*"Number of Islands II: land cells appear one at a time, report the island count after each."* "Union-find on the grid cells. Each new land cell starts as its own island, adding one, then I union it with each adjacent land cell, subtracting one for every successful merge. Each step is almost constant time."

> **New words**
> - **Path halving:** a compression variant that points each visited node at its grandparent as it walks.

### Check yourself

**1. After the union of 4 and 5, how many groups remain?**
Two: {0, 1, 2, 3} and {4, 5}.

**2. Why should `size` be read only at roots?**
Entries at non-roots are stale leftovers from when those nodes were roots.

## 6
### Union 0 and 2: already connected

The next edge is **0 and 2.** Look carefully.

### The steps

```
find(0) = 0
find(2) = 0       (2's parent is 0)
the roots are THE SAME   →  already connected
```

**Nothing changes.** The array is the same:

```
node:     0  1  2  3  4  5
parent:  [0, 0, 0, 2, 4, 4]
```

The caption: *both have root 0, so this edge would form a **cycle**.*

### What the failed union means

0 and 2 were already connected, through the union of 1 and 3 earlier. The new edge between them would create a **loop** in the graph:

```
0 ─── 1 ─── 3 ─── 2 ─── 0       ← the new edge closes the loop
```

When `union` finds that both nodes have the same root, the edge is **redundant**: it connects things already connected. That return value `False` from our `union` function is exactly the signal.

### Cycle detection in an undirected graph

This gives a neat algorithm: process the edges one by one. **The first edge whose endpoints already share a root is the one that creates a cycle.**

```python
def has_cycle(n, edges):
    dsu = DSU(n)
    for a, b in edges:
        if not dsu.union(a, b):
            return True
    return False
```

For the problem *"Redundant Connection"*: *"A tree of n nodes had one extra edge added. Which edge can be removed to make it a tree again?"* Return the first edge for which `union` fails:

```python
def find_redundant(edges):
    dsu = DSU(len(edges) + 1)
    for a, b in edges:
        if not dsu.union(a, b):
            return [a, b]
```

It runs in O(E · α(n)), essentially linear. The BFS approach would need a search for each edge.

### Minimum spanning tree: Kruskal's algorithm

The most famous use. A **spanning tree** connects all nodes with no cycles, and the **minimum** spanning tree has the least total edge weight. Think of laying cable between towns at the cheapest total cost. Kruskal's algorithm:

```
1. sort all edges by weight, smallest first
2. for each edge in that order:
      if its endpoints are in different groups (union succeeds): keep the edge
      otherwise (it would make a cycle): skip it
3. stop after n − 1 edges are kept
```

```python
def kruskal(n, edges):               # edges are (weight, a, b)
    dsu = DSU(n)
    total, chosen = 0, []
    for w, a, b in sorted(edges):
        if dsu.union(a, b):
            total += w
            chosen.append((a, b, w))
    return total, chosen
```

The sort dominates: O(E log E). The union-find part, with α(n), is negligible. Without a fast union-find, Kruskal's would be much slower. **That's the reason this data structure exists in every algorithms textbook.**

### Counting the edges against nodes

For a connected group of k nodes, a tree has exactly k − 1 edges. If a graph has n nodes and c components, a **forest** (no cycles) has exactly `n − c` edges. Any extra edge forms a cycle. In our trace, we accepted 4 edges and got 2 components from 6 nodes: 6 − 2 = 4 ✓, and the 5th edge (0, 2) was rejected.

### Trace table

```
 op        │ roots found │ action              │ parent array         │ groups
───────────┼─────────────┼─────────────────────┼──────────────────────┼───────
 union 4,5 │ 4 and 5     │ attach 5 under 4    │ [0, 0, 0, 2, 4, 4]   │ 2
 union 0,2 │ 0 and 0     │ already connected   │ [0, 0, 0, 2, 4, 4]   │ 2
```

### Reading the diagram

Nodes 0 and 2 are tinted active, and **no new arrow appears**, since the edge was rejected. The array is unchanged, `[0, 0, 0, 2, 4, 4]`. The caption warns it would form a cycle. Say which three existing edges, plus this one, make the loop.

### What an interviewer will push on

*"Detect a cycle in an undirected graph using union-find."* "Process the edges in turn. If an edge's endpoints already have the same root, adding it would create a cycle. That's the signal, and it's near-constant time per edge."

*"Describe Kruskal's algorithm."* "Sort the edges by weight and add each one unless it would create a cycle, tested with union-find, until n − 1 edges are chosen. It costs O(E log E) for the sort."

> **New words**
> - **Redundant edge:** an edge connecting nodes that are already connected.
> - **Spanning tree:** a set of edges connecting all nodes with no cycle.
> - **Minimum spanning tree (MST):** the spanning tree with the lowest total weight.
> - **Kruskal's algorithm:** building an MST by adding the cheapest edges that don't form a cycle.

### Check yourself

**1. Why does `union(0, 2)` change nothing?**
Both already have root 0, so they are in the same group, and the edge would only create a cycle.

**2. How many edges does a forest on n nodes with c components have?**
n − c.

## 7
### Path compression: flatten the tree

The tree has one deep node: **3**, whose chain is `3 → 2 → 0`. Every time we ask for `find(3)`, we walk two links. If that node is queried a million times, we walk two million links, for no new information. **Path compression** fixes this: while finding the root, make each node you pass **point straight at the root.**

### The move

```
find(3):  3 → 2 → 0   the root is 0
on the way back, set parent[3] = 0 (and parent[2] = 0, which is already true)
```

```
before:  [0, 0, 0, 2, 4, 4]       3 → 2 → 0
after:   [0, 0, 0, 0, 4, 4]       3 → 0
```

```
        0                    0
       / \                 / | \
      1   2     →         1  2  3
          │
          3
```

The picture shows the arrow from 3 now pointing **straight at 0**, and node 3 tinted active. The caption: *while finding a root, point the nodes you pass straight at it. With union by size, operations are almost O(1).*

### The code

Recursive:

```python
def find(self, x):
    if self.parent[x] != x:
        self.parent[x] = self.find(self.parent[x])     # point at the root
    return self.parent[x]
```

Iterative, **path halving** (each node on the path points at its grandparent), which avoids recursion limits:

```python
def find(self, x):
    while self.parent[x] != x:
        self.parent[x] = self.parent[self.parent[x]]   # skip one level
        x = self.parent[x]
    return x
```

Both give the same flattening effect asymptotically. Path halving is a favourite because it needs no stack and one pass.

### Why it pays off

The first `find(3)` costs two steps, and it fixes the structure so that **every later find(3) costs one step.** Nodes that were on the path also benefit: after compressing a long chain `v₁ → v₂ → ... → vₖ → root`, every vᵢ points at the root. A chain of length k that costs k to walk once costs 1 per node afterwards.

```
chain of 1,000,000 nodes:
first find at the bottom:   1,000,000 steps   (one time)
after:                      every node on the chain is 1 step from the root
```

So the expensive finds are rare and **pay for themselves**: an amortised argument, like the dynamic array's resize and the monotonic stack's pops.

### Putting both tricks together

```python
class DSU:
    def __init__(self, n):
        self.parent = list(range(n))
        self.size = [1] * n
        self.count = n

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        self.count -= 1
        return True

    def connected(self, a, b):
        return self.find(a) == self.find(b)
```

Under union by size and path compression together, a sequence of m operations on n elements costs **O(m · α(n))** in total, where α is the inverse Ackermann function. It grows so slowly that α(n) ≤ 4 for any n up to far more than the number of atoms in the universe. So treat it as constant.

### Summary of costs

| | Time | Notes |
|---|---|---|
| `find` | amortised O(α(n)) ≈ O(1) | with compression |
| `union` | amortised O(α(n)) ≈ O(1) | two finds and a few writes |
| `connected` | amortised O(α(n)) ≈ O(1) | two finds |
| space | O(n) | `parent`, plus `size` if used |

### When to use union-find, and when not

**Use it when:**
- Edges arrive online and you need connectivity queries
- You're detecting cycles while adding edges
- You need components in an undirected graph and edges only get added
- Kruskal's algorithm, or "accounts merge"-style grouping

**Not when:**
- You need the **actual path** between two nodes (union-find only says whether it exists)
- The graph is **directed** (connectivity here is symmetric)
- Edges are **removed**
- You need shortest paths or distances: use BFS or Dijkstra

### Common bugs

| Bug | Symptom |
|---|---|
| `parent[a] = b` instead of linking the roots | Breaks existing groups |
| Forgetting that `size` is valid only at roots | Wrong group sizes |
| Not compressing, with a bad union order | Degenerates to O(n) per find |
| Recursion in `find` on a million-node chain | `RecursionError`; use path halving |
| Off-by-one when nodes are numbered from 1 | Allocate `n + 1` slots |

### The whole answer, in one minute

> "Union-find keeps disjoint groups as trees in a parent array, where each group's root identifies it. `find` walks to the root, and `union` links the root of one group under the root of the other. Two connected items share a root. To keep trees flat, I attach the smaller tree under the larger and compress paths during find, so both operations cost nearly constant amortised time, O(α(n)). It's ideal when edges arrive over time: counting components, detecting cycles, and Kruskal's minimum spanning tree. It can't remove edges or give the path itself."

### Reading the diagram

The tree has been flattened: **node 3 now points straight at 0**, and the array reads `[0, 0, 0, 0, 4, 4]`. Three of the four nodes in the first group hang directly from the root, so any find there takes one step. Compare with the array before compression and say which entry changed, and why nothing else did.

### What an interviewer will push on

*"What are union by size and path compression, and what do they give together?"* "Union by size keeps a tree's depth at most log n by always attaching the smaller tree under the larger. Path compression points every node visited by a find directly at the root. Together they make a sequence of operations cost O(α(n)) each on average, effectively constant."

*"When is union-find the wrong tool?"* "When I need the path itself or distances, when the graph is directed or when edges are deleted. Then BFS, Dijkstra, or more advanced structures are needed."

> **New words**
> - **Path compression:** pointing every node on a find path directly at the root.
> - **Amortised:** averaged over a whole sequence of operations.
> - **Inverse Ackermann α(n):** an extremely slowly growing function, at most 4 in practice.

### Check yourself

**1. After compressing the path of 3, what is the parent array?**
`[0, 0, 0, 0, 4, 4]`.

**2. Why is path compression's first find the expensive one but later finds cheap?**
The first find walks the whole chain and rewires it, so every node on it is then one step from the root.

**3. Give one problem union-find cannot solve that BFS can.**
Finding the shortest path (or any actual path) between two nodes: union-find only tells you whether they are connected.
