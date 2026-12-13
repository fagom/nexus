from lib import A, M, Q, S, lesson, step

MOD = "stacks-queues"


def stacks():
    s = "{[()]}("
    pairs = {")": "(", "]": "[", "}": "{"}
    st, steps = [], [step("Problem", "problem", "Are the brackets balanced?",
                          "The bracket to close next is always the **most recently opened** one. Last in, first out: a stack.",
                          A(list(s)), S([]))]
    for i, c in enumerate(s):
        if c in pairs:
            top = st.pop()
            steps.append(step(f"close {c}", "technique", f"'{c}' matches '{top}'", "Pop the matching opener.",
                              A(list(s), ptr={"i": i}, tones={i: "found"}), S(st)))
        else:
            st.append(c)
            steps.append(step(f"open {c}", "technique", f"Push '{c}'", "It waits for its closer.",
                              A(list(s), ptr={"i": i}, tones={i: "active"}), S(st, tones={len(st) - 1: "active"})))
    steps.append(step("End", "recap", "Something is left over", "One `(` was never closed, so the string is invalid. A valid string ends with an empty stack.",
                      A(list(s), tones={6: "bad"}), S(st, tones={0: "bad"})))
    lesson(
        MOD, "stacks",
        title="Stacks", level="beginner",
        summary="Last in, first out: matching, undo, expression evaluation and explicit recursion.",
        goals=[("Recognise nested or most-recent-first structure", 0), ("Validate and evaluate with a stack", len(steps) - 1)],
        steps=steps,
        template=("Balanced brackets", """
            def valid(s):
                pairs, st = {")": "(", "]": "[", "}": "{"}, []
                for c in s:
                    if c in pairs:
                        if not st or st.pop() != pairs[c]:
                            return False
                    else:
                        st.append(c)
                return not st

            print(valid("{[()]}"), valid("{[()]}("))
        """, """
            package main

            import "fmt"

            func valid(s string) bool {
            	pairs := map[rune]rune{')': '(', ']': '[', '}': '{'}
            	var st []rune
            	for _, c := range s {
            		if open, ok := pairs[c]; ok {
            			if len(st) == 0 || st[len(st)-1] != open {
            				return false
            			}
            			st = st[:len(st)-1]
            		} else {
            			st = append(st, c)
            		}
            	}
            	return len(st) == 0
            }

            func main() {
            	fmt.Println(valid("{[()]}"), valid("{[()]}("))
            }
        """, """
            import java.util.*;

            public class Main {
                static boolean valid(String s) {
                    Deque<Character> st = new ArrayDeque<>();
                    for (char c : s.toCharArray()) {
                        if (c == '(') st.push(')');
                        else if (c == '[') st.push(']');
                        else if (c == '{') st.push('}');
                        else if (st.isEmpty() || st.pop() != c) return false;
                    }
                    return st.isEmpty();
                }
                public static void main(String[] args) {
                    System.out.println(valid("{[()]}") + " " + valid("{[()]}("));
                }
            }
        """),
        md="""
            ## Operations

            Push, pop and peek are all O(1). In Python use a list, in Go a slice, in Java `ArrayDeque` (not the legacy `Stack`).

            ## Where stacks appear

            - Matching and nesting: brackets, HTML tags.
            - Expression evaluation: reverse Polish notation; two stacks for infix.
            - Undo and backtracking.
            - Replacing recursion in depth-first traversals.
            - **Min stack:** store the minimum alongside each element so `getMin` stays O(1).
        """,
        qa=[("How do you support getMin in O(1)?",
             "Push pairs of (value, minimum so far), or keep a second stack of minima.", "beginner")],
        points=["LIFO: the latest unfinished thing", "Valid structure ends empty", "Check for empty before popping"],
        practice=["valid-parentheses", "min-stack", "evaluate-rpn"],
    )


def monotonic():
    t = [73, 74, 75, 71, 69, 72, 76, 73]
    ans, st, steps = [0] * len(t), [], [
        step("Problem", "problem", "Days until a warmer temperature",
             "For each day, find the next larger value. Keep a stack of days **still waiting**; their temperatures never increase from bottom to top.",
             A(t), S([], title="waiting (index)"), A([0] * len(t), title="answer"))]
    for i, x in enumerate(t):
        popped = []
        while st and t[st[-1]] < x:
            j = st.pop()
            ans[j] = i - j
            popped.append(j)
        st.append(i)
        steps.append(step(f"day {i}", "solution" if popped else "technique",
                          f"{x}°" + (f" resolves day {', '.join(map(str, popped))}" if popped else " waits"),
                          "Pop every colder day: today is its answer. Then push today." if popped else "Nothing on the stack is colder. Push today.",
                          A(t, ptr={"i": i}, tones={i: "active", **{j: "found" for j in popped}}),
                          S(st, tones={len(st) - 1: "active"}, title="waiting (index)"),
                          A(ans, title="answer", tones={j: "found" for j in popped})))
    lesson(
        MOD, "monotonic-stack",
        title="Monotonic stack", level="intermediate",
        summary="Keep a sorted stack of unresolved items to find the next or previous greater element in O(n).",
        goals=[("Maintain the monotonic invariant", 1), ("Solve next-greater and histogram problems", len(steps) - 1)],
        steps=steps,
        template=("Daily temperatures", """
            def daily(t):
                ans, st = [0] * len(t), []
                for i, x in enumerate(t):
                    while st and t[st[-1]] < x:
                        j = st.pop()
                        ans[j] = i - j
                    st.append(i)
                return ans

            print(daily([73, 74, 75, 71, 69, 72, 76, 73]))
        """, """
            package main

            import "fmt"

            func daily(t []int) []int {
            	ans := make([]int, len(t))
            	var st []int
            	for i, x := range t {
            		for len(st) > 0 && t[st[len(st)-1]] < x {
            			j := st[len(st)-1]
            			st = st[:len(st)-1]
            			ans[j] = i - j
            		}
            		st = append(st, i)
            	}
            	return ans
            }

            func main() {
            	fmt.Println(daily([]int{73, 74, 75, 71, 69, 72, 76, 73}))
            }
        """, """
            import java.util.*;

            public class Main {
                static int[] daily(int[] t) {
                    int[] ans = new int[t.length];
                    Deque<Integer> st = new ArrayDeque<>();
                    for (int i = 0; i < t.length; i++) {
                        while (!st.isEmpty() && t[st.peek()] < t[i]) {
                            int j = st.pop();
                            ans[j] = i - j;
                        }
                        st.push(i);
                    }
                    return ans;
                }
                public static void main(String[] args) {
                    System.out.println(Arrays.toString(daily(new int[]{73, 74, 75, 71, 69, 72, 76, 73})));
                }
            }
        """),
        md="""
            ## The invariant

            The stack holds indices whose answer is unknown, with values in sorted order. A new value resolves every item it beats, and those are exactly the ones on top.

            ## Why O(n)

            Each index is pushed once and popped at most once.

            ## Which direction

            | Want | Stack keeps | Pop while |
            |---|---|---|
            | next greater | decreasing | new > top |
            | next smaller | increasing | new < top |

            The **previous** greater or smaller element is whatever remains on top just before you push.

            ## Largest rectangle in a histogram

            With an increasing stack, popping a bar reveals its limits: the current index on the right and the new top on the left. Add a zero-height sentinel to flush the stack at the end.
        """,
        qa=[("Why store indices rather than values?",
             "You need distances and widths, and the value is still available as a[i].", "intermediate")],
        points=["Unresolved items stay sorted", "Each index pushed and popped once", "Indices, not values"],
        practice=["daily-temperatures", "next-greater-element", "largest-rectangle-histogram"],
    )


def queues():
    a, k = [1, 3, -1, -3, 5, 3, 6], 3
    dq, out, steps = [], [], [
        step("Problem", "problem", "Maximum of every window of 3",
             "A plain queue is first in, first out. A **deque** lets us also drop from the back, keeping only candidates that could still be the maximum.",
             A(a), Q([], title="deque (index)"), A([], title="maxima"))]
    for i, x in enumerate(a):
        dropped = []
        while dq and a[dq[-1]] <= x:
            dropped.append(dq.pop())
        dq.append(i)
        expired = dq[0] <= i - k
        if expired:
            dq.pop(0)
        if i >= k - 1:
            out.append(a[dq[0]])
        note = []
        if dropped:
            note.append(f"drop smaller values from the back (index {', '.join(map(str, dropped))})")
        if expired:
            note.append("the front left the window")
        steps.append(step(f"i = {i}", "technique", f"Add {x}",
                          ("; ".join(note).capitalize() + ". " if note else "") + (f"Front is the maximum: **{a[dq[0]]}**." if i >= k - 1 else "Window not full yet."),
                          A(a, ptr={"i": i}, window=(max(0, i - k + 1), i), tones={dq[0]: "found"}),
                          Q(dq, tones={0: "found"}, title="deque (index)"), A(out, title="maxima")))
    lesson(
        MOD, "queues-deques",
        title="Queues and deques", level="intermediate",
        summary="FIFO processing, ring buffers, and the monotonic deque for sliding-window maximum.",
        goals=[("Implement a queue efficiently", 0), ("Use a deque for window maxima", len(steps) - 1)],
        steps=steps,
        template=("Sliding window maximum", """
            from collections import deque

            def window_max(a, k):
                dq, out = deque(), []
                for i, x in enumerate(a):
                    while dq and a[dq[-1]] <= x:
                        dq.pop()
                    dq.append(i)
                    if dq[0] <= i - k:
                        dq.popleft()
                    if i >= k - 1:
                        out.append(a[dq[0]])
                return out

            print(window_max([1, 3, -1, -3, 5, 3, 6], 3))
        """, """
            package main

            import "fmt"

            func windowMax(a []int, k int) []int {
            	var dq, out []int
            	for i, x := range a {
            		for len(dq) > 0 && a[dq[len(dq)-1]] <= x {
            			dq = dq[:len(dq)-1]
            		}
            		dq = append(dq, i)
            		if dq[0] <= i-k {
            			dq = dq[1:]
            		}
            		if i >= k-1 {
            			out = append(out, a[dq[0]])
            		}
            	}
            	return out
            }

            func main() {
            	fmt.Println(windowMax([]int{1, 3, -1, -3, 5, 3, 6}, 3))
            }
        """, """
            import java.util.*;

            public class Main {
                static int[] windowMax(int[] a, int k) {
                    Deque<Integer> dq = new ArrayDeque<>();
                    int[] out = new int[a.length - k + 1];
                    for (int i = 0; i < a.length; i++) {
                        while (!dq.isEmpty() && a[dq.peekLast()] <= a[i]) dq.pollLast();
                        dq.addLast(i);
                        if (dq.peekFirst() <= i - k) dq.pollFirst();
                        if (i >= k - 1) out[i - k + 1] = a[dq.peekFirst()];
                    }
                    return out;
                }
                public static void main(String[] args) {
                    System.out.println(Arrays.toString(windowMax(new int[]{1, 3, -1, -3, 5, 3, 6}, 3)));
                }
            }
        """),
        md="""
            ## Implementations

            - **Python:** `collections.deque`; `list.pop(0)` is O(n).
            - **Go:** a slice with a head index, or a ring buffer for a bounded queue.
            - **Java:** `ArrayDeque`.
            - **Two stacks** make a queue with amortised O(1) operations: push onto one, pop from the other, and refill it only when empty.

            ## Monotonic deque

            The front is the current maximum. From the back, remove anything no larger than the newcomer: it is older and smaller, so it can never win. From the front, remove indices that left the window.

            ## In systems

            Queues are everywhere: breadth-first search, task schedulers, and message queues that absorb bursts. A bounded queue gives backpressure.
        """,
        qa=[("Why is a queue built from two stacks amortised O(1)?",
             "Each element is moved between stacks at most once in its life.", "intermediate")],
        points=["FIFO: use a real deque", "Monotonic deque gives window max in O(n)", "Bounded queues create backpressure"],
        practice=["sliding-window-maximum", "queue-using-stacks", "hit-counter"],
    )


def build():
    stacks(); monotonic(); queues()
