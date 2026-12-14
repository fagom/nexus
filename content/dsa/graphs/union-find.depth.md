## Real costs and memory

Near constant per operation with path compression and union by size, using two small arrays. It cannot undo a union, so it suits data that only merges.

## Where it is used

Connected components, deduplicating linked accounts, clustering and network connectivity.

## A worked example

```python
class DSU:
    def __init__(self, n):
        self.parent = list(range(n))
        self.size = [1] * n
        self.groups = n

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]   # halve the path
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
        self.groups -= 1
        return True
```

Each set is a tree and its root is the set's name. With five items, joining 0–1, 2–3 and then 1–3 leaves two groups: {0,1,2,3} and {4}. A further union of 0 and 2 returns false, because they already share a root, which in a graph means this edge closes a cycle.

Two small ideas make it fast. Hanging the smaller tree under the larger keeps heights logarithmic. Shortening paths during `find` flattens them further. Together each operation is effectively constant, described by the inverse Ackermann function.

## Where it shines

Kruskal's minimum spanning tree sorts edges by cost and keeps each one that joins two different sets. Merging user accounts that share an email, grouping connected pixels and answering “are these connected yet?” while edges keep arriving are all the same structure.

It cannot split sets. If edges are removed, a common trick is to process the deletions backwards, as additions.

## Common mistakes

- Comparing `parent[a]` with `parent[b]` instead of the two roots.
- Attaching `b` to `a` rather than root to root.
- Skipping both optimisations and building a chain.
- Forgetting to map arbitrary keys such as strings to indexes.

## What interviewers probe

Compare with a graph search: one search answers connectivity for a fixed graph in O(V + E), but union–find handles edges arriving one at a time without searching again. Be ready to count components by starting at n and subtracting on each successful union. Weighted variants store each node's relation to its parent, such as a ratio for equations like a / b = 2, and multiply along the path during `find`.

## Check yourself

**Why return a boolean from `union`?** It tells the caller whether anything merged, which is exactly the cycle test and the Kruskal decision.

**Is the recursive `find` safe?** It is shorter, but a long chain can exceed the recursion limit before compression has flattened it.

## Practice problems

1. **Number of provinces.** Union each connected pair and report the group count.
2. **Redundant connection.** The first edge whose union returns false.
3. **Accounts merge.** Union accounts sharing an email, then collect emails per root.
4. **Kruskal's minimum spanning tree.** Sort edges and keep those that join groups, stopping after n − 1.
5. **Number of islands as land is added.** Each new cell starts a group and merges with land neighbours; the count after each step is the answer.
6. **Equations with ratios.** Store each node's ratio to its parent.
7. **Making a large island.** Group the islands, record sizes, then try flipping each water cell and add the distinct neighbouring groups.

Problem 5 is the case a graph search handles badly: repeating a search after every addition is quadratic, while union–find handles each in near constant time.

Test joining an element with itself, repeating a union and a fully connected input. After a sequence of unions, check that the group count equals the number of distinct roots.

In an interview, mention both optimisations and what each bounds: union by size limits height to log n, and path compression makes repeated lookups nearly free.

## Before you move on

Draw the parent array after four unions and then run one find, updating the array as path halving moves pointers. Seeing the trees flatten makes the near constant cost believable. Then state the one limitation plainly: sets can be joined and never separated, so a problem with deletions needs a different plan, or the deletions replayed backwards as additions.

## In one minute

Each group is a tree named by its root. Join roots by size and shorten paths while searching. A failed union means a cycle.
