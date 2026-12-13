from lib import A, Tab, lesson, step

MOD = "dynamic-programming"


def one_d():
    a = [2, 7, 9, 3, 1]
    dp = [None] * len(a)
    steps = [step("Problem", "problem", "Rob houses, never two neighbours",
                  "Choosing greedily fails. Define `best[i]` = the most from the first i+1 houses.", A(a, title="houses"), A(dp, title="best"))]
    for i, x in enumerate(a):
        take = x + (dp[i - 2] if i >= 2 else 0)
        skip = dp[i - 1] if i >= 1 else 0
        dp[i] = max(take, skip)
        steps.append(step(f"i = {i}", "technique", f"best[{i}] = max(skip {skip}, take {take})",
                          "Either skip this house and keep the previous best, or take it and add the best from two back.",
                          A(a, title="houses", ptr={"i": i}, tones={i: "active"}),
                          A(dp, title="best", tones={i: "found", **({i - 1: "blue"} if i else {}), **({i - 2: "blue"} if i > 1 else {})})))
    steps.append(step("Space", "insight", "Only two values are needed",
                      "Each cell reads the previous two, so keep two variables: O(1) space.", A(dp[-2:], title="rolling window", tones={1: "found"})))
    lesson(
        MOD, "dp-intro",
        title="Dynamic programming: one dimension", level="intermediate",
        summary="State, recurrence, base case and order — the four things to say before coding.",
        goals=[("Define a state and recurrence", 1), ("Compress the table", len(steps) - 1)],
        steps=steps,
        template=("House robber and climbing stairs", """
            def rob(a):
                two, one = 0, 0
                for x in a:
                    two, one = one, max(one, two + x)
                return one

            def climb(n):
                a, b = 1, 1
                for _ in range(n - 1):
                    a, b = b, a + b
                return b

            print(rob([2, 7, 9, 3, 1]), climb(10))
        """, """
            package main

            import "fmt"

            func rob(a []int) int {
            	two, one := 0, 0
            	for _, x := range a {
            		two, one = one, max(one, two+x)
            	}
            	return one
            }

            func climb(n int) int {
            	a, b := 1, 1
            	for i := 1; i < n; i++ {
            		a, b = b, a+b
            	}
            	return b
            }

            func main() {
            	fmt.Println(rob([]int{2, 7, 9, 3, 1}), climb(10))
            }
        """, """
            public class Main {
                static int rob(int[] a) {
                    int two = 0, one = 0;
                    for (int x : a) {
                        int next = Math.max(one, two + x);
                        two = one;
                        one = next;
                    }
                    return one;
                }
                static int climb(int n) {
                    int a = 1, b = 1;
                    for (int i = 1; i < n; i++) { int t = a + b; a = b; b = t; }
                    return b;
                }
                public static void main(String[] args) {
                    System.out.println(rob(new int[]{2, 7, 9, 3, 1}) + " " + climb(10));
                }
            }
        """),
        md="""
            ## When DP applies

            **Overlapping subproblems** (the same smaller question is asked repeatedly) and **optimal substructure** (the best answer is built from best sub-answers).

            ## Four sentences before code

            1. **State:** `dp[i]` means …
            2. **Recurrence:** `dp[i]` = …
            3. **Base cases.**
            4. **Order** of evaluation and where the answer is.

            ## Top-down or bottom-up

            Memoised recursion is closest to your reasoning. A table is faster and lets you drop old rows. Say both, implement one.
        """,
        qa=[("How do you handle houses in a circle?",
             "The first and last are neighbours, so solve twice (excluding one end each time) and take the better.", "intermediate")],
        points=["State, recurrence, base, order", "Memoise first if unsure", "Keep only what the recurrence reads"],
        practice=["climbing-stairs", "house-robber", "decode-ways"],
    )


def knapsack():
    coins, amount = [1, 3, 4], 6
    inf = "∞"
    dp = [0] + [inf] * amount
    steps = [step("Greedy fails", "problem", f"Fewest coins to make {amount} from {coins}",
                  "Greedy takes 4+1+1 = three coins, but 3+3 is two. Compute the best count for **every** amount up to the target.",
                  A(dp, title="fewest coins for amount"))]
    for s in range(1, amount + 1):
        options = [(dp[s - c] + 1, c) for c in coins if c <= s and dp[s - c] != inf]
        dp[s], used = min(options)
        steps.append(step(f"amount {s}", "technique", f"dp[{s}] = {dp[s]} using a {used}",
                          "Try each coin as the **last** one: " + ", ".join(f"{c} → {v}" for v, c in options) + ".",
                          A(dp, title="fewest coins for amount", tones={s: "found", **{s - c: "blue" for c in coins if c <= s}}),
                          A(coins, title="coins", tones={coins.index(used): "found"})))
    steps.append(step("Order", "insight", "Loop order decides what you count",
                      "Coins outside, amounts inside counts **combinations**. Amounts outside counts **ordered** sequences. For 0/1 items, loop amounts downward so each is used once.",
                      A(dp, title="answer", tones={amount: "found"})))
    lesson(
        MOD, "knapsack",
        title="Knapsack and coin change", level="advanced",
        summary="Choose items under a capacity: unbounded, 0/1, counting and feasibility variants.",
        goals=[("Fill a DP over amounts", 1), ("Choose the loop order", len(steps) - 1)],
        steps=steps,
        template=("Coin change and subset sum", """
            def fewest(coins, amount):
                dp = [0] + [amount + 1] * amount
                for s in range(1, amount + 1):
                    for c in coins:
                        if c <= s:
                            dp[s] = min(dp[s], dp[s - c] + 1)
                return dp[amount] if dp[amount] <= amount else -1

            def can_make(nums, target):
                ok = [True] + [False] * target
                for x in nums:
                    for s in range(target, x - 1, -1):
                        ok[s] = ok[s] or ok[s - x]
                return ok[target]

            print(fewest([1, 3, 4], 6), can_make([1, 5, 11, 5], 11))
        """, """
            package main

            import "fmt"

            func fewest(coins []int, amount int) int {
            	dp := make([]int, amount+1)
            	for s := 1; s <= amount; s++ {
            		dp[s] = amount + 1
            		for _, c := range coins {
            			if c <= s {
            				dp[s] = min(dp[s], dp[s-c]+1)
            			}
            		}
            	}
            	if dp[amount] > amount {
            		return -1
            	}
            	return dp[amount]
            }

            func main() {
            	fmt.Println(fewest([]int{1, 3, 4}, 6))
            }
        """, """
            import java.util.Arrays;

            public class Main {
                static int fewest(int[] coins, int amount) {
                    int[] dp = new int[amount + 1];
                    Arrays.fill(dp, amount + 1);
                    dp[0] = 0;
                    for (int s = 1; s <= amount; s++)
                        for (int c : coins)
                            if (c <= s) dp[s] = Math.min(dp[s], dp[s - c] + 1);
                    return dp[amount] > amount ? -1 : dp[amount];
                }
                public static void main(String[] args) {
                    System.out.println(fewest(new int[]{1, 3, 4}, 6));
                }
            }
        """),
        md="""
            ## Family

            | Variant | Items | Inner loop |
            |---|---|---|
            | 0/1 knapsack | each once | capacity **downward** |
            | unbounded (coin change) | reusable | capacity upward |
            | count combinations | reusable | coins outer |
            | count sequences | reusable | amount outer |

            ## Complexity

            O(items × capacity). That is **pseudo-polynomial**: it grows with the numeric value of the capacity, not its number of digits.

            ## Recognising it

            "Pick a subset that reaches / fits / maximises under a limit": partition into equal halves, target sum, last stone weight II.
        """,
        qa=[("Why iterate the capacity downward in 0/1 knapsack?",
             "So dp[s − w] still holds the value from before the current item, which prevents using it twice.", "intermediate")],
        points=["State is remaining capacity or amount", "Direction of the loop controls reuse", "Pseudo-polynomial"],
        practice=["coin-change", "partition-equal-subset", "word-break"],
    )


def two_d():
    s, t = "horse", "ros"
    rows, cols = [""] + list(s), [""] + list(t)
    dp = [[None] * len(cols) for _ in rows]
    for j in range(len(cols)):
        dp[0][j] = j
    for i in range(len(rows)):
        dp[i][0] = i
    steps = [step("Table", "setup", "Edit distance from 'horse' to 'ros'",
                  "`dp[i][j]` = edits to turn the first i letters of one word into the first j of the other. The borders are all inserts or deletes.",
                  Tab(dp, rows, cols))]
    for i in range(1, len(rows)):
        for j in range(1, len(cols)):
            same = s[i - 1] == t[j - 1]
            dp[i][j] = dp[i - 1][j - 1] if same else 1 + min(dp[i - 1][j - 1], dp[i - 1][j], dp[i][j - 1])
            if same or j == len(cols) - 1:
                steps.append(step(f"{s[i-1]},{t[j-1]}", "technique", f"dp[{i}][{j}] = {dp[i][j]}",
                                  f"'{s[i-1]}' equals '{t[j-1]}': copy the diagonal, no edit." if same else
                                  "1 + the cheapest of replace (diagonal), delete (above) or insert (left).",
                                  Tab(dp, rows, cols, current=(i, j), deps=[(i - 1, j - 1)] + ([] if same else [(i - 1, j), (i, j - 1)]))))
    steps.append(step("Answer", "solution", f"{dp[-1][-1]} edits", "The bottom-right corner. Each row only reads the one above, so memory can be O(n).",
                      Tab(dp, rows, cols, tones={f"{len(rows)-1},{len(cols)-1}": "found"})))
    lesson(
        MOD, "two-sequence-dp",
        title="Two-sequence and grid DP", level="advanced",
        summary="Edit distance, longest common subsequence and grid paths with a two-dimensional table.",
        goals=[("Define dp over two prefixes", 0), ("Read dependencies to reduce memory", len(steps) - 1)],
        steps=steps,
        template=("Edit distance and LCS", """
            def edit(a, b):
                prev = list(range(len(b) + 1))
                for i, x in enumerate(a, 1):
                    cur = [i]
                    for j, y in enumerate(b, 1):
                        cur.append(prev[j - 1] if x == y else 1 + min(prev[j - 1], prev[j], cur[j - 1]))
                    prev = cur
                return prev[-1]

            def lcs(a, b):
                dp = [0] * (len(b) + 1)
                for x in a:
                    diag = 0
                    for j, y in enumerate(b, 1):
                        diag, dp[j] = dp[j], diag + 1 if x == y else max(dp[j], dp[j - 1])
                return dp[-1]

            print(edit("horse", "ros"), lcs("abcde", "ace"))
        """, """
            package main

            import "fmt"

            func edit(a, b string) int {
            	prev := make([]int, len(b)+1)
            	for j := range prev {
            		prev[j] = j
            	}
            	for i := 1; i <= len(a); i++ {
            		cur := []int{i}
            		for j := 1; j <= len(b); j++ {
            			if a[i-1] == b[j-1] {
            				cur = append(cur, prev[j-1])
            			} else {
            				cur = append(cur, 1+min(prev[j-1], prev[j], cur[j-1]))
            			}
            		}
            		prev = cur
            	}
            	return prev[len(b)]
            }

            func main() {
            	fmt.Println(edit("horse", "ros"))
            }
        """, """
            public class Main {
                static int edit(String a, String b) {
                    int[][] dp = new int[a.length() + 1][b.length() + 1];
                    for (int i = 0; i <= a.length(); i++) dp[i][0] = i;
                    for (int j = 0; j <= b.length(); j++) dp[0][j] = j;
                    for (int i = 1; i <= a.length(); i++)
                        for (int j = 1; j <= b.length(); j++)
                            dp[i][j] = a.charAt(i - 1) == b.charAt(j - 1) ? dp[i - 1][j - 1]
                                : 1 + Math.min(dp[i - 1][j - 1], Math.min(dp[i - 1][j], dp[i][j - 1]));
                    return dp[a.length()][b.length()];
                }
                public static void main(String[] args) {
                    System.out.println(edit("horse", "ros"));
                }
            }
        """),
        md="""
            ## Shape

            State is a pair of prefixes (or a grid cell). The transition looks at the neighbours above, left and diagonal.

            | Problem | Match | Mismatch |
            |---|---|---|
            | LCS | diagonal + 1 | max(up, left) |
            | edit distance | diagonal | 1 + min(three) |
            | unique paths | — | up + left |

            ## Recovering the solution

            Walk back from the corner, following whichever neighbour produced each value. That needs the full table, so memory compression and reconstruction trade off.

            ## Real uses

            `diff` is built on LCS; spell checkers and DNA alignment use edit distance.
        """,
        qa=[("Can you compute edit distance in O(min(m,n)) memory?",
             "Yes: only the previous row is needed, so make the shorter string the columns.", "intermediate")],
        points=["dp over prefixes", "Empty prefix row and column", "Rolling rows save memory"],
        practice=["edit-distance", "longest-common-subsequence", "unique-paths"],
    )


def lis():
    a = [10, 9, 2, 5, 3, 7, 101, 18]
    tails, steps = [], [step("Problem", "problem", "Longest increasing subsequence",
                             "The O(n²) DP asks each element about all earlier ones. Instead keep `tails[k]`, the **smallest possible last value** of an increasing run of length k+1.",
                             A(a), A([], title="tails"))]
    from bisect import bisect_left
    for i, x in enumerate(a):
        k = bisect_left(tails, x)
        extend = k == len(tails)
        if extend:
            tails.append(x)
        else:
            old = tails[k]
            tails[k] = x
        steps.append(step(f"see {x}", "solution" if extend else "technique",
                          f"{x} " + ("extends the longest run" if extend else f"replaces {old}"),
                          "It beats every tail, so the length grows." if extend else
                          "A smaller tail of the same length leaves more room later. The length doesn't change.",
                          A(a, ptr={"i": i}, tones={i: "active"}), A(tails, title="tails (sorted)", tones={k: "found"})))
    steps.append(step("Answer", "recap", f"Length {len(tails)}", "`tails` is **not** the subsequence itself; keep parent links to reconstruct it.",
                      A(tails, title="tails")))
    lesson(
        MOD, "lis",
        title="Longest increasing subsequence", level="advanced",
        summary="From the O(n²) DP to the O(n log n) method with binary search.",
        goals=[("Write the O(n²) recurrence", 0), ("Explain what tails means", len(steps) - 1)],
        steps=steps,
        template=("LIS in O(n log n)", """
            from bisect import bisect_left

            def lis(a):
                tails = []
                for x in a:
                    k = bisect_left(tails, x)
                    if k == len(tails):
                        tails.append(x)
                    else:
                        tails[k] = x
                return len(tails)

            print(lis([10, 9, 2, 5, 3, 7, 101, 18]))
        """, """
            package main

            import (
            	"fmt"
            	"slices"
            )

            func lis(a []int) int {
            	var tails []int
            	for _, x := range a {
            		k, _ := slices.BinarySearch(tails, x)
            		if k == len(tails) {
            			tails = append(tails, x)
            		} else {
            			tails[k] = x
            		}
            	}
            	return len(tails)
            }

            func main() {
            	fmt.Println(lis([]int{10, 9, 2, 5, 3, 7, 101, 18}))
            }
        """, """
            import java.util.Arrays;

            public class Main {
                static int lis(int[] a) {
                    int[] tails = new int[a.length];
                    int n = 0;
                    for (int x : a) {
                        int k = Arrays.binarySearch(tails, 0, n, x);
                        if (k < 0) k = -k - 1;
                        tails[k] = x;
                        if (k == n) n++;
                    }
                    return n;
                }
                public static void main(String[] args) {
                    System.out.println(lis(new int[]{10, 9, 2, 5, 3, 7, 101, 18}));
                }
            }
        """),
        md="""
            ## Quadratic version

            `dp[i] = 1 + max(dp[j] for j < i if a[j] < a[i])`. Simple, and fine for n ≤ 5,000.

            ## Faster version

            `tails` stays sorted, so each element is placed with a binary search: **O(n log n)**.

            For **non-decreasing** subsequences use the upper bound instead of the lower bound.

            ## Disguises

            Nesting envelopes (sort by width ascending, height descending, then LIS on height), and the fewest removals to make an array increasing.
        """,
        qa=[("Why sort envelopes with height descending for equal widths?",
             "So two envelopes of the same width cannot both be chosen by the increasing-height subsequence.", "advanced")],
        points=["tails holds best endings per length", "Binary search each element", "Length only, unless you keep parents"],
        practice=["longest-increasing-subsequence", "maximum-subarray"],
    )


def build():
    one_d(); knapsack(); two_d(); lis()
