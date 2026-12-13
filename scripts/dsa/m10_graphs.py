import heapq
from collections import deque

from lib import G, M, Q, S, A, lesson, step

MOD = "graphs"

POS = {"A": (0, 1), "B": (1.6, 0), "C": (1.6, 2), "D": (3.2, 0), "E": (3.2, 2), "F": (4.8, 1)}


def adj(edges, directed=False):
    g = {n: [] for n in POS}
    for u, v, *_ in edges:
        g[u].append(v)
        if not directed:
            g[v].append(u)
    return g


def bfs_dfs():
    edges = [("A", "B"), ("A", "C"), ("B", "D"), ("C", "E"), ("D", "F"), ("E", "F")]
    g = adj(edges)
    steps = [step("Graph", "setup", "Nodes, edges and a visited set",
                  "Unlike a tree, a graph can reach a node by several routes and can loop. Mark nodes when you **first discover** them.", G(POS, edges))]
    q, seen, dist = deque(["A"]), {"A"}, {"A": 0}
    while q:
        u = q.popleft()
        new = [v for v in g[u] if v not in seen]
        for v in new:
            seen.add(v)
            dist[v] = dist[u] + 1
            q.append(v)
        steps.append(step(f"BFS {u}", "technique", f"BFS: visit {u}",
                          f"Discover {', '.join(new) if new else 'nothing new'}. Numbers are the shortest distance in edges.",
                          G(POS, edges, tones={**{n: "done" for n in seen}, **{n: "blue" for n in q}, u: "active"}, notes=dist), Q(q)))
    st, order, mark = ["A"], [], set()
    while st and len(order) < 4:
        u = st.pop()
        if u in mark:
            continue
        mark.add(u)
        order.append(u)
        st.extend(v for v in reversed(g[u]) if v not in mark)
        steps.append(step(f"DFS {u}", "technique", f"DFS: go deep to {u}",
                          "A stack (or recursion) follows one path as far as possible before backing up.",
                          G(POS, edges, tones={**{n: "found" for n in order}, u: "active"}), S(st)))
    lesson(
        MOD, "bfs-dfs",
        title="Graph search: BFS and DFS", level="beginner",
        summary="Explore graphs and grids, find components and shortest unweighted paths.",
        goals=[("Represent a graph as an adjacency list", 0), ("Choose BFS or DFS", len(steps) - 2)],
        steps=steps,
        template=("BFS shortest path and components", """
            from collections import deque

            edges = [(0, 1), (0, 2), (1, 3), (2, 4), (3, 5), (4, 5), (6, 7)]
            g = {i: [] for i in range(8)}
            for u, v in edges:
                g[u].append(v)
                g[v].append(u)

            def bfs(src):
                dist, q = {src: 0}, deque([src])
                while q:
                    u = q.popleft()
                    for v in g[u]:
                        if v not in dist:
                            dist[v] = dist[u] + 1
                            q.append(v)
                return dist

            seen, components = set(), 0
            for n in g:
                if n not in seen:
                    components += 1
                    seen |= bfs(n).keys()
            print(bfs(0)[5], components)
        """, """
            package main

            import "fmt"

            func main() {
            	edges := [][2]int{{0, 1}, {0, 2}, {1, 3}, {2, 4}, {3, 5}, {4, 5}, {6, 7}}
            	g := make([][]int, 8)
            	for _, e := range edges {
            		g[e[0]] = append(g[e[0]], e[1])
            		g[e[1]] = append(g[e[1]], e[0])
            	}
            	dist := make([]int, 8)
            	for i := range dist {
            		dist[i] = -1
            	}
            	components, target := 0, 0
            	for s := range g {
            		if dist[s] >= 0 {
            			continue
            		}
            		components++
            		dist[s] = 0
            		for q := []int{s}; len(q) > 0; q = q[1:] {
            			for _, v := range g[q[0]] {
            				if dist[v] < 0 {
            					dist[v] = dist[q[0]] + 1
            					q = append(q, v)
            				}
            			}
            		}
            		if s == 0 {
            			target = dist[5]
            		}
            	}
            	fmt.Println(target, components)
            }
        """, """
            import java.util.*;

            public class Main {
                public static void main(String[] args) {
                    int[][] edges = {{0, 1}, {0, 2}, {1, 3}, {2, 4}, {3, 5}, {4, 5}, {6, 7}};
                    List<List<Integer>> g = new ArrayList<>();
                    for (int i = 0; i < 8; i++) g.add(new ArrayList<>());
                    for (int[] e : edges) { g.get(e[0]).add(e[1]); g.get(e[1]).add(e[0]); }
                    int[] dist = new int[8];
                    Arrays.fill(dist, -1);
                    int components = 0, target = 0;
                    for (int s = 0; s < 8; s++) {
                        if (dist[s] >= 0) continue;
                        components++;
                        dist[s] = 0;
                        Deque<Integer> q = new ArrayDeque<>(List.of(s));
                        while (!q.isEmpty()) {
                            int u = q.poll();
                            for (int v : g.get(u))
                                if (dist[v] < 0) { dist[v] = dist[u] + 1; q.add(v); }
                        }
                        if (s == 0) target = dist[5];
                    }
                    System.out.println(target + " " + components);
                }
            }
        """),
        md="""
            ## Representations

            An **adjacency list** costs O(V + E) space and suits most problems. A matrix costs O(V²) and suits dense graphs. A **grid** is a graph where the neighbours are the four adjacent cells.

            ## Choosing

            | Need | Use |
            |---|---|
            | shortest path, unweighted | BFS |
            | spread from many sources at once | multi-source BFS |
            | components, flood fill | either |
            | cycle detection, topological order, paths | DFS |

            Both visit each node and edge once: **O(V + E)**.

            ## Traps

            Mark a node when you **enqueue** it, not when you dequeue it, or it can be queued many times. Recursive DFS on a large grid can overflow the stack.
        """,
        qa=[("How do you find the shortest path through a maze with keys and doors?",
             "BFS over states (position, set of keys). The state, not the position, is what gets marked visited.", "advanced")],
        points=["Visited set is essential", "BFS gives fewest edges", "O(V+E)", "The state can be more than a node"],
        practice=["number-of-islands", "rotting-oranges", "word-ladder"],
    )


def topo():
    edges = [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D"), ("C", "E"), ("D", "F"), ("E", "F")]
    g = adj(edges, directed=True)
    indeg = {n: 0 for n in POS}
    for _, v in edges:
        indeg[v] += 1
    q = deque(n for n in POS if indeg[n] == 0)
    order = []
    steps = [step("Dependencies", "setup", "Order tasks so prerequisites come first",
                  "An edge A → B means A must happen before B. The number on each node is how many prerequisites it still waits for.",
                  G(POS, edges, directed=True, notes=indeg), Q(q, title="ready"))]
    while q:
        u = q.popleft()
        order.append(u)
        freed = []
        for v in g[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
                freed.append(v)
        steps.append(step(f"take {u}", "technique", f"Do {u}",
                          f"Decrease its neighbours' counts. {'Now ready: ' + ', '.join(freed) if freed else 'Nothing new is ready.'}",
                          G(POS, edges, directed=True, tones={**{n: "found" for n in order}, u: "active"}, notes=indeg),
                          Q(q, title="ready"), A(order, title="order", index=False)))
    steps.append(step("Cycle", "insight", "If some nodes never become ready",
                      "In a cycle every node waits on another, so the order comes out shorter than the number of nodes.",
                      G(POS, [("A", "B"), ("B", "D"), ("D", "A")], directed=True, tones={"A": "bad", "B": "bad", "D": "bad"})))
    lesson(
        MOD, "topological-sort",
        title="Topological sort", level="intermediate",
        summary="Order a dependency graph with Kahn's algorithm and detect cycles.",
        goals=[("Run Kahn's algorithm", 1), ("Detect cycles", len(steps) - 1)],
        steps=steps,
        template=("Kahn's algorithm", """
            from collections import deque

            def order(n, edges):
                g, indeg = [[] for _ in range(n)], [0] * n
                for u, v in edges:
                    g[u].append(v)
                    indeg[v] += 1
                q = deque(i for i in range(n) if not indeg[i])
                out = []
                while q:
                    u = q.popleft()
                    out.append(u)
                    for v in g[u]:
                        indeg[v] -= 1
                        if not indeg[v]:
                            q.append(v)
                return out if len(out) == n else []

            print(order(4, [(0, 1), (0, 2), (1, 3), (2, 3)]))
            print(order(2, [(0, 1), (1, 0)]))
        """, """
            package main

            import "fmt"

            func order(n int, edges [][2]int) []int {
            	g, indeg := make([][]int, n), make([]int, n)
            	for _, e := range edges {
            		g[e[0]] = append(g[e[0]], e[1])
            		indeg[e[1]]++
            	}
            	var out []int
            	for i := range indeg {
            		if indeg[i] == 0 {
            			out = append(out, i)
            		}
            	}
            	for k := 0; k < len(out); k++ {
            		for _, v := range g[out[k]] {
            			indeg[v]--
            			if indeg[v] == 0 {
            				out = append(out, v)
            			}
            		}
            	}
            	if len(out) < n {
            		return []int{}
            	}
            	return out
            }

            func main() {
            	fmt.Println(order(4, [][2]int{{0, 1}, {0, 2}, {1, 3}, {2, 3}}))
            	fmt.Println(order(2, [][2]int{{0, 1}, {1, 0}}))
            }
        """, """
            import java.util.*;

            public class Main {
                static List<Integer> order(int n, int[][] edges) {
                    List<List<Integer>> g = new ArrayList<>();
                    for (int i = 0; i < n; i++) g.add(new ArrayList<>());
                    int[] indeg = new int[n];
                    for (int[] e : edges) { g.get(e[0]).add(e[1]); indeg[e[1]]++; }
                    List<Integer> out = new ArrayList<>();
                    for (int i = 0; i < n; i++) if (indeg[i] == 0) out.add(i);
                    for (int k = 0; k < out.size(); k++)
                        for (int v : g.get(out.get(k))) if (--indeg[v] == 0) out.add(v);
                    return out.size() == n ? out : List.of();
                }
                public static void main(String[] args) {
                    System.out.println(order(4, new int[][]{{0, 1}, {0, 2}, {1, 3}, {2, 3}}));
                    System.out.println(order(2, new int[][]{{0, 1}, {1, 0}}));
                }
            }
        """),
        md="""
            ## Kahn's algorithm

            1. Count incoming edges.
            2. Queue every node with zero.
            3. Remove one, output it, decrement its neighbours, queue those that reach zero.

            If the output has fewer than V nodes, there is a cycle.

            ## DFS alternative

            Colour nodes white, grey (on the current path), black (done). Meeting a grey node is a cycle. Reverse post-order is a topological order.

            ## In systems

            Build tools, package managers, workflow engines (Airflow DAGs) and spreadsheet recalculation. Everything ready at the same moment can run **in parallel**, and the longest path is the critical path.
        """,
        qa=[("What is the minimum number of semesters to finish all courses?",
             "Process Kahn's queue level by level; the number of levels is the longest dependency chain.", "intermediate")],
        points=["Zero in-degree means ready", "Short output means cycle", "Levels show parallelism"],
        practice=["course-schedule", "course-schedule-ii"],
    )


def dijkstra():
    edges = [("A", "B", 4), ("A", "C", 1), ("C", "B", 2), ("B", "D", 1), ("C", "E", 7), ("D", "E", 2), ("D", "F", 5), ("E", "F", 1)]
    g = {n: [] for n in POS}
    for u, v, w in edges:
        g[u].append((v, w))
        g[v].append((u, w))
    dist = {n: "∞" for n in POS}
    dist["A"] = 0
    num = {"A": 0}
    h, done, parent = [(0, "A")], [], {}
    steps = [step("Weights", "setup", "Shortest path when edges have costs",
                  "BFS counts edges, not cost. Dijkstra always settles the **closest unsettled node** next, using a min-heap.",
                  G(POS, edges, notes=dist))]
    while h:
        d, u = heapq.heappop(h)
        if u in done:
            continue
        done.append(u)
        better = []
        for v, w in g[u]:
            if d + w < num.get(v, 10**9):
                num[v] = dist[v] = d + w
                parent[v] = u
                better.append(f"{v}={d + w}")
                heapq.heappush(h, (d + w, v))
        tree = {(p, c) for c, p in parent.items()}
        es = [(a, b, w, "found" if (a, b) in tree or (b, a) in tree else None) for a, b, w in edges]
        steps.append(step(f"settle {u}", "technique", f"Settle {u} at distance {d}",
                          "Its distance is final: any other route would go through something at least as far. "
                          + (f"Improved: {', '.join(better)}." if better else "No neighbour improves."),
                          G(POS, es, tones={**{n: "found" for n in done}, u: "active"}, notes=dist),
                          M([(n, c) for c, n in sorted(h) if n not in done][:4], title="heap (node → dist)")))
    lesson(
        MOD, "dijkstra",
        title="Weighted shortest paths", level="advanced",
        summary="Dijkstra with a heap, why negative edges break it, and when to use Bellman-Ford.",
        goals=[("Implement Dijkstra with lazy deletion", 1), ("Pick the right shortest-path algorithm", len(steps) - 1)],
        steps=steps,
        template=("Dijkstra", """
            import heapq

            edges = [(0, 1, 4), (0, 2, 1), (2, 1, 2), (1, 3, 1), (2, 4, 7), (3, 4, 2), (3, 5, 5), (4, 5, 1)]
            g = [[] for _ in range(6)]
            for u, v, w in edges:
                g[u].append((v, w))
                g[v].append((u, w))

            dist = [float("inf")] * 6
            dist[0] = 0
            h = [(0, 0)]
            while h:
                d, u = heapq.heappop(h)
                if d > dist[u]:
                    continue
                for v, w in g[u]:
                    if d + w < dist[v]:
                        dist[v] = d + w
                        heapq.heappush(h, (dist[v], v))
            print(dist)
        """, """
            package main

            import (
            	"container/heap"
            	"fmt"
            )

            type item struct{ d, u int }
            type pq []item

            func (p pq) Len() int            { return len(p) }
            func (p pq) Less(i, j int) bool  { return p[i].d < p[j].d }
            func (p pq) Swap(i, j int)       { p[i], p[j] = p[j], p[i] }
            func (p *pq) Push(x any)         { *p = append(*p, x.(item)) }
            func (p *pq) Pop() any           { o := *p; x := o[len(o)-1]; *p = o[:len(o)-1]; return x }

            func main() {
            	edges := [][3]int{{0, 1, 4}, {0, 2, 1}, {2, 1, 2}, {1, 3, 1}, {2, 4, 7}, {3, 4, 2}, {3, 5, 5}, {4, 5, 1}}
            	g := make([][][2]int, 6)
            	for _, e := range edges {
            		g[e[0]] = append(g[e[0]], [2]int{e[1], e[2]})
            		g[e[1]] = append(g[e[1]], [2]int{e[0], e[2]})
            	}
            	const inf = 1 << 60
            	dist := []int{0, inf, inf, inf, inf, inf}
            	h := &pq{{0, 0}}
            	for h.Len() > 0 {
            		it := heap.Pop(h).(item)
            		if it.d > dist[it.u] {
            			continue
            		}
            		for _, e := range g[it.u] {
            			if nd := it.d + e[1]; nd < dist[e[0]] {
            				dist[e[0]] = nd
            				heap.Push(h, item{nd, e[0]})
            			}
            		}
            	}
            	fmt.Println(dist)
            }
        """, """
            import java.util.*;

            public class Main {
                public static void main(String[] args) {
                    int[][] edges = {{0, 1, 4}, {0, 2, 1}, {2, 1, 2}, {1, 3, 1}, {2, 4, 7}, {3, 4, 2}, {3, 5, 5}, {4, 5, 1}};
                    List<List<int[]>> g = new ArrayList<>();
                    for (int i = 0; i < 6; i++) g.add(new ArrayList<>());
                    for (int[] e : edges) { g.get(e[0]).add(new int[]{e[1], e[2]}); g.get(e[1]).add(new int[]{e[0], e[2]}); }
                    int[] dist = new int[6];
                    Arrays.fill(dist, Integer.MAX_VALUE);
                    dist[0] = 0;
                    var h = new PriorityQueue<int[]>((a, b) -> a[0] - b[0]);
                    h.add(new int[]{0, 0});
                    while (!h.isEmpty()) {
                        int[] it = h.poll();
                        if (it[0] > dist[it[1]]) continue;
                        for (int[] e : g.get(it[1]))
                            if (it[0] + e[1] < dist[e[0]]) {
                                dist[e[0]] = it[0] + e[1];
                                h.add(new int[]{dist[e[0]], e[0]});
                            }
                    }
                    System.out.println(Arrays.toString(dist));
                }
            }
        """),
        md="""
            ## Algorithm choice

            | Graph | Algorithm | Cost |
            |---|---|---|
            | unweighted | BFS | O(V+E) |
            | weights 0 or 1 | 0-1 BFS with a deque | O(V+E) |
            | non-negative | Dijkstra | O((V+E) log V) |
            | negative edges, or at most k hops | Bellman-Ford | O(V·E) or O(k·E) |
            | all pairs, small V | Floyd-Warshall | O(V³) |

            ## Why negative edges break Dijkstra

            It assumes that once a node is the closest unsettled one, nothing later can improve it. A negative edge can.

            ## Variations

            The "distance" can be any value that only gets worse along a path: the maximum edge (minimum effort path), or a product of probabilities.
        """,
        qa=[("Cheapest flight with at most k stops?",
             "Bellman-Ford for k+1 rounds, relaxing from the previous round's distances, or Dijkstra over (city, stops).", "advanced")],
        points=["Heap of (distance, node)", "Skip stale heap entries", "No negative edges"],
        practice=["network-delay-time", "path-min-effort", "cheapest-flights"],
    )


def union_find():
    parent = list(range(6))
    pos = {str(i): (i * 1.3, 0 if i % 2 == 0 else 1.4) for i in range(6)}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    def forest(active=()):
        es = [(str(i), str(p)) for i, p in enumerate(parent) if p != i]
        return G(pos, es, directed=True, tones={str(i): "active" for i in active}, title="each node points to its parent")

    steps = [step("Sets", "setup", "Which things are connected?",
                  "Each node starts alone, its own parent. A set is identified by its **root**.",
                  forest(), A(list(parent), title="parent"))]
    for a, b in [(0, 1), (2, 3), (1, 3), (4, 5), (0, 2)]:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
        steps.append(step(f"union {a},{b}", "technique" if ra != rb else "insight",
                          f"Union {a} and {b}" + ("" if ra != rb else ": already connected"),
                          f"Attach root {rb} under root {ra}." if ra != rb else f"Both have root {ra}, so this edge would form a **cycle**.",
                          forest((a, b)), A(list(parent), title="parent", tones={rb: "found"} if ra != rb else {})))
    root = find(3)
    parent[3] = root
    steps.append(step("Compress", "solution", "Path compression flattens the tree",
                      "While finding a root, point the nodes you pass straight at it. With union by size, operations are almost O(1).",
                      forest((3,)), A(list(parent), title="parent", tones={3: "found"})))
    lesson(
        MOD, "union-find",
        title="Union-find", level="intermediate",
        summary="Merge groups and test connectivity almost instantly as edges arrive.",
        goals=[("Implement find with compression and union by size", len(steps) - 1), ("Know when it beats BFS", 0)],
        steps=steps,
        template=("Disjoint set union", """
            class DSU:
                def __init__(self, n):
                    self.p, self.size, self.groups = list(range(n)), [1] * n, n

                def find(self, x):
                    while self.p[x] != x:
                        self.p[x] = self.p[self.p[x]]
                        x = self.p[x]
                    return x

                def union(self, a, b):
                    a, b = self.find(a), self.find(b)
                    if a == b:
                        return False
                    if self.size[a] < self.size[b]:
                        a, b = b, a
                    self.p[b] = a
                    self.size[a] += self.size[b]
                    self.groups -= 1
                    return True

            d = DSU(6)
            print([d.union(a, b) for a, b in [(0, 1), (2, 3), (1, 3), (4, 5), (0, 2)]], d.groups)
        """, """
            package main

            import "fmt"

            type DSU struct {
            	p, size []int
            	groups  int
            }

            func (d *DSU) Find(x int) int {
            	for d.p[x] != x {
            		d.p[x] = d.p[d.p[x]]
            		x = d.p[x]
            	}
            	return x
            }

            func (d *DSU) Union(a, b int) bool {
            	a, b = d.Find(a), d.Find(b)
            	if a == b {
            		return false
            	}
            	if d.size[a] < d.size[b] {
            		a, b = b, a
            	}
            	d.p[b] = a
            	d.size[a] += d.size[b]
            	d.groups--
            	return true
            }

            func main() {
            	d := &DSU{[]int{0, 1, 2, 3, 4, 5}, []int{1, 1, 1, 1, 1, 1}, 6}
            	for _, e := range [][2]int{{0, 1}, {2, 3}, {1, 3}, {4, 5}, {0, 2}} {
            		fmt.Print(d.Union(e[0], e[1]), " ")
            	}
            	fmt.Println(d.groups)
            }
        """, """
            public class Main {
                static int[] p = {0, 1, 2, 3, 4, 5}, size = {1, 1, 1, 1, 1, 1};
                static int groups = 6;

                static int find(int x) {
                    while (p[x] != x) { p[x] = p[p[x]]; x = p[x]; }
                    return x;
                }
                static boolean union(int a, int b) {
                    a = find(a); b = find(b);
                    if (a == b) return false;
                    if (size[a] < size[b]) { int t = a; a = b; b = t; }
                    p[b] = a; size[a] += size[b]; groups--;
                    return true;
                }
                public static void main(String[] args) {
                    for (int[] e : new int[][]{{0, 1}, {2, 3}, {1, 3}, {4, 5}, {0, 2}}) System.out.print(union(e[0], e[1]) + " ");
                    System.out.println(groups);
                }
            }
        """),
        md="""
            ## Two operations

            `find(x)` returns the root of x's set; `union(a, b)` links two roots. With **path compression** and **union by size or rank** the amortised cost is nearly constant.

            ## When to prefer it over search

            When edges **arrive over time** and you must answer connectivity between arrivals. It also detects the edge that closes a cycle and powers Kruskal's minimum spanning tree.

            ## Limits

            It cannot remove edges. For deletions, process the queries offline in reverse.
        """,
        qa=[("How do you find a redundant edge in a graph that should be a tree?",
             "Union each edge in turn; the first one whose ends already share a root closes a cycle.", "intermediate")],
        points=["Roots identify sets", "Compress and union by size", "Great for incremental connectivity"],
        practice=["redundant-connection", "count-components", "number-of-provinces"],
    )


def build():
    bfs_dfs(); topo(); dijkstra(); union_find()
