import heapq

from lib import A, M, T, lesson, step

MOD = "heaps"


def basics():
    h, steps = [], [step("Shape", "setup", "A heap is a tree stored in an array",
                         "Every parent is ≤ its children. Index i has children 2i+1 and 2i+2. Only the root is guaranteed to be the minimum.",
                         T([1, 3, 2, 7, 4]), A([1, 3, 2, 7, 4]))]
    for x in [5, 3, 8, 1]:
        h.append(x)
        i = len(h) - 1
        steps.append(step(f"push {x}", "technique", f"Add {x} at the end", "Then sift it up while it is smaller than its parent.",
                          T(h, tones={i: "active"}), A(h, tones={i: "active"})))
        while i and h[(i - 1) // 2] > h[i]:
            p = (i - 1) // 2
            h[i], h[p] = h[p], h[i]
            i = p
            steps.append(step(f"sift {x}", "technique", f"Swap {x} with its parent", "At most one swap per level: O(log n).",
                              T(h, tones={i: "found"}), A(h, tones={i: "found"})))
    h[0] = h.pop()
    steps.append(step("pop", "solution", "Pop the minimum",
                      "Remove the root, move the last element there, and sift it **down** toward the smaller child.",
                      T(h, tones={0: "active"}), A(h, tones={0: "active"})))
    lesson(
        MOD, "heap-basics",
        title="Heaps and priority queues", level="beginner",
        summary="Always get the smallest (or largest) item in O(log n), without keeping everything sorted.",
        goals=[("Explain sift up and sift down", 2), ("Use the library heap in each language", len(steps) - 1)],
        steps=steps,
        template=("A priority queue", """
            import heapq

            h = []
            for x in [5, 3, 8, 1]:
                heapq.heappush(h, x)
            while h:
                print(heapq.heappop(h), end=" ")
            print()
            tasks = [(2, "write"), (1, "fix bug"), (3, "coffee")]
            heapq.heapify(tasks)
            print(heapq.heappop(tasks))
        """, """
            package main

            import (
            	"container/heap"
            	"fmt"
            )

            type IntHeap []int

            func (h IntHeap) Len() int            { return len(h) }
            func (h IntHeap) Less(i, j int) bool  { return h[i] < h[j] }
            func (h IntHeap) Swap(i, j int)       { h[i], h[j] = h[j], h[i] }
            func (h *IntHeap) Push(x any)         { *h = append(*h, x.(int)) }
            func (h *IntHeap) Pop() any {
            	old := *h
            	x := old[len(old)-1]
            	*h = old[:len(old)-1]
            	return x
            }

            func main() {
            	h := &IntHeap{}
            	for _, x := range []int{5, 3, 8, 1} {
            		heap.Push(h, x)
            	}
            	for h.Len() > 0 {
            		fmt.Print(heap.Pop(h), " ")
            	}
            }
        """, """
            import java.util.*;

            public class Main {
                public static void main(String[] args) {
                    var min = new PriorityQueue<Integer>();
                    var max = new PriorityQueue<Integer>(Comparator.reverseOrder());
                    for (int x : new int[]{5, 3, 8, 1}) { min.add(x); max.add(x); }
                    System.out.println("min " + min.peek() + ", max " + max.peek());
                    while (!min.isEmpty()) System.out.print(min.poll() + " ");
                }
            }
        """),
        md="""
            ## Costs

            | Operation | Cost |
            |---|---|
            | peek | O(1) |
            | push, pop | O(log n) |
            | build from n items | O(n) |
            | find arbitrary item | O(n) |

            ## Language notes

            Python's `heapq` is a min-heap: negate values for a max-heap, and push tuples `(priority, seq, item)` to break ties. Go requires implementing `heap.Interface`. Java has `PriorityQueue`.

            ## Removing arbitrary items

            Use **lazy deletion**: leave the stale entry and skip it when it surfaces. Dijkstra and schedulers do this.
        """,
        qa=[("Why is building a heap O(n) rather than O(n log n)?",
             "Sifting down from the bottom: most nodes are near the leaves and move very little, and the sum of the work converges to O(n).", "advanced")],
        points=["Partial order: only the root is known", "push/pop O(log n), heapify O(n)", "Lazy deletion for updates"],
        practice=["last-stone-weight", "kth-largest", "k-closest-points"],
    )


def top_k():
    a, k = [5, 1, 9, 3, 7, 8, 2], 3
    h, steps = [], [step("Problem", "problem", f"The {k} largest of a stream",
                         "Sorting everything is O(n log n) and needs it all in memory. Keep a **min-heap of size k**: its root is the weakest of the current winners.",
                         A(a), A([], title="heap (size ≤ 3)"))]
    for i, x in enumerate(a):
        if len(h) < k:
            heapq.heappush(h, x)
            title, body = f"Keep {x}", "The heap has room."
        elif x > h[0]:
            out = heapq.heapreplace(h, x)
            title, body = f"{x} beats {out}", "Evict the smallest winner and keep the newcomer."
        else:
            title, body = f"{x} is too small", f"It can't beat {h[0]}, the weakest winner."
        steps.append(step(f"see {x}", "technique", title, body, A(a, ptr={"i": i}, tones={i: "active"}), T(h, title="min-heap", tones={0: "amber"})))
    steps.append(step("Answer", "solution", f"The root is the {k}rd largest: {h[0]}", "O(n log k) time, O(k) memory.",
                      T(h, title="min-heap", tones={0: "found"})))
    lesson(
        MOD, "top-k",
        title="Top-k with heaps", level="intermediate",
        summary="A size-k heap finds the largest, closest or most frequent items in a stream.",
        goals=[("Choose min- or max-heap for top-k", 0), ("State the complexity and alternatives", len(steps) - 1)],
        steps=steps,
        template=("K-th largest in a stream", """
            import heapq

            def kth_largest(a, k):
                h = []
                for x in a:
                    heapq.heappush(h, x)
                    if len(h) > k:
                        heapq.heappop(h)
                return h[0]

            print(kth_largest([5, 1, 9, 3, 7, 8, 2], 3))
        """, """
            package main

            import (
            	"container/heap"
            	"fmt"
            	"sort"
            )

            type MinHeap struct{ sort.IntSlice }

            func (h *MinHeap) Push(x any) { h.IntSlice = append(h.IntSlice, x.(int)) }
            func (h *MinHeap) Pop() any {
            	n := len(h.IntSlice)
            	x := h.IntSlice[n-1]
            	h.IntSlice = h.IntSlice[:n-1]
            	return x
            }

            func main() {
            	h := &MinHeap{}
            	for _, x := range []int{5, 1, 9, 3, 7, 8, 2} {
            		heap.Push(h, x)
            		if h.Len() > 3 {
            			heap.Pop(h)
            		}
            	}
            	fmt.Println(h.IntSlice[0])
            }
        """, """
            import java.util.PriorityQueue;

            public class Main {
                public static void main(String[] args) {
                    var h = new PriorityQueue<Integer>();
                    for (int x : new int[]{5, 1, 9, 3, 7, 8, 2}) {
                        h.add(x);
                        if (h.size() > 3) h.poll();
                    }
                    System.out.println(h.peek());
                }
            }
        """),
        md="""
            ## The rule

            For the k **largest**, use a **min**-heap of size k; for the k smallest, a max-heap. The root is the one to evict.

            ## Alternatives

            - **Quickselect:** O(n) average, in place, needs all data.
            - **Bucket sort:** O(n) when the key range is bounded (frequencies).
            - **Distributed top-k:** each shard returns its top k and a merger combines them. Exact for scores per item; only approximate when one item's count is spread across shards.
        """,
        qa=[("Heap or quickselect?",
             "A heap for streams or small k relative to memory; quickselect when the array is in memory and you can reorder it.", "intermediate")],
        points=["Min-heap for largest", "O(n log k), O(k) space", "Works on unbounded streams"],
        practice=["kth-largest", "top-k-frequent", "k-closest-points"],
    )


def two_heaps():
    low, high, steps = [], [], [step("Problem", "problem", "Median of a stream",
                                     "Split the numbers into a **max-heap** of the lower half and a **min-heap** of the upper half. The median is at their roots.",
                                     A([], title="lower (max at front)"), A([], title="upper (min at front)"))]
    for x in [5, 15, 1, 3, 8]:
        heapq.heappush(low, -x)
        heapq.heappush(high, -heapq.heappop(low))
        if len(high) > len(low):
            heapq.heappush(low, -heapq.heappop(high))
        lo, hi = sorted((-v for v in low), reverse=True), sorted(high)
        med = lo[0] if len(lo) > len(hi) else (lo[0] + hi[0]) / 2
        steps.append(step(f"add {x}", "technique", f"Median is now {med:g}",
                          "Push into the lower half, move its largest to the upper half, then rebalance so the lower half is never smaller.",
                          A(lo, title="lower (max at front)", tones={0: "found"}),
                          A(hi, title="upper (min at front)", tones={0: "found"} if hi else {}), M({"median": med}, title="state")))
    lesson(
        MOD, "two-heaps",
        title="Two heaps", level="advanced",
        summary="Balance a max-heap and a min-heap to track a running median or schedule by two priorities.",
        goals=[("Keep the two halves balanced", 1), ("Apply the idea to scheduling", len(steps) - 1)],
        steps=steps,
        template=("Running median", """
            import heapq

            low, high = [], []
            for x in [5, 15, 1, 3, 8]:
                heapq.heappush(low, -x)
                heapq.heappush(high, -heapq.heappop(low))
                if len(high) > len(low):
                    heapq.heappush(low, -heapq.heappop(high))
                median = -low[0] if len(low) > len(high) else (-low[0] + high[0]) / 2
                print(median)
        """, """
            package main

            import (
            	"container/heap"
            	"fmt"
            	"sort"
            )

            type H struct{ sort.IntSlice }

            func (h *H) Push(x any) { h.IntSlice = append(h.IntSlice, x.(int)) }
            func (h *H) Pop() any {
            	n := len(h.IntSlice)
            	x := h.IntSlice[n-1]
            	h.IntSlice = h.IntSlice[:n-1]
            	return x
            }

            func main() {
            	low, high := &H{}, &H{} // low stores negated values, so it acts as a max-heap
            	for _, x := range []int{5, 15, 1, 3, 8} {
            		heap.Push(low, -x)
            		heap.Push(high, -heap.Pop(low).(int))
            		if high.Len() > low.Len() {
            			heap.Push(low, -heap.Pop(high).(int))
            		}
            		if low.Len() > high.Len() {
            			fmt.Println(-low.IntSlice[0])
            		} else {
            			fmt.Println(float64(-low.IntSlice[0]+high.IntSlice[0]) / 2)
            		}
            	}
            }
        """, """
            import java.util.*;

            public class Main {
                public static void main(String[] args) {
                    var low = new PriorityQueue<Integer>(Comparator.reverseOrder());
                    var high = new PriorityQueue<Integer>();
                    for (int x : new int[]{5, 15, 1, 3, 8}) {
                        low.add(x);
                        high.add(low.poll());
                        if (high.size() > low.size()) low.add(high.poll());
                        System.out.println(low.size() > high.size() ? low.peek() : (low.peek() + high.peek()) / 2.0);
                    }
                }
            }
        """),
        md="""
            ## Invariants

            1. Every element of `low` ≤ every element of `high`.
            2. `len(low)` equals `len(high)` or exceeds it by one.

            Insert in O(log n), read the median in O(1).

            ## Other two-heap problems

            Scheduling with "available" and "waiting" sets: one heap ordered by the time a job becomes ready, another by priority among ready jobs.

            ## Approximate percentiles at scale

            Exact medians need all the data. Monitoring systems use histograms or sketches (t-digest) that merge across machines.
        """,
        qa=[("How would you support removing an arbitrary value, for a sliding-window median?",
             "Lazy deletion with a count of pending removals, discarding them when they reach a root, while tracking the real sizes.", "advanced")],
        points=["Two halves, two roots", "Rebalance after every insert", "Sketches for huge streams"],
        practice=["median-finder", "task-scheduler"],
    )


def build():
    basics(); top_k(); two_heaps()
