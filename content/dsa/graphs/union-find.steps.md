## 1
Edges arrive one at a time and you must keep answering whether two nodes are connected. Re-running a graph search after every edge is wasteful. Union-find keeps one array, `parent`, where each node points towards a representative. Initially `parent[i] = i`, so there are six separate sets.

## 2
To union 0 and 1, find both roots and attach one under the other: `parent[1] = 0`. Now both report root 0, so they are connected. Only roots are ever re-parented, which keeps each set a single tree and makes merging a one-line change to the array.

## 3
2 and 3 form their own set with root 2. The structure is a forest, one tree per group. You can track the number of groups by starting at n and subtracting one on every successful union, which answers “how many components?” instantly.

## 4
Union 1 and 3 does not link those two nodes directly. It finds their roots, 0 and 2, and attaches 2 under 0. Linking non-roots is the classic mistake: it silently detaches the rest of a set. Now 0, 1, 2 and 3 are one group.

## 5
4 and 5 merge separately. Attaching the smaller tree under the larger one, called union by size, stops the trees from becoming long chains. Without it, unions done in an unlucky order make a single list, and each find would cost O(n).

## 6
0 and 2 already share root 0, so this edge joins nothing new. In an undirected graph that means it closes a cycle. Returning false from `union` in that case solves “find the redundant connection” and is the test Kruskal's spanning tree algorithm uses.

## 7
Looking up node 3 walks 3 → 2 → 0, and then points 3 straight at 0 so the next lookup is one hop. Combined with union by size, the cost per operation is nearly constant. Union-find cannot remove edges; for that you need a different approach.
