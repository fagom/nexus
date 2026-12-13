import heapq

from lib import A, M, lesson, step

MOD = "greedy-intervals"


def greedy():
    a = [2, 3, 1, 1, 4, 0, 1]
    far, steps = 0, [step("Problem", "problem", "Can you reach the last cell?",
                          "Each value is the longest jump from there. Instead of trying paths, track the **farthest reachable index**.", A(a))]
    for i, x in enumerate(a):
        if i > far:
            break
        far = max(far, i + x)
        done = far >= len(a) - 1
        steps.append(step(f"i = {i}", "solution" if done else "technique", f"farthest = {far}",
                          "The end is within reach." if done else f"From {i} you can reach {i + x}.",
                          A(a, ptr={"i": i, "far": min(far, len(a) - 1)}, window=(0, min(far, len(a) - 1)), tones={i: "active"})))
        if done:
            break
    steps.append(step("Proof", "insight", "Why greedy is allowed here",
                      "Every index up to `farthest` is reachable, so nothing is lost by remembering only that number. When you can't argue that, use DP.",
                      A(a, window=(0, len(a) - 1))))
    lesson(
        MOD, "greedy",
        title="Greedy choices", level="intermediate",
        summary="Take the locally best step — but only when an exchange argument says it is safe.",
        goals=[("Track the one value that matters", 1), ("Justify a greedy choice", len(steps) - 1)],
        steps=steps,
        template=("Jump game and gas station", """
            def can_jump(a):
                far = 0
                for i, x in enumerate(a):
                    if i > far:
                        return False
                    far = max(far, i + x)
                return True

            def start(gas, cost):
                if sum(gas) < sum(cost):
                    return -1
                tank, s = 0, 0
                for i in range(len(gas)):
                    tank += gas[i] - cost[i]
                    if tank < 0:
                        tank, s = 0, i + 1
                return s

            print(can_jump([2, 3, 1, 1, 4]), can_jump([3, 2, 1, 0, 4]))
            print(start([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]))
        """, """
            package main

            import "fmt"

            func canJump(a []int) bool {
            	far := 0
            	for i, x := range a {
            		if i > far {
            			return false
            		}
            		far = max(far, i+x)
            	}
            	return true
            }

            func main() {
            	fmt.Println(canJump([]int{2, 3, 1, 1, 4}), canJump([]int{3, 2, 1, 0, 4}))
            }
        """, """
            public class Main {
                static boolean canJump(int[] a) {
                    int far = 0;
                    for (int i = 0; i < a.length; i++) {
                        if (i > far) return false;
                        far = Math.max(far, i + a[i]);
                    }
                    return true;
                }
                public static void main(String[] args) {
                    System.out.println(canJump(new int[]{2, 3, 1, 1, 4}) + " " + canJump(new int[]{3, 2, 1, 0, 4}));
                }
            }
        """),
        md="""
            ## When greedy works

            - **Exchange argument:** any optimal solution can be changed to include the greedy choice without getting worse.
            - **Stays ahead:** after each step the greedy solution is at least as far along as any other.

            If you can find a small counterexample (coins 1, 3, 4 for 6), use dynamic programming.

            ## Common greedy rules

            Earliest finishing time for non-overlapping intervals; smallest first for Huffman coding; reset the start when a running balance goes negative (gas station).
        """,
        qa=[("In the gas station problem, why can every station between the old start and the failure point be skipped?",
             "Each was reached with a non-negative tank, so starting there instead has no more fuel and fails at the same place.", "advanced")],
        points=["Prove it or don't use it", "Hunt for counterexamples", "Often one pass after sorting"],
        practice=["jump-game", "gas-station", "partition-labels"],
    )


def merging():
    iv = [[1, 3], [2, 6], [8, 10], [9, 12], [15, 18]]
    out, steps = [], [step("Sort", "setup", "Sort by start",
                           "After sorting, anything that overlaps the current block must come next.",
                           A([str(x) for x in iv], title="intervals", index=False))]
    for i, (s, e) in enumerate(iv):
        overlap = bool(out) and s <= out[-1][1]
        if overlap:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
        steps.append(step(f"[{s},{e}]", "technique", "Merge into the last block" if overlap else "Start a new block",
                          f"{s} ≤ previous end, so extend it." if overlap else "No overlap with the previous block.",
                          A([str(x) for x in iv], title="intervals", index=False, ptr={"i": i}, tones={i: "active"}),
                          A([str(x) for x in out], title="merged", index=False, tones={len(out) - 1: "found"})))
    steps.append(step("Schedule", "insight", "Most meetings you can keep",
                      "A different question needs a different sort: by **end** time, always keep the one that finishes first.",
                      A([str(x) for x in [[1, 3], [8, 10], [15, 18]]], title="kept", index=False, tones={0: "found", 1: "found", 2: "found"})))
    lesson(
        MOD, "merge-intervals",
        title="Intervals", level="intermediate",
        summary="Merge, insert and select intervals by sorting on the right key.",
        goals=[("Merge overlapping intervals", 1), ("Choose sort-by-start or sort-by-end", len(steps) - 1)],
        steps=steps,
        template=("Merge intervals", """
            def merge(iv):
                out = []
                for s, e in sorted(iv):
                    if out and s <= out[-1][1]:
                        out[-1][1] = max(out[-1][1], e)
                    else:
                        out.append([s, e])
                return out

            print(merge([[8, 10], [1, 3], [15, 18], [2, 6], [9, 12]]))
        """, """
            package main

            import (
            	"fmt"
            	"slices"
            )

            func merge(iv [][]int) (out [][]int) {
            	slices.SortFunc(iv, func(a, b []int) int { return a[0] - b[0] })
            	for _, v := range iv {
            		if n := len(out); n > 0 && v[0] <= out[n-1][1] {
            			out[n-1][1] = max(out[n-1][1], v[1])
            		} else {
            			out = append(out, v)
            		}
            	}
            	return
            }

            func main() {
            	fmt.Println(merge([][]int{{8, 10}, {1, 3}, {15, 18}, {2, 6}, {9, 12}}))
            }
        """, """
            import java.util.*;

            public class Main {
                public static void main(String[] args) {
                    int[][] iv = {{8, 10}, {1, 3}, {15, 18}, {2, 6}, {9, 12}};
                    Arrays.sort(iv, (a, b) -> Integer.compare(a[0], b[0]));
                    List<int[]> out = new ArrayList<>();
                    for (int[] v : iv) {
                        if (!out.isEmpty() && v[0] <= out.get(out.size() - 1)[1])
                            out.get(out.size() - 1)[1] = Math.max(out.get(out.size() - 1)[1], v[1]);
                        else out.add(v);
                    }
                    out.forEach(v -> System.out.print(Arrays.toString(v)));
                }
            }
        """),
        md="""
            ## Overlap test

            Closed intervals `[a,b]` and `[c,d]` overlap when `a ≤ d and c ≤ b`. Decide early whether touching endpoints count.

            ## Which sort

            | Goal | Sort by |
            |---|---|
            | merge or insert | start |
            | keep the most non-overlapping | end |
            | count concurrent | starts and ends separately |

            ## In systems

            Compacting time ranges, merging free memory blocks, calendar availability.
        """,
        qa=[("How do you insert one interval into a sorted non-overlapping list in O(n)?",
             "Copy those ending before it, merge all that overlap it into it, then copy the rest.", "intermediate")],
        points=["Sort first", "Extend with max of ends", "Sort by end for selection"],
        practice=["merge-intervals", "insert-interval", "non-overlapping-intervals"],
    )


def sweep():
    meetings = [(0, 30), (5, 10), (15, 20), (16, 25)]
    events = sorted([(s, 1) for s, _ in meetings] + [(e, -1) for _, e in meetings])
    live, peak, steps = 0, 0, [step("Problem", "problem", "How many rooms are needed?",
                                    "Turn each meeting into a +1 at its start and a −1 at its end, sort by time, and sweep.",
                                    A([f"{s}-{e}" for s, e in meetings], title="meetings", index=False))]
    for i, (t, d) in enumerate(events):
        live += d
        peak = max(peak, live)
        steps.append(step(f"t = {t}", "technique", f"{'Start' if d > 0 else 'End'} at {t}: {live} running",
                          f"Peak so far **{peak}**.",
                          A([f"{'+' if x > 0 else '−'}{u}" for u, x in events], title="events", ptr={"t": i}, tones={i: "found" if d > 0 else "dim"}),
                          M({"running": live, "rooms needed": peak}, title="state")))
    lesson(
        MOD, "sweep-line",
        title="Sweep line", level="advanced",
        summary="Sort events by time and keep a running state: rooms, load, overlaps and skylines.",
        goals=[("Convert intervals into events", 0), ("Find peak concurrency", len(steps) - 1)],
        steps=steps,
        template=("Minimum meeting rooms", """
            import heapq

            def rooms(meetings):
                ends = []
                for s, e in sorted(meetings):
                    if ends and ends[0] <= s:
                        heapq.heapreplace(ends, e)
                    else:
                        heapq.heappush(ends, e)
                return len(ends)

            print(rooms([(0, 30), (5, 10), (15, 20), (16, 25)]))
        """, """
            package main

            import (
            	"fmt"
            	"slices"
            )

            func rooms(m [][2]int) int {
            	var starts, ends []int
            	for _, x := range m {
            		starts, ends = append(starts, x[0]), append(ends, x[1])
            	}
            	slices.Sort(starts)
            	slices.Sort(ends)
            	live, peak, j := 0, 0, 0
            	for _, s := range starts {
            		for ends[j] <= s {
            			j++
            			live--
            		}
            		live++
            		peak = max(peak, live)
            	}
            	return peak
            }

            func main() {
            	fmt.Println(rooms([][2]int{{0, 30}, {5, 10}, {15, 20}, {16, 25}}))
            }
        """, """
            import java.util.*;

            public class Main {
                public static void main(String[] args) {
                    int[][] m = {{0, 30}, {5, 10}, {15, 20}, {16, 25}};
                    TreeMap<Integer, Integer> diff = new TreeMap<>();
                    for (int[] x : m) {
                        diff.merge(x[0], 1, Integer::sum);
                        diff.merge(x[1], -1, Integer::sum);
                    }
                    int live = 0, peak = 0;
                    for (int d : diff.values()) peak = Math.max(peak, live += d);
                    System.out.println(peak);
                }
            }
        """),
        md="""
            ## Recipe

            1. Turn intervals into start and end events.
            2. Sort by time; decide the order of ties (end before start if touching meetings can share a room).
            3. Sweep, updating a counter or a structure of active items.

            ## Heap variant

            Keep the end times of rooms in use; reuse the earliest if it has finished. This also tells you **which** room.

            ## In systems

            Capacity planning from request logs, peak concurrent connections, and detecting double bookings.
        """,
        qa=[("How does the tie rule change the answer?",
             "If a meeting ending at 10 frees the room for one starting at 10, process ends first; otherwise count both.", "intermediate")],
        points=["+1 at start, −1 at end", "Define tie order", "Peak of the running sum"],
        practice=["meeting-rooms-ii", "non-overlapping-intervals"],
    )


def build():
    greedy(); merging(); sweep()
