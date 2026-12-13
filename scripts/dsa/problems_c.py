"""More medium and hard practice: windows, matrices, stacks, binary search on the answer, lists and trees."""
from problems_lib import P, fn

P("max-consecutive-ones-iii", "Longest Run of Ones with K Flips", "medium", ["sliding-window", "arrays"],
  "Given a binary array `nums` and `k`, return the length of the longest run of 1s you can get by flipping at most `k` zeros.",
  fn("longestOnes", [("nums", "int[]"), ("k", "int")], "int"),
  [([[1,1,0,0,1,1,1,0], 1], 4), ([[0,0,1,1,0,1], 2], 5)], [([[0,0,0], 0],), ([[1,1,1], 2],), ([[0,1,0,1,1,0,1,1,1,0,0,1], 3],)],
  """
  class Solution:
      def longestOnes(self, nums, k):
          left = zeros = best = 0
          for right, x in enumerate(nums):
              zeros += x == 0
              while zeros > k:
                  zeros -= nums[left] == 0
                  left += 1
              best = max(best, right - left + 1)
          return best
  """,
  """
  func longestOnes(nums []int, k int) int {
  	left, zeros, best := 0, 0, 0
  	for right, x := range nums {
  		if x == 0 {
  			zeros++
  		}
  		for zeros > k {
  			if nums[left] == 0 {
  				zeros--
  			}
  			left++
  		}
  		best = max(best, right-left+1)
  	}
  	return best
  }
  """,
  """
  class Solution {
      public int longestOnes(int[] nums, int k) {
          int left = 0, zeros = 0, best = 0;
          for (int right = 0; right < nums.length; right++) {
              if (nums[right] == 0) zeros++;
              while (zeros > k) if (nums[left++] == 0) zeros--;
              best = Math.max(best, right - left + 1);
          }
          return best;
      }
  }
  """,
  ["Reframe: the longest window containing at most k zeros."], "A window that grows to the right and shrinks only while it holds too many zeros.", "O(n) time, O(1) space")

P("subarray-product-less-than-k", "Subarrays with Product Below K", "medium", ["sliding-window", "arrays"],
  "Count the contiguous subarrays of positive integers `nums` whose product is strictly less than `k`.",
  fn("countSubarrays", [("nums", "int[]"), ("k", "int")], "int"),
  [([[10,5,2,6], 100], 8), ([[1,2,3], 0], 0)], [([[1,1,1], 2],), ([[100,200], 50],), ([[2,3,4,1,1,5,2], 25],)],
  """
  class Solution:
      def countSubarrays(self, nums, k):
          if k <= 1:
              return 0
          product, left, count = 1, 0, 0
          for right, x in enumerate(nums):
              product *= x
              while product >= k:
                  product //= nums[left]
                  left += 1
              count += right - left + 1
          return count
  """,
  """
  func countSubarrays(nums []int, k int) int {
  	if k <= 1 {
  		return 0
  	}
  	product, left, count := 1, 0, 0
  	for right, x := range nums {
  		product *= x
  		for product >= k {
  			product /= nums[left]
  			left++
  		}
  		count += right - left + 1
  	}
  	return count
  }
  """,
  """
  class Solution {
      public int countSubarrays(int[] nums, int k) {
          if (k <= 1) return 0;
          long product = 1;
          int left = 0, count = 0;
          for (int right = 0; right < nums.length; right++) {
              product *= nums[right];
              while (product >= k) product /= nums[left++];
              count += right - left + 1;
          }
          return count;
      }
  }
  """,
  ["How many valid subarrays end at `right`?"], "Every start between left and right is valid, so add the window length each step. Works because all values are positive.", "O(n) time, O(1) space")

P("minimum-size-subarray-sum", "Shortest Subarray Reaching a Sum", "medium", ["sliding-window", "arrays"],
  "Given positive integers `nums` and `target`, return the length of the shortest subarray with sum at least `target`, or 0.",
  fn("minLength", [("target", "int"), ("nums", "int[]")], "int"),
  [([7, [2,3,1,2,4,3]], 2), ([11, [1,1,1,1]], 0)], [([4, [1,4,4]],), ([15, [1,2,3,4,5]],), ([1, [5]],)],
  """
  class Solution:
      def minLength(self, target, nums):
          total, left, best = 0, 0, len(nums) + 1
          for right, x in enumerate(nums):
              total += x
              while total >= target:
                  best = min(best, right - left + 1)
                  total -= nums[left]
                  left += 1
          return best if best <= len(nums) else 0
  """,
  """
  func minLength(target int, nums []int) int {
  	total, left, best := 0, 0, len(nums)+1
  	for right, x := range nums {
  		total += x
  		for total >= target {
  			best = min(best, right-left+1)
  			total -= nums[left]
  			left++
  		}
  	}
  	if best > len(nums) {
  		return 0
  	}
  	return best
  }
  """,
  """
  class Solution {
      public int minLength(int target, int[] nums) {
          int total = 0, left = 0, best = nums.length + 1;
          for (int right = 0; right < nums.length; right++) {
              total += nums[right];
              while (total >= target) {
                  best = Math.min(best, right - left + 1);
                  total -= nums[left++];
              }
          }
          return best > nums.length ? 0 : best;
      }
  }
  """,
  ["Shrink while the window still qualifies."], "The mirror of the usual window: shrink while valid and record the length.", "O(n) time, O(1) space")

P("rotate-image", "Rotate Matrix 90°", "medium", ["matrix", "arrays"],
  "Return the square matrix rotated 90 degrees clockwise. Aim to do it in place.",
  fn("rotate", [("matrix", "int[][]")], "int[][]"),
  [([[[1,2],[3,4]]], [[3,1],[4,2]]), ([[[1,2,3],[4,5,6],[7,8,9]]], [[7,4,1],[8,5,2],[9,6,3]])], [([[[5]]],), ([[[1,2,3,4],[5,6,7,8],[9,10,11,12],[13,14,15,16]]],)],
  """
  class Solution:
      def rotate(self, matrix):
          matrix.reverse()
          for i in range(len(matrix)):
              for j in range(i):
                  matrix[i][j], matrix[j][i] = matrix[j][i], matrix[i][j]
          return matrix
  """,
  """
  func rotate(matrix [][]int) [][]int {
  	n := len(matrix)
  	for i, j := 0, n-1; i < j; i, j = i+1, j-1 {
  		matrix[i], matrix[j] = matrix[j], matrix[i]
  	}
  	for i := range n {
  		for j := range i {
  			matrix[i][j], matrix[j][i] = matrix[j][i], matrix[i][j]
  		}
  	}
  	return matrix
  }
  """,
  """
  class Solution {
      public int[][] rotate(int[][] matrix) {
          int n = matrix.length;
          for (int i = 0, j = n - 1; i < j; i++, j--) { int[] t = matrix[i]; matrix[i] = matrix[j]; matrix[j] = t; }
          for (int i = 0; i < n; i++)
              for (int j = 0; j < i; j++) { int t = matrix[i][j]; matrix[i][j] = matrix[j][i]; matrix[j][i] = t; }
          return matrix;
      }
  }
  """,
  ["A rotation is two reflections."], "Reverse the rows, then transpose.", "O(n²) time, O(1) space")

P("spiral-matrix", "Spiral Order", "medium", ["matrix"],
  "Return all elements of the matrix in clockwise spiral order, starting at the top left.",
  fn("spiralOrder", [("matrix", "int[][]")], "int[]"),
  [([[[1,2,3],[4,5,6],[7,8,9]]], [1,2,3,6,9,8,7,4,5]), ([[[1,2,3,4],[5,6,7,8]]], [1,2,3,4,8,7,6,5])], [([[[1],[2],[3]]],), ([[[1,2,3]]],), ([[[1,2],[3,4],[5,6],[7,8]]],)],
  """
  class Solution:
      def spiralOrder(self, matrix):
          out = []
          while matrix:
              out += matrix.pop(0)
              matrix = [list(r) for r in zip(*matrix)][::-1]
          return out
  """,
  """
  func spiralOrder(m [][]int) []int {
  	out := []int{}
  	top, bottom, left, right := 0, len(m)-1, 0, len(m[0])-1
  	for top <= bottom && left <= right {
  		for j := left; j <= right; j++ {
  			out = append(out, m[top][j])
  		}
  		top++
  		for i := top; i <= bottom; i++ {
  			out = append(out, m[i][right])
  		}
  		right--
  		if top <= bottom {
  			for j := right; j >= left; j-- {
  				out = append(out, m[bottom][j])
  			}
  			bottom--
  		}
  		if left <= right {
  			for i := bottom; i >= top; i-- {
  				out = append(out, m[i][left])
  			}
  			left++
  		}
  	}
  	return out
  }
  """,
  """
  class Solution {
      public int[] spiralOrder(int[][] m) {
          int top = 0, bottom = m.length - 1, left = 0, right = m[0].length - 1, k = 0;
          int[] out = new int[m.length * m[0].length];
          while (top <= bottom && left <= right) {
              for (int j = left; j <= right; j++) out[k++] = m[top][j];
              top++;
              for (int i = top; i <= bottom; i++) out[k++] = m[i][right];
              right--;
              if (top <= bottom) { for (int j = right; j >= left; j--) out[k++] = m[bottom][j]; bottom--; }
              if (left <= right) { for (int i = bottom; i >= top; i--) out[k++] = m[i][left]; left++; }
          }
          return out;
      }
  }
  """,
  ["Keep four boundaries and move them inward."], "Peel the outer ring and repeat. Guard the bottom row and left column so a single row is not read twice.", "O(mn)")

P("set-matrix-zeroes", "Zero Rows and Columns", "medium", ["matrix"],
  "If a cell is 0, set its whole row and column to 0. Return the matrix. Can you use O(1) extra space?",
  fn("setZeroes", [("matrix", "int[][]")], "int[][]"),
  [([[[1,1,1],[1,0,1],[1,1,1]]], [[1,0,1],[0,0,0],[1,0,1]]), ([[[0,1],[1,1]]], [[0,0],[0,1]])], [([[[1,2,3],[4,5,6]]],), ([[[0]]],), ([[[1,0,3],[4,5,6],[7,8,0]]],)],
  """
  class Solution:
      def setZeroes(self, matrix):
          rows = {i for i, r in enumerate(matrix) if 0 in r}
          cols = {j for r in matrix for j, v in enumerate(r) if v == 0}
          return [[0 if i in rows or j in cols else v for j, v in enumerate(r)] for i, r in enumerate(matrix)]
  """,
  """
  func setZeroes(m [][]int) [][]int {
  	rows, cols := map[int]bool{}, map[int]bool{}
  	for i, r := range m {
  		for j, v := range r {
  			if v == 0 {
  				rows[i], cols[j] = true, true
  			}
  		}
  	}
  	for i, r := range m {
  		for j := range r {
  			if rows[i] || cols[j] {
  				m[i][j] = 0
  			}
  		}
  	}
  	return m
  }
  """,
  """
  class Solution {
      public int[][] setZeroes(int[][] m) {
          boolean[] rows = new boolean[m.length], cols = new boolean[m[0].length];
          for (int i = 0; i < m.length; i++)
              for (int j = 0; j < m[0].length; j++)
                  if (m[i][j] == 0) rows[i] = cols[j] = true;
          for (int i = 0; i < m.length; i++)
              for (int j = 0; j < m[0].length; j++)
                  if (rows[i] || cols[j]) m[i][j] = 0;
          return m;
      }
  }
  """,
  ["Record first, change second.", "The first row and column can hold the record."], "Two sets of indices; to reach O(1) space, store the marks in the first row and column and remember separately whether they had zeros.", "O(mn)")

P("first-missing-positive", "First Missing Positive", "hard", ["arrays", "hashing"],
  "Return the smallest positive integer not present in `nums`, in O(n) time and O(1) extra space.",
  fn("firstMissing", [("nums", "int[]")], "int"),
  [([[3,4,-1,1]], 2), ([[1,2,0]], 3)], [([[7,8,9]],), ([[]],), ([[1,1,1]],), ([[2,3,4,5,6,1]],)],
  """
  class Solution:
      def firstMissing(self, nums):
          n = len(nums)
          for i in range(n):
              while 1 <= nums[i] <= n and nums[nums[i] - 1] != nums[i]:
                  j = nums[i] - 1
                  nums[i], nums[j] = nums[j], nums[i]
          return next((i + 1 for i in range(n) if nums[i] != i + 1), n + 1)
  """,
  """
  func firstMissing(nums []int) int {
  	n := len(nums)
  	for i := range nums {
  		for nums[i] >= 1 && nums[i] <= n && nums[nums[i]-1] != nums[i] {
  			j := nums[i] - 1
  			nums[i], nums[j] = nums[j], nums[i]
  		}
  	}
  	for i, v := range nums {
  		if v != i+1 {
  			return i + 1
  		}
  	}
  	return n + 1
  }
  """,
  """
  class Solution {
      public int firstMissing(int[] nums) {
          int n = nums.length;
          for (int i = 0; i < n; i++)
              while (nums[i] >= 1 && nums[i] <= n && nums[nums[i] - 1] != nums[i]) {
                  int j = nums[i] - 1, t = nums[i];
                  nums[i] = nums[j];
                  nums[j] = t;
              }
          for (int i = 0; i < n; i++) if (nums[i] != i + 1) return i + 1;
          return n + 1;
      }
  }
  """,
  ["The answer lies between 1 and n+1.", "Put value v at index v−1."], "Cyclic placement: each swap puts one value in its final place, so the total work is linear.", "O(n) time, O(1) space")

P("longest-valid-parentheses", "Longest Valid Parentheses", "hard", ["stack", "dynamic-programming"],
  "Return the length of the longest well-formed parentheses substring of `s`.",
  fn("longestValid", [("s", "string")], "int"),
  [([")()())"], 4), (["(()"], 2)], [([""],), (["()(())"],), (["((((("],), (["()(()(()"],)],
  """
  class Solution:
      def longestValid(self, s):
          stack, best = [-1], 0
          for i, c in enumerate(s):
              if c == "(":
                  stack.append(i)
              else:
                  stack.pop()
                  if stack:
                      best = max(best, i - stack[-1])
                  else:
                      stack.append(i)
          return best
  """,
  """
  func longestValid(s string) int {
  	stack, best := []int{-1}, 0
  	for i, c := range s {
  		if c == '(' {
  			stack = append(stack, i)
  			continue
  		}
  		stack = stack[:len(stack)-1]
  		if len(stack) > 0 {
  			best = max(best, i-stack[len(stack)-1])
  		} else {
  			stack = append(stack, i)
  		}
  	}
  	return best
  }
  """,
  """
  class Solution {
      public int longestValid(String s) {
          Deque<Integer> stack = new ArrayDeque<>();
          stack.push(-1);
          int best = 0;
          for (int i = 0; i < s.length(); i++) {
              if (s.charAt(i) == '(') { stack.push(i); continue; }
              stack.pop();
              if (stack.isEmpty()) stack.push(i);
              else best = Math.max(best, i - stack.peek());
          }
          return best;
      }
  }
  """,
  ["Keep the index of the last unmatched position on the stack."], "The stack's bottom is the last position that cannot be part of a match, so each match's length is the distance to the new top.", "O(n)")

P("basic-calculator-ii", "Evaluate an Expression", "medium", ["stack", "strings"],
  "Evaluate an expression of non-negative integers with `+ - * /` and spaces, without parentheses. Division truncates toward zero.",
  fn("calculate", [("s", "string")], "int"),
  [(["3+2*2"], 7), ([" 3/2 "], 1)], [(["14-3/2"],), (["100"],), (["1-1-1"],), (["2*3*4+5/2-10"],)],
  """
  class Solution:
      def calculate(self, s):
          stack, num, op = [], 0, "+"
          for c in s + "+":
              if c.isdigit():
                  num = num * 10 + int(c)
              elif c != " ":
                  if op == "+":
                      stack.append(num)
                  elif op == "-":
                      stack.append(-num)
                  elif op == "*":
                      stack.append(stack.pop() * num)
                  else:
                      stack.append(int(stack.pop() / num))
                  num, op = 0, c
          return sum(stack)
  """,
  """
  func calculate(s string) int {
  	stack, num, op := []int{}, 0, byte('+')
  	s += "+"
  	for i := range len(s) {
  		c := s[i]
  		if c >= '0' && c <= '9' {
  			num = num*10 + int(c-'0')
  		} else if c != ' ' {
  			switch op {
  			case '+':
  				stack = append(stack, num)
  			case '-':
  				stack = append(stack, -num)
  			case '*':
  				stack[len(stack)-1] *= num
  			default:
  				stack[len(stack)-1] /= num
  			}
  			num, op = 0, c
  		}
  	}
  	total := 0
  	for _, v := range stack {
  		total += v
  	}
  	return total
  }
  """,
  """
  class Solution {
      public int calculate(String s) {
          Deque<Integer> stack = new ArrayDeque<>();
          int num = 0;
          char op = '+';
          for (char c : (s + "+").toCharArray()) {
              if (Character.isDigit(c)) num = num * 10 + (c - '0');
              else if (c != ' ') {
                  if (op == '+') stack.push(num);
                  else if (op == '-') stack.push(-num);
                  else if (op == '*') stack.push(stack.pop() * num);
                  else stack.push(stack.pop() / num);
                  num = 0;
                  op = c;
              }
          }
          return stack.stream().mapToInt(Integer::intValue).sum();
      }
  }
  """,
  ["Apply * and / at once; defer + and -."], "Push signed terms; multiplication and division rewrite the top. The answer is the sum.", "O(n)")

P("decode-string", "Decode Repeated String", "medium", ["stack", "strings"],
  "Decode strings like `3[a2[c]]` where `k[text]` repeats `text` k times.",
  fn("decodeString", [("s", "string")], "string"),
  [(["3[a]2[bc]"], "aaabcbc"), (["3[a2[c]]"], "accaccacc")], [(["abc"],), (["10[a]"],), (["2[ab3[c]]d"],)],
  """
  class Solution:
      def decodeString(self, s):
          stack, cur, num = [], "", 0
          for c in s:
              if c.isdigit():
                  num = num * 10 + int(c)
              elif c == "[":
                  stack.append((cur, num))
                  cur, num = "", 0
              elif c == "]":
                  prev, k = stack.pop()
                  cur = prev + cur * k
              else:
                  cur += c
          return cur
  """,
  """
  import "strings"

  func decodeString(s string) string {
  	type frame struct {
  		prev string
  		k    int
  	}
  	stack, cur, num := []frame{}, "", 0
  	for _, c := range s {
  		switch {
  		case c >= '0' && c <= '9':
  			num = num*10 + int(c-'0')
  		case c == '[':
  			stack = append(stack, frame{cur, num})
  			cur, num = "", 0
  		case c == ']':
  			f := stack[len(stack)-1]
  			stack = stack[:len(stack)-1]
  			cur = f.prev + strings.Repeat(cur, f.k)
  		default:
  			cur += string(c)
  		}
  	}
  	return cur
  }
  """,
  """
  class Solution {
      public String decodeString(String s) {
          Deque<String> prev = new ArrayDeque<>();
          Deque<Integer> counts = new ArrayDeque<>();
          String cur = "";
          int num = 0;
          for (char c : s.toCharArray()) {
              if (Character.isDigit(c)) num = num * 10 + (c - '0');
              else if (c == '[') { prev.push(cur); counts.push(num); cur = ""; num = 0; }
              else if (c == ']') cur = prev.pop() + cur.repeat(counts.pop());
              else cur += c;
          }
          return cur;
      }
  }
  """,
  ["Save what you had when a bracket opens."], "A stack of (text so far, repeat count) mirrors the nesting.", "O(output length)")

P("asteroid-collision", "Asteroid Collision", "medium", ["stack", "arrays"],
  "Positive asteroids move right, negative move left, all at the same speed. When two meet the smaller explodes; equal sizes both do. Return what remains.",
  fn("collide", [("asteroids", "int[]")], "int[]"),
  [([[5,10,-5]], [5,10]), ([[8,-8]], [])], [([[10,2,-5]],), ([[-2,-1,1,2]],), ([[1,2,3,-10,4]],)],
  """
  class Solution:
      def collide(self, asteroids):
          out = []
          for a in asteroids:
              while out and a < 0 < out[-1] and out[-1] < -a:
                  out.pop()
              if out and a < 0 < out[-1]:
                  if out[-1] == -a:
                      out.pop()
              else:
                  out.append(a)
          return out
  """,
  """
  func collide(asteroids []int) []int {
  	out := []int{}
  	for _, a := range asteroids {
  		for len(out) > 0 && a < 0 && out[len(out)-1] > 0 && out[len(out)-1] < -a {
  			out = out[:len(out)-1]
  		}
  		if len(out) > 0 && a < 0 && out[len(out)-1] > 0 {
  			if out[len(out)-1] == -a {
  				out = out[:len(out)-1]
  			}
  		} else {
  			out = append(out, a)
  		}
  	}
  	return out
  }
  """,
  """
  class Solution {
      public int[] collide(int[] asteroids) {
          int[] out = new int[asteroids.length];
          int n = 0;
          for (int a : asteroids) {
              while (n > 0 && a < 0 && out[n - 1] > 0 && out[n - 1] < -a) n--;
              if (n > 0 && a < 0 && out[n - 1] > 0) {
                  if (out[n - 1] == -a) n--;
              } else out[n++] = a;
          }
          return Arrays.copyOf(out, n);
      }
  }
  """,
  ["Only a right-mover followed by a left-mover collide."], "The stack holds survivors; a left-mover destroys smaller right-movers on top.", "O(n)")

P("capacity-to-ship-packages", "Ship Within D Days", "medium", ["binary-search"],
  "Packages `weights` must be shipped in order within `days` days. Return the smallest daily capacity that works.",
  fn("shipCapacity", [("weights", "int[]"), ("days", "int")], "int"),
  [([[1,2,3,4,5,6,7,8,9,10], 5], 15), ([[3,2,2,4,1,4], 3], 6)], [([[1,2,3,1,1], 4],), ([[10], 1],), ([[5,5,5,5], 4],)],
  """
  class Solution:
      def shipCapacity(self, weights, days):
          lo, hi = max(weights), sum(weights)
          while lo < hi:
              mid = (lo + hi) // 2
              used, load = 1, 0
              for w in weights:
                  if load + w > mid:
                      used, load = used + 1, 0
                  load += w
              if used <= days:
                  hi = mid
              else:
                  lo = mid + 1
          return lo
  """,
  """
  func shipCapacity(weights []int, days int) int {
  	lo, hi := 0, 0
  	for _, w := range weights {
  		lo, hi = max(lo, w), hi+w
  	}
  	for lo < hi {
  		mid, used, load := (lo+hi)/2, 1, 0
  		for _, w := range weights {
  			if load+w > mid {
  				used, load = used+1, 0
  			}
  			load += w
  		}
  		if used <= days {
  			hi = mid
  		} else {
  			lo = mid + 1
  		}
  	}
  	return lo
  }
  """,
  """
  class Solution {
      public int shipCapacity(int[] weights, int days) {
          int lo = 0, hi = 0;
          for (int w : weights) { lo = Math.max(lo, w); hi += w; }
          while (lo < hi) {
              int mid = (lo + hi) / 2, used = 1, load = 0;
              for (int w : weights) {
                  if (load + w > mid) { used++; load = 0; }
                  load += w;
              }
              if (used <= days) hi = mid;
              else lo = mid + 1;
          }
          return lo;
      }
  }
  """,
  ["If capacity c works, so does anything larger."], "Binary search the answer between the heaviest package and the total, checking each guess greedily.", "O(n log sum)")

P("split-array-largest-sum", "Split Array, Minimise the Largest Sum", "hard", ["binary-search", "dynamic-programming"],
  "Split `nums` (non-negative) into `k` non-empty contiguous parts so that the largest part sum is as small as possible; return it.",
  fn("splitArray", [("nums", "int[]"), ("k", "int")], "int"),
  [([[7,2,5,10,8], 2], 18), ([[1,2,3,4,5], 2], 9)], [([[1,4,4], 3],), ([[0,0,0], 2],), ([[10,1,1,1,1,10], 3],)],
  """
  class Solution:
      def splitArray(self, nums, k):
          lo, hi = max(nums), sum(nums)
          while lo < hi:
              mid = (lo + hi) // 2
              parts, total = 1, 0
              for x in nums:
                  if total + x > mid:
                      parts, total = parts + 1, 0
                  total += x
              if parts <= k:
                  hi = mid
              else:
                  lo = mid + 1
          return lo
  """,
  """
  func splitArray(nums []int, k int) int {
  	lo, hi := 0, 0
  	for _, x := range nums {
  		lo, hi = max(lo, x), hi+x
  	}
  	for lo < hi {
  		mid, parts, total := (lo+hi)/2, 1, 0
  		for _, x := range nums {
  			if total+x > mid {
  				parts, total = parts+1, 0
  			}
  			total += x
  		}
  		if parts <= k {
  			hi = mid
  		} else {
  			lo = mid + 1
  		}
  	}
  	return lo
  }
  """,
  """
  class Solution {
      public int splitArray(int[] nums, int k) {
          int lo = 0, hi = 0;
          for (int x : nums) { lo = Math.max(lo, x); hi += x; }
          while (lo < hi) {
              int mid = (lo + hi) / 2, parts = 1, total = 0;
              for (int x : nums) {
                  if (total + x > mid) { parts++; total = 0; }
                  total += x;
              }
              if (parts <= k) hi = mid;
              else lo = mid + 1;
          }
          return lo;
      }
  }
  """,
  ["Ask the reverse question: with a limit, how many parts are needed?"], "Fewer than k parts can always be split further without raising the maximum, so the greedy count is a monotone test.", "O(n log sum)")

P("single-element-sorted-array", "Single Element in a Sorted Array", "medium", ["binary-search"],
  "Every element of the sorted array appears twice except one. Find it in O(log n).",
  fn("singleElement", [("nums", "int[]")], "int"),
  [([[1,1,2,3,3,4,4,8,8]], 2), ([[3,3,7,7,10,11,11]], 10)], [([[1]],), ([[1,1,2]],), ([[0,1,1,2,2,3,3]],)],
  """
  class Solution:
      def singleElement(self, nums):
          lo, hi = 0, len(nums) - 1
          while lo < hi:
              mid = (lo + hi) // 2
              mid -= mid % 2
              if nums[mid] == nums[mid + 1]:
                  lo = mid + 2
              else:
                  hi = mid
          return nums[lo]
  """,
  """
  func singleElement(nums []int) int {
  	lo, hi := 0, len(nums)-1
  	for lo < hi {
  		mid := (lo + hi) / 2
  		mid -= mid % 2
  		if nums[mid] == nums[mid+1] {
  			lo = mid + 2
  		} else {
  			hi = mid
  		}
  	}
  	return nums[lo]
  }
  """,
  """
  class Solution {
      public int singleElement(int[] nums) {
          int lo = 0, hi = nums.length - 1;
          while (lo < hi) {
              int mid = (lo + hi) / 2;
              mid -= mid % 2;
              if (nums[mid] == nums[mid + 1]) lo = mid + 2;
              else hi = mid;
          }
          return nums[lo];
      }
  }
  """,
  ["Before the single element, pairs start at even indices."], "Align mid to an even index; whether its pair follows tells which side the break is on.", "O(log n)")

P("count-smaller-after-self", "Count Smaller Elements to the Right", "hard", ["binary-search", "divide-and-conquer"],
  "For each element, count how many elements to its right are strictly smaller.",
  fn("countSmaller", [("nums", "int[]")], "int[]"),
  [([[5,2,6,1]], [2,1,1,0]), ([[-1,-1]], [0,0])], [([[1]],), ([[3,2,1]],), ([[1,2,3]],), ([[5,5,1,5,0,2]],)],
  """
  class Solution:
      def countSmaller(self, nums):
          seen, out = [], []
          for x in reversed(nums):
              out.append(bisect.bisect_left(seen, x))
              bisect.insort(seen, x)
          return out[::-1]
  """,
  """
  func countSmaller(nums []int) []int {
  	out := make([]int, len(nums))
  	idx := make([]int, len(nums))
  	for i := range idx {
  		idx[i] = i
  	}
  	var sortRange func(a []int) []int
  	sortRange = func(a []int) []int {
  		if len(a) < 2 {
  			return a
  		}
  		l, r := sortRange(a[:len(a)/2]), sortRange(a[len(a)/2:])
  		m := make([]int, 0, len(a))
  		j := 0
  		for _, i := range l {
  			for j < len(r) && nums[r[j]] < nums[i] {
  				m = append(m, r[j])
  				j++
  			}
  			out[i] += j
  			m = append(m, i)
  		}
  		return append(m, r[j:]...)
  	}
  	sortRange(idx)
  	return out
  }
  """,
  """
  class Solution {
      private int[] nums, out;

      public int[] countSmaller(int[] a) {
          nums = a;
          out = new int[a.length];
          int[] idx = new int[a.length];
          for (int i = 0; i < a.length; i++) idx[i] = i;
          sort(idx);
          return out;
      }

      private int[] sort(int[] a) {
          if (a.length < 2) return a;
          int[] l = sort(Arrays.copyOfRange(a, 0, a.length / 2)), r = sort(Arrays.copyOfRange(a, a.length / 2, a.length));
          int[] m = new int[a.length];
          int j = 0, k = 0;
          for (int i : l) {
              while (j < r.length && nums[r[j]] < nums[i]) m[k++] = r[j++];
              out[i] += j;
              m[k++] = i;
          }
          while (j < r.length) m[k++] = r[j++];
          return m;
      }
  }
  """,
  ["Merge sort sees exactly the pairs that are out of order."], "During a merge, when a left element is placed, the right elements already placed are the smaller ones to its right. A Fenwick tree over ranks also works.", "O(n log n)")

P("reverse-nodes-k-group", "Reverse Nodes in Groups of K", "hard", ["linked-list"],
  "Reverse the list in groups of `k` nodes. A final group shorter than `k` stays as it is. Relink nodes rather than copying values.",
  fn("reverseKGroup", [("head", "ListNode"), ("k", "int")], "ListNode"),
  [([[1,2,3,4,5], 2], [2,1,4,3,5]), ([[1,2,3,4,5], 3], [3,2,1,4,5])], [([[1], 1],), ([[1,2,3,4], 4],), ([[1,2,3,4,5,6,7,8], 3],)],
  """
  class Solution:
      def reverseKGroup(self, head, k):
          node = head
          for _ in range(k):
              if not node:
                  return head
              node = node.next
          prev, cur = self.reverseKGroup(node, k), head
          for _ in range(k):
              cur.next, prev, cur = prev, cur, cur.next
          return prev
  """,
  """
  func reverseKGroup(head *ListNode, k int) *ListNode {
  	node := head
  	for range k {
  		if node == nil {
  			return head
  		}
  		node = node.Next
  	}
  	prev, cur := reverseKGroup(node, k), head
  	for range k {
  		next := cur.Next
  		cur.Next = prev
  		prev, cur = cur, next
  	}
  	return prev
  }
  """,
  """
  class Solution {
      public ListNode reverseKGroup(ListNode head, int k) {
          ListNode node = head;
          for (int i = 0; i < k; i++) {
              if (node == null) return head;
              node = node.next;
          }
          ListNode prev = reverseKGroup(node, k), cur = head;
          for (int i = 0; i < k; i++) {
              ListNode next = cur.next;
              cur.next = prev;
              prev = cur;
              cur = next;
          }
          return prev;
      }
  }
  """,
  ["First check that k nodes remain.", "Reverse the rest first, then hook this group onto it."], "Recursion is shortest; an iterative version with a dummy head gets O(1) space, which is worth writing if asked.", "O(n)")

P("merge-k-sorted-arrays", "Merge K Sorted Lists", "hard", ["heaps", "divide-and-conquer"],
  "Merge `lists`, each sorted ascending, into one sorted array.",
  fn("mergeK", [("lists", "list<list<int>>")], "list<int>"),
  [([[[1,4,5],[1,3,4],[2,6]]], [1,1,2,3,4,4,5,6]), ([[]], [])], [([[[]]],), ([[[5],[4],[3],[2],[1]]],), ([[[1,2,3],[],[0,9]]],)],
  """
  class Solution:
      def mergeK(self, lists):
          import heapq
          heap = [(a[0], i, 0) for i, a in enumerate(lists) if a]
          heapq.heapify(heap)
          out = []
          while heap:
              v, i, j = heapq.heappop(heap)
              out.append(v)
              if j + 1 < len(lists[i]):
                  heapq.heappush(heap, (lists[i][j + 1], i, j + 1))
          return out
  """,
  """
  func mergeK(lists [][]int) []int {
  	if len(lists) == 0 {
  		return []int{}
  	}
  	if len(lists) == 1 {
  		return append([]int{}, lists[0]...)
  	}
  	a, b := mergeK(lists[:len(lists)/2]), mergeK(lists[len(lists)/2:])
  	out := make([]int, 0, len(a)+len(b))
  	i, j := 0, 0
  	for i < len(a) && j < len(b) {
  		if a[i] <= b[j] {
  			out = append(out, a[i])
  			i++
  		} else {
  			out = append(out, b[j])
  			j++
  		}
  	}
  	return append(append(out, a[i:]...), b[j:]...)
  }
  """,
  """
  class Solution {
      public List<Integer> mergeK(List<List<Integer>> lists) {
          PriorityQueue<int[]> heap = new PriorityQueue<>((x, y) -> Integer.compare(x[0], y[0]));
          for (int i = 0; i < lists.size(); i++)
              if (!lists.get(i).isEmpty()) heap.add(new int[] {lists.get(i).get(0), i, 0});
          List<Integer> out = new ArrayList<>();
          while (!heap.isEmpty()) {
              int[] t = heap.poll();
              out.add(t[0]);
              List<Integer> from = lists.get(t[1]);
              if (t[2] + 1 < from.size()) heap.add(new int[] {from.get(t[2] + 1), t[1], t[2] + 1});
          }
          return out;
      }
  }
  """,
  ["Only the head of each list can be next."], "A heap of k heads, or pairwise merging in rounds. Both are O(n log k); the heap also works on streams.", "O(n log k)")

P("count-good-nodes", "Count Good Nodes in a Tree", "medium", ["trees"],
  "A node is good if no node on the path from the root to it has a larger value. Count the good nodes.",
  fn("goodNodes", [("root", "TreeNode")], "int"),
  [([[3,1,4,3,None,1,5]], 4), ([[3,3,None,4,2]], 3)], [([[1]],), ([[5,4,3,2,1]],), ([[1,2,3,4,5,6,7]],)],
  """
  class Solution:
      def goodNodes(self, root):
          def walk(node, high):
              if not node:
                  return 0
              top = max(high, node.val)
              return (node.val >= high) + walk(node.left, top) + walk(node.right, top)
          return walk(root, float("-inf"))
  """,
  """
  func goodNodes(root *TreeNode) int {
  	var walk func(n *TreeNode, high int) int
  	walk = func(n *TreeNode, high int) int {
  		if n == nil {
  			return 0
  		}
  		c := 0
  		if n.Val >= high {
  			c = 1
  		}
  		top := max(high, n.Val)
  		return c + walk(n.Left, top) + walk(n.Right, top)
  	}
  	return walk(root, -1<<62)
  }
  """,
  """
  class Solution {
      public int goodNodes(TreeNode root) {
          return walk(root, Integer.MIN_VALUE);
      }

      private int walk(TreeNode n, int high) {
          if (n == null) return 0;
          int top = Math.max(high, n.val);
          return (n.val >= high ? 1 : 0) + walk(n.left, top) + walk(n.right, top);
      }
  }
  """,
  ["Carry the maximum down the recursion."], "Information flows from the root downwards as a parameter.", "O(n)")

P("zigzag-level-order", "Zigzag Level Order", "medium", ["trees", "bfs"],
  "Return the tree's values level by level, alternating left-to-right and right-to-left.",
  fn("zigzag", [("root", "TreeNode")], "list<list<int>>"),
  [([[3,9,20,None,None,15,7]], [[3],[20,9],[15,7]]), ([[]], [])], [([[1]],), ([[1,2,3,4,5,6,7]],), ([[1,2,None,3,None,4]],)],
  """
  class Solution:
      def zigzag(self, root):
          out, level = [], [root] if root else []
          while level:
              values = [n.val for n in level]
              out.append(values[::-1] if len(out) % 2 else values)
              level = [c for n in level for c in (n.left, n.right) if c]
          return out
  """,
  """
  func zigzag(root *TreeNode) [][]int {
  	out := [][]int{}
  	level := []*TreeNode{}
  	if root != nil {
  		level = append(level, root)
  	}
  	for len(level) > 0 {
  		values, next := make([]int, len(level)), []*TreeNode{}
  		for i, n := range level {
  			at := i
  			if len(out)%2 == 1 {
  				at = len(level) - 1 - i
  			}
  			values[at] = n.Val
  			for _, c := range []*TreeNode{n.Left, n.Right} {
  				if c != nil {
  					next = append(next, c)
  				}
  			}
  		}
  		out, level = append(out, values), next
  	}
  	return out
  }
  """,
  """
  class Solution {
      public List<List<Integer>> zigzag(TreeNode root) {
          List<List<Integer>> out = new ArrayList<>();
          List<TreeNode> level = new ArrayList<>();
          if (root != null) level.add(root);
          while (!level.isEmpty()) {
              List<Integer> values = new ArrayList<>();
              List<TreeNode> next = new ArrayList<>();
              for (TreeNode n : level) {
                  values.add(n.val);
                  if (n.left != null) next.add(n.left);
                  if (n.right != null) next.add(n.right);
              }
              if (out.size() % 2 == 1) Collections.reverse(values);
              out.add(values);
              level = next;
          }
          return out;
      }
  }
  """,
  ["Traverse normally; flip how you record."], "Level-order traversal, reversing every other level's values.", "O(n)")

P("path-sum-iii", "Count Downward Paths with a Sum", "medium", ["trees", "prefix-sum"],
  "Count the downward paths (starting and ending anywhere) whose values sum to `target`.",
  fn("pathSum", [("root", "TreeNode"), ("target", "int")], "int"),
  [([[10,5,-3,3,2,None,11,3,-2,None,1], 8], 3), ([[1,2,3], 3], 2)], [([[], 0],), ([[1,-1,1,-1,1], 0],), ([[5,4,8,11,None,13,4,7,2,None,None,5,1], 22],)],
  """
  class Solution:
      def pathSum(self, root, target):
          seen = {0: 1}
          def walk(node, total):
              if not node:
                  return 0
              total += node.val
              found = seen.get(total - target, 0)
              seen[total] = seen.get(total, 0) + 1
              found += walk(node.left, total) + walk(node.right, total)
              seen[total] -= 1
              return found
          return walk(root, 0)
  """,
  """
  func pathSum(root *TreeNode, target int) int {
  	seen := map[int]int{0: 1}
  	var walk func(n *TreeNode, total int) int
  	walk = func(n *TreeNode, total int) int {
  		if n == nil {
  			return 0
  		}
  		total += n.Val
  		found := seen[total-target]
  		seen[total]++
  		found += walk(n.Left, total) + walk(n.Right, total)
  		seen[total]--
  		return found
  	}
  	return walk(root, 0)
  }
  """,
  """
  class Solution {
      private final Map<Long, Integer> seen = new HashMap<>();
      private int target;

      public int pathSum(TreeNode root, int t) {
          target = t;
          seen.put(0L, 1);
          return walk(root, 0);
      }

      private int walk(TreeNode n, long total) {
          if (n == null) return 0;
          total += n.val;
          int found = seen.getOrDefault(total - target, 0);
          seen.merge(total, 1, Integer::sum);
          found += walk(n.left, total) + walk(n.right, total);
          seen.merge(total, -1, Integer::sum);
          return found;
      }
  }
  """,
  ["The same trick as counting subarrays with a sum."], "Prefix sums along the current root path, with the count removed on the way back up.", "O(n)")

P("house-robber-iii", "Rob a Binary Tree", "medium", ["trees", "dynamic-programming"],
  "Return the largest sum of node values where no two chosen nodes are parent and child.",
  fn("rob", [("root", "TreeNode")], "int"),
  [([[3,2,3,None,3,None,1]], 7), ([[3,4,5,1,3,None,1]], 9)], [([[]],), ([[5]],), ([[2,1,3,None,4]],)],
  """
  class Solution:
      def rob(self, root):
          def best(node):
              if not node:
                  return 0, 0
              l, r = best(node.left), best(node.right)
              return node.val + l[1] + r[1], max(l) + max(r)
          return max(best(root))
  """,
  """
  func rob(root *TreeNode) int {
  	var best func(n *TreeNode) (int, int)
  	best = func(n *TreeNode) (int, int) {
  		if n == nil {
  			return 0, 0
  		}
  		lt, ls := best(n.Left)
  		rt, rs := best(n.Right)
  		return n.Val + ls + rs, max(lt, ls) + max(rt, rs)
  	}
  	a, b := best(root)
  	return max(a, b)
  }
  """,
  """
  class Solution {
      public int rob(TreeNode root) {
          int[] b = best(root);
          return Math.max(b[0], b[1]);
      }

      private int[] best(TreeNode n) {
          if (n == null) return new int[] {0, 0};
          int[] l = best(n.left), r = best(n.right);
          return new int[] {n.val + l[1] + r[1], Math.max(l[0], l[1]) + Math.max(r[0], r[1])};
      }
  }
  """,
  ["Return two answers per subtree: with and without its root."], "Tree DP: each call reports the best if the node is taken and if it is skipped.", "O(n)")
