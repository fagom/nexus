from lib import A, M, lesson, step

MOD = "two-pointers"


def opposite():
    a, t = [1, 3, 4, 6, 8, 11], 10
    steps = [step("Sorted", "setup", f"Find a pair summing to {t} in a sorted array",
                  "Start one pointer at each end. The array is sorted, so each comparison safely removes one element.",
                  A(a, ptr={"l": 0, "r": len(a) - 1}))]
    l, r, gone = 0, len(a) - 1, {}
    while l < r:
        s = a[l] + a[r]
        tones = {**gone, l: "active", r: "active"}
        if s == t:
            steps.append(step("Found", "solution", f"{a[l]} + {a[r]} = {t}", "Done in one pass with no extra memory.",
                              A(a, ptr={"l": l, "r": r}, tones={**gone, l: "found", r: "found"})))
            break
        big = s > t
        steps.append(step(f"{a[l]}+{a[r]}", "technique", f"{a[l]} + {a[r]} = {s}: too {'big' if big else 'small'}",
                          (f"Even the smallest partner makes {a[r]} overshoot, so **{a[r]}** can't be in any pair. Move `r` left."
                           if big else
                           f"Even the largest partner leaves {a[l]} short, so **{a[l]}** can't be in any pair. Move `l` right."),
                          A(a, ptr={"l": l, "r": r}, tones=tones)))
        gone[r if big else l] = "dim"
        if big:
            r -= 1
        else:
            l += 1
    lesson(
        MOD, "opposite-ends",
        title="Two pointers from both ends", level="beginner",
        summary="On sorted or symmetric data, move two indices inward and discard one candidate per step.",
        goals=[("Explain why each move is safe", 1), ("Apply it to pairs, palindromes and containers", len(steps) - 1)],
        steps=steps,
        template=("Pair with a target sum", """
            def pair(a, t):
                l, r = 0, len(a) - 1
                while l < r:
                    s = a[l] + a[r]
                    if s == t:
                        return [l, r]
                    if s < t:
                        l += 1
                    else:
                        r -= 1
                return []

            print(pair([1, 3, 4, 6, 8, 11], 10))
        """, """
            package main

            import "fmt"

            func pair(a []int, t int) []int {
            	l, r := 0, len(a)-1
            	for l < r {
            		switch s := a[l] + a[r]; {
            		case s == t:
            			return []int{l, r}
            		case s < t:
            			l++
            		default:
            			r--
            		}
            	}
            	return nil
            }

            func main() {
            	fmt.Println(pair([]int{1, 3, 4, 6, 8, 11}, 10))
            }
        """, """
            import java.util.Arrays;

            public class Main {
                static int[] pair(int[] a, int t) {
                    int l = 0, r = a.length - 1;
                    while (l < r) {
                        int s = a[l] + a[r];
                        if (s == t) return new int[]{l, r};
                        if (s < t) l++; else r--;
                    }
                    return new int[0];
                }
                public static void main(String[] args) {
                    System.out.println(Arrays.toString(pair(new int[]{1, 3, 4, 6, 8, 11}, 10)));
                }
            }
        """),
        md="""
            ## When to use it

            The input is **sorted** (or sorting is allowed), or the structure is **symmetric**: palindromes, reversing, the widest container.

            ## The argument you must be able to make

            Each step discards one index, and you have to say why nothing is lost. For pair sums: if `a[l] + a[r] > t`, then `a[r]` added to anything at or right of `l` is also too big. For the container problem: the shorter wall limits the area, and keeping it while narrowing can only shrink the result, so move it.

            ## Cost

            O(n) after sorting, O(1) extra space. Compare with the hash-map solution to two-sum: O(n) time but O(n) space, and it keeps the original indices.
        """,
        qa=[("Why can't you use this on an unsorted array?",
             "Without order, a sum that is too big tells you nothing about which pointer to move.", "beginner"),
            ("In the container-with-most-water problem, why move the shorter side?",
             "Any container that keeps the shorter side and is narrower cannot hold more, so that side is finished.", "intermediate")],
        points=["Sorted or symmetric input", "Justify every discarded candidate", "O(1) extra space"],
        practice=["valid-palindrome", "container-with-most-water", "trapping-rain-water"],
    )


def read_write():
    a = [1, 1, 2, 2, 2, 3, 4, 4]
    b = list(a)
    w, steps = 1, [step("Problem", "problem", "Remove duplicates in place",
                        "The array is sorted. Keep one of each value without a second array. One pointer **reads**, the other marks where to **write**.",
                        A(b, ptr={"write": 1, "read": 1}))]
    for r in range(1, len(a)):
        new = b[r] != b[w - 1]
        if new:
            b[w] = b[r]
            w += 1
        steps.append(step(f"read {r}", "solution" if new else "technique",
                          f"{a[r]} is {'new: write it' if new else 'a repeat: skip'}",
                          "Everything left of `write` is the finished result." if new else "Only the read pointer advances.",
                          A(b, ptr={"write": min(w, len(a) - 1), "read": r},
                            tones={**{i: "done" for i in range(w)}, r: "found" if new else "active"})))
    steps.append(step("Result", "recap", f"The first {w} cells are the answer",
                      "Return the new length. Whatever is beyond it doesn't matter.",
                      A(b, tones={i: ("found" if i < w else "dim") for i in range(len(b))})))
    lesson(
        MOD, "read-write",
        title="Read and write pointers", level="beginner",
        summary="Compact or partition an array in place with a fast reader and a slow writer.",
        goals=[("State the invariant of the write pointer", 1), ("Filter an array in O(1) space", len(steps) - 1)],
        steps=steps,
        template=("Remove duplicates from a sorted array", """
            def dedupe(a):
                w = 1
                for r in range(1, len(a)):
                    if a[r] != a[w - 1]:
                        a[w] = a[r]
                        w += 1
                return a[:w]

            print(dedupe([1, 1, 2, 2, 2, 3, 4, 4]))
        """, """
            package main

            import "fmt"

            func dedupe(a []int) []int {
            	w := 1
            	for r := 1; r < len(a); r++ {
            		if a[r] != a[w-1] {
            			a[w] = a[r]
            			w++
            		}
            	}
            	return a[:w]
            }

            func main() {
            	fmt.Println(dedupe([]int{1, 1, 2, 2, 2, 3, 4, 4}))
            }
        """, """
            import java.util.Arrays;

            public class Main {
                static int[] dedupe(int[] a) {
                    int w = 1;
                    for (int r = 1; r < a.length; r++)
                        if (a[r] != a[w - 1]) a[w++] = a[r];
                    return Arrays.copyOf(a, w);
                }
                public static void main(String[] args) {
                    System.out.println(Arrays.toString(dedupe(new int[]{1, 1, 2, 2, 2, 3, 4, 4})));
                }
            }
        """),
        md="""
            ## The invariant

            **Everything before `write` is correct and final.** `read` scans every element once and decides whether it joins that prefix.

            ## Family of problems

            - Remove duplicates or a given value.
            - Move zeroes to the end while keeping order (write non-zeroes, then fill).
            - Partition for quicksort.
            - **Three-way partition** (Dutch national flag): pointers `low`, `mid`, `high` sort an array of 0s, 1s and 2s in one pass.

            ## Cost

            O(n) time, O(1) space. It is stable when you only copy forward, and not stable when you swap from the far end.
        """,
        qa=[("How do you sort an array of 0, 1 and 2 in one pass?",
             "Keep boundaries low and high and a cursor mid. Swap 0s to low, 2s to high, and leave 1s. After swapping with high, don't advance mid, because the new value is unexamined.", "intermediate")],
        points=["Write pointer marks the finished prefix", "One pass, constant space", "Swapping from the end loses order"],
        practice=["move-zeroes", "sort-colors"],
    )


def three_sum():
    a = sorted([-1, 0, 1, 2, -1, -4])
    found = []
    steps = [step("Sort", "setup", "Sort first",
                  "We want all unique triples summing to 0. Sorting lets us skip duplicates and use two pointers.",
                  A(a))]
    for i, x in enumerate(a[:-2]):
        if x > 0:
            break
        if i and a[i - 1] == x:
            steps.append(step("Skip", "insight", f"Skip the repeated {x}",
                              "Fixing the same first value again would only produce the same triples.",
                              A(a, ptr={"i": i}, tones={i: "dim"}), A([str(t) for t in found], title="found", index=False)))
            continue
        l, r = i + 1, len(a) - 1
        while l < r:
            s = x + a[l] + a[r]
            if s == 0:
                found.append([x, a[l], a[r]])
                steps.append(step("Hit", "solution", f"{x} + {a[l]} + {a[r]} = 0",
                                  "Record it, then move both pointers past equal values.",
                                  A(a, ptr={"i": i, "l": l, "r": r}, tones={i: "blue", l: "found", r: "found"}),
                                  A([str(t) for t in found], title="found", index=False)))
                l, r = l + 1, r - 1
                while l < r and a[l] == a[l - 1]:
                    l += 1
            else:
                steps.append(step(f"{s:+d}", "technique", f"Sum is {s}: {'raise it' if s < 0 else 'lower it'}",
                                  f"Move `{'l' if s < 0 else 'r'}`.",
                                  A(a, ptr={"i": i, "l": l, "r": r}, tones={i: "blue", l: "active", r: "active"}),
                                  A([str(t) for t in found], title="found", index=False)))
                if s < 0:
                    l += 1
                else:
                    r -= 1
    lesson(
        MOD, "k-sum",
        title="3Sum and k-sum", level="intermediate",
        summary="Fix one element and run two pointers on the rest, skipping duplicates correctly.",
        goals=[("Reduce 3Sum to repeated 2Sum", 1), ("Avoid duplicate triples without a set", len(steps) - 1)],
        steps=steps,
        template=("All unique triples summing to zero", """
            def three_sum(a):
                a.sort()
                out = []
                for i, x in enumerate(a):
                    if x > 0:
                        break
                    if i and a[i - 1] == x:
                        continue
                    l, r = i + 1, len(a) - 1
                    while l < r:
                        s = x + a[l] + a[r]
                        if s < 0:
                            l += 1
                        elif s > 0:
                            r -= 1
                        else:
                            out.append([x, a[l], a[r]])
                            l, r = l + 1, r - 1
                            while l < r and a[l] == a[l - 1]:
                                l += 1
                return out

            print(three_sum([-1, 0, 1, 2, -1, -4]))
        """, """
            package main

            import (
            	"fmt"
            	"slices"
            )

            func threeSum(a []int) [][]int {
            	slices.Sort(a)
            	var out [][]int
            	for i, x := range a {
            		if x > 0 {
            			break
            		}
            		if i > 0 && a[i-1] == x {
            			continue
            		}
            		l, r := i+1, len(a)-1
            		for l < r {
            			switch s := x + a[l] + a[r]; {
            			case s < 0:
            				l++
            			case s > 0:
            				r--
            			default:
            				out = append(out, []int{x, a[l], a[r]})
            				l, r = l+1, r-1
            				for l < r && a[l] == a[l-1] {
            					l++
            				}
            			}
            		}
            	}
            	return out
            }

            func main() {
            	fmt.Println(threeSum([]int{-1, 0, 1, 2, -1, -4}))
            }
        """, """
            import java.util.*;

            public class Main {
                static List<List<Integer>> threeSum(int[] a) {
                    Arrays.sort(a);
                    List<List<Integer>> out = new ArrayList<>();
                    for (int i = 0; i < a.length && a[i] <= 0; i++) {
                        if (i > 0 && a[i - 1] == a[i]) continue;
                        int l = i + 1, r = a.length - 1;
                        while (l < r) {
                            int s = a[i] + a[l] + a[r];
                            if (s < 0) l++;
                            else if (s > 0) r--;
                            else {
                                out.add(List.of(a[i], a[l++], a[r--]));
                                while (l < r && a[l] == a[l - 1]) l++;
                            }
                        }
                    }
                    return out;
                }
                public static void main(String[] args) {
                    System.out.println(threeSum(new int[]{-1, 0, 1, 2, -1, -4}));
                }
            }
        """),
        md="""
            ## Reduction

            `a + b + c = 0` is the same as, for each `a`, finding a pair with sum `−a` in the part after it. That is n rounds of an O(n) scan: **O(n²)** total.

            ## Duplicates

            1. Skip a first element equal to the previous one.
            2. After a match, advance past equal values.

            This beats collecting into a set, which costs memory and hides whether you understand where duplicates come from.

            ## k-sum

            Recurse: fix one element and solve (k−1)-sum on the rest, down to 2-sum with two pointers. Cost O(n^(k−1)). For 4-sum, pairing sums in a hash map gives O(n²) at the price of more memory and messier de-duplication.
        """,
        qa=[("Can 3Sum be solved much faster than O(n²)?",
             "No substantially faster general algorithm is known, and the problem is used as a hardness assumption.", "advanced")],
        points=["Sort, fix one, two-pointer the rest", "Skip duplicates at both levels", "Stop early when the smallest value is positive"],
        practice=["three-sum", "two-sum"],
    )


def build():
    opposite(); read_write(); three_sum()
