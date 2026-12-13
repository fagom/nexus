from lib import A, Gr, S, lesson, step

MOD = "backtracking"


def subsets():
    a = [1, 2, 3]
    out, cur, steps = [], [], [step("Choices", "setup", "Every element is in or out",
                                    "Backtracking walks a decision tree: **choose**, explore, then **undo** the choice.",
                                    A(a), S([], title="current"))]

    def go(start):
        out.append(list(cur))
        steps.append(step(str(cur) if cur else "[]", "technique", f"Record {cur}", "Each node of the tree is one subset.",
                          A(a, ptr={"start": start} if start < len(a) else {}, tones={a.index(x): "found" for x in cur}),
                          S(cur, title="current"), A([str(s) for s in out], title="subsets", index=False)))
        for i in range(start, len(a)):
            cur.append(a[i])
            go(i + 1)
            cur.pop()

    go(0)
    steps.append(step("Total", "recap", f"{len(out)} subsets = 2³", "Time O(n·2ⁿ): the output itself is that large.",
                      A([str(s) for s in out], title="subsets", index=False)))
    lesson(
        MOD, "subsets",
        title="Backtracking: subsets and combinations", level="intermediate",
        summary="The choose, explore, un-choose template and how to avoid duplicate results.",
        goals=[("Write the backtracking template", 0), ("Handle duplicates and combination sums", len(steps) - 1)],
        steps=steps,
        template=("All subsets and combination sum", """
            def subsets(a):
                out, cur = [], []
                def go(start):
                    out.append(cur[:])
                    for i in range(start, len(a)):
                        cur.append(a[i])
                        go(i + 1)
                        cur.pop()
                go(0)
                return out

            def combos(a, target):
                out, cur = [], []
                def go(start, left):
                    if left == 0:
                        out.append(cur[:])
                        return
                    for i in range(start, len(a)):
                        if a[i] <= left:
                            cur.append(a[i])
                            go(i, left - a[i])
                            cur.pop()
                go(0, target)
                return out

            print(subsets([1, 2, 3]))
            print(combos([2, 3, 6, 7], 7))
        """, """
            package main

            import (
            	"fmt"
            	"slices"
            )

            func subsets(a []int) (out [][]int) {
            	var cur []int
            	var rec func(int)
            	rec = func(start int) {
            		out = append(out, slices.Clone(cur))
            		for i := start; i < len(a); i++ {
            			cur = append(cur, a[i])
            			rec(i + 1)
            			cur = cur[:len(cur)-1]
            		}
            	}
            	rec(0)
            	return
            }

            func main() {
            	fmt.Println(subsets([]int{1, 2, 3}))
            }
        """, """
            import java.util.*;

            public class Main {
                static List<List<Integer>> out = new ArrayList<>();
                static List<Integer> cur = new ArrayList<>();

                static void go(int[] a, int start) {
                    out.add(new ArrayList<>(cur));
                    for (int i = start; i < a.length; i++) {
                        cur.add(a[i]);
                        go(a, i + 1);
                        cur.remove(cur.size() - 1);
                    }
                }
                public static void main(String[] args) {
                    go(new int[]{1, 2, 3}, 0);
                    System.out.println(out);
                }
            }
        """),
        md="""
            ## Template

            ```
            def go(state):
                if complete(state): record(copy of state); return
                for choice in choices(state):
                    apply(choice)
                    go(state)
                    undo(choice)
            ```

            ## Key decisions

            - **`start` index** stops the same combination appearing in different orders.
            - Recurse with `i + 1` to use each element once, or `i` to reuse it.
            - **Duplicates:** sort, then skip `a[i] == a[i-1]` when `i > start`.
            - **Copy** when you record; the working list keeps changing.

            ## Pruning

            Stop a branch as soon as it cannot succeed, for example when the remaining target is smaller than the next (sorted) candidate.
        """,
        qa=[("Why does Go need slices.Clone when recording a subset?",
             "The working slice shares its backing array, so later appends would overwrite saved results.", "intermediate")],
        points=["Choose, explore, undo", "start index avoids permutations", "Record a copy", "Prune early"],
        practice=["subsets", "combination-sum", "palindrome-partitioning"],
    )


def permutations():
    a = [1, 2, 3]
    out, cur, used, steps = [], [], set(), [step("Order matters", "setup", "Permutations",
                                                 "Any unused element may come next, so there is no `start` index, just a **used** set.",
                                                 A(a), S([], title="current"))]

    def go():
        if len(cur) == len(a):
            out.append("".join(map(str, cur)))
        steps.append(step("".join(map(str, cur)) or "start", "solution" if len(cur) == len(a) else "technique",
                          f"Current {cur}", "A complete ordering: record it." if len(cur) == len(a) else "Pick any unused element.",
                          A(a, tones={a.index(x): "dim" for x in cur}), S(cur, title="current"), A(out, title="found", index=False)))
        if len(cur) == len(a):
            return
        for x in a:
            if x in used:
                continue
            used.add(x)
            cur.append(x)
            go()
            cur.pop()
            used.remove(x)

    go()
    lesson(
        MOD, "permutations",
        title="Backtracking: permutations", level="intermediate",
        summary="Generate orderings and arrangements, and count how big the search really is.",
        goals=[("Track used elements", 1), ("Estimate n! growth", len(steps) - 1)],
        steps=steps[:12],
        template=("All permutations", """
            def permutations(a):
                out, cur, used = [], [], [False] * len(a)
                def go():
                    if len(cur) == len(a):
                        out.append(cur[:])
                        return
                    for i, x in enumerate(a):
                        if not used[i]:
                            used[i] = True
                            cur.append(x)
                            go()
                            cur.pop()
                            used[i] = False
                go()
                return out

            print(permutations([1, 2, 3]))
        """, """
            package main

            import (
            	"fmt"
            	"slices"
            )

            func permutations(a []int) (out [][]int) {
            	var rec func(int)
            	rec = func(k int) {
            		if k == len(a) {
            			out = append(out, slices.Clone(a))
            			return
            		}
            		for i := k; i < len(a); i++ {
            			a[k], a[i] = a[i], a[k]
            			rec(k + 1)
            			a[k], a[i] = a[i], a[k]
            		}
            	}
            	rec(0)
            	return
            }

            func main() {
            	fmt.Println(permutations([]int{1, 2, 3}))
            }
        """, """
            import java.util.*;

            public class Main {
                static List<String> out = new ArrayList<>();

                static void go(String left, String built) {
                    if (left.isEmpty()) { out.add(built); return; }
                    for (int i = 0; i < left.length(); i++)
                        go(left.substring(0, i) + left.substring(i + 1), built + left.charAt(i));
                }
                public static void main(String[] args) {
                    go("123", "");
                    System.out.println(out);
                }
            }
        """),
        md="""
            ## Growth

            n! is 720 for n=6, 3.6 million for n=10 and 1.3×10¹² for n=15. Exhaustive permutation search is only for small n.

            ## Variants

            - **In place by swapping:** position k takes each remaining element in turn.
            - **Duplicates:** sort, and skip an element equal to the previous one that is currently unused.
            - **Next permutation:** find the last rise, swap it with the next larger element to its right, and reverse the suffix.

            ## Beyond brute force

            When the question only asks for a count or a best value, look for dynamic programming over a bitmask (n ≤ 20): O(2ⁿ·n) beats n!.
        """,
        qa=[("How would you avoid duplicate permutations of [1,1,2]?",
             "Sort, and skip a[i] when it equals a[i-1] and a[i-1] has not been used in the current prefix.", "intermediate")],
        points=["used[] instead of start", "n! grows extremely fast", "Bitmask DP for optimisation"],
        practice=["permutations", "letter-combinations", "generate-parentheses"],
    )


def constraints():
    n = 4
    board = [["."] * n for _ in range(n)]
    steps = [step("Queens", "problem", "Place 4 queens so none attack",
                  "One queen per row. Try each column, reject attacked squares **immediately**, and back up when a row has no option.", Gr(board))]
    cols = []

    def attacked(r, c):
        return any(x == c or abs(x - c) == r - i for i, x in enumerate(cols))

    def go(r):
        if r == n:
            return True
        for c in range(n):
            if attacked(r, c):
                continue
            board[r][c] = "Q"
            cols.append(c)
            steps.append(step(f"row {r} col {c}", "technique", f"Try row {r}, column {c}", "No conflict with the queens above.",
                              Gr(board, tones={f"{r},{c}": "active"})))
            if go(r + 1):
                return True
            cols.pop()
            board[r][c] = "."
            steps.append(step(f"undo {r},{c}", "tradeoff", f"Undo row {r}, column {c}", "That choice leads nowhere. Remove it and try the next column.",
                              Gr(board, tones={f"{r},{c}": "bad"})))
        return False

    go(0)
    steps.append(step("Solved", "solution", "A valid placement", "Pruning skipped most of the 256 column combinations.",
                      Gr(board, tones={f"{i},{c}": "found" for i, c in enumerate(cols)})))
    lesson(
        MOD, "constraint-search",
        title="Constraint search: N-Queens and grids", level="advanced",
        summary="Prune aggressively, mark and unmark cells, and keep constraint checks O(1).",
        goals=[("Undo state on the way back", 1), ("Make checks constant time with sets", len(steps) - 1)],
        steps=steps,
        template=("Count N-Queens solutions", """
            def queens(n):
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

            print([queens(n) for n in range(1, 9)])
        """, """
            package main

            import "fmt"

            func queens(n int) int {
            	var rec func(r, cols, d1, d2 int) int
            	rec = func(r, cols, d1, d2 int) int {
            		if r == n {
            			return 1
            		}
            		total := 0
            		for c := 0; c < n; c++ {
            			a, b := 1<<(r-c+n), 1<<(r+c)
            			if cols&(1<<c) != 0 || d1&a != 0 || d2&b != 0 {
            				continue
            			}
            			total += rec(r+1, cols|1<<c, d1|a, d2|b)
            		}
            		return total
            	}
            	return rec(0, 0, 0, 0)
            }

            func main() {
            	for n := 1; n <= 8; n++ {
            		fmt.Print(queens(n), " ")
            	}
            }
        """, """
            public class Main {
                static int queens(int n, int r, int cols, int d1, int d2) {
                    if (r == n) return 1;
                    int total = 0;
                    for (int c = 0; c < n; c++) {
                        int a = 1 << (r - c + n), b = 1 << (r + c);
                        if ((cols & (1 << c)) != 0 || (d1 & a) != 0 || (d2 & b) != 0) continue;
                        total += queens(n, r + 1, cols | 1 << c, d1 | a, d2 | b);
                    }
                    return total;
                }
                public static void main(String[] args) {
                    for (int n = 1; n <= 8; n++) System.out.print(queens(n, 0, 0, 0, 0) + " ");
                }
            }
        """),
        md="""
            ## Making checks cheap

            A queen at (r, c) occupies column c and the diagonals `r − c` and `r + c`. Three sets (or bitmasks) give O(1) checks.

            ## Grid search

            For word search, mark the current cell before recursing and **restore it** afterwards. The visited state belongs to the current path, not to the whole search.

            ## Pruning strength

            Good pruning changes what is feasible: check constraints as early as possible, try the most constrained variable first, and stop at the first solution when only one is needed.
        """,
        qa=[("Why must a grid-search mark be undone, unlike in flood fill?",
             "Word search explores paths: a cell unusable on one path may be needed on another. Flood fill only cares whether a cell was reached at all.", "intermediate")],
        points=["Prune before recursing", "Restore state after each branch", "Sets or bitmasks for O(1) checks"],
        practice=["word-search", "n-queens-count", "generate-parentheses"],
    )


def build():
    subsets(); permutations(); constraints()
