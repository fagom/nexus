from problems_lib import P, fn

P("power-of-x", "Power of x", "medium", ["recursion", "math"],
  "Compute `x` raised to the power `n` (n may be negative) without using the built-in power function.",
  fn("myPow", [("x", "double"), ("n", "int")], "double"),
  [([2.0, 10], 1024.0), ([2.0, -2], 0.25)], [([1.5, 0],), ([3.0, 5],), ([1.0, 2147483647],), ([-2.0, 3],)],
  """
  class Solution:
      def myPow(self, x: float, n: int) -> float:
          if n < 0:
              x, n = 1 / x, -n
          out = 1.0
          while n:
              if n & 1:
                  out *= x
              x *= x
              n >>= 1
          return out
  """, """
  func myPow(x float64, n int) float64 {
  	if n < 0 {
  		x, n = 1/x, -n
  	}
  	out := 1.0
  	for ; n > 0; n >>= 1 {
  		if n&1 == 1 {
  			out *= x
  		}
  		x *= x
  	}
  	return out
  }
  """, """
  class Solution {
      public double myPow(double x, int n) {
          long e = n;
          if (e < 0) { x = 1 / x; e = -e; }
          double out = 1;
          for (; e > 0; e >>= 1) {
              if ((e & 1) == 1) out *= x;
              x *= x;
          }
          return out;
      }
  }
  """, ["Multiplying n times is too slow for large n.", "x^n = (x^(n/2))², with one extra x when n is odd."],
  "Exponentiation by squaring: walk the bits of n, squaring x each time and multiplying it in when the bit is set. Negate both for negative n, in a type wide enough to hold −(−2³¹).",
  "O(log n) time, O(1) space", compare="float")

P("sort-an-array", "Sort an Array", "medium", ["sorting"],
  "Sort an integer array in ascending order **without** the library sort, in O(n log n) time.",
  fn("sortArray", [("nums", "int[]")], "int[]"),
  [([[5, 2, 3, 1]], [1, 2, 3, 5]), ([[5, 1, 1, 2, 0, 0]], [0, 0, 1, 1, 2, 5])], [([[1]],), ([[-4, 0, 7, -4]],), ([[9, 8, 7, 6, 5, 4]],)],
  """
  class Solution:
      def sortArray(self, nums: List[int]) -> List[int]:
          if len(nums) <= 1:
              return nums
          m = len(nums) // 2
          l, r = self.sortArray(nums[:m]), self.sortArray(nums[m:])
          out, i, j = [], 0, 0
          while i < len(l) and j < len(r):
              if l[i] <= r[j]:
                  out.append(l[i]); i += 1
              else:
                  out.append(r[j]); j += 1
          return out + l[i:] + r[j:]
  """, """
  func sortArray(nums []int) []int {
  	if len(nums) <= 1 {
  		return nums
  	}
  	m := len(nums) / 2
  	l, r := sortArray(nums[:m]), sortArray(nums[m:])
  	out := make([]int, 0, len(nums))
  	i, j := 0, 0
  	for i < len(l) && j < len(r) {
  		if l[i] <= r[j] {
  			out = append(out, l[i])
  			i++
  		} else {
  			out = append(out, r[j])
  			j++
  		}
  	}
  	out = append(out, l[i:]...)
  	return append(out, r[j:]...)
  }
  """, """
  class Solution {
      public int[] sortArray(int[] nums) {
          if (nums.length <= 1) return nums;
          int m = nums.length / 2;
          int[] l = sortArray(java.util.Arrays.copyOfRange(nums, 0, m));
          int[] r = sortArray(java.util.Arrays.copyOfRange(nums, m, nums.length));
          int[] out = new int[nums.length];
          for (int i = 0, j = 0, k = 0; k < out.length; k++)
              out[k] = j >= r.length || (i < l.length && l[i] <= r[j]) ? l[i++] : r[j++];
          return out;
      }
  }
  """, ["Sorting two halves separately makes combining them easy."],
  "Merge sort: split, sort each half, merge with two pointers. It is stable and O(n log n) in the worst case. Quicksort with a random pivot or heapsort are also accepted.",
  "O(n log n) time, O(n) space")

P("sort-colors", "Sort Colors", "medium", ["two-pointers", "sorting"],
  "The array holds only 0, 1 and 2. Return it sorted. Aim for **one pass** and O(1) extra space.",
  fn("sortColors", [("nums", "int[]")], "void", output_param="nums"),
  [([[2, 0, 2, 1, 1, 0]], [0, 0, 1, 1, 2, 2]), ([[2, 0, 1]], [0, 1, 2])], [([[0]],), ([[2, 2, 1]],), ([[1, 2, 0, 0, 2, 1, 1]],)],
  """
  class Solution:
      def sortColors(self, nums: List[int]) -> None:
          lo, mid, hi = 0, 0, len(nums) - 1
          while mid <= hi:
              if nums[mid] == 0:
                  nums[lo], nums[mid] = nums[mid], nums[lo]
                  lo += 1; mid += 1
              elif nums[mid] == 2:
                  nums[mid], nums[hi] = nums[hi], nums[mid]
                  hi -= 1
              else:
                  mid += 1
  """, """
  func sortColors(nums []int) {
  	lo, mid, hi := 0, 0, len(nums)-1
  	for mid <= hi {
  		switch nums[mid] {
  		case 0:
  			nums[lo], nums[mid] = nums[mid], nums[lo]
  			lo++
  			mid++
  		case 2:
  			nums[mid], nums[hi] = nums[hi], nums[mid]
  			hi--
  		default:
  			mid++
  		}
  	}
  }
  """, """
  class Solution {
      public void sortColors(int[] nums) {
          int lo = 0, mid = 0, hi = nums.length - 1;
          while (mid <= hi) {
              if (nums[mid] == 0) { int t = nums[lo]; nums[lo++] = nums[mid]; nums[mid++] = t; }
              else if (nums[mid] == 2) { int t = nums[hi]; nums[hi--] = nums[mid]; nums[mid] = t; }
              else mid++;
          }
      }
  }
  """, ["Keep a region of 0s at the front and 2s at the back."],
  "Dutch national flag: `lo` ends the 0s, `hi` starts the 2s, `mid` scans. After swapping with `hi` don't advance `mid`, because the new value is unexamined.",
  "O(n) time, O(1) space")

P("subarray-sum-equals-k", "Subarray Sum Equals K", "medium", ["arrays", "hashing", "prefix-sum"],
  "Return how many **contiguous** subarrays of `nums` sum to exactly `k`. Values may be negative.",
  fn("subarraySum", [("nums", "int[]"), ("k", "int")], "int"),
  [([[1, 1, 1], 2], 2), ([[1, 2, 3], 3], 2)], [([[0, 0, 0], 0],), ([[-1, -1, 1], 0],), ([[3, 4, -2, 5, 2], 7],), ([[5], 1],)],
  """
  class Solution:
      def subarraySum(self, nums: List[int], k: int) -> int:
          seen, run, n = {0: 1}, 0, 0
          for x in nums:
              run += x
              n += seen.get(run - k, 0)
              seen[run] = seen.get(run, 0) + 1
          return n
  """, """
  func subarraySum(nums []int, k int) int {
  	seen := map[int]int{0: 1}
  	run, n := 0, 0
  	for _, x := range nums {
  		run += x
  		n += seen[run-k]
  		seen[run]++
  	}
  	return n
  }
  """, """
  class Solution {
      public int subarraySum(int[] nums, int k) {
          Map<Integer, Integer> seen = new HashMap<>();
          seen.put(0, 1);
          int run = 0, n = 0;
          for (int x : nums) {
              run += x;
              n += seen.getOrDefault(run - k, 0);
              seen.merge(run, 1, Integer::sum);
          }
          return n;
      }
  }
  """, ["A sliding window fails with negative numbers. Why?", "A subarray sum is the difference of two prefix sums."],
  "Count earlier prefixes equal to `running − k` in a hash map, seeded with the empty prefix.", "O(n) time, O(n) space")

P("range-sum-query", "Range Sum Query", "easy", ["arrays", "prefix-sum", "design"],
  """
  Design `NumArray(nums)` with `sumRange(left, right)`, which returns the sum of `nums[left..right]` (inclusive).
  It will be called many times, so each call should be O(1).
  """,
  {"class": "NumArray", "constructor": [{"name": "nums", "type": "int[]"}],
   "methods": [{"name": "sumRange", "params": [{"name": "left", "type": "int"}, {"name": "right", "type": "int"}], "returns": "int"}]},
  [((["NumArray", "sumRange", "sumRange", "sumRange"], [[[-2, 0, 3, -5, 2, -1]], [0, 2], [2, 5], [0, 5]]), [None, 1, -1, -3])],
  [((["NumArray", "sumRange", "sumRange"], [[[5]], [0, 0], [0, 0]]),),
   ((["NumArray", "sumRange", "sumRange", "sumRange"], [[[1, 2, 3, 4]], [1, 3], [0, 0], [3, 3]]),)],
  """
  class NumArray:
      def __init__(self, nums: List[int]):
          self.pre = [0]
          for x in nums:
              self.pre.append(self.pre[-1] + x)

      def sumRange(self, left: int, right: int) -> int:
          return self.pre[right + 1] - self.pre[left]
  """, """
  type NumArray struct{ pre []int }

  func Constructor(nums []int) NumArray {
  	pre := []int{0}
  	for _, x := range nums {
  		pre = append(pre, pre[len(pre)-1]+x)
  	}
  	return NumArray{pre}
  }

  func (a *NumArray) SumRange(left int, right int) int { return a.pre[right+1] - a.pre[left] }
  """, """
  class NumArray {
      private final int[] pre;
      public NumArray(int[] nums) {
          pre = new int[nums.length + 1];
          for (int i = 0; i < nums.length; i++) pre[i + 1] = pre[i] + nums[i];
      }
      public int sumRange(int left, int right) { return pre[right + 1] - pre[left]; }
  }
  """, ["Do the work once, in the constructor."], "Store prefix sums with a leading zero; each query is one subtraction.",
  "O(n) to build, O(1) per query")

P("happy-number", "Happy Number", "easy", ["math", "fast-slow"],
  "Repeatedly replace `n` with the sum of the squares of its digits. It is **happy** if this reaches 1; otherwise it loops forever. Return whether `n` is happy.",
  fn("isHappy", [("n", "int")], "bool"),
  [([19], True), ([2], False)], [([1],), ([7],), ([4],), ([100],)],
  """
  class Solution:
      def isHappy(self, n: int) -> bool:
          seen = set()
          while n != 1 and n not in seen:
              seen.add(n)
              n = sum(int(d) ** 2 for d in str(n))
          return n == 1
  """, """
  func next(n int) int {
  	s := 0
  	for ; n > 0; n /= 10 {
  		s += (n % 10) * (n % 10)
  	}
  	return s
  }

  func isHappy(n int) bool {
  	slow, fast := n, next(n)
  	for fast != 1 && slow != fast {
  		slow, fast = next(slow), next(next(fast))
  	}
  	return fast == 1
  }
  """, """
  class Solution {
      private int next(int n) {
          int s = 0;
          for (; n > 0; n /= 10) s += (n % 10) * (n % 10);
          return s;
      }
      public boolean isHappy(int n) {
          int slow = n, fast = next(n);
          while (fast != 1 && slow != fast) { slow = next(slow); fast = next(next(fast)); }
          return fast == 1;
      }
  }
  """, ["The sequence either hits 1 or repeats.", "That is cycle detection: can you do it without a set?"],
  "Treat the sequence as a linked list and use Floyd's fast and slow pointers, or remember seen values in a set.",
  "O(log n) time, O(1) space")

P("find-duplicate-number", "Find the Duplicate Number", "medium", ["arrays", "fast-slow"],
  "`nums` has n+1 integers between 1 and n, with exactly one value repeated (possibly many times). Find it **without modifying** the array and with O(1) extra space.",
  fn("findDuplicate", [("nums", "int[]")], "int"),
  [([[1, 3, 4, 2, 2]], 2), ([[3, 1, 3, 4, 2]], 3)], [([[1, 1]],), ([[2, 2, 2, 2, 2]],), ([[5, 4, 1, 2, 3, 5]],)],
  """
  class Solution:
      def findDuplicate(self, nums: List[int]) -> int:
          slow = fast = 0
          while True:
              slow, fast = nums[slow], nums[nums[fast]]
              if slow == fast:
                  break
          p = 0
          while p != slow:
              p, slow = nums[p], nums[slow]
          return p
  """, """
  func findDuplicate(nums []int) int {
  	slow, fast := 0, 0
  	for {
  		slow, fast = nums[slow], nums[nums[fast]]
  		if slow == fast {
  			break
  		}
  	}
  	p := 0
  	for p != slow {
  		p, slow = nums[p], nums[slow]
  	}
  	return p
  }
  """, """
  class Solution {
      public int findDuplicate(int[] nums) {
          int slow = 0, fast = 0;
          do { slow = nums[slow]; fast = nums[nums[fast]]; } while (slow != fast);
          int p = 0;
          while (p != slow) { p = nums[p]; slow = nums[slow]; }
          return p;
      }
  }
  """, ["Read each value as a pointer to another index.", "Two indices point at the duplicate, so there is a cycle."],
  "The array is an implicit linked list starting at index 0. The duplicate is the entry of its cycle: find a meeting point with fast and slow, then walk from the start and the meeting point together.",
  "O(n) time, O(1) space")

P("next-greater-element", "Next Greater Element", "easy", ["stack", "monotonic"],
  "For each element, return the first **strictly greater** element to its right, or -1 if there is none.",
  fn("nextGreater", [("nums", "int[]")], "int[]"),
  [([[2, 1, 2, 4, 3]], [4, 2, 4, -1, -1]), ([[5, 4, 3]], [-1, -1, -1])], [([[1, 2, 3]],), ([[7]],), ([[3, 3, 3, 4]],)],
  """
  class Solution:
      def nextGreater(self, nums: List[int]) -> List[int]:
          out, st = [-1] * len(nums), []
          for i, x in enumerate(nums):
              while st and nums[st[-1]] < x:
                  out[st.pop()] = x
              st.append(i)
          return out
  """, """
  func nextGreater(nums []int) []int {
  	out := make([]int, len(nums))
  	var st []int
  	for i, x := range nums {
  		out[i] = -1
  		for len(st) > 0 && nums[st[len(st)-1]] < x {
  			out[st[len(st)-1]] = x
  			st = st[:len(st)-1]
  		}
  		st = append(st, i)
  	}
  	return out
  }
  """, """
  class Solution {
      public int[] nextGreater(int[] nums) {
          int[] out = new int[nums.length];
          Arrays.fill(out, -1);
          Deque<Integer> st = new ArrayDeque<>();
          for (int i = 0; i < nums.length; i++) {
              while (!st.isEmpty() && nums[st.peek()] < nums[i]) out[st.pop()] = nums[i];
              st.push(i);
          }
          return out;
      }
  }
  """, ["Which earlier elements are still waiting for an answer?"],
  "A decreasing stack of indices: each new value answers every smaller one on top.", "O(n) time, O(n) space")

P("queue-using-stacks", "Queue from Two Stacks", "easy", ["stack", "queue", "design"],
  "Implement a FIFO queue using only stack operations: `push(x)`, `pop()`, `peek()` and `empty()`. `pop` and `peek` are only called on a non-empty queue.",
  {"class": "MyQueue", "constructor": [],
   "methods": [{"name": "push", "params": [{"name": "x", "type": "int"}], "returns": "void"},
               {"name": "pop", "params": [], "returns": "int"}, {"name": "peek", "params": [], "returns": "int"},
               {"name": "empty", "params": [], "returns": "bool"}]},
  [((["MyQueue", "push", "push", "peek", "pop", "empty"], [[], [1], [2], [], [], []]), [None, None, None, 1, 1, False])],
  [((["MyQueue", "empty", "push", "pop", "empty"], [[], [], [5], [], []]),),
   ((["MyQueue", "push", "push", "pop", "push", "pop", "pop"], [[], [1], [2], [], [3], [], []]),)],
  """
  class MyQueue:
      def __init__(self):
          self.a, self.b = [], []

      def push(self, x: int) -> None:
          self.a.append(x)

      def pop(self) -> int:
          self.peek()
          return self.b.pop()

      def peek(self) -> int:
          if not self.b:
              while self.a:
                  self.b.append(self.a.pop())
          return self.b[-1]

      def empty(self) -> bool:
          return not self.a and not self.b
  """, """
  type MyQueue struct{ a, b []int }

  func Constructor() MyQueue { return MyQueue{} }

  func (q *MyQueue) Push(x int) { q.a = append(q.a, x) }

  func (q *MyQueue) Peek() int {
  	if len(q.b) == 0 {
  		for len(q.a) > 0 {
  			q.b = append(q.b, q.a[len(q.a)-1])
  			q.a = q.a[:len(q.a)-1]
  		}
  	}
  	return q.b[len(q.b)-1]
  }

  func (q *MyQueue) Pop() int {
  	v := q.Peek()
  	q.b = q.b[:len(q.b)-1]
  	return v
  }

  func (q *MyQueue) Empty() bool { return len(q.a) == 0 && len(q.b) == 0 }
  """, """
  class MyQueue {
      private final Deque<Integer> a = new ArrayDeque<>(), b = new ArrayDeque<>();
      public MyQueue() {}
      public void push(int x) { a.push(x); }
      public int peek() {
          if (b.isEmpty()) while (!a.isEmpty()) b.push(a.pop());
          return b.peek();
      }
      public int pop() { peek(); return b.pop(); }
      public boolean empty() { return a.isEmpty() && b.isEmpty(); }
  }
  """, ["Moving everything from one stack to another reverses the order."],
  "Push onto the input stack. Serve from the output stack, refilling it only when it is empty, so each element moves once: amortised O(1).",
  "Amortised O(1) per operation")

P("number-of-provinces", "Number of Provinces", "medium", ["graphs", "union-find"],
  "`isConnected[i][j] = 1` means cities i and j are directly linked. A province is a group of cities connected directly or indirectly. Return the number of provinces.",
  fn("findCircleNum", [("isConnected", "int[][]")], "int"),
  [([[[1, 1, 0], [1, 1, 0], [0, 0, 1]]], 2), ([[[1, 0, 0], [0, 1, 0], [0, 0, 1]]], 3)],
  [([[[1]]],), ([[[1, 0, 0, 1], [0, 1, 1, 0], [0, 1, 1, 1], [1, 0, 1, 1]]],), ([[[1, 1, 1], [1, 1, 1], [1, 1, 1]]],)],
  """
  class Solution:
      def findCircleNum(self, isConnected: List[List[int]]) -> int:
          p = list(range(len(isConnected)))
          def find(x):
              while p[x] != x:
                  p[x] = p[p[x]]
                  x = p[x]
              return x
          groups = len(p)
          for i, row in enumerate(isConnected):
              for j, v in enumerate(row):
                  if v and find(i) != find(j):
                      p[find(i)] = find(j)
                      groups -= 1
          return groups
  """, """
  func findCircleNum(isConnected [][]int) int {
  	p := make([]int, len(isConnected))
  	for i := range p {
  		p[i] = i
  	}
  	var find func(int) int
  	find = func(x int) int {
  		if p[x] != x {
  			p[x] = find(p[x])
  		}
  		return p[x]
  	}
  	groups := len(p)
  	for i, row := range isConnected {
  		for j, v := range row {
  			if v == 1 && find(i) != find(j) {
  				p[find(i)] = find(j)
  				groups--
  			}
  		}
  	}
  	return groups
  }
  """, """
  class Solution {
      private int[] p;
      private int find(int x) { return p[x] == x ? x : (p[x] = find(p[x])); }
      public int findCircleNum(int[][] isConnected) {
          int n = isConnected.length, groups = n;
          p = new int[n];
          for (int i = 0; i < n; i++) p[i] = i;
          for (int i = 0; i < n; i++)
              for (int j = 0; j < n; j++)
                  if (isConnected[i][j] == 1 && find(i) != find(j)) { p[find(i)] = find(j); groups--; }
          return groups;
      }
  }
  """, ["Count connected components."], "Union every linked pair and count the remaining roots; DFS from each unvisited city works equally well.",
  "O(n²) time, O(n) space")

P("course-schedule-ii", "Course Order", "medium", ["graphs", "topological-sort"],
  "There are `n` courses numbered 0..n-1. `[a, b]` in `prerequisites` means b must be taken before a. Return the **lexicographically smallest** valid order, or an empty list if there is none.",
  fn("findOrder", [("n", "int"), ("prerequisites", "int[][]")], "int[]"),
  [([2, [[1, 0]]], [0, 1]), ([4, [[1, 0], [2, 0], [3, 1], [3, 2]]], [0, 1, 2, 3])],
  [([2, [[0, 1], [1, 0]]],), ([1, []],), ([4, [[0, 3], [1, 3]]],), ([5, [[1, 4], [2, 1], [3, 2]]],)],
  """
  class Solution:
      def findOrder(self, n: int, prerequisites: List[List[int]]) -> List[int]:
          g, indeg = [[] for _ in range(n)], [0] * n
          for a, b in prerequisites:
              g[b].append(a)
              indeg[a] += 1
          h = [i for i in range(n) if not indeg[i]]
          heapq.heapify(h)
          out = []
          while h:
              u = heapq.heappop(h)
              out.append(u)
              for v in g[u]:
                  indeg[v] -= 1
                  if not indeg[v]:
                      heapq.heappush(h, v)
          return out if len(out) == n else []
  """, """
  func findOrder(n int, prerequisites [][]int) []int {
  	g, indeg := make([][]int, n), make([]int, n)
  	for _, p := range prerequisites {
  		g[p[1]] = append(g[p[1]], p[0])
  		indeg[p[0]]++
  	}
  	done := make([]bool, n)
  	out := []int{}
  	for len(out) < n {
  		u := -1
  		for i := 0; i < n; i++ {
  			if !done[i] && indeg[i] == 0 {
  				u = i
  				break
  			}
  		}
  		if u < 0 {
  			return []int{}
  		}
  		done[u] = true
  		out = append(out, u)
  		for _, v := range g[u] {
  			indeg[v]--
  		}
  	}
  	return out
  }
  """, """
  class Solution {
      public int[] findOrder(int n, int[][] prerequisites) {
          List<List<Integer>> g = new ArrayList<>();
          for (int i = 0; i < n; i++) g.add(new ArrayList<>());
          int[] indeg = new int[n];
          for (int[] p : prerequisites) { g.get(p[1]).add(p[0]); indeg[p[0]]++; }
          var q = new PriorityQueue<Integer>();
          for (int i = 0; i < n; i++) if (indeg[i] == 0) q.add(i);
          int[] out = new int[n];
          int k = 0;
          while (!q.isEmpty()) {
              int u = q.poll();
              out[k++] = u;
              for (int v : g.get(u)) if (--indeg[v] == 0) q.add(v);
          }
          return k == n ? out : new int[0];
      }
  }
  """, ["Which courses can you take right now?", "To get the smallest order, always take the smallest available course."],
  "Kahn's algorithm with a min-heap as the ready set. If fewer than n courses come out, there is a cycle.", "O((V+E) log V) time")

P("path-min-effort", "Path With Minimum Effort", "medium", ["graphs", "dijkstra", "binary-search"],
  "Move through a grid of heights from the top-left to the bottom-right, up, down, left or right. A route's **effort** is the largest height difference between consecutive cells. Return the minimum effort.",
  fn("minimumEffortPath", [("heights", "int[][]")], "int"),
  [([[[1, 2, 2], [3, 8, 2], [5, 3, 5]]], 2), ([[[1, 2, 3], [3, 8, 4], [5, 3, 5]]], 1)],
  [([[[7]]],), ([[[1, 10, 6, 7, 9, 10, 4, 9]]],), ([[[1, 2, 1, 1, 1], [1, 2, 1, 2, 1], [1, 1, 1, 2, 1]]],)],
  """
  class Solution:
      def minimumEffortPath(self, heights: List[List[int]]) -> int:
          R, C = len(heights), len(heights[0])
          best = {(0, 0): 0}
          h = [(0, 0, 0)]
          while h:
              d, r, c = heapq.heappop(h)
              if (r, c) == (R - 1, C - 1):
                  return d
              for y, x in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                  if 0 <= y < R and 0 <= x < C:
                      nd = max(d, abs(heights[y][x] - heights[r][c]))
                      if nd < best.get((y, x), 10**9):
                          best[(y, x)] = nd
                          heapq.heappush(h, (nd, y, x))
          return 0
  """, """
  func minimumEffortPath(heights [][]int) int {
  	R, C := len(heights), len(heights[0])
  	abs := func(x int) int {
  		if x < 0 {
  			return -x
  		}
  		return x
  	}
  	ok := func(k int) bool {
  		seen := make([]bool, R*C)
  		seen[0] = true
  		st := []int{0}
  		for len(st) > 0 {
  			u := st[len(st)-1]
  			st = st[:len(st)-1]
  			r, c := u/C, u%C
  			for _, d := range [][2]int{{1, 0}, {-1, 0}, {0, 1}, {0, -1}} {
  				y, x := r+d[0], c+d[1]
  				if y >= 0 && y < R && x >= 0 && x < C && !seen[y*C+x] && abs(heights[y][x]-heights[r][c]) <= k {
  					seen[y*C+x] = true
  					st = append(st, y*C+x)
  				}
  			}
  		}
  		return seen[R*C-1]
  	}
  	lo, hi := 0, 1000000
  	for lo < hi {
  		m := (lo + hi) / 2
  		if ok(m) {
  			hi = m
  		} else {
  			lo = m + 1
  		}
  	}
  	return lo
  }
  """, """
  class Solution {
      public int minimumEffortPath(int[][] heights) {
          int R = heights.length, C = heights[0].length;
          int[][] best = new int[R][C];
          for (int[] row : best) Arrays.fill(row, Integer.MAX_VALUE);
          best[0][0] = 0;
          var h = new PriorityQueue<int[]>((a, b) -> a[0] - b[0]);
          h.add(new int[]{0, 0, 0});
          int[][] dirs = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
          while (!h.isEmpty()) {
              int[] t = h.poll();
              if (t[1] == R - 1 && t[2] == C - 1) return t[0];
              for (int[] d : dirs) {
                  int y = t[1] + d[0], x = t[2] + d[1];
                  if (y < 0 || y >= R || x < 0 || x >= C) continue;
                  int nd = Math.max(t[0], Math.abs(heights[y][x] - heights[t[1]][t[2]]));
                  if (nd < best[y][x]) { best[y][x] = nd; h.add(new int[]{nd, y, x}); }
              }
          }
          return 0;
      }
  }
  """, ["The cost of a path is a maximum, not a sum.", "Dijkstra still works; so does binary searching the allowed step."],
  "Dijkstra where a path's distance is its largest step. Alternatively binary search the effort and check reachability.",
  "O(RC log RC) time")

P("cheapest-flights", "Cheapest Flight With K Stops", "medium", ["graphs", "dp", "shortest-path"],
  "`flights[i] = [from, to, price]`. Return the cheapest price from `src` to `dst` using **at most k stops**, or -1.",
  fn("findCheapestPrice", [("n", "int"), ("flights", "int[][]"), ("src", "int"), ("dst", "int"), ("k", "int")], "int"),
  [([4, [[0, 1, 100], [1, 2, 100], [2, 0, 100], [1, 3, 600], [2, 3, 200]], 0, 3, 1], 700),
   ([3, [[0, 1, 100], [1, 2, 100], [0, 2, 500]], 0, 2, 1], 200)],
  [([3, [[0, 1, 100], [1, 2, 100], [0, 2, 500]], 0, 2, 0],), ([2, [], 0, 1, 1],), ([4, [[0, 1, 1], [1, 2, 1], [2, 3, 1], [0, 3, 10]], 0, 3, 2],)],
  """
  class Solution:
      def findCheapestPrice(self, n: int, flights: List[List[int]], src: int, dst: int, k: int) -> int:
          dist = [10**9] * n
          dist[src] = 0
          for _ in range(k + 1):
              nxt = dist[:]
              for u, v, w in flights:
                  nxt[v] = min(nxt[v], dist[u] + w)
              dist = nxt
          return dist[dst] if dist[dst] < 10**9 else -1
  """, """
  func findCheapestPrice(n int, flights [][]int, src int, dst int, k int) int {
  	const inf = 1000000000
  	dist := make([]int, n)
  	for i := range dist {
  		dist[i] = inf
  	}
  	dist[src] = 0
  	for i := 0; i <= k; i++ {
  		nxt := append([]int{}, dist...)
  		for _, f := range flights {
  			nxt[f[1]] = min(nxt[f[1]], dist[f[0]]+f[2])
  		}
  		dist = nxt
  	}
  	if dist[dst] >= inf {
  		return -1
  	}
  	return dist[dst]
  }
  """, """
  class Solution {
      public int findCheapestPrice(int n, int[][] flights, int src, int dst, int k) {
          int inf = 1_000_000_000;
          int[] dist = new int[n];
          Arrays.fill(dist, inf);
          dist[src] = 0;
          for (int i = 0; i <= k; i++) {
              int[] next = dist.clone();
              for (int[] f : flights) next[f[1]] = Math.min(next[f[1]], dist[f[0]] + f[2]);
              dist = next;
          }
          return dist[dst] >= inf ? -1 : dist[dst];
      }
  }
  """, ["Plain Dijkstra ignores the stop limit.", "Relax all edges k+1 times."],
  "Bellman-Ford limited to k+1 rounds. Each round relaxes from the **previous** round's distances, so a path grows by at most one edge per round.",
  "O(k·E) time, O(n) space")
