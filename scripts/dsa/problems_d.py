"""More medium and hard practice: graphs, grids, dynamic programming and heaps."""
from problems_lib import P, fn

GRID = "int[][]"

P("minimum-arrows-burst-balloons", "Fewest Points to Hit All Intervals", "medium", ["greedy", "intervals"],
  "Each interval `[start, end]` is closed. Return the fewest points so that every interval contains at least one.",
  fn("minArrows", [("points", GRID)], "int"),
  [([[[10,16],[2,8],[1,6],[7,12]]], 2), ([[[1,2],[3,4],[5,6]]], 3)], [([[[1,2],[2,3],[3,4],[4,5]]],), ([[[1,10],[2,3]]],), ([[[5,5]]],)],
  """
  class Solution:
      def minArrows(self, points):
          count, end = 0, float("-inf")
          for s, e in sorted(points, key=lambda p: p[1]):
              if s > end:
                  count, end = count + 1, e
          return count
  """,
  """
  import "sort"

  func minArrows(points [][]int) int {
  	sort.Slice(points, func(i, j int) bool { return points[i][1] < points[j][1] })
  	count, end := 0, -1<<62
  	for _, p := range points {
  		if p[0] > end {
  			count, end = count+1, p[1]
  		}
  	}
  	return count
  }
  """,
  """
  class Solution {
      public int minArrows(int[][] points) {
          Arrays.sort(points, (a, b) -> Integer.compare(a[1], b[1]));
          int count = 0;
          long end = Long.MIN_VALUE;
          for (int[] p : points) if (p[0] > end) { count++; end = p[1]; }
          return count;
      }
  }
  """,
  ["Sort by where intervals end."], "Placing a point at the earliest end covers as much as possible; an exchange argument shows it is optimal.", "O(n log n)")

P("car-fleet", "Car Fleets", "medium", ["stack", "sorting"],
  "Cars drive to `target` on a one-lane road from `position[i]` at `speed[i]`. A faster car cannot pass; it joins the slower one ahead. Return the number of fleets that arrive.",
  fn("carFleet", [("target", "int"), ("position", "int[]"), ("speed", "int[]")], "int"),
  [([12, [10,8,0,5,3], [2,4,1,1,3]], 3), ([10, [3], [3]], 1)], [([100, [0,2,4], [4,2,1]],), ([10, [6,8], [3,2]],), ([10, [0,4,2], [2,1,3]],)],
  """
  class Solution:
      def carFleet(self, target, position, speed):
          fleets, slowest = 0, 0.0
          for p, s in sorted(zip(position, speed), reverse=True):
              t = (target - p) / s
              if t > slowest:
                  fleets, slowest = fleets + 1, t
          return fleets
  """,
  """
  import "sort"

  func carFleet(target int, position []int, speed []int) int {
  	idx := make([]int, len(position))
  	for i := range idx {
  		idx[i] = i
  	}
  	sort.Slice(idx, func(a, b int) bool { return position[idx[a]] > position[idx[b]] })
  	fleets, slowest := 0, 0.0
  	for _, i := range idx {
  		t := float64(target-position[i]) / float64(speed[i])
  		if t > slowest {
  			fleets, slowest = fleets+1, t
  		}
  	}
  	return fleets
  }
  """,
  """
  class Solution {
      public int carFleet(int target, int[] position, int[] speed) {
          Integer[] idx = new Integer[position.length];
          for (int i = 0; i < idx.length; i++) idx[i] = i;
          Arrays.sort(idx, (a, b) -> position[b] - position[a]);
          int fleets = 0;
          double slowest = 0;
          for (int i : idx) {
              double t = (double) (target - position[i]) / speed[i];
              if (t > slowest) { fleets++; slowest = t; }
          }
          return fleets;
      }
  }
  """,
  ["Look from the car nearest the target backwards.", "Compare arrival times."], "A car behind that would arrive no later than the fleet ahead merges into it.", "O(n log n)")

P("ipo-capital", "Maximise Capital", "hard", ["heaps", "greedy"],
  "You may finish at most `k` projects. Project `i` needs `capital[i]` to start and adds `profits[i]`. Starting with `w`, return the largest final capital.",
  fn("maximizeCapital", [("k", "int"), ("w", "int"), ("profits", "int[]"), ("capital", "int[]")], "int"),
  [([2, 0, [1,2,3], [0,1,1]], 4), ([3, 0, [1,2,3], [0,1,2]], 6)], [([1, 0, [1,2,3], [1,1,2]],), ([10, 1, [2,3], [0,5]],), ([2, 2, [5,1,4,2], [3,0,2,1]],)],
  """
  class Solution:
      def maximizeCapital(self, k, w, profits, capital):
          import heapq
          todo, ready, i = sorted(zip(capital, profits)), [], 0
          for _ in range(k):
              while i < len(todo) and todo[i][0] <= w:
                  heapq.heappush(ready, -todo[i][1])
                  i += 1
              if not ready:
                  break
              w -= heapq.heappop(ready)
          return w
  """,
  """
  import (
  	"container/heap"
  	"sort"
  )

  type maxHeap []int

  func (h maxHeap) Len() int            { return len(h) }
  func (h maxHeap) Less(i, j int) bool  { return h[i] > h[j] }
  func (h maxHeap) Swap(i, j int)       { h[i], h[j] = h[j], h[i] }
  func (h *maxHeap) Push(x any)         { *h = append(*h, x.(int)) }
  func (h *maxHeap) Pop() any {
  	old := *h
  	v := old[len(old)-1]
  	*h = old[:len(old)-1]
  	return v
  }

  func maximizeCapital(k int, w int, profits []int, capital []int) int {
  	idx := make([]int, len(profits))
  	for i := range idx {
  		idx[i] = i
  	}
  	sort.Slice(idx, func(a, b int) bool { return capital[idx[a]] < capital[idx[b]] })
  	ready, i := &maxHeap{}, 0
  	for range k {
  		for i < len(idx) && capital[idx[i]] <= w {
  			heap.Push(ready, profits[idx[i]])
  			i++
  		}
  		if ready.Len() == 0 {
  			break
  		}
  		w += heap.Pop(ready).(int)
  	}
  	return w
  }
  """,
  """
  class Solution {
      public int maximizeCapital(int k, int w, int[] profits, int[] capital) {
          Integer[] idx = new Integer[profits.length];
          for (int i = 0; i < idx.length; i++) idx[i] = i;
          Arrays.sort(idx, (a, b) -> capital[a] - capital[b]);
          PriorityQueue<Integer> ready = new PriorityQueue<>(Collections.reverseOrder());
          int i = 0;
          for (int n = 0; n < k; n++) {
              while (i < idx.length && capital[idx[i]] <= w) ready.add(profits[idx[i++]]);
              if (ready.isEmpty()) break;
              w += ready.poll();
          }
          return w;
      }
  }
  """,
  ["Capital never decreases, so affordable projects stay affordable."], "Unlock projects in order of cost into a max-heap of profits and take the best each round.", "O((n + k) log n)")

P("pacific-atlantic", "Water to Both Oceans", "medium", ["graphs", "dfs", "matrix"],
  "Water flows from a cell to a neighbour of equal or lower height. The top and left edges touch one ocean, the bottom and right the other. Return `[row, col]` of every cell that reaches both, in any order.",
  fn("bothOceans", [("heights", GRID)], "int[][]"),
  [([[[1,2],[4,3]]], [[0,1],[1,0],[1,1]]), ([[[1]]], [[0,0]])], [([[[1,2,2,3,5],[3,2,3,4,4],[2,4,5,3,1],[6,7,1,4,5],[5,1,1,2,4]]],), ([[[3,3],[3,3]]],), ([[[9,8,7],[1,2,6],[3,4,5]]],)],
  """
  class Solution:
      def bothOceans(self, heights):
          m, n = len(heights), len(heights[0])
          def climb(starts):
              seen, stack = set(starts), list(starts)
              while stack:
                  r, c = stack.pop()
                  for x, y in ((r+1, c), (r-1, c), (r, c+1), (r, c-1)):
                      if 0 <= x < m and 0 <= y < n and (x, y) not in seen and heights[x][y] >= heights[r][c]:
                          seen.add((x, y))
                          stack.append((x, y))
              return seen
          a = climb([(0, j) for j in range(n)] + [(i, 0) for i in range(m)])
          b = climb([(m-1, j) for j in range(n)] + [(i, n-1) for i in range(m)])
          return [list(p) for p in sorted(a & b)]
  """,
  """
  func bothOceans(h [][]int) [][]int {
  	m, n := len(h), len(h[0])
  	climb := func(starts [][2]int) map[[2]int]bool {
  		seen := map[[2]int]bool{}
  		stack := [][2]int{}
  		for _, s := range starts {
  			if !seen[s] {
  				seen[s] = true
  				stack = append(stack, s)
  			}
  		}
  		for len(stack) > 0 {
  			p := stack[len(stack)-1]
  			stack = stack[:len(stack)-1]
  			for _, d := range [][2]int{{1, 0}, {-1, 0}, {0, 1}, {0, -1}} {
  				q := [2]int{p[0] + d[0], p[1] + d[1]}
  				if q[0] >= 0 && q[0] < m && q[1] >= 0 && q[1] < n && !seen[q] && h[q[0]][q[1]] >= h[p[0]][p[1]] {
  					seen[q] = true
  					stack = append(stack, q)
  				}
  			}
  		}
  		return seen
  	}
  	first, second := [][2]int{}, [][2]int{}
  	for j := range n {
  		first, second = append(first, [2]int{0, j}), append(second, [2]int{m - 1, j})
  	}
  	for i := range m {
  		first, second = append(first, [2]int{i, 0}), append(second, [2]int{i, n - 1})
  	}
  	a, b := climb(first), climb(second)
  	out := [][]int{}
  	for i := range m {
  		for j := range n {
  			if a[[2]int{i, j}] && b[[2]int{i, j}] {
  				out = append(out, []int{i, j})
  			}
  		}
  	}
  	return out
  }
  """,
  """
  class Solution {
      public int[][] bothOceans(int[][] h) {
          int m = h.length, n = h[0].length;
          boolean[][] a = new boolean[m][n], b = new boolean[m][n];
          for (int j = 0; j < n; j++) { climb(h, a, 0, j); climb(h, b, m - 1, j); }
          for (int i = 0; i < m; i++) { climb(h, a, i, 0); climb(h, b, i, n - 1); }
          List<int[]> out = new ArrayList<>();
          for (int i = 0; i < m; i++)
              for (int j = 0; j < n; j++)
                  if (a[i][j] && b[i][j]) out.add(new int[] {i, j});
          return out.toArray(new int[0][]);
      }

      private void climb(int[][] h, boolean[][] seen, int r, int c) {
          if (seen[r][c]) return;
          seen[r][c] = true;
          for (int[] d : new int[][] {{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) {
              int x = r + d[0], y = c + d[1];
              if (x >= 0 && x < h.length && y >= 0 && y < h[0].length && h[x][y] >= h[r][c]) climb(h, seen, x, y);
          }
      }
  }
  """,
  ["Search uphill from each ocean instead of downhill from each cell."], "Two multi-source searches from the edges; the answer is their intersection.", "O(mn)", compare="unordered")

P("surrounded-regions", "Capture Surrounded Regions", "medium", ["graphs", "matrix"],
  "Flip to `X` every region of `O` that is completely surrounded by `X`. Regions touching the border survive. Return the board.",
  fn("capture", [("board", "char[][]")], "char[][]"),
  [([[["X","X","X"],["X","O","X"],["X","X","X"]]], [["X","X","X"],["X","X","X"],["X","X","X"]]), ([[["O","O"],["O","O"]]], [["O","O"],["O","O"]])], [([[["X"]]],), ([[["X","X","X","X"],["X","O","O","X"],["X","X","O","X"],["X","O","X","X"]]],)],
  """
  class Solution:
      def capture(self, board):
          m, n = len(board), len(board[0])
          stack = [(i, j) for i in range(m) for j in range(n) if (i in (0, m-1) or j in (0, n-1)) and board[i][j] == "O"]
          safe = set(stack)
          while stack:
              r, c = stack.pop()
              for x, y in ((r+1, c), (r-1, c), (r, c+1), (r, c-1)):
                  if 0 <= x < m and 0 <= y < n and board[x][y] == "O" and (x, y) not in safe:
                      safe.add((x, y))
                      stack.append((x, y))
          return [["O" if (i, j) in safe else "X" for j in range(n)] for i in range(m)]
  """,
  """
  func capture(board [][]byte) [][]byte {
  	m, n := len(board), len(board[0])
  	var mark func(r, c int)
  	mark = func(r, c int) {
  		if r < 0 || r >= m || c < 0 || c >= n || board[r][c] != 'O' {
  			return
  		}
  		board[r][c] = 'S'
  		mark(r+1, c)
  		mark(r-1, c)
  		mark(r, c+1)
  		mark(r, c-1)
  	}
  	for i := range m {
  		mark(i, 0)
  		mark(i, n-1)
  	}
  	for j := range n {
  		mark(0, j)
  		mark(m-1, j)
  	}
  	for i := range m {
  		for j := range n {
  			if board[i][j] == 'S' {
  				board[i][j] = 'O'
  			} else {
  				board[i][j] = 'X'
  			}
  		}
  	}
  	return board
  }
  """,
  """
  class Solution {
      public char[][] capture(char[][] board) {
          int m = board.length, n = board[0].length;
          for (int i = 0; i < m; i++) { mark(board, i, 0); mark(board, i, n - 1); }
          for (int j = 0; j < n; j++) { mark(board, 0, j); mark(board, m - 1, j); }
          for (int i = 0; i < m; i++)
              for (int j = 0; j < n; j++) board[i][j] = board[i][j] == 'S' ? 'O' : 'X';
          return board;
      }

      private void mark(char[][] b, int r, int c) {
          if (r < 0 || r >= b.length || c < 0 || c >= b[0].length || b[r][c] != 'O') return;
          b[r][c] = 'S';
          mark(b, r + 1, c); mark(b, r - 1, c); mark(b, r, c + 1); mark(b, r, c - 1);
      }
  }
  """,
  ["Decide what survives, not what is captured."], "Mark everything connected to the border; all other O cells are surrounded.", "O(mn)")

P("shortest-path-binary-matrix", "Shortest Clear Path", "medium", ["graphs", "bfs"],
  "In a square grid of 0s and 1s, return the number of cells on the shortest path of 0s from top left to bottom right, moving in 8 directions, or -1.",
  fn("shortestPath", [("grid", GRID)], "int"),
  [([[[0,1],[1,0]]], 2), ([[[0,0,0],[1,1,0],[1,1,0]]], 4)], [([[[1,0],[0,0]]],), ([[[0]]],), ([[[0,1,1],[1,1,1],[1,1,0]]],)],
  """
  class Solution:
      def shortestPath(self, grid):
          n = len(grid)
          if grid[0][0] or grid[n-1][n-1]:
              return -1
          frontier, seen, steps = [(0, 0)], {(0, 0)}, 1
          while frontier:
              if (n-1, n-1) in frontier:
                  return steps
              nxt = []
              for r, c in frontier:
                  for x in (r-1, r, r+1):
                      for y in (c-1, c, c+1):
                          if 0 <= x < n and 0 <= y < n and not grid[x][y] and (x, y) not in seen:
                              seen.add((x, y))
                              nxt.append((x, y))
              frontier, steps = nxt, steps + 1
          return -1
  """,
  """
  func shortestPath(grid [][]int) int {
  	n := len(grid)
  	if grid[0][0] != 0 || grid[n-1][n-1] != 0 {
  		return -1
  	}
  	frontier := [][2]int{{0, 0}}
  	grid[0][0] = 1
  	for steps := 1; len(frontier) > 0; steps++ {
  		next := [][2]int{}
  		for _, p := range frontier {
  			if p[0] == n-1 && p[1] == n-1 {
  				return steps
  			}
  			for x := p[0] - 1; x <= p[0]+1; x++ {
  				for y := p[1] - 1; y <= p[1]+1; y++ {
  					if x >= 0 && x < n && y >= 0 && y < n && grid[x][y] == 0 {
  						grid[x][y] = 1
  						next = append(next, [2]int{x, y})
  					}
  				}
  			}
  		}
  		frontier = next
  	}
  	return -1
  }
  """,
  """
  class Solution {
      public int shortestPath(int[][] grid) {
          int n = grid.length;
          if (grid[0][0] != 0 || grid[n - 1][n - 1] != 0) return -1;
          Deque<int[]> queue = new ArrayDeque<>();
          queue.add(new int[] {0, 0});
          grid[0][0] = 1;
          for (int steps = 1; !queue.isEmpty(); steps++) {
              for (int size = queue.size(); size > 0; size--) {
                  int[] p = queue.poll();
                  if (p[0] == n - 1 && p[1] == n - 1) return steps;
                  for (int x = p[0] - 1; x <= p[0] + 1; x++)
                      for (int y = p[1] - 1; y <= p[1] + 1; y++)
                          if (x >= 0 && x < n && y >= 0 && y < n && grid[x][y] == 0) {
                              grid[x][y] = 1;
                              queue.add(new int[] {x, y});
                          }
              }
          }
          return -1;
      }
  }
  """,
  ["Unweighted shortest path means breadth first."], "BFS by layers; mark cells when they are queued, not when taken.", "O(n²)")

P("evaluate-division", "Evaluate Ratios", "medium", ["graphs", "union-find"],
  "`equations[i] = [a, b]` means `a / b = values[i]`. Answer each query `[c, d]` with `c / d`, or -1.0 if unknown.",
  fn("ratios", [("equations", "string[][]"), ("values", "double[]"), ("queries", "string[][]")], "double[]"),
  [([[["a","b"],["b","c"]], [2.0, 3.0], [["a","c"],["b","a"],["a","e"],["a","a"]]], [6.0, 0.5, -1.0, 1.0]), ([[["x","y"]], [4.0], [["y","x"],["z","z"]]], [0.25, -1.0])],
  [([[["a","b"],["c","d"]], [2.0, 5.0], [["a","d"],["d","c"]]],), ([[["a","b"],["b","c"],["c","d"]], [2.0, 2.0, 2.0], [["a","d"],["d","a"]]],)],
  """
  class Solution:
      def ratios(self, equations, values, queries):
          graph = {}
          for (a, b), v in zip(equations, values):
              graph.setdefault(a, {})[b] = v
              graph.setdefault(b, {})[a] = 1 / v
          def find(a, b, seen):
              if a not in graph or b not in graph:
                  return -1.0
              if a == b:
                  return 1.0
              seen.add(a)
              for n, w in graph[a].items():
                  if n not in seen:
                      rest = find(n, b, seen)
                      if rest != -1.0:
                          return w * rest
              return -1.0
          return [find(a, b, set()) for a, b in queries]
  """,
  """
  func ratios(equations [][]string, values []float64, queries [][]string) []float64 {
  	g := map[string]map[string]float64{}
  	add := func(a, b string, v float64) {
  		if g[a] == nil {
  			g[a] = map[string]float64{}
  		}
  		g[a][b] = v
  	}
  	for i, e := range equations {
  		add(e[0], e[1], values[i])
  		add(e[1], e[0], 1/values[i])
  	}
  	var find func(a, b string, seen map[string]bool) float64
  	find = func(a, b string, seen map[string]bool) float64 {
  		if g[a] == nil || g[b] == nil {
  			return -1
  		}
  		if a == b {
  			return 1
  		}
  		seen[a] = true
  		for n, w := range g[a] {
  			if !seen[n] {
  				if rest := find(n, b, seen); rest != -1 {
  					return w * rest
  				}
  			}
  		}
  		return -1
  	}
  	out := []float64{}
  	for _, q := range queries {
  		out = append(out, find(q[0], q[1], map[string]bool{}))
  	}
  	return out
  }
  """,
  """
  class Solution {
      private final Map<String, Map<String, Double>> g = new HashMap<>();

      public double[] ratios(String[][] equations, double[] values, String[][] queries) {
          for (int i = 0; i < equations.length; i++) {
              g.computeIfAbsent(equations[i][0], k -> new HashMap<>()).put(equations[i][1], values[i]);
              g.computeIfAbsent(equations[i][1], k -> new HashMap<>()).put(equations[i][0], 1 / values[i]);
          }
          double[] out = new double[queries.length];
          for (int i = 0; i < queries.length; i++) out[i] = find(queries[i][0], queries[i][1], new HashSet<>());
          return out;
      }

      private double find(String a, String b, Set<String> seen) {
          if (!g.containsKey(a) || !g.containsKey(b)) return -1;
          if (a.equals(b)) return 1;
          seen.add(a);
          for (var e : g.get(a).entrySet()) {
              if (seen.contains(e.getKey())) continue;
              double rest = find(e.getKey(), b, seen);
              if (rest != -1) return e.getValue() * rest;
          }
          return -1;
      }
  }
  """,
  ["A ratio is a weighted edge; a query is a path product."], "DFS multiplying weights. Weighted union-find answers many queries faster.", "O(q·(V+E))", compare="float")

P("alien-dictionary", "Alien Alphabet", "hard", ["graphs", "topological-sort"],
  "`words` are sorted by an unknown alphabet of lowercase letters. Return the letters that appear, in an order consistent with the sorting; if several work, return the alphabetically smallest. If none works, return an empty string.",
  fn("alienOrder", [("words", "string[]")], "string"),
  [([["wrt","wrf","er","ett","rftt"]], "wertf"), ([["z","x","z"]], "")], [([["abc","ab"]],), ([["z","z"]],), ([["b","a"]],), ([["ac","ab","zc","zb"]],)],
  """
  class Solution:
      def alienOrder(self, words):
          after = {c: set() for w in words for c in w}
          for a, b in zip(words, words[1:]):
              for x, y in zip(a, b):
                  if x != y:
                      after[x].add(y)
                      break
              else:
                  if len(a) > len(b):
                      return ""
          indeg = {c: 0 for c in after}
          for c in after:
              for d in after[c]:
                  indeg[d] += 1
          out = ""
          while True:
              free = [c for c in indeg if not indeg[c]]
              if not free:
                  break
              c = min(free)
              out += c
              del indeg[c]
              for d in after[c]:
                  indeg[d] -= 1
          return out if not indeg else ""
  """,
  """
  func alienOrder(words []string) string {
  	after := map[byte]map[byte]bool{}
  	for _, w := range words {
  		for i := range len(w) {
  			if after[w[i]] == nil {
  				after[w[i]] = map[byte]bool{}
  			}
  		}
  	}
  	for i := 0; i+1 < len(words); i++ {
  		a, b := words[i], words[i+1]
  		k := 0
  		for k < len(a) && k < len(b) && a[k] == b[k] {
  			k++
  		}
  		if k < len(a) && k < len(b) {
  			after[a[k]][b[k]] = true
  		} else if len(a) > len(b) {
  			return ""
  		}
  	}
  	indeg := map[byte]int{}
  	for c := range after {
  		indeg[c] += 0
  		for d := range after[c] {
  			indeg[d]++
  		}
  	}
  	out := []byte{}
  	for len(indeg) > 0 {
  		best := byte(0)
  		for c, n := range indeg {
  			if n == 0 && (best == 0 || c < best) {
  				best = c
  			}
  		}
  		if best == 0 {
  			return ""
  		}
  		out = append(out, best)
  		delete(indeg, best)
  		for d := range after[best] {
  			indeg[d]--
  		}
  	}
  	return string(out)
  }
  """,
  """
  class Solution {
      public String alienOrder(String[] words) {
          Map<Character, Set<Character>> after = new TreeMap<>();
          for (String w : words) for (char c : w.toCharArray()) after.computeIfAbsent(c, k -> new HashSet<>());
          for (int i = 0; i + 1 < words.length; i++) {
              String a = words[i], b = words[i + 1];
              int k = 0;
              while (k < a.length() && k < b.length() && a.charAt(k) == b.charAt(k)) k++;
              if (k < a.length() && k < b.length()) after.get(a.charAt(k)).add(b.charAt(k));
              else if (a.length() > b.length()) return "";
          }
          Map<Character, Integer> indeg = new TreeMap<>();
          for (char c : after.keySet()) indeg.putIfAbsent(c, 0);
          for (var set : after.values()) for (char d : set) indeg.merge(d, 1, Integer::sum);
          StringBuilder out = new StringBuilder();
          while (!indeg.isEmpty()) {
              Character best = null;
              for (var e : indeg.entrySet()) if (e.getValue() == 0) { best = e.getKey(); break; }
              if (best == null) return "";
              out.append(best);
              indeg.remove(best);
              for (char d : after.get(best)) indeg.merge(d, -1, Integer::sum);
          }
          return out.toString();
      }
  }
  """,
  ["Each adjacent pair gives at most one rule: the first differing letter.", "A longer word before its own prefix is impossible."], "Build the precedence graph, then topologically sort, always taking the smallest free letter.", "O(total characters)")

P("critical-connections", "Critical Connections", "hard", ["graphs", "dfs"],
  "In an undirected network of `n` servers, return every connection whose removal would disconnect some pair. Any order.",
  fn("criticalConnections", [("n", "int"), ("connections", GRID)], "int[][]"),
  [([4, [[0,1],[1,2],[2,0],[1,3]]], [[1,3]]), ([2, [[0,1]]], [[0,1]])], [([3, [[0,1],[1,2],[2,0]]],), ([5, [[0,1],[1,2],[2,3],[3,4]]],), ([6, [[0,1],[1,2],[2,0],[1,3],[3,4],[4,5],[5,3]]],)],
  """
  class Solution:
      def criticalConnections(self, n, connections):
          graph = [[] for _ in range(n)]
          for a, b in connections:
              graph[a].append(b)
              graph[b].append(a)
          disc, out = [0] * n, []
          clock = 0
          def dfs(u, parent):
              nonlocal clock
              clock += 1
              disc[u] = low = clock
              for v in graph[u]:
                  if v == parent:
                      continue
                  if not disc[v]:
                      child = dfs(v, u)
                      low = min(low, child)
                      if child > disc[u]:
                          out.append(sorted([u, v]))
                  else:
                      low = min(low, disc[v])
              return low
          for i in range(n):
              if not disc[i]:
                  dfs(i, -1)
          return sorted(out)
  """,
  """
  func criticalConnections(n int, connections [][]int) [][]int {
  	g := make([][]int, n)
  	for _, c := range connections {
  		g[c[0]] = append(g[c[0]], c[1])
  		g[c[1]] = append(g[c[1]], c[0])
  	}
  	disc, out, clock := make([]int, n), [][]int{}, 0
  	var dfs func(u, parent int) int
  	dfs = func(u, parent int) int {
  		clock++
  		disc[u] = clock
  		low := clock
  		for _, v := range g[u] {
  			if v == parent {
  				continue
  			}
  			if disc[v] == 0 {
  				child := dfs(v, u)
  				low = min(low, child)
  				if child > disc[u] {
  					out = append(out, []int{min(u, v), max(u, v)})
  				}
  			} else {
  				low = min(low, disc[v])
  			}
  		}
  		return low
  	}
  	for i := range n {
  		if disc[i] == 0 {
  			dfs(i, -1)
  		}
  	}
  	return out
  }
  """,
  """
  class Solution {
      private List<List<Integer>> g = new ArrayList<>();
      private int[] disc;
      private int clock;
      private final List<int[]> out = new ArrayList<>();

      public int[][] criticalConnections(int n, int[][] connections) {
          for (int i = 0; i < n; i++) g.add(new ArrayList<>());
          for (int[] c : connections) { g.get(c[0]).add(c[1]); g.get(c[1]).add(c[0]); }
          disc = new int[n];
          for (int i = 0; i < n; i++) if (disc[i] == 0) dfs(i, -1);
          return out.toArray(new int[0][]);
      }

      private int dfs(int u, int parent) {
          disc[u] = ++clock;
          int low = clock;
          for (int v : g.get(u)) {
              if (v == parent) continue;
              if (disc[v] == 0) {
                  int child = dfs(v, u);
                  low = Math.min(low, child);
                  if (child > disc[u]) out.add(new int[] {Math.min(u, v), Math.max(u, v)});
              } else low = Math.min(low, disc[v]);
          }
          return low;
      }
  }
  """,
  ["An edge is a bridge if nothing below it can climb back above it."], "Tarjan's bridge finding: track discovery time and the earliest time reachable from each subtree.", "O(V + E)", compare="unordered")

P("longest-increasing-path-matrix", "Longest Increasing Path in a Grid", "hard", ["dynamic-programming", "graphs"],
  "Return the length of the longest strictly increasing path, moving up, down, left or right.",
  fn("longestPath", [("matrix", GRID)], "int"),
  [([[[9,9,4],[6,6,8],[2,1,1]]], 4), ([[[1]]], 1)], [([[[3,4,5],[3,2,6],[2,2,1]]],), ([[[1,2,3],[6,5,4],[7,8,9]]],), ([[[7,7],[7,7]]],)],
  """
  class Solution:
      def longestPath(self, matrix):
          from functools import cache
          m, n = len(matrix), len(matrix[0])
          @cache
          def best(r, c):
              return 1 + max((best(x, y) for x, y in ((r+1, c), (r-1, c), (r, c+1), (r, c-1))
                              if 0 <= x < m and 0 <= y < n and matrix[x][y] > matrix[r][c]), default=0)
          return max(best(i, j) for i in range(m) for j in range(n))
  """,
  """
  func longestPath(a [][]int) int {
  	m, n := len(a), len(a[0])
  	memo := map[[2]int]int{}
  	var best func(r, c int) int
  	best = func(r, c int) int {
  		k := [2]int{r, c}
  		if v, ok := memo[k]; ok {
  			return v
  		}
  		top := 1
  		for _, d := range [][2]int{{1, 0}, {-1, 0}, {0, 1}, {0, -1}} {
  			x, y := r+d[0], c+d[1]
  			if x >= 0 && x < m && y >= 0 && y < n && a[x][y] > a[r][c] {
  				top = max(top, 1+best(x, y))
  			}
  		}
  		memo[k] = top
  		return top
  	}
  	out := 0
  	for i := range m {
  		for j := range n {
  			out = max(out, best(i, j))
  		}
  	}
  	return out
  }
  """,
  """
  class Solution {
      private int[][] a, memo;

      public int longestPath(int[][] matrix) {
          a = matrix;
          memo = new int[a.length][a[0].length];
          int out = 0;
          for (int i = 0; i < a.length; i++)
              for (int j = 0; j < a[0].length; j++) out = Math.max(out, best(i, j));
          return out;
      }

      private int best(int r, int c) {
          if (memo[r][c] != 0) return memo[r][c];
          int top = 1;
          for (int[] d : new int[][] {{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) {
              int x = r + d[0], y = c + d[1];
              if (x >= 0 && x < a.length && y >= 0 && y < a[0].length && a[x][y] > a[r][c]) top = Math.max(top, 1 + best(x, y));
          }
          return memo[r][c] = top;
      }
  }
  """,
  ["Strictly increasing means no cycles.", "Memoise the best path starting at each cell."], "DFS with memoisation on an implicit DAG.", "O(mn)")

P("distinct-subsequences", "Count Distinct Subsequences", "hard", ["dynamic-programming", "strings"],
  "Count the ways to delete characters from `s` to obtain `t`.",
  fn("numDistinct", [("s", "string"), ("t", "string")], "int"),
  [(["rabbbit", "rabbit"], 3), (["babgbag", "bag"], 5)], [(["abc", ""],), (["", "a"],), (["aaaaa", "aa"],), (["abcabc", "abc"],)],
  """
  class Solution:
      def numDistinct(self, s, t):
          ways = [1] + [0] * len(t)
          for c in s:
              for j in range(len(t), 0, -1):
                  if t[j-1] == c:
                      ways[j] += ways[j-1]
          return ways[-1]
  """,
  """
  func numDistinct(s string, t string) int {
  	ways := make([]int, len(t)+1)
  	ways[0] = 1
  	for i := range len(s) {
  		for j := len(t); j > 0; j-- {
  			if t[j-1] == s[i] {
  				ways[j] += ways[j-1]
  			}
  		}
  	}
  	return ways[len(t)]
  }
  """,
  """
  class Solution {
      public int numDistinct(String s, String t) {
          int[] ways = new int[t.length() + 1];
          ways[0] = 1;
          for (char c : s.toCharArray())
              for (int j = t.length(); j > 0; j--)
                  if (t.charAt(j - 1) == c) ways[j] += ways[j - 1];
          return ways[t.length()];
      }
  }
  """,
  ["ways[j]: ways to form the first j characters of t."], "One row updated from the right so each character of s is used once.", "O(|s|·|t|)")

P("burst-balloons", "Burst Balloons", "hard", ["dynamic-programming"],
  "Bursting balloon `i` earns `left × nums[i] × right` using its current neighbours (missing ones count as 1). Return the most you can earn.",
  fn("maxCoins", [("nums", "int[]")], "int"),
  [([[3,1,5,8]], 167), ([[1,5]], 10)], [([[5]],), ([[1,2,3]],), ([[7,9,8,0,7,1,3,5]],)],
  """
  class Solution:
      def maxCoins(self, nums):
          a = [1] + nums + [1]
          n = len(a)
          dp = [[0] * n for _ in range(n)]
          for width in range(2, n):
              for i in range(n - width):
                  j = i + width
                  dp[i][j] = max(dp[i][k] + dp[k][j] + a[i] * a[k] * a[j] for k in range(i + 1, j))
          return dp[0][n-1]
  """,
  """
  func maxCoins(nums []int) int {
  	a := append(append([]int{1}, nums...), 1)
  	n := len(a)
  	dp := make([][]int, n)
  	for i := range dp {
  		dp[i] = make([]int, n)
  	}
  	for width := 2; width < n; width++ {
  		for i := 0; i+width < n; i++ {
  			j := i + width
  			for k := i + 1; k < j; k++ {
  				dp[i][j] = max(dp[i][j], dp[i][k]+dp[k][j]+a[i]*a[k]*a[j])
  			}
  		}
  	}
  	return dp[0][n-1]
  }
  """,
  """
  class Solution {
      public int maxCoins(int[] nums) {
          int n = nums.length + 2;
          int[] a = new int[n];
          a[0] = a[n - 1] = 1;
          System.arraycopy(nums, 0, a, 1, nums.length);
          int[][] dp = new int[n][n];
          for (int width = 2; width < n; width++)
              for (int i = 0; i + width < n; i++) {
                  int j = i + width;
                  for (int k = i + 1; k < j; k++) dp[i][j] = Math.max(dp[i][j], dp[i][k] + dp[k][j] + a[i] * a[k] * a[j]);
              }
          return dp[0][n - 1];
      }
  }
  """,
  ["Choose which balloon in a range bursts last, not first."], "Interval DP: the last balloon splits the range into independent halves with fixed borders.", "O(n³)")

P("regex-matching", "Regular Expression Matching", "hard", ["dynamic-programming", "strings"],
  "Does pattern `p` match all of `s`? `.` matches any character and `*` means zero or more of the preceding one.",
  fn("isMatch", [("s", "string"), ("p", "string")], "bool"),
  [(["aa", "a"], False), (["aa", "a*"], True), (["ab", ".*"], True)], [(["aab", "c*a*b"],), (["mississippi", "mis*is*p*."],), (["", "a*b*"],), (["abc", "a.d"],)],
  """
  class Solution:
      def isMatch(self, s, p):
          from functools import cache
          @cache
          def go(i, j):
              if j == len(p):
                  return i == len(s)
              first = i < len(s) and p[j] in (s[i], ".")
              if j + 1 < len(p) and p[j+1] == "*":
                  return go(i, j+2) or (first and go(i+1, j))
              return first and go(i+1, j+1)
          return go(0, 0)
  """,
  """
  func isMatch(s string, p string) bool {
  	memo := map[[2]int]bool{}
  	var match func(i, j int) bool
  	match = func(i, j int) bool {
  		if j == len(p) {
  			return i == len(s)
  		}
  		k := [2]int{i, j}
  		if v, ok := memo[k]; ok {
  			return v
  		}
  		first := i < len(s) && (p[j] == s[i] || p[j] == '.')
  		var v bool
  		if j+1 < len(p) && p[j+1] == '*' {
  			v = match(i, j+2) || (first && match(i+1, j))
  		} else {
  			v = first && match(i+1, j+1)
  		}
  		memo[k] = v
  		return v
  	}
  	return match(0, 0)
  }
  """,
  """
  class Solution {
      public boolean isMatch(String s, String p) {
          boolean[][] dp = new boolean[s.length() + 1][p.length() + 1];
          dp[s.length()][p.length()] = true;
          for (int i = s.length(); i >= 0; i--)
              for (int j = p.length() - 1; j >= 0; j--) {
                  boolean first = i < s.length() && (p.charAt(j) == s.charAt(i) || p.charAt(j) == '.');
                  if (j + 1 < p.length() && p.charAt(j + 1) == '*') dp[i][j] = dp[i][j + 2] || (first && dp[i + 1][j]);
                  else dp[i][j] = first && dp[i + 1][j + 1];
              }
          return dp[0][0];
      }
  }
  """,
  ["A starred character has two choices: skip it, or use one and stay."], "DP over (position in s, position in p).", "O(|s|·|p|)")

P("best-time-with-cooldown", "Trade with a Cooldown", "medium", ["dynamic-programming"],
  "Buy and sell one share as often as you like, but you cannot buy on the day after selling. Return the best profit.",
  fn("maxProfit", [("prices", "int[]")], "int"),
  [([[1,2,3,0,2]], 3), ([[1]], 0)], [([[5,4,3]],), ([[1,4,2,7]],), ([[6,1,3,2,4,7]],)],
  """
  class Solution:
      def maxProfit(self, prices):
          hold, sold, rest = -10**9, 0, 0
          for p in prices:
              hold, sold, rest = max(hold, rest - p), hold + p, max(rest, sold)
          return max(sold, rest)
  """,
  """
  func maxProfit(prices []int) int {
  	hold, sold, rest := -1<<60, 0, 0
  	for _, p := range prices {
  		hold, sold, rest = max(hold, rest-p), hold+p, max(rest, sold)
  	}
  	return max(sold, rest)
  }
  """,
  """
  class Solution {
      public int maxProfit(int[] prices) {
          int hold = -1_000_000_000, sold = 0, rest = 0;
          for (int p : prices) {
              int h = Math.max(hold, rest - p), s = hold + p, r = Math.max(rest, sold);
              hold = h; sold = s; rest = r;
          }
          return Math.max(sold, rest);
      }
  }
  """,
  ["Name the states you can be in at the end of a day."], "A three-state machine: holding, just sold, free to buy.", "O(n)")

P("maximal-square", "Largest Square of Ones", "medium", ["dynamic-programming", "matrix"],
  "Return the area of the largest square containing only 1s.",
  fn("maximalSquare", [("matrix", GRID)], "int"),
  [([[[1,0,1,0,0],[1,0,1,1,1],[1,1,1,1,1],[1,0,0,1,0]]], 4), ([[[0]]], 0)], [([[[1]]],), ([[[1,1,1],[1,1,1],[1,1,1]]],), ([[[0,1],[1,0]]],)],
  """
  class Solution:
      def maximalSquare(self, matrix):
          row = [0] * (len(matrix[0]) + 1)
          best = 0
          for line in matrix:
              diag = 0
              for j, v in enumerate(line, 1):
                  diag, row[j] = row[j], (min(row[j], row[j-1], diag) + 1 if v else 0)
                  best = max(best, row[j])
          return best * best
  """,
  """
  func maximalSquare(matrix [][]int) int {
  	row := make([]int, len(matrix[0])+1)
  	best := 0
  	for _, line := range matrix {
  		diag := 0
  		for j := 1; j <= len(line); j++ {
  			up := row[j]
  			if line[j-1] == 1 {
  				row[j] = min(up, row[j-1], diag) + 1
  			} else {
  				row[j] = 0
  			}
  			diag = up
  			best = max(best, row[j])
  		}
  	}
  	return best * best
  }
  """,
  """
  class Solution {
      public int maximalSquare(int[][] matrix) {
          int[] row = new int[matrix[0].length + 1];
          int best = 0;
          for (int[] line : matrix) {
              int diag = 0;
              for (int j = 1; j <= line.length; j++) {
                  int up = row[j];
                  row[j] = line[j - 1] == 1 ? Math.min(Math.min(up, row[j - 1]), diag) + 1 : 0;
                  diag = up;
                  best = Math.max(best, row[j]);
              }
          }
          return best * best;
      }
  }
  """,
  ["The square ending at a cell is limited by three neighbours."], "dp = min(left, up, diagonal) + 1 for each 1.", "O(mn) time, O(n) space")

P("target-sum", "Assign Signs to Reach a Target", "medium", ["dynamic-programming", "backtracking"],
  "Put `+` or `-` before every number in `nums`. Count the assignments that total `target`.",
  fn("findTargetWays", [("nums", "int[]"), ("target", "int")], "int"),
  [([[1,1,1,1,1], 3], 5), ([[1], 1], 1)], [([[1], 2],), ([[0,0,1], 1],), ([[2,3,5,7,11], 6],)],
  """
  class Solution:
      def findTargetWays(self, nums, target):
          ways = {0: 1}
          for x in nums:
              nxt = {}
              for total, c in ways.items():
                  for t in (total + x, total - x):
                      nxt[t] = nxt.get(t, 0) + c
              ways = nxt
          return ways.get(target, 0)
  """,
  """
  func findTargetWays(nums []int, target int) int {
  	ways := map[int]int{0: 1}
  	for _, x := range nums {
  		next := map[int]int{}
  		for total, c := range ways {
  			next[total+x] += c
  			next[total-x] += c
  		}
  		ways = next
  	}
  	return ways[target]
  }
  """,
  """
  class Solution {
      public int findTargetWays(int[] nums, int target) {
          Map<Integer, Integer> ways = new HashMap<>(Map.of(0, 1));
          for (int x : nums) {
              Map<Integer, Integer> next = new HashMap<>();
              for (var e : ways.entrySet()) {
                  next.merge(e.getKey() + x, e.getValue(), Integer::sum);
                  next.merge(e.getKey() - x, e.getValue(), Integer::sum);
              }
              ways = next;
          }
          return ways.getOrDefault(target, 0);
      }
  }
  """,
  ["Many sign choices give the same running total."], "DP over reachable totals; it is also a subset-sum count in disguise.", "O(n · sum)")

P("sudoku-solver", "Sudoku Solver", "hard", ["backtracking", "matrix"],
  "Fill the empty cells (`.`) of a 9×9 Sudoku that has exactly one solution, and return the board.",
  fn("solveSudoku", [("board", "char[][]")], "char[][]"),
  [([[list("53..7...."),list("6..195..."),list(".98....6."),list("8...6...3"),list("4..8.3..1"),list("7...2...6"),list(".6....28."),list("...419..5"),list("....8..79")]],
    [list("534678912"),list("672195348"),list("198342567"),list("859761423"),list("426853791"),list("713924856"),list("961537284"),list("287419635"),list("345286179")])],
  [([[list("..9748..."),list("7........"),list(".2.1.9..."),list("..7...24."),list(".64.1.59."),list(".98...3.."),list("...8.3.2."),list("........6"),list("...2759..")]],)],
  """
  class Solution:
      def solveSudoku(self, board):
          empty = [(r, c) for r in range(9) for c in range(9) if board[r][c] == "."]
          def options(r, c):
              used = set(board[r]) | {board[i][c] for i in range(9)}
              used |= {board[i][j] for i in range(r//3*3, r//3*3+3) for j in range(c//3*3, c//3*3+3)}
              return [d for d in "123456789" if d not in used]
          def solve():
              if not empty:
                  return True
              k = min(range(len(empty)), key=lambda i: len(options(*empty[i])))
              r, c = empty.pop(k)
              for d in options(r, c):
                  board[r][c] = d
                  if solve():
                      return True
              board[r][c] = "."
              empty.append((r, c))
              return False
          solve()
          return board
  """,
  """
  func solveSudoku(board [][]byte) [][]byte {
  	var rows, cols, boxes [9]int
  	empty := [][2]int{}
  	for r := range 9 {
  		for c := range 9 {
  			if board[r][c] == '.' {
  				empty = append(empty, [2]int{r, c})
  				continue
  			}
  			bit := 1 << (board[r][c] - '1')
  			rows[r] |= bit
  			cols[c] |= bit
  			boxes[r/3*3+c/3] |= bit
  		}
  	}
  	var solve func(n int) bool
  	solve = func(n int) bool {
  		if n == len(empty) {
  			return true
  		}
  		r, c := empty[n][0], empty[n][1]
  		b := r/3*3 + c/3
  		for d := range 9 {
  			bit := 1 << d
  			if (rows[r]|cols[c]|boxes[b])&bit != 0 {
  				continue
  			}
  			rows[r] |= bit
  			cols[c] |= bit
  			boxes[b] |= bit
  			board[r][c] = byte('1' + d)
  			if solve(n + 1) {
  				return true
  			}
  			rows[r] &^= bit
  			cols[c] &^= bit
  			boxes[b] &^= bit
  			board[r][c] = '.'
  		}
  		return false
  	}
  	solve(0)
  	return board
  }
  """,
  """
  class Solution {
      private final int[] rows = new int[9], cols = new int[9], boxes = new int[9];
      private final List<int[]> empty = new ArrayList<>();

      public char[][] solveSudoku(char[][] board) {
          for (int r = 0; r < 9; r++)
              for (int c = 0; c < 9; c++) {
                  if (board[r][c] == '.') { empty.add(new int[] {r, c}); continue; }
                  set(r, c, 1 << (board[r][c] - '1'));
              }
          solve(board, 0);
          return board;
      }

      private void set(int r, int c, int bit) {
          rows[r] ^= bit;
          cols[c] ^= bit;
          boxes[r / 3 * 3 + c / 3] ^= bit;
      }

      private boolean solve(char[][] board, int n) {
          if (n == empty.size()) return true;
          int r = empty.get(n)[0], c = empty.get(n)[1];
          for (int d = 0; d < 9; d++) {
              int bit = 1 << d;
              if (((rows[r] | cols[c] | boxes[r / 3 * 3 + c / 3]) & bit) != 0) continue;
              set(r, c, bit);
              board[r][c] = (char) ('1' + d);
              if (solve(board, n + 1)) return true;
              set(r, c, bit);
              board[r][c] = '.';
          }
          return false;
      }
  }
  """,
  ["Track used digits per row, column and box.", "Fill the most constrained cell first."], "Backtracking with constraint sets (bit masks in Go and Java). Choosing the cell with fewest options prunes sharply.", "Exponential in the worst case")
