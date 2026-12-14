## Real costs and memory

Linear in nodes and edges. Kahn's method also shows which tasks can run in parallel: everything with no remaining dependency.

## Where it is used

Build systems, package installation, workflow engines and database migrations. Report the actual cycle when there is one, since "a cycle exists" helps nobody.

## A worked example

Ordering courses with prerequisites:

```python
from collections import deque

def order(n, prereqs):            # (course, needs) pairs
    graph = [[] for _ in range(n)]
    indegree = [0] * n
    for course, need in prereqs:
        graph[need].append(course)
        indegree[course] += 1
    ready = deque(i for i in range(n) if indegree[i] == 0)
    out = []
    while ready:
        node = ready.popleft()
        out.append(node)
        for nxt in graph[node]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
    return out if len(out) == n else None
```

With pairs (1,0), (2,0), (3,1), (3,2): course 0 has nothing to wait for. Taking it releases 1 and 2, and taking both releases 3. The result is 0, 1, 2, 3.

The indegree counts how many requirements are still unmet. Vertices in a cycle never reach zero, so a short output proves there is one. No separate cycle check is needed.

The depth-first alternative appends a vertex after all its descendants are finished and reverses the list at the end.

## Where the answer is not unique

Any vertex in the ready set may go next. If the question asks for the smallest order, use a heap instead of a queue. If the ready set ever holds only one vertex at every step, the order is forced.

Processing the queue one level at a time gives the number of rounds needed when independent items run in parallel, which is the length of the longest chain.

## Common mistakes

- Reversing the edge direction: point from the requirement to the thing that needs it.
- Forgetting vertices with no edges at all.
- Not checking the output length.
- Duplicate edges counted in the indegree but stored once, or the reverse.

## What interviewers probe

Recognise it in disguise: build systems, package installation, spreadsheet recalculation, task pipelines. Say the cost, O(V + E). A good follow-up is to report which items form the cycle, using depth-first search with a path stack. Another is scheduling with durations: visit in topological order and set each start to the latest finish of its requirements; the longest path through the graph is the minimum total time.

For an alien dictionary, compare adjacent words, take the first differing letter as an edge, and reject the case where a longer word precedes its own prefix.

## Check yourself

**Can an undirected graph be topologically sorted?** No. An edge without direction gives no “before”.

**What would you do when new dependencies arrive while running?** Keep the indegrees, add the edge, and reject it if the source is already reachable from the target.

## Practice problems

1. **Course schedule.** Can all courses be taken: the output length equals the count.
2. **Course schedule II.** Return the order.
3. **Minimum number of semesters.** Process the queue level by level.
4. **Alien dictionary.** Build edges from the first differing letters of neighbouring words, then sort.
5. **Minimum height trees.** Peel leaves of an undirected tree layer by layer; the last one or two nodes are the centres.
6. **Longest increasing path in a matrix.** Cells are vertices with edges to larger neighbours; memoised depth-first search or peeling by indegree.
7. **Parallel courses with durations.** Finish time is the duration plus the latest finish among prerequisites.

Problem 6 shows that any graph whose edges go from smaller to larger values has no cycle, so dynamic programming can run over it in topological order.

Test a graph with no edges, a single chain, a diamond and a cycle that is not reachable from any starting vertex. The last one is why the output length, and not the emptiness of the queue, decides success.

State O(V + E) and the direction of your edges explicitly. Many wrong solutions are correct code with every edge reversed.

## Before you move on

Draw a diamond of four tasks and run the queue by hand, writing each indegree as it drops.

## In one minute

Repeatedly take a task with nothing left to wait for. If some are never taken, there is a cycle.
