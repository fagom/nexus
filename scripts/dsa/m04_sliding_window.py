from lib import A, M, Q, lesson, step

MOD = "sliding-window"


def fixed():
    a, k = [2, 1, 5, 1, 3, 2], 3
    s = sum(a[:k])
    best = s
    steps = [step("First", "setup", f"Largest sum of {k} neighbours",
                  "Recomputing each window costs O(n·k). Build the first window once.",
                  A(a, window=(0, k - 1), tones={i: "active" for i in range(k)}), M({"sum": s, "best": best}, title="state"))]
    for r in range(k, len(a)):
        s += a[r] - a[r - k]
        improved = s > best
        best = max(best, s)
        steps.append(step(f"r = {r}", "solution" if improved else "technique", f"Add {a[r]}, drop {a[r - k]}",
                          f"The window sum becomes {s}{', a new best' if improved else ''}. Each element enters once and leaves once.",
                          A(a, window=(r - k + 1, r), ptr={"in": r, "out": r - k}, tones={r: "found", r - k: "bad"}),
                          M({"sum": s, "best": best}, title="state")))
    lesson(
        MOD, "fixed-window",
        title="Fixed-size windows", level="beginner",
        summary="Slide a window of size k, updating the answer by what enters and what leaves.",
        goals=[("Update window state in O(1)", 1), ("Recognise fixed-window questions", len(steps) - 1)],
        steps=steps,
        template=("Maximum sum of k consecutive elements", """
            def max_sum(a, k):
                s = best = sum(a[:k])
                for r in range(k, len(a)):
                    s += a[r] - a[r - k]
                    best = max(best, s)
                return best

            print(max_sum([2, 1, 5, 1, 3, 2], 3))
        """, """
            package main

            import "fmt"

            func maxSum(a []int, k int) int {
            	s := 0
            	for _, x := range a[:k] {
            		s += x
            	}
            	best := s
            	for r := k; r < len(a); r++ {
            		s += a[r] - a[r-k]
            		best = max(best, s)
            	}
            	return best
            }

            func main() {
            	fmt.Println(maxSum([]int{2, 1, 5, 1, 3, 2}, 3))
            }
        """, """
            public class Main {
                static int maxSum(int[] a, int k) {
                    int s = 0;
                    for (int i = 0; i < k; i++) s += a[i];
                    int best = s;
                    for (int r = k; r < a.length; r++) {
                        s += a[r] - a[r - k];
                        best = Math.max(best, s);
                    }
                    return best;
                }
                public static void main(String[] args) {
                    System.out.println(maxSum(new int[]{2, 1, 5, 1, 3, 2}, 3));
                }
            }
        """),
        md="""
            ## Shape of the solution

            1. Build the state for the first k elements.
            2. For each new element: add it, remove the one that fell out, record the answer.

            The state can be a sum, a count of characters, a number of distinct values or a deque of candidates. What matters is that **adding and removing are cheap**.

            ## Signals

            "Every k consecutive…", "substring of length k", "moving average", "within the last k events".

            ## In systems

            The same idea powers sliding-window rate limiters and streaming aggregations, where events are bucketed by time and old buckets expire.
        """,
        qa=[("What if you need the maximum of each window, not the sum?",
             "A removed maximum can't be undone with arithmetic. Keep a monotonic deque of candidates, giving O(n) overall.", "intermediate")],
        points=["Add the newcomer, remove the leaver", "O(n) regardless of k", "State must support removal"],
        practice=["permutation-in-string", "sliding-window-maximum"],
    )


def variable():
    text = "abcabdc"
    l, best, last, steps = 0, 0, {}, [
        step("Problem", "problem", "Longest substring without repeats",
             "Grow the window to the right. When it becomes invalid, shrink from the left until it is valid again.",
             A(list(text)), M({}, title="char → last index"))]
    for r, c in enumerate(text):
        jumped = c in last and last[c] >= l
        if jumped:
            prev = last[c]
            l = prev + 1
        last[c] = r
        best = max(best, r - l + 1)
        steps.append(step(f"r = {r}", "technique",
                          f"Add '{c}'" + (": repeat, move left edge" if jumped else ""),
                          (f"'{c}' was already inside at index {prev}. Jump `l` to {l}. " if jumped else "Still all unique. ")
                          + f"Window length {r - l + 1}, best **{best}**.",
                          A(list(text), ptr={"l": l, "r": r}, window=(l, r), tones={r: "bad" if jumped else "found"}),
                          M(last, tones={c: "active"}, title="char → last index")))
    lesson(
        MOD, "variable-window",
        title="Variable-size windows", level="intermediate",
        summary="Expand right, shrink left: longest or shortest subarray meeting a condition, in O(n).",
        goals=[("Apply the expand-then-shrink template", 0), ("Explain why it is O(n)", len(steps) - 1)],
        steps=steps,
        template=("Longest substring without repeating characters", """
            def longest(s):
                last, l, best = {}, 0, 0
                for r, c in enumerate(s):
                    if c in last and last[c] >= l:
                        l = last[c] + 1
                    last[c] = r
                    best = max(best, r - l + 1)
                return best

            print(longest("abcabdc"))
        """, """
            package main

            import "fmt"

            func longest(s string) int {
            	last := map[byte]int{}
            	l, best := 0, 0
            	for r := 0; r < len(s); r++ {
            		if i, ok := last[s[r]]; ok && i >= l {
            			l = i + 1
            		}
            		last[s[r]] = r
            		best = max(best, r-l+1)
            	}
            	return best
            }

            func main() {
            	fmt.Println(longest("abcabdc"))
            }
        """, """
            import java.util.*;

            public class Main {
                static int longest(String s) {
                    Map<Character, Integer> last = new HashMap<>();
                    int l = 0, best = 0;
                    for (int r = 0; r < s.length(); r++) {
                        Integer i = last.put(s.charAt(r), r);
                        if (i != null && i >= l) l = i + 1;
                        best = Math.max(best, r - l + 1);
                    }
                    return best;
                }
                public static void main(String[] args) {
                    System.out.println(longest("abcabdc"));
                }
            }
        """),
        md="""
            ## Template

            ```
            for r in range(n):
                add(a[r])
                while window is invalid:      # longest: shrink until valid
                    remove(a[l]); l += 1
                best = max(best, r - l + 1)
            ```

            For **shortest** windows, flip it: `while window is valid: record; remove(a[l]); l += 1`.

            ## Why O(n)

            The inner `while` looks quadratic, but `l` only moves forward and at most n times across the whole run.

            ## When it applies

            The condition must be **monotonic**: growing a window can only make it more invalid (for longest) or more valid (for shortest). With negative numbers, sums are not monotonic, so use prefix sums instead.
        """,
        qa=[("How would you count subarrays with exactly k distinct values?",
             "atMost(k) − atMost(k−1), where atMost counts r−l+1 for each r with a valid window.", "advanced")],
        points=["Both pointers only move right", "Validity must be monotonic", "Longest shrinks when invalid; shortest shrinks while valid"],
        practice=["longest-unique-substring", "character-replacement", "best-time-to-buy-sell"],
    )


def counts():
    s, t = "ADOBECODEBANC", "ABC"
    need = {c: t.count(c) for c in t}
    missing, l, best = len(t), 0, None
    steps = [step("Problem", "problem", "Smallest window containing A, B and C",
                  "Keep how many of each letter are still **needed**, plus a single `missing` counter so validity is O(1) to check.",
                  A(list(s)), M(need, title="still needed"))]
    for r, c in enumerate(s):
        if c in need:
            if need[c] > 0:
                missing -= 1
            need[c] -= 1
        if missing == 0:
            while s[l] not in need or need[s[l]] < 0:
                if s[l] in need:
                    need[s[l]] += 1
                l += 1
            if best is None or r - l < best[1] - best[0]:
                best = (l, r)
            steps.append(step(f"r = {r}", "solution", f"Covered: window '{s[l:r + 1]}'",
                              f"Surplus letters trimmed from the left. Best so far: **{s[best[0]:best[1] + 1]}**. Now drop `{s[l]}` to look for another.",
                              A(list(s), ptr={"l": l, "r": r}, window=(l, r), tones={l: "found", r: "found"}),
                              M(need, title="still needed")))
            need[s[l]] += 1
            missing += 1
            l += 1
        elif c in need and r < 6:
            steps.append(step(f"r = {r}", "technique", f"Take '{c}'", f"{missing} letter(s) still missing.",
                              A(list(s), ptr={"l": l, "r": r}, window=(l, r), tones={r: "active"}),
                              M(need, title="still needed")))
    steps.append(step("Answer", "recap", f"Minimum window: {s[best[0]:best[1] + 1]}", "Each index entered and left once.",
                      A(list(s), window=best, tones={i: "found" for i in range(best[0], best[1] + 1)})))
    lesson(
        MOD, "window-counts",
        title="Windows with frequency counts", level="advanced",
        summary="Track what the window still needs with a counter to solve minimum-window and anagram problems.",
        goals=[("Maintain a needed-counts map and a missing total", 0), ("Solve minimum window substring", len(steps) - 1)],
        steps=steps,
        template=("Minimum window substring", """
            from collections import Counter

            def min_window(s, t):
                need, missing = Counter(t), len(t)
                l, best = 0, (0, float("inf"))
                for r, c in enumerate(s):
                    if need[c] > 0:
                        missing -= 1
                    need[c] -= 1
                    if not missing:
                        while need[s[l]] < 0:
                            need[s[l]] += 1
                            l += 1
                        if r - l < best[1] - best[0]:
                            best = (l, r)
                        need[s[l]] += 1
                        missing += 1
                        l += 1
                return "" if best[1] == float("inf") else s[best[0]:best[1] + 1]

            print(min_window("ADOBECODEBANC", "ABC"))
        """, """
            package main

            import "fmt"

            func minWindow(s, t string) string {
            	var need [128]int
            	for i := range t {
            		need[t[i]]++
            	}
            	missing, l, start, size := len(t), 0, 0, len(s)+1
            	for r := 0; r < len(s); r++ {
            		if need[s[r]] > 0 {
            			missing--
            		}
            		need[s[r]]--
            		if missing == 0 {
            			for need[s[l]] < 0 {
            				need[s[l]]++
            				l++
            			}
            			if r-l+1 < size {
            				start, size = l, r-l+1
            			}
            			need[s[l]]++
            			missing++
            			l++
            		}
            	}
            	if size > len(s) {
            		return ""
            	}
            	return s[start : start+size]
            }

            func main() {
            	fmt.Println(minWindow("ADOBECODEBANC", "ABC"))
            }
        """, """
            public class Main {
                static String minWindow(String s, String t) {
                    int[] need = new int[128];
                    for (char c : t.toCharArray()) need[c]++;
                    int missing = t.length(), l = 0, start = 0, size = s.length() + 1;
                    for (int r = 0; r < s.length(); r++) {
                        if (need[s.charAt(r)]-- > 0) missing--;
                        if (missing == 0) {
                            while (need[s.charAt(l)] < 0) need[s.charAt(l++)]++;
                            if (r - l + 1 < size) { start = l; size = r - l + 1; }
                            need[s.charAt(l++)]++;
                            missing++;
                        }
                    }
                    return size > s.length() ? "" : s.substring(start, start + size);
                }
                public static void main(String[] args) {
                    System.out.println(minWindow("ADOBECODEBANC", "ABC"));
                }
            }
        """),
        md="""
            ## The bookkeeping

            - `need[c]` starts as the count of c in the target. It goes **negative** when the window has a surplus.
            - `missing` counts target characters not yet covered. The window is valid when it is 0, so you never compare whole maps.

            ## Flow

            Extend right until valid, trim surplus from the left, record, then drop one needed character and continue.

            ## Variants

            Find all anagrams or check for a permutation: a fixed window of length `len(t)` where `missing == 0` means a match. Longest repeating character replacement: a window is valid while `length − most frequent count ≤ k`.
        """,
        qa=[("In character replacement, why is it fine not to recompute the max frequency when shrinking?",
             "The answer only improves when a higher frequency appears, so a stale maximum never produces a longer invalid result.", "advanced")],
        points=["A single missing counter makes validity O(1)", "Negative need means surplus", "Fixed window for anagrams, variable for minimum cover"],
        practice=["min-window-substring", "permutation-in-string", "character-replacement"],
    )


def build():
    fixed(); variable(); counts()
