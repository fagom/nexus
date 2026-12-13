from lib import A, M, S, lesson, step

MOD = "foundations"


def big_o():
    arr = [3, 8, 12, 17, 21, 29, 35, 42]
    lesson(
        MOD, "big-o",
        title="Big-O: how cost grows", level="beginner",
        summary="Read the constraints, estimate the operations, and pick an algorithm that fits.",
        goals=[("Read time and space complexity off a piece of code", 0), ("Use input limits to choose an approach", 3)],
        steps=[
            step("Linear", "problem", "Looking at every item: O(n)",
                 "To find 35 in an unsorted array you may need to check every element. Double the input and the worst case doubles.",
                 A(arr, ptr={"i": 6}, tones={**{i: "done" for i in range(6)}, 6: "found"})),
            step("Quadratic", "problem", "Every pair: O(n²)",
                 ["Comparing each element with every later one costs n·(n−1)/2 steps: 28 for 8 items, **half a billion million** for 10⁹.",
                  "Nested loops over the same data are the usual sign."],
                 A(arr, ptr={"i": 1, "j": 4}, tones={1: "active", 4: "blue"})),
            step("Logarithmic", "insight", "Halving: O(log n)",
                 "If the array is sorted, check the middle and throw away half. A billion items need about 30 steps.",
                 A(arr, ptr={"lo": 4, "mid": 5, "hi": 7}, tones={0: "dim", 1: "dim", 2: "dim", 3: "dim", 5: "active"})),
            step("Budget", "technique", "Work backwards from the limits",
                 ["A judge or an interviewer's n tells you what will pass. Roughly 10⁸ simple operations fit in a second (less in Python).",
                  "n ≤ 20 → exponential is fine. n ≤ 5,000 → O(n²). n ≤ 10⁵–10⁶ → O(n log n) or O(n). n ≥ 10⁹ → O(log n) or a formula."],
                 M([("n ≤ 20", "O(2ⁿ)"), ("n ≤ 500", "O(n³)"), ("n ≤ 5,000", "O(n²)"),
                    ("n ≤ 10⁶", "O(n log n)"), ("n ≥ 10⁹", "O(log n)")], title="limit → target"),
                 interview="Say the target complexity out loud before coding. It shows you are choosing, not guessing."),
            step("Space", "tradeoff", "Trading memory for time",
                 "A hash map of values already seen turns many O(n²) searches into O(n), at the price of O(n) extra memory. Recursion also costs space: one stack frame per level.",
                 A(arr, ptr={"i": 4}, tones={4: "active"}), M({3: 0, 8: 1, 12: 2, 17: 3}, title="seen")),
        ],
        template=("Count the steps", """
            def linear(a, x):
                steps = 0
                for v in a:
                    steps += 1
                    if v == x: break
                return steps

            def binary(a, x):
                lo, hi, steps = 0, len(a) - 1, 0
                while lo <= hi:
                    steps += 1
                    mid = (lo + hi) // 2
                    if a[mid] == x: break
                    if a[mid] < x: lo = mid + 1
                    else: hi = mid - 1
                return steps

            for n in (10, 1_000, 1_000_000):
                a = list(range(n))
                print(n, linear(a, n - 1), binary(a, n - 1))
        """, """
            package main

            import "fmt"

            func linear(a []int, x int) int {
            	steps := 0
            	for _, v := range a {
            		steps++
            		if v == x {
            			break
            		}
            	}
            	return steps
            }

            func binary(a []int, x int) int {
            	lo, hi, steps := 0, len(a)-1, 0
            	for lo <= hi {
            		steps++
            		mid := lo + (hi-lo)/2
            		if a[mid] == x {
            			break
            		} else if a[mid] < x {
            			lo = mid + 1
            		} else {
            			hi = mid - 1
            		}
            	}
            	return steps
            }

            func main() {
            	for _, n := range []int{10, 1000, 1000000} {
            		a := make([]int, n)
            		for i := range a {
            			a[i] = i
            		}
            		fmt.Println(n, linear(a, n-1), binary(a, n-1))
            	}
            }
        """, """
            public class Main {
                static int linear(int[] a, int x) {
                    int steps = 0;
                    for (int v : a) { steps++; if (v == x) break; }
                    return steps;
                }
                static int binary(int[] a, int x) {
                    int lo = 0, hi = a.length - 1, steps = 0;
                    while (lo <= hi) {
                        steps++;
                        int mid = lo + (hi - lo) / 2;
                        if (a[mid] == x) break;
                        if (a[mid] < x) lo = mid + 1; else hi = mid - 1;
                    }
                    return steps;
                }
                public static void main(String[] args) {
                    for (int n : new int[]{10, 1000, 1000000}) {
                        int[] a = new int[n];
                        for (int i = 0; i < n; i++) a[i] = i;
                        System.out.println(n + " " + linear(a, n - 1) + " " + binary(a, n - 1));
                    }
                }
            }
        """),
        md="""
            ## What Big-O measures

            Big-O describes how the work (or memory) grows as the input grows, ignoring constant factors and smaller terms. `3n² + 10n + 5` is O(n²), because for large n the square dominates.

            | Class | Typical source | n = 1,000,000 |
            |---|---|---|
            | O(1) | index, hash lookup | 1 |
            | O(log n) | halving, balanced trees | 20 |
            | O(n) | one pass | 10⁶ |
            | O(n log n) | sorting, heap operations per item | 2×10⁷ |
            | O(n²) | all pairs | 10¹² (too slow) |

            ## Reading it off code

            - Sequential loops **add**; nested loops **multiply**.
            - A loop that halves or doubles its variable is logarithmic.
            - For recursion, count calls × work per call. Two recursive calls per level and depth n gives O(2ⁿ).
            - Watch hidden costs: slicing, string concatenation in a loop, `x in list`, and `list.pop(0)` are all O(n).

            ## Amortised cost

            Appending to a dynamic array is occasionally O(n) when it resizes, but the average over many appends is O(1). The same argument shows why a sliding window with two nested loops can be O(n): each pointer only moves forward.
        """,
        qa=[("Why is the average cost of appending to a dynamic array O(1)?",
             "Capacity grows geometrically, so copying n items happens only after about n cheap appends. Spread over them it is constant per append.", "beginner"),
            ("Is O(n) always faster than O(n²)?",
             "Only for large enough n. Constants and memory locality matter; small inputs often favour the simpler quadratic code, which is why sort libraries use insertion sort for tiny slices.", "intermediate")],
        points=["Drop constants and lower-order terms", "About 10⁸ simple operations per second is a safe budget",
                "Recursion depth counts as space", "Say the target complexity before coding"],
        practice=["two-sum", "contains-duplicate", "binary-search"],
    )


def arrays():
    a = [5, 2, 9, 4]
    lesson(
        MOD, "arrays-memory",
        title="Arrays and memory", level="beginner",
        summary="Why indexing is instant, why inserting is not, and what a dynamic array does when it fills up.",
        goals=[("Explain the cost of each array operation", 0), ("Know how dynamic arrays grow", 3)],
        steps=[
            step("Index", "setup", "One block of memory",
                 "Array elements sit side by side. The address of element i is `start + i × size`, so reading or writing any index is O(1).",
                 A(a, ptr={"i": 2}, tones={2: "found"})),
            step("Insert", "problem", "Inserting in the middle",
                 "To insert 7 at index 1, everything after it has to shift right. That is O(n).",
                 A([5, 2, 2, 9, 4], tones={2: "active", 3: "active", 4: "active"}, title="shifting"),
                 A([5, 7, 2, 9, 4], tones={1: "found"}, title="after insert")),
            step("Delete", "problem", "Removing keeps it contiguous",
                 "Removing index 1 shifts the tail left, again O(n). Removing the **last** element is O(1).",
                 A([5, 9, 4], tones={1: "active", 2: "active"})),
            step("Grow", "technique", "When a dynamic array is full",
                 ["Python's `list`, Go's slice and Java's `ArrayList` keep spare capacity.",
                  "When it runs out they allocate a bigger block (often 2×) and copy. One append costs O(n), but the **average** is O(1)."],
                 A([5, 2, 9, 4], title="capacity 4, full", tones={i: "done" for i in range(4)}),
                 A([5, 2, 9, 4, 8, None, None, None], title="capacity 8", tones={4: "found"}),
                 tip="If you know the final size, pre-allocate it."),
            step("Swap-remove", "insight", "Delete in O(1) when order doesn't matter",
                 "Move the last element into the hole and shrink by one.",
                 A([5, 4, 9], tones={1: "found"})),
        ],
        template=("Capacity growth", """
            import sys

            a, last = [], 0
            for i in range(30):
                a.append(i)
                size = sys.getsizeof(a)
                if size != last:
                    print(f"len={len(a):2} bytes={size}")
                    last = size
        """, """
            package main

            import "fmt"

            func main() {
            	var a []int
            	last := -1
            	for i := 0; i < 2000; i++ {
            		a = append(a, i)
            		if cap(a) != last {
            			fmt.Println("len", len(a), "cap", cap(a))
            			last = cap(a)
            		}
            	}
            }
        """, """
            import java.util.ArrayList;

            public class Main {
                public static void main(String[] args) {
                    var list = new ArrayList<Integer>(4);
                    for (int i = 0; i < 10; i++) list.add(i);
                    list.add(1, 99);                       // shifts everything after index 1
                    System.out.println(list);
                    int last = list.remove(list.size() - 1);
                    list.set(0, last);                     // O(1) swap-remove of index 0
                    System.out.println(list);
                }
            }
        """),
        md="""
            ## Operations and their costs

            | Operation | Cost |
            |---|---|
            | read / write by index | O(1) |
            | append at the end | O(1) amortised |
            | insert / delete in the middle | O(n) |
            | search unsorted | O(n) |
            | search sorted | O(log n) |

            ## Why arrays are fast in practice

            Neighbouring elements share a cache line, so a linear scan is far faster than following pointers through a linked list with the same Big-O.

            ## Language notes

            - **Python:** slicing `a[1:]` copies. `insert(0, x)` and `pop(0)` are O(n); use `collections.deque`.
            - **Go:** a slice is a view (pointer, length, capacity). Two slices can share one backing array, so `append` may or may not affect the other. Use `copy` or `slices.Clone` when you need your own.
            - **Java:** `int[]` is fixed-size; `ArrayList<Integer>` boxes each value, which costs memory and time.
        """,
        qa=[("In Go, why can appending to a sub-slice change the original?",
             "The sub-slice shares the backing array. If it has spare capacity, append writes into that array in place.", "intermediate"),
            ("When would you choose a linked list over a dynamic array?",
             "When you need O(1) insert or delete at a node you already hold, as in an LRU cache. Otherwise arrays usually win on locality.", "intermediate")],
        points=["Index in O(1), shift in O(n)", "Append is amortised O(1)", "Slices may share memory", "Locality matters as much as Big-O"],
        practice=["move-zeroes", "product-except-self"],
    )


def recursion():
    frames = ["sum(0)", "sum(1)"]
    lesson(
        MOD, "recursion",
        title="Recursion and the call stack", level="beginner",
        summary="Base case, smaller problem, combine — and what the call stack is doing meanwhile.",
        goals=[("Write a recursive function from its contract", 0), ("Trace the call stack and its space cost", 2)],
        steps=[
            step("Contract", "setup", "Trust the smaller call",
                 "`sum(a, i)` returns the sum of `a[i:]`. So it is `a[i] + sum(a, i+1)`, and `0` when i is past the end.",
                 A([4, 7, 2], ptr={"i": 0}), S(["sum(0)"], title="call stack")),
            step("Descend", "technique", "Calls pile up",
                 "Each call waits for the next one. Its local variables stay in a stack frame.",
                 A([4, 7, 2], ptr={"i": 2}, tones={2: "active"}), S(["sum(0)", "sum(1)", "sum(2)"], title="call stack")),
            step("Base", "technique", "The base case stops it",
                 "`sum(3)` returns 0 without calling further. Forgetting this gives a stack overflow.",
                 A([4, 7, 2]), S(["sum(0)", "sum(1)", "sum(2)", "sum(3) → 0"], tones={3: "found"}, title="call stack")),
            step("Unwind", "solution", "Answers flow back up",
                 "Frames pop one by one: 2 + 0, then 7 + 2, then 4 + 9 = 13.",
                 A([4, 7, 2], tones={1: "found", 2: "found"}), S(["sum(0)", "sum(1) → 9"], tones={1: "found"}, title="call stack"),
                 warn="Python stops at about 1,000 frames by default. For deep inputs, use a loop with your own stack."),
            step("Memo", "insight", "Overlapping calls",
                 "Naive Fibonacci recomputes the same values exponentially often. Caching each result makes it linear. That is the doorway to dynamic programming.",
                 M({"fib(2)": 1, "fib(3)": 2, "fib(4)": 3, "fib(5)": 5}, title="memo")),
        ],
        template=("Recursion with and without a memo", """
            from functools import lru_cache

            def total(a, i=0):
                return 0 if i == len(a) else a[i] + total(a, i + 1)

            @lru_cache(None)
            def fib(n):
                return n if n < 2 else fib(n - 1) + fib(n - 2)

            print(total([4, 7, 2]))
            print(fib(80))
        """, """
            package main

            import "fmt"

            func total(a []int) int {
            	if len(a) == 0 {
            		return 0
            	}
            	return a[0] + total(a[1:])
            }

            var memo = map[int]int{}

            func fib(n int) int {
            	if n < 2 {
            		return n
            	}
            	if v, ok := memo[n]; ok {
            		return v
            	}
            	memo[n] = fib(n-1) + fib(n-2)
            	return memo[n]
            }

            func main() {
            	fmt.Println(total([]int{4, 7, 2}))
            	fmt.Println(fib(80))
            }
        """, """
            import java.util.HashMap;

            public class Main {
                static int total(int[] a, int i) { return i == a.length ? 0 : a[i] + total(a, i + 1); }

                static HashMap<Integer, Long> memo = new HashMap<>();

                static long fib(int n) {
                    if (n < 2) return n;
                    Long v = memo.get(n);
                    if (v != null) return v;
                    long r = fib(n - 1) + fib(n - 2);
                    memo.put(n, r);
                    return r;
                }

                public static void main(String[] args) {
                    System.out.println(total(new int[]{4, 7, 2}, 0));
                    System.out.println(fib(80));
                }
            }
        """),
        md="""
            ## Three questions

            1. **What does the function promise?** State it in one sentence.
            2. **What is the smallest input**, where the answer is obvious?
            3. **How do you build the answer** from the promise applied to something smaller?

            If you can answer them, write the code and don't trace every level in your head.

            ## Cost

            Time = number of calls × work per call. Space = maximum depth (plus anything you store).

            ## Recursion vs iteration

            Any recursion can be rewritten with an explicit stack. Do it when depth can reach tens of thousands (a degenerate tree, a long linked list, a large grid). Go grows goroutine stacks, Java throws `StackOverflowError` after some thousands of deep frames, and Python raises `RecursionError` early.

            ## Where it appears

            Trees, graphs (depth-first search), backtracking, divide and conquer, and dynamic programming with memoisation.
        """,
        qa=[("How do you remove recursion from a depth-first search?",
             "Keep your own stack of nodes (with any per-node state such as the next child to visit) and loop until it is empty.", "intermediate")],
        points=["Define the contract, base case, recursive step", "Depth is memory", "Memoise when calls overlap"],
        practice=["climbing-stairs", "power-of-x", "merge-two-sorted-lists"],
    )


def sorting():
    lesson(
        MOD, "sorting",
        title="Sorting you should know", level="beginner",
        summary="Merge sort, quicksort and counting sort, plus when sorting first makes a problem easy.",
        goals=[("Implement merge sort", 0), ("Choose a sort and know its guarantees", 3)],
        steps=[
            step("Split", "setup", "Merge sort: split in half",
                 "Keep splitting until each piece has one element, which is already sorted.",
                 A([5, 2, 8, 1], title="input"), A([5, 2], title="left"), A([8, 1], title="right")),
            step("Merge", "technique", "Merge two sorted halves",
                 "Compare the two fronts and take the smaller. One pass merges both.",
                 A([2, 5], ptr={"i": 0}, tones={0: "active"}), A([1, 8], ptr={"j": 0}, tones={0: "found"}), A([1], title="output", tones={0: "found"})),
            step("Done", "solution", "O(n log n) always",
                 "There are log n levels, each merging n elements. It is stable and needs O(n) extra space.",
                 A([1, 2, 5, 8], tones={i: "found" for i in range(4)})),
            step("Quicksort", "tradeoff", "Partition around a pivot",
                 "Move smaller elements left of the pivot and larger ones right, then recurse on each side. Average O(n log n) in place; a bad pivot gives O(n²), so choose it at random.",
                 A([2, 1, 4, 8, 5], ptr={"pivot": 2}, tones={0: "blue", 1: "blue", 2: "found", 3: "amber", 4: "amber"})),
            step("Counting", "insight", "Beat n log n when values are small",
                 "If values are integers in a small range, count each and write them out: O(n + k).",
                 A([2, 0, 1, 2, 0], title="input"), M({0: 2, 1: 1, 2: 2}, title="counts"), A([0, 0, 1, 2, 2], title="output")),
        ],
        template=("Merge sort", """
            def merge_sort(a):
                if len(a) <= 1:
                    return a
                m = len(a) // 2
                left, right = merge_sort(a[:m]), merge_sort(a[m:])
                out, i, j = [], 0, 0
                while i < len(left) and j < len(right):
                    if left[i] <= right[j]:
                        out.append(left[i]); i += 1
                    else:
                        out.append(right[j]); j += 1
                return out + left[i:] + right[j:]

            print(merge_sort([5, 2, 8, 1, 9, 3]))
        """, """
            package main

            import "fmt"

            func mergeSort(a []int) []int {
            	if len(a) <= 1 {
            		return a
            	}
            	m := len(a) / 2
            	l, r := mergeSort(a[:m]), mergeSort(a[m:])
            	out := make([]int, 0, len(a))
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
            	return append(append(out, l[i:]...), r[j:]...)
            }

            func main() {
            	fmt.Println(mergeSort([]int{5, 2, 8, 1, 9, 3}))
            }
        """, """
            import java.util.Arrays;

            public class Main {
                static int[] mergeSort(int[] a) {
                    if (a.length <= 1) return a;
                    int m = a.length / 2;
                    int[] l = mergeSort(Arrays.copyOfRange(a, 0, m)), r = mergeSort(Arrays.copyOfRange(a, m, a.length));
                    int[] out = new int[a.length];
                    for (int i = 0, j = 0, k = 0; k < out.length; k++)
                        out[k] = j >= r.length || (i < l.length && l[i] <= r[j]) ? l[i++] : r[j++];
                    return out;
                }
                public static void main(String[] args) {
                    System.out.println(Arrays.toString(mergeSort(new int[]{5, 2, 8, 1, 9, 3})));
                }
            }
        """),
        md="""
            ## The comparison

            | Sort | Time | Extra space | Stable |
            |---|---|---|---|
            | Merge | O(n log n) | O(n) | yes |
            | Quick | O(n log n) average, O(n²) worst | O(log n) | no |
            | Heap | O(n log n) | O(1) | no |
            | Counting | O(n + k) | O(k) | can be |

            Comparison sorts cannot beat O(n log n): there are n! orderings and each comparison only halves the possibilities.

            ## In practice

            Use the library. Python and Java (for objects) use Timsort, which is stable and fast on partly sorted data; Go uses a pattern-defeating quicksort. Learn to sort by a key, for example `intervals.sort(key=lambda x: x[0])` or `slices.SortFunc`.

            ## Sorting as a first step

            Once data is sorted, duplicates are adjacent, two pointers work, binary search works, and overlapping intervals become neighbours. If O(n log n) fits the limits, ask whether sorting makes the rest trivial.
        """,
        qa=[("What does stable mean and why care?",
             "Equal keys keep their original order. It lets you sort by a secondary key first and then by the primary one.", "beginner"),
            ("How would you sort 1 TB with 16 GB of memory?",
             "External merge sort: sort memory-sized chunks to disk, then k-way merge them with a heap.", "advanced")],
        points=["Merge sort: stable, guaranteed n log n", "Quicksort: random pivot", "Counting sort for small ranges", "Sorting often unlocks a simpler algorithm"],
        practice=["sort-an-array", "sort-colors", "merge-intervals"],
    )


def build():
    big_o(); arrays(); recursion(); sorting()
