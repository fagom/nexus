from problems_lib import P, fn

P("letter-combinations", "Phone Letter Combinations", "medium", ["backtracking", "strings"],
  "On a phone keypad, 2→abc, 3→def, 4→ghi, 5→jkl, 6→mno, 7→pqrs, 8→tuv, 9→wxyz. Return every letter string the `digits` could spell. An empty input gives an empty list.",
  fn("letterCombinations", [("digits", "string")], "list<string>"),
  [(["23"], ["ad", "ae", "af", "bd", "be", "bf", "cd", "ce", "cf"]), ([""], [])], [(["2"],), (["79"],), (["234"],)],
  """
  class Solution:
      def letterCombinations(self, digits: str) -> List[str]:
          if not digits:
              return []
          keys = {"2": "abc", "3": "def", "4": "ghi", "5": "jkl", "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz"}
          out = [""]
          for d in digits:
              out = [p + c for p in out for c in keys[d]]
          return out
  """, """
  func letterCombinations(digits string) []string {
  	if digits == "" {
  		return []string{}
  	}
  	keys := []string{"", "", "abc", "def", "ghi", "jkl", "mno", "pqrs", "tuv", "wxyz"}
  	out := []string{""}
  	for _, d := range digits {
  		var next []string
  		for _, p := range out {
  			for _, c := range keys[d-'0'] {
  				next = append(next, p+string(c))
  			}
  		}
  		out = next
  	}
  	return out
  }
  """, """
  class Solution {
      public List<String> letterCombinations(String digits) {
          if (digits.isEmpty()) return new ArrayList<>();
          String[] keys = {"", "", "abc", "def", "ghi", "jkl", "mno", "pqrs", "tuv", "wxyz"};
          List<String> out = new ArrayList<>(List.of(""));
          for (char d : digits.toCharArray()) {
              List<String> next = new ArrayList<>();
              for (String p : out)
                  for (char c : keys[d - '0'].toCharArray()) next.add(p + c);
              out = next;
          }
          return out;
      }
  }
  """, ["Build the strings one digit at a time."], "Extend every partial string with each letter of the next digit (or recurse).",
  "O(4ⁿ·n) time", compare="unordered")

P("palindrome-partitioning", "Palindrome Partitioning", "medium", ["backtracking", "strings"],
  "Return every way to cut `s` into pieces that are **all palindromes**.",
  fn("partition", [("s", "string")], "list<list<string>>"),
  [(["aab"], [["a", "a", "b"], ["aa", "b"]]), (["a"], [["a"]])], [(["aba"],), (["efe"],), (["abc"],), (["aaaa"],)],
  """
  class Solution:
      def partition(self, s: str) -> List[List[str]]:
          out, cur = [], []
          def go(i):
              if i == len(s):
                  out.append(cur[:])
                  return
              for j in range(i + 1, len(s) + 1):
                  piece = s[i:j]
                  if piece == piece[::-1]:
                      cur.append(piece)
                      go(j)
                      cur.pop()
          go(0)
          return out
  """, """
  func partition(s string) [][]string {
  	var out [][]string
  	var cur []string
  	isPal := func(a, b int) bool {
  		for ; a < b; a, b = a+1, b-1 {
  			if s[a] != s[b] {
  				return false
  			}
  		}
  		return true
  	}
  	var rec func(int)
  	rec = func(i int) {
  		if i == len(s) {
  			out = append(out, append([]string{}, cur...))
  			return
  		}
  		for j := i + 1; j <= len(s); j++ {
  			if isPal(i, j-1) {
  				cur = append(cur, s[i:j])
  				rec(j)
  				cur = cur[:len(cur)-1]
  			}
  		}
  	}
  	rec(0)
  	return out
  }
  """, """
  class Solution {
      private final List<List<String>> out = new ArrayList<>();
      private final List<String> cur = new ArrayList<>();
      private void go(String s, int i) {
          if (i == s.length()) { out.add(new ArrayList<>(cur)); return; }
          for (int j = i + 1; j <= s.length(); j++) {
              String piece = s.substring(i, j);
              if (new StringBuilder(piece).reverse().toString().equals(piece)) {
                  cur.add(piece);
                  go(s, j);
                  cur.remove(cur.size() - 1);
              }
          }
      }
      public List<List<String>> partition(String s) { go(s, 0); return out; }
  }
  """, ["Choose where the first piece ends, then solve the rest."],
  "Backtrack over the end of the next piece, recursing only when the piece is a palindrome. A palindrome table makes each check O(1).",
  "O(n·2ⁿ) time", compare="unordered")

P("n-queens-count", "N-Queens: Count Solutions", "hard", ["backtracking"],
  "Count the ways to place `n` queens on an n×n board so that no two share a row, column or diagonal.",
  fn("totalNQueens", [("n", "int")], "int"),
  [([4], 2), ([1], 1)], [([2],), ([5],), ([6],), ([8],), ([9],)],
  """
  class Solution:
      def totalNQueens(self, n: int) -> int:
          cols, d1, d2 = set(), set(), set()
          def go(r):
              if r == n:
                  return 1
              total = 0
              for c in range(n):
                  if c in cols or r - c in d1 or r + c in d2:
                      continue
                  cols.add(c); d1.add(r - c); d2.add(r + c)
                  total += go(r + 1)
                  cols.remove(c); d1.remove(r - c); d2.remove(r + c)
              return total
          return go(0)
  """, """
  func totalNQueens(n int) int {
  	var rec func(r, cols, d1, d2 int) int
  	rec = func(r, cols, d1, d2 int) int {
  		if r == n {
  			return 1
  		}
  		total := 0
  		for c := 0; c < n; c++ {
  			a, b := 1<<(r-c+n), 1<<(r+c)
  			if cols&(1<<c) == 0 && d1&a == 0 && d2&b == 0 {
  				total += rec(r+1, cols|1<<c, d1|a, d2|b)
  			}
  		}
  		return total
  	}
  	return rec(0, 0, 0, 0)
  }
  """, """
  class Solution {
      private int go(int n, int r, int cols, int d1, int d2) {
          if (r == n) return 1;
          int total = 0;
          for (int c = 0; c < n; c++) {
              int a = 1 << (r - c + n), b = 1 << (r + c);
              if ((cols & (1 << c)) == 0 && (d1 & a) == 0 && (d2 & b) == 0)
                  total += go(n, r + 1, cols | 1 << c, d1 | a, d2 | b);
          }
          return total;
      }
      public int totalNQueens(int n) { return go(n, 0, 0, 0, 0); }
  }
  """, ["One queen per row.", "What identifies a diagonal?"],
  "Place row by row, rejecting columns and diagonals (`r−c`, `r+c`) already taken, and undo after each branch.", "O(n!) time, O(n) space")

P("gas-station", "Gas Station", "medium", ["greedy"],
  "Stations sit on a circle. You gain `gas[i]` at station i and spend `cost[i]` to reach the next. Starting with an empty tank, return the station from which you can complete the circuit, or -1. If a solution exists it is unique.",
  fn("canCompleteCircuit", [("gas", "int[]"), ("cost", "int[]")], "int"),
  [([[1, 2, 3, 4, 5], [3, 4, 5, 1, 2]], 3), ([[2, 3, 4], [3, 4, 3]], -1)], [([[5], [4]],), ([[5, 1, 2, 3, 4], [4, 4, 1, 5, 1]],), ([[2], [3]],)],
  """
  class Solution:
      def canCompleteCircuit(self, gas: List[int], cost: List[int]) -> int:
          if sum(gas) < sum(cost):
              return -1
          tank = start = 0
          for i in range(len(gas)):
              tank += gas[i] - cost[i]
              if tank < 0:
                  tank, start = 0, i + 1
          return start
  """, """
  func canCompleteCircuit(gas []int, cost []int) int {
  	total, tank, start := 0, 0, 0
  	for i := range gas {
  		d := gas[i] - cost[i]
  		total += d
  		tank += d
  		if tank < 0 {
  			tank, start = 0, i+1
  		}
  	}
  	if total < 0 {
  		return -1
  	}
  	return start
  }
  """, """
  class Solution {
      public int canCompleteCircuit(int[] gas, int[] cost) {
          int total = 0, tank = 0, start = 0;
          for (int i = 0; i < gas.length; i++) {
              int d = gas[i] - cost[i];
              total += d;
              tank += d;
              if (tank < 0) { tank = 0; start = i + 1; }
          }
          return total < 0 ? -1 : start;
      }
  }
  """, ["If total gas is less than total cost, give up.", "If you run dry between a and b, can any station between them work?"],
  "A circuit exists when total gas ≥ total cost. Scan once; whenever the tank goes negative, the next station becomes the start.",
  "O(n) time, O(1) space")

P("partition-labels", "Partition Labels", "medium", ["greedy", "strings"],
  "Cut `s` into as many parts as possible so that each letter appears in **at most one part**. Return the part lengths in order.",
  fn("partitionLabels", [("s", "string")], "int[]"),
  [(["ababcbacadefegdehijhklij"], [9, 7, 8]), (["eccbbbbdec"], [10])], [(["a"],), (["abc"],), (["aabbcc"],), (["abab"],)],
  """
  class Solution:
      def partitionLabels(self, s: str) -> List[int]:
          last = {c: i for i, c in enumerate(s)}
          out, start, end = [], 0, 0
          for i, c in enumerate(s):
              end = max(end, last[c])
              if i == end:
                  out.append(i - start + 1)
                  start = i + 1
          return out
  """, """
  func partitionLabels(s string) []int {
  	last := map[rune]int{}
  	for i, c := range s {
  		last[c] = i
  	}
  	var out []int
  	start, end := 0, 0
  	for i, c := range s {
  		end = max(end, last[c])
  		if i == end {
  			out = append(out, i-start+1)
  			start = i + 1
  		}
  	}
  	return out
  }
  """, """
  class Solution {
      public int[] partitionLabels(String s) {
          int[] last = new int[128];
          for (int i = 0; i < s.length(); i++) last[s.charAt(i)] = i;
          List<Integer> out = new ArrayList<>();
          for (int i = 0, start = 0, end = 0; i < s.length(); i++) {
              end = Math.max(end, last[s.charAt(i)]);
              if (i == end) { out.add(end - start + 1); start = i + 1; }
          }
          return out.stream().mapToInt(Integer::intValue).toArray();
      }
  }
  """, ["A part must reach the last occurrence of every letter in it."],
  "Record each letter's last index; extend the current part's end as you scan and cut when you reach it.", "O(n) time, O(1) space")

P("non-overlapping-intervals", "Non-overlapping Intervals", "medium", ["intervals", "greedy"],
  "Return the minimum number of intervals to remove so that the rest don't overlap. Touching ends (`[1,2]`, `[2,3]`) do not overlap.",
  fn("eraseOverlapIntervals", [("intervals", "int[][]")], "int"),
  [([[[1, 2], [2, 3], [3, 4], [1, 3]]], 1), ([[[1, 2], [1, 2], [1, 2]]], 2)],
  [([[[1, 2], [2, 3]]],), ([[[1, 100], [11, 22], [1, 11], [2, 12]]],), ([[[0, 2], [1, 3], [2, 4], [3, 5], [4, 6]]],)],
  """
  class Solution:
      def eraseOverlapIntervals(self, intervals: List[List[int]]) -> int:
          end, removed = float("-inf"), 0
          for s, e in sorted(intervals, key=lambda x: x[1]):
              if s >= end:
                  end = e
              else:
                  removed += 1
          return removed
  """, """
  import "slices"

  func eraseOverlapIntervals(intervals [][]int) int {
  	slices.SortFunc(intervals, func(a, b []int) int { return a[1] - b[1] })
  	end, removed := -1000000000, 0
  	for _, v := range intervals {
  		if v[0] >= end {
  			end = v[1]
  		} else {
  			removed++
  		}
  	}
  	return removed
  }
  """, """
  class Solution {
      public int eraseOverlapIntervals(int[][] intervals) {
          Arrays.sort(intervals, (a, b) -> Integer.compare(a[1], b[1]));
          int end = Integer.MIN_VALUE, removed = 0;
          for (int[] v : intervals) {
              if (v[0] >= end) end = v[1];
              else removed++;
          }
          return removed;
      }
  }
  """, ["Equivalently, keep as many as possible.", "Which interval leaves the most room for the others?"],
  "Sort by end time and keep every interval that starts at or after the last kept end; the rest are removals.", "O(n log n) time")

P("longest-common-prefix", "Longest Common Prefix", "easy", ["strings", "trie"],
  "Return the longest prefix shared by all the words, or an empty string.",
  fn("longestCommonPrefix", [("words", "string[]")], "string"),
  [([["flower", "flow", "flight"]], "fl"), ([["dog", "racecar", "car"]], "")], [([["a"]],), ([["", "b"]],), ([["interview", "internal", "interval"]],)],
  """
  class Solution:
      def longestCommonPrefix(self, words: List[str]) -> str:
          lo, hi = min(words), max(words)
          i = 0
          while i < len(lo) and lo[i] == hi[i]:
              i += 1
          return lo[:i]
  """, """
  func longestCommonPrefix(words []string) string {
  	p := words[0]
  	for _, w := range words[1:] {
  		i := 0
  		for i < len(p) && i < len(w) && p[i] == w[i] {
  			i++
  		}
  		p = p[:i]
  	}
  	return p
  }
  """, """
  class Solution {
      public String longestCommonPrefix(String[] words) {
          String p = words[0];
          for (String w : words) while (!w.startsWith(p)) p = p.substring(0, p.length() - 1);
          return p;
      }
  }
  """, ["Start with the first word and shrink."], "Compare column by column, or shrink a candidate against each word. A trie does the same walk for many queries.",
  "O(total characters) time")

P("replace-words", "Replace Words With Roots", "medium", ["trie", "strings", "hashing"],
  "Given a list of `roots` and a `sentence`, replace every word that starts with a root by that root. If several match, use the **shortest**.",
  fn("replaceWords", [("roots", "string[]"), ("sentence", "string")], "string"),
  [([["cat", "bat", "rat"], "the cattle was rattled by the battery"], "the cat was rat by the bat"),
   ([["a", "b", "c"], "aadsfasf absbs bbab cadsfafs"], "a a b c")],
  [([["x"], "no match here"],), ([["catt", "cat"], "cattle"],), ([["a", "aa"], "aaa bbb aab"],)],
  """
  class Solution:
      def replaceWords(self, roots: List[str], sentence: str) -> str:
          rs = set(roots)
          def cut(w):
              for i in range(1, len(w)):
                  if w[:i] in rs:
                      return w[:i]
              return w
          return " ".join(cut(w) for w in sentence.split(" "))
  """, """
  func replaceWords(roots []string, sentence string) string {
  	rs := map[string]bool{}
  	for _, r := range roots {
  		rs[r] = true
  	}
  	words := []string{}
  	cur := ""
  	for _, c := range sentence + " " {
  		if c != ' ' {
  			cur += string(c)
  			continue
  		}
  		for i := 1; i < len(cur); i++ {
  			if rs[cur[:i]] {
  				cur = cur[:i]
  				break
  			}
  		}
  		words = append(words, cur)
  		cur = ""
  	}
  	out := ""
  	for i, w := range words {
  		if i > 0 {
  			out += " "
  		}
  		out += w
  	}
  	return out
  }
  """, """
  class Solution {
      public String replaceWords(String[] roots, String sentence) {
          Set<String> rs = new HashSet<>(Arrays.asList(roots));
          StringJoiner out = new StringJoiner(" ");
          for (String w : sentence.split(" ")) {
              for (int i = 1; i < w.length(); i++)
                  if (rs.contains(w.substring(0, i))) { w = w.substring(0, i); break; }
              out.add(w);
          }
          return out.toString();
      }
  }
  """, ["For each word, check its prefixes from shortest."],
  "Put roots in a trie (or set) and walk each word until the first root ends.", "O(total characters) with a trie")

P("add-search-words", "Add and Search Words", "medium", ["trie", "design"],
  "Design `WordDictionary` with `addWord(word)` and `search(word)`. In a search, `.` matches any single letter.",
  {"class": "WordDictionary", "constructor": [],
   "methods": [{"name": "addWord", "params": [{"name": "word", "type": "string"}], "returns": "void"},
               {"name": "search", "params": [{"name": "word", "type": "string"}], "returns": "bool"}]},
  [((["WordDictionary", "addWord", "addWord", "addWord", "search", "search", "search", "search"],
     [[], ["bad"], ["dad"], ["mad"], ["pad"], ["bad"], [".ad"], ["b.."]]), [None, None, None, None, False, True, True, True])],
  [((["WordDictionary", "search", "addWord", "search", "search", "search"], [[], ["a"], ["a"], ["."], ["a."], ["a"]]),),
   ((["WordDictionary", "addWord", "addWord", "search", "search", "search"], [[], ["at"], ["and"], ["a"], [".t"], ["..d"]]),)],
  """
  class WordDictionary:
      def __init__(self):
          self.root = {}

      def addWord(self, word: str) -> None:
          n = self.root
          for c in word:
              n = n.setdefault(c, {})
          n["$"] = True

      def search(self, word: str) -> bool:
          def go(n, i):
              if i == len(word):
                  return "$" in n
              c = word[i]
              if c == ".":
                  return any(go(v, i + 1) for k, v in n.items() if k != "$")
              return c in n and go(n[c], i + 1)
          return go(self.root, 0)
  """, """
  type node struct {
  	kids [26]*node
  	end  bool
  }

  type WordDictionary struct{ root *node }

  func Constructor() WordDictionary { return WordDictionary{&node{}} }

  func (d *WordDictionary) AddWord(word string) {
  	n := d.root
  	for _, c := range word {
  		if n.kids[c-'a'] == nil {
  			n.kids[c-'a'] = &node{}
  		}
  		n = n.kids[c-'a']
  	}
  	n.end = true
  }

  func match(n *node, w string) bool {
  	if n == nil {
  		return false
  	}
  	if w == "" {
  		return n.end
  	}
  	if w[0] != '.' {
  		return match(n.kids[w[0]-'a'], w[1:])
  	}
  	for _, k := range n.kids {
  		if match(k, w[1:]) {
  			return true
  		}
  	}
  	return false
  }

  func (d *WordDictionary) Search(word string) bool { return match(d.root, word) }
  """, """
  class WordDictionary {
      private static class Node { Node[] kids = new Node[26]; boolean end; }
      private final Node root = new Node();
      public WordDictionary() {}
      public void addWord(String word) {
          Node n = root;
          for (char c : word.toCharArray()) {
              if (n.kids[c - 'a'] == null) n.kids[c - 'a'] = new Node();
              n = n.kids[c - 'a'];
          }
          n.end = true;
      }
      private boolean match(Node n, String w, int i) {
          if (n == null) return false;
          if (i == w.length()) return n.end;
          char c = w.charAt(i);
          if (c != '.') return match(n.kids[c - 'a'], w, i + 1);
          for (Node k : n.kids) if (match(k, w, i + 1)) return true;
          return false;
      }
      public boolean search(String word) { return match(root, word, 0); }
  }
  """, ["A trie handles exact lookups; what should a dot do?"],
  "Store words in a trie. A dot branches into every child; other characters follow one edge.", "O(L) add; O(26^dots · L) search worst case")

P("single-number", "Single Number", "easy", ["bits", "arrays"],
  "Every element appears twice except one. Find it using O(1) extra space.",
  fn("singleNumber", [("nums", "int[]")], "int"),
  [([[2, 2, 1]], 1), ([[4, 1, 2, 1, 2]], 4)], [([[1]],), ([[-3, 7, -3]],), ([[0, 5, 5]],)],
  """
  class Solution:
      def singleNumber(self, nums: List[int]) -> int:
          x = 0
          for v in nums:
              x ^= v
          return x
  """, """
  func singleNumber(nums []int) int {
  	x := 0
  	for _, v := range nums {
  		x ^= v
  	}
  	return x
  }
  """, """
  class Solution {
      public int singleNumber(int[] nums) {
          int x = 0;
          for (int v : nums) x ^= v;
          return x;
      }
  }
  """, ["What is a ^ a?"], "XOR everything; pairs cancel.", "O(n) time, O(1) space")

P("counting-bits", "Counting Bits", "easy", ["bits", "dp"],
  "Return a list where item i is the number of 1-bits in i, for i from 0 to `n`. Aim for O(n).",
  fn("countBits", [("n", "int")], "int[]"),
  [([2], [0, 1, 1]), ([5], [0, 1, 1, 2, 1, 2])], [([0],), ([8],), ([17],)],
  """
  class Solution:
      def countBits(self, n: int) -> List[int]:
          out = [0]
          for i in range(1, n + 1):
              out.append(out[i >> 1] + (i & 1))
          return out
  """, """
  func countBits(n int) []int {
  	out := make([]int, n+1)
  	for i := 1; i <= n; i++ {
  		out[i] = out[i>>1] + i&1
  	}
  	return out
  }
  """, """
  class Solution {
      public int[] countBits(int n) {
          int[] out = new int[n + 1];
          for (int i = 1; i <= n; i++) out[i] = out[i >> 1] + (i & 1);
          return out;
      }
  }
  """, ["How does i relate to i // 2 in binary?"], "`bits[i] = bits[i >> 1] + (i & 1)`.", "O(n) time")

P("missing-number", "Missing Number", "easy", ["bits", "math", "arrays"],
  "`nums` holds n distinct numbers from 0..n. Return the one that is missing.",
  fn("missingNumber", [("nums", "int[]")], "int"),
  [([[3, 0, 1]], 2), ([[0, 1]], 2)], [([[9, 6, 4, 2, 3, 5, 7, 0, 1]],), ([[1]],), ([[0]],)],
  """
  class Solution:
      def missingNumber(self, nums: List[int]) -> int:
          x = len(nums)
          for i, v in enumerate(nums):
              x ^= i ^ v
          return x
  """, """
  func missingNumber(nums []int) int {
  	x := len(nums)
  	for i, v := range nums {
  		x ^= i ^ v
  	}
  	return x
  }
  """, """
  class Solution {
      public int missingNumber(int[] nums) {
          int x = nums.length;
          for (int i = 0; i < nums.length; i++) x ^= i ^ nums[i];
          return x;
      }
  }
  """, ["You know what the full set should be."], "XOR all indices, n and all values; or subtract the sum from n(n+1)/2.", "O(n) time, O(1) space")

P("unique-paths", "Unique Paths", "medium", ["dp", "math"],
  "A robot starts at the top-left of an `m` × `n` grid and can only move right or down. How many paths reach the bottom-right?",
  fn("uniquePaths", [("m", "int"), ("n", "int")], "int"),
  [([3, 7], 28), ([3, 2], 3)], [([1, 1],), ([1, 10],), ([10, 10],), ([7, 3],)],
  """
  class Solution:
      def uniquePaths(self, m: int, n: int) -> int:
          row = [1] * n
          for _ in range(m - 1):
              for j in range(1, n):
                  row[j] += row[j - 1]
          return row[-1]
  """, """
  func uniquePaths(m int, n int) int {
  	row := make([]int, n)
  	for j := range row {
  		row[j] = 1
  	}
  	for i := 1; i < m; i++ {
  		for j := 1; j < n; j++ {
  			row[j] += row[j-1]
  		}
  	}
  	return row[n-1]
  }
  """, """
  class Solution {
      public int uniquePaths(int m, int n) {
          int[] row = new int[n];
          Arrays.fill(row, 1);
          for (int i = 1; i < m; i++)
              for (int j = 1; j < n; j++) row[j] += row[j - 1];
          return row[n - 1];
      }
  }
  """, ["How can you arrive at a cell?"], "Paths to a cell = paths from above + from the left. One row of memory is enough.", "O(m·n) time, O(n) space")

P("min-path-sum", "Minimum Path Sum", "medium", ["dp", "matrix"],
  "Move only right or down from the top-left to the bottom-right of a grid of non-negative numbers. Return the smallest possible sum along the way.",
  fn("minPathSum", [("grid", "int[][]")], "int"),
  [([[[1, 3, 1], [1, 5, 1], [4, 2, 1]]], 7), ([[[1, 2, 3], [4, 5, 6]]], 12)], [([[[5]]],), ([[[1, 2], [1, 1]]],), ([[[9, 1, 4, 8]]],)],
  """
  class Solution:
      def minPathSum(self, grid: List[List[int]]) -> int:
          row = [10**9] * len(grid[0])
          row[0] = 0
          for line in grid:
              for j, v in enumerate(line):
                  row[j] = v + (row[j] if j == 0 else min(row[j], row[j - 1]))
          return row[-1]
  """, """
  func minPathSum(grid [][]int) int {
  	row := make([]int, len(grid[0]))
  	for i, line := range grid {
  		for j, v := range line {
  			switch {
  			case i == 0 && j == 0:
  				row[j] = v
  			case i == 0:
  				row[j] = row[j-1] + v
  			case j == 0:
  				row[j] += v
  			default:
  				row[j] = v + min(row[j], row[j-1])
  			}
  		}
  	}
  	return row[len(row)-1]
  }
  """, """
  class Solution {
      public int minPathSum(int[][] grid) {
          int[] row = new int[grid[0].length];
          Arrays.fill(row, 1_000_000_000);
          row[0] = 0;
          for (int[] line : grid)
              for (int j = 0; j < line.length; j++)
                  row[j] = line[j] + (j == 0 ? row[j] : Math.min(row[j], row[j - 1]));
          return row[row.length - 1];
      }
  }
  """, ["Greedy takes the cheaper neighbour now. Why can that fail?"], "DP: each cell is its value plus the cheaper of above and left.", "O(m·n) time, O(n) space")

P("partition-equal-subset", "Partition Equal Subset Sum", "medium", ["dp", "knapsack"],
  "Can `nums` (positive integers) be split into two groups with equal sums?",
  fn("canPartition", [("nums", "int[]")], "bool"),
  [([[1, 5, 11, 5]], True), ([[1, 2, 3, 5]], False)], [([[1]],), ([[2, 2]],), ([[3, 3, 3, 4, 5]],), ([[1, 2, 5]],)],
  """
  class Solution:
      def canPartition(self, nums: List[int]) -> bool:
          total = sum(nums)
          if total % 2:
              return False
          ok = 1
          for x in nums:
              ok |= ok << x
          return bool(ok >> (total // 2) & 1)
  """, """
  func canPartition(nums []int) bool {
  	total := 0
  	for _, x := range nums {
  		total += x
  	}
  	if total%2 == 1 {
  		return false
  	}
  	ok := make([]bool, total/2+1)
  	ok[0] = true
  	for _, x := range nums {
  		for s := total / 2; s >= x; s-- {
  			ok[s] = ok[s] || ok[s-x]
  		}
  	}
  	return ok[total/2]
  }
  """, """
  class Solution {
      public boolean canPartition(int[] nums) {
          int total = 0;
          for (int x : nums) total += x;
          if (total % 2 == 1) return false;
          boolean[] ok = new boolean[total / 2 + 1];
          ok[0] = true;
          for (int x : nums)
              for (int s = total / 2; s >= x; s--) ok[s] |= ok[s - x];
          return ok[total / 2];
      }
  }
  """, ["What must each half sum to?", "Which sums are reachable using each number at most once?"],
  "0/1 subset-sum up to total/2, iterating sums downward so each number is used once.", "O(n · sum) time, O(sum) space")
