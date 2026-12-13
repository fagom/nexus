from lib import A, M, lesson, step

MOD = "binary-search"


def trace(a, label, goal, note):
    """Generic lower-bound trace over indices [0, len(a)) with predicate goal(i)."""
    lo, hi, steps = 0, len(a), []
    while lo < hi:
        mid = (lo + hi) // 2
        ok = goal(mid)
        tones = {i: "dim" for i in range(len(a)) if i < lo or i >= hi}
        tones[mid] = "found" if ok else "bad"
        ptr = {"lo": lo, "mid": mid}
        if hi < len(a):
            ptr["hi"] = hi
        steps.append(step(f"mid = {mid}", "technique", note(mid, ok),
                          f"Range [{lo}, {hi}). " + ("The answer is here or to the left: `hi = mid`." if ok else "The answer is to the right: `lo = mid + 1`."),
                          A(a, ptr=ptr, tones=tones, title=label)))
        if ok:
            hi = mid
        else:
            lo = mid + 1
    return lo, steps


def bounds():
    a, t = [1, 3, 5, 5, 5, 8, 10, 13], 5
    first, mid_steps = trace(a, f"first index with a[i] ≥ {t}", lambda i: a[i] >= t,
                             lambda i, ok: f"a[{i}] = {a[i]} {'≥' if ok else '<'} {t}")
    steps = [step("Idea", "setup", "Find a boundary, not a value",
                  "For a sorted array, `a[i] ≥ t` is false, false … then true, true. Binary search finds where it flips.",
                  A(a, notes={i: ("T" if v >= t else "F") for i, v in enumerate(a)}))] + mid_steps
    steps.append(step("Answer", "solution", f"First {t} is at index {first}",
                      "`lo == hi` is the boundary. The last occurrence is `lower_bound(t+1) − 1`.",
                      A(a, ptr={"lo": first}, tones={first: "found"})))
    lesson(
        MOD, "bounds",
        title="Binary search and boundaries", level="beginner",
        summary="One template that finds the first position where a condition becomes true.",
        goals=[("Write lower-bound without off-by-one errors", 1), ("Derive upper bound and counts from it", len(steps) - 1)],
        steps=steps,
        template=("Lower and upper bound", """
            def lower_bound(a, t):
                lo, hi = 0, len(a)
                while lo < hi:
                    mid = (lo + hi) // 2
                    if a[mid] >= t:
                        hi = mid
                    else:
                        lo = mid + 1
                return lo

            a = [1, 3, 5, 5, 5, 8, 10, 13]
            print(lower_bound(a, 5), lower_bound(a, 6) - 1, lower_bound(a, 99))
        """, """
            package main

            import "fmt"

            func lowerBound(a []int, t int) int {
            	lo, hi := 0, len(a)
            	for lo < hi {
            		mid := lo + (hi-lo)/2
            		if a[mid] >= t {
            			hi = mid
            		} else {
            			lo = mid + 1
            		}
            	}
            	return lo
            }

            func main() {
            	a := []int{1, 3, 5, 5, 5, 8, 10, 13}
            	fmt.Println(lowerBound(a, 5), lowerBound(a, 6)-1, lowerBound(a, 99))
            }
        """, """
            public class Main {
                static int lowerBound(int[] a, int t) {
                    int lo = 0, hi = a.length;
                    while (lo < hi) {
                        int mid = lo + (hi - lo) / 2;
                        if (a[mid] >= t) hi = mid; else lo = mid + 1;
                    }
                    return lo;
                }
                public static void main(String[] args) {
                    int[] a = {1, 3, 5, 5, 5, 8, 10, 13};
                    System.out.println(lowerBound(a, 5) + " " + (lowerBound(a, 6) - 1) + " " + lowerBound(a, 99));
                }
            }
        """),
        md="""
            ## One template

            Search the half-open range `[lo, hi)` for the first index where `pred(i)` is true. Invariant: everything before `lo` is false and everything from `hi` on is true. When they meet, that is the answer; `n` means "never true".

            ## Why this form

            - `hi = mid` and `lo = mid + 1` always shrink the range, so it cannot loop forever.
            - `mid = lo + (hi - lo) // 2` avoids overflow in fixed-width integers.

            ## Libraries

            Python `bisect_left` / `bisect_right`, Go `slices.BinarySearch` and `sort.Search`, Java `Arrays.binarySearch` (which returns *some* match, not necessarily the first).
        """,
        qa=[("How do you count occurrences of t in a sorted array?",
             "upper_bound(t) − lower_bound(t).", "beginner")],
        points=["Search for where a predicate flips", "Half-open range, hi = mid, lo = mid + 1", "Result n means not found"],
        practice=["binary-search", "time-based-kv-store", "find-min-rotated"],
    )


def rotated():
    a, t = [8, 10, 13, 1, 3, 5, 6], 3
    lo, hi, steps = 0, len(a) - 1, [step("Rotated", "problem", "A sorted array, rotated",
                                          f"Find {t}. It isn't sorted end to end, but **at least one half around mid always is**.",
                                          A(a))]
    while lo <= hi:
        mid = (lo + hi) // 2
        tones = {i: "dim" for i in range(len(a)) if i < lo or i > hi}
        tones[mid] = "active"
        if a[mid] == t:
            tones[mid] = "found"
            steps.append(step("Found", "solution", f"a[{mid}] = {t}", "Done.", A(a, ptr={"lo": lo, "mid": mid, "hi": hi}, tones=tones)))
            break
        left_sorted = a[lo] <= a[mid]
        inside = a[lo] <= t < a[mid] if left_sorted else a[mid] < t <= a[hi]
        side = "left" if left_sorted else "right"
        go_left = inside if left_sorted else not inside
        steps.append(step(f"mid = {mid}", "technique", f"The {side} half is sorted",
                          f"{t} is {'inside' if inside else 'outside'} its range, so go **{'left' if go_left else 'right'}**.",
                          A(a, ptr={"lo": lo, "mid": mid, "hi": hi}, tones=tones)))
        if go_left:
            hi = mid - 1
        else:
            lo = mid + 1
    lesson(
        MOD, "rotated-arrays",
        title="Searching rotated arrays", level="intermediate",
        summary="Binary search still works when you can decide which half to discard.",
        goals=[("Identify the sorted half", 1), ("Find the rotation point", len(steps) - 1)],
        steps=steps,
        template=("Search in a rotated sorted array", """
            def search(a, t):
                lo, hi = 0, len(a) - 1
                while lo <= hi:
                    mid = (lo + hi) // 2
                    if a[mid] == t:
                        return mid
                    if a[lo] <= a[mid]:
                        if a[lo] <= t < a[mid]:
                            hi = mid - 1
                        else:
                            lo = mid + 1
                    elif a[mid] < t <= a[hi]:
                        lo = mid + 1
                    else:
                        hi = mid - 1
                return -1

            print(search([8, 10, 13, 1, 3, 5, 6], 3))
        """, """
            package main

            import "fmt"

            func search(a []int, t int) int {
            	lo, hi := 0, len(a)-1
            	for lo <= hi {
            		mid := lo + (hi-lo)/2
            		if a[mid] == t {
            			return mid
            		}
            		if a[lo] <= a[mid] {
            			if a[lo] <= t && t < a[mid] {
            				hi = mid - 1
            			} else {
            				lo = mid + 1
            			}
            		} else if a[mid] < t && t <= a[hi] {
            			lo = mid + 1
            		} else {
            			hi = mid - 1
            		}
            	}
            	return -1
            }

            func main() {
            	fmt.Println(search([]int{8, 10, 13, 1, 3, 5, 6}, 3))
            }
        """, """
            public class Main {
                static int search(int[] a, int t) {
                    int lo = 0, hi = a.length - 1;
                    while (lo <= hi) {
                        int mid = lo + (hi - lo) / 2;
                        if (a[mid] == t) return mid;
                        if (a[lo] <= a[mid]) {
                            if (a[lo] <= t && t < a[mid]) hi = mid - 1; else lo = mid + 1;
                        } else if (a[mid] < t && t <= a[hi]) lo = mid + 1;
                        else hi = mid - 1;
                    }
                    return -1;
                }
                public static void main(String[] args) {
                    System.out.println(search(new int[]{8, 10, 13, 1, 3, 5, 6}, 3));
                }
            }
        """),
        md="""
            ## Key observation

            A rotation makes two sorted runs. Around any `mid`, one side lies entirely within a run, so you can test in O(1) whether the target belongs there.

            ## Finding the minimum

            Compare `a[mid]` with `a[hi]`: if `a[mid] > a[hi]`, the minimum is right of mid; otherwise it is at mid or left.

            ## Duplicates

            With repeated values, `a[lo] == a[mid] == a[hi]` gives no information. Shrink both ends by one; the worst case becomes O(n).
        """,
        qa=[("Why does duplication break O(log n)?",
             "An array of all equal values with one different element gives no way to decide which half holds it.", "advanced")],
        points=["One half is always sorted", "Test whether the target lies in that half", "Duplicates can force O(n)"],
        practice=["search-rotated-array", "find-min-rotated"],
    )


def on_answer():
    piles, h = [3, 6, 7, 11], 8
    speeds = list(range(1, 12))
    hours = {s: sum((p + s - 1) // s for p in piles) for s in speeds}
    idx, mid_steps = trace(speeds, "speed", lambda i: hours[speeds[i]] <= h,
                           lambda i, ok: f"speed {speeds[i]} needs {hours[speeds[i]]} h: {'fits' if ok else 'too slow'}")
    steps = [step("Reframe", "problem", "Search the answer space",
                  f"Eat piles {piles} within {h} hours. What is the slowest speed that works? We can't compute it directly, but we can **check** any speed in O(n).",
                  A(piles, title="piles"), A(speeds, title="candidate speeds")),
             step("Monotonic", "insight", "Feasibility flips once",
                  "If a speed works, every faster speed works too. So the candidates read false … false, true … true.",
                  A(speeds, notes={i: ("T" if hours[s] <= h else "F") for i, s in enumerate(speeds)}, title="speed"))] + mid_steps
    steps.append(step("Answer", "solution", f"Minimum speed: {speeds[idx]}",
                      "Cost: O(n log M), where M is the largest pile.", A(speeds, tones={idx: "found"}, title="speed")))
    lesson(
        MOD, "search-on-answer",
        title="Binary search on the answer", level="advanced",
        summary="When you can cheaply check a candidate and feasibility is monotonic, binary search the answer itself.",
        goals=[("Spot minimise-the-maximum problems", 0), ("Write a feasibility check and bounds", 1)],
        steps=steps,
        template=("Minimum eating speed", """
            def min_speed(piles, h):
                lo, hi = 1, max(piles)
                while lo < hi:
                    mid = (lo + hi) // 2
                    if sum((p + mid - 1) // mid for p in piles) <= h:
                        hi = mid
                    else:
                        lo = mid + 1
                return lo

            print(min_speed([3, 6, 7, 11], 8))
        """, """
            package main

            import (
            	"fmt"
            	"slices"
            )

            func minSpeed(piles []int, h int) int {
            	lo, hi := 1, slices.Max(piles)
            	for lo < hi {
            		mid := (lo + hi) / 2
            		hours := 0
            		for _, p := range piles {
            			hours += (p + mid - 1) / mid
            		}
            		if hours <= h {
            			hi = mid
            		} else {
            			lo = mid + 1
            		}
            	}
            	return lo
            }

            func main() {
            	fmt.Println(minSpeed([]int{3, 6, 7, 11}, 8))
            }
        """, """
            import java.util.Arrays;

            public class Main {
                static int minSpeed(int[] piles, int h) {
                    int lo = 1, hi = Arrays.stream(piles).max().getAsInt();
                    while (lo < hi) {
                        int mid = (lo + hi) / 2;
                        long hours = 0;
                        for (int p : piles) hours += (p + mid - 1) / mid;
                        if (hours <= h) hi = mid; else lo = mid + 1;
                    }
                    return lo;
                }
                public static void main(String[] args) {
                    System.out.println(minSpeed(new int[]{3, 6, 7, 11}, 8));
                }
            }
        """),
        md="""
            ## Recipe

            1. State the answer as a number: speed, capacity, days, distance.
            2. Write `feasible(x)`, usually a greedy pass in O(n).
            3. Check monotonicity: if x works, does x+1 work?
            4. Pick bounds that certainly contain the answer and run lower-bound.

            ## Signals

            "Minimise the largest…", "maximise the smallest…", "smallest capacity such that…".

            ## Real-world echo

            Capacity planning does the same: load-test at a replica count, decide pass or fail, and search for the smallest fleet that meets the SLO.
        """,
        qa=[("How do you search a real-valued answer?",
             "Iterate a fixed number of times (around 100) or until hi − lo is below the tolerance.", "advanced")],
        points=["Check candidates instead of computing directly", "Needs monotonic feasibility", "O(check × log range)"],
        practice=["koko-eating-bananas", "median-two-sorted-arrays"],
    )


def build():
    bounds(); rotated(); on_answer()
