## Real costs and memory

Linear in vertices plus edges. The visited set is often the memory limit for large graphs, and breadth-first frontiers grow very quickly. Recursive depth-first search overflows on long chains.

## Where it is used

Dependency analysis, reachability for permissions and garbage collection, and friend-of-friend queries, which need a depth limit.

## A worked example

Counting islands in a grid of land `1` and water `0`:

```python
def islands(grid):
    rows, cols = len(grid), len(grid[0])
    seen = set()

    def flood(r, c):
        stack = [(r, c)]
        while stack:
            r, c = stack.pop()
            for nr, nc in ((r+1,c), (r-1,c), (r,c+1), (r,c-1)):
                if (0 <= nr < rows and 0 <= nc < cols
                        and grid[nr][nc] == "1" and (nr, nc) not in seen):
                    seen.add((nr, nc))
                    stack.append((nr, nc))

    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "1" and (r, c) not in seen:
                seen.add((r, c))
                flood(r, c)
                count += 1
    return count
```

The outer loop looks at every cell. Each time it finds land nobody has visited, it has found a new island, and the flood marks all of it so it is not counted again. Every cell is pushed at most once, so the cost is O(rows × cols).

Nothing built a graph object here. The cells are the vertices and the four neighbours are the edges. Recognising an implicit graph in a grid, a set of word transformations or a lock's number wheels is most of the work.

## Choosing between them

Breadth-first search explores in rings and gives the fewest edges to each vertex. Depth-first search follows one path to its end and is natural for connectivity, cycle detection and ordering. When every start matters at once, such as rot spreading from several oranges, put all of them in the queue at distance zero and run one search.

For cycle detection in a directed graph, depth-first search uses three colours: unvisited, on the current path and finished. Meeting a vertex that is on the current path is a cycle. In an undirected graph, meeting any visited vertex other than the one you came from is enough.

## Common mistakes

- Marking a vertex as seen when it is taken out rather than when it is added, so it is queued many times.
- Recursion on a large grid, which exceeds Python's depth limit.
- Using one visited flag where directed cycle detection needs three states.
- Forgetting disconnected parts: loop over every vertex as a start.
- An adjacency matrix for a sparse graph, wasting O(V²) memory.

## What interviewers probe

State the cost as O(V + E) and say what V and E are in this problem. Ask whether the graph is directed, weighted and possibly disconnected. Be ready to reconstruct a path by storing each vertex's parent and walking back. For very large graphs mention that the frontier can be huge, and that searching from both ends meets in the middle after exploring far fewer vertices.

## Check yourself

**Why does breadth-first search give shortest paths only for unweighted edges?** It settles vertices in order of edge count, which matches distance only when every edge costs the same.

**How would you test whether a graph is bipartite?** Colour neighbours with alternating colours during a search; an edge joining two of the same colour proves it is not.

## Practice problems

1. **Number of islands** and **largest island area.** Flood fill, counting cells.
2. **Clone a graph.** A map from original node to copy serves as the visited set.
3. **Course schedule.** Cycle detection with three colours.
4. **Pacific and Atlantic water flow.** Search inwards from each ocean's border and intersect the two sets; reversing the direction avoids searching from every cell.
5. **Surrounded regions.** Mark everything connected to the border, then flip the rest.
6. **Word ladder.** Breadth-first search where neighbours differ by one letter; bucket words by patterns such as `h*t`.
7. **Shortest bridge.** Flood one island, then expand from all its cells together.

Problems 4 and 5 show a useful reversal: start from where the answer is known and work backwards.

For each, write down the vertex, the edge and the starting set before code. Then choose the search: shortest number of steps means breadth first; reachability or grouping allows either.

Test a single cell, everything land, everything water and a disconnected graph. Count how often each vertex can be added: once. That gives O(V + E), and in a grid E is at most four times V, so the whole cost is linear in the cells.
