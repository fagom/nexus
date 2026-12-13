from lib import L, lesson, step

MOD = "linked-lists"


def reversal():
    v = [1, 2, 3, 4]
    nxt = [1, 2, 3, None]
    steps = [step("Start", "setup", "Reverse the pointers, not the values",
                  "Walk with `prev` and `cur`. Before changing `cur.next`, save it, or the rest of the list is lost.",
                  L(v, ptr={"prev": None, "cur": 0}, nxt=nxt))]
    for i in range(len(v)):
        nxt[i] = i - 1 if i else None
        steps.append(step(f"node {v[i]}", "technique", f"Point {v[i]} backwards",
                          f"Set `cur.next = prev`, then advance both. Nodes up to {v[i]} are reversed.",
                          L(v, ptr={"prev": i, "cur": i + 1 if i + 1 < len(v) else None}, nxt=list(nxt),
                            tones={**{j: "done" for j in range(i)}, i: "found"})))
    steps.append(step("Done", "solution", "`prev` is the new head", "O(n) time, O(1) space.",
                      L(v[::-1], ptr={"head": 0}, tones={i: "found" for i in range(4)})))
    lesson(
        MOD, "reversal",
        title="Linked lists and reversal", level="beginner",
        summary="Pointer surgery done safely: save the next node, relink, advance.",
        goals=[("Reverse a list iteratively", 1), ("Use a dummy head to remove edge cases", len(steps) - 1)],
        steps=steps,
        template=("Reverse a linked list", """
            class Node:
                def __init__(self, val, nxt=None): self.val, self.next = val, nxt

            def reverse(head):
                prev = None
                while head:
                    head.next, prev, head = prev, head, head.next
                return prev

            head = None
            for v in [4, 3, 2, 1]:
                head = Node(v, head)
            head = reverse(head)
            while head:
                print(head.val, end=" ")
                head = head.next
        """, """
            package main

            import "fmt"

            type Node struct {
            	Val  int
            	Next *Node
            }

            func reverse(head *Node) *Node {
            	var prev *Node
            	for head != nil {
            		next := head.Next
            		head.Next = prev
            		prev, head = head, next
            	}
            	return prev
            }

            func main() {
            	var head *Node
            	for _, v := range []int{4, 3, 2, 1} {
            		head = &Node{v, head}
            	}
            	for n := reverse(head); n != nil; n = n.Next {
            		fmt.Print(n.Val, " ")
            	}
            }
        """, """
            public class Main {
                static class Node {
                    int val; Node next;
                    Node(int val, Node next) { this.val = val; this.next = next; }
                }
                static Node reverse(Node head) {
                    Node prev = null;
                    while (head != null) {
                        Node next = head.next;
                        head.next = prev;
                        prev = head;
                        head = next;
                    }
                    return prev;
                }
                public static void main(String[] args) {
                    Node head = null;
                    for (int v : new int[]{4, 3, 2, 1}) head = new Node(v, head);
                    for (Node n = reverse(head); n != null; n = n.next) System.out.print(n.val + " ");
                }
            }
        """),
        md="""
            ## The three lines

            ```
            next = cur.next
            cur.next = prev
            prev, cur = cur, next
            ```

            ## Dummy head

            When the head itself might change (removing or inserting at the front, merging), start with `dummy.next = head` and return `dummy.next`. One less special case.

            ## Draw it

            Pointer bugs come from doing it in your head. Draw three nodes, and note which references you still hold before overwriting one.
        """,
        qa=[("How do you reverse only a section of a list?",
             "Walk to the node before the section, then repeatedly move the next node of the section to its front, and reconnect.", "intermediate")],
        points=["Save next before relinking", "Dummy head removes edge cases", "Check empty and single-node lists"],
        practice=["reverse-linked-list", "add-two-numbers", "reorder-list"],
    )


def fast_slow():
    v = [1, 2, 3, 4, 5, 6]
    nxt = [1, 2, 3, 4, 5, 2]
    steps = [step("Cycle", "problem", "Does this list loop?",
                  "Node 6 points back to node 3. A set of visited nodes works, but costs O(n) memory.", L(v, nxt=nxt))]
    s = f = 0
    for k in range(1, 10):
        s, f = nxt[s], nxt[nxt[f]]
        met = s == f
        steps.append(step(f"move {k}", "solution" if met else "technique",
                          "They meet: there is a cycle" if met else "Slow moves 1, fast moves 2",
                          "Inside a loop, the gap shrinks by one each move, so fast must land on slow." if met else f"slow at {v[s]}, fast at {v[f]}.",
                          L(v, ptr={"slow": s, "fast": f} if s != f else {"both": s}, nxt=nxt,
                            tones={s: "found"} if met else {s: "blue", f: "amber"})))
        if met:
            break
    steps.append(step("Middle", "insight", "The same trick finds the middle",
                      "In a straight list, when fast reaches the end, slow is halfway. It needs one pass and no length count.",
                      L(v, ptr={"slow": 3, "fast": None})))
    lesson(
        MOD, "fast-slow",
        title="Fast and slow pointers", level="intermediate",
        summary="Two speeds reveal cycles, middles and the k-th node from the end.",
        goals=[("Detect a cycle in O(1) space", 1), ("Find middle and n-th from end in one pass", len(steps) - 1)],
        steps=steps,
        template=("Floyd's cycle detection on a sequence", """
            def happy(n):
                step = lambda x: sum(int(d) ** 2 for d in str(x))
                slow, fast = n, step(n)
                while fast != 1 and slow != fast:
                    slow, fast = step(slow), step(step(fast))
                return fast == 1

            print(happy(19), happy(2))
        """, """
            package main

            import "fmt"

            func step(x int) int {
            	s := 0
            	for ; x > 0; x /= 10 {
            		s += (x % 10) * (x % 10)
            	}
            	return s
            }

            func happy(n int) bool {
            	slow, fast := n, step(n)
            	for fast != 1 && slow != fast {
            		slow, fast = step(slow), step(step(fast))
            	}
            	return fast == 1
            }

            func main() {
            	fmt.Println(happy(19), happy(2))
            }
        """, """
            public class Main {
                static int step(int x) {
                    int s = 0;
                    for (; x > 0; x /= 10) s += (x % 10) * (x % 10);
                    return s;
                }
                static boolean happy(int n) {
                    int slow = n, fast = step(n);
                    while (fast != 1 && slow != fast) {
                        slow = step(slow);
                        fast = step(step(fast));
                    }
                    return fast == 1;
                }
                public static void main(String[] args) {
                    System.out.println(happy(19) + " " + happy(2));
                }
            }
        """),
        md="""
            ## Why they meet

            Once both are in the cycle, fast gains one node per move on slow, so the distance between them hits zero within one lap.

            ## Where the cycle starts

            After they meet, put one pointer back at the head and move both one step at a time. They meet at the first node of the cycle.

            ## Beyond lists

            Any sequence where each value determines the next is an implicit linked list: repeated functions, happy numbers, and finding a duplicate in an array of 1..n by treating values as next pointers.

            ## Fixed gap

            To remove the n-th node from the end, advance one pointer n steps first, then move both together.
        """,
        qa=[("Why does restarting from the head find the cycle start?",
             "If the tail has length a and they meet b steps into a cycle of length c, then a + b is a multiple of c, so a steps from the meeting point lands on the entry.", "advanced")],
        points=["Fast ×2 detects cycles in O(1) space", "Works on any next-function", "A fixed gap locates from the end"],
        practice=["happy-number", "find-duplicate-number", "remove-nth-from-end"],
    )


def merging():
    a, b = [1, 4, 7], [2, 3, 8]
    i = j = 0
    out, steps = [], [step("Two lists", "setup", "Merge two sorted lists",
                           "Compare the heads and splice the smaller onto the result.", L(a, ptr={"a": 0}, title="a"), L(b, ptr={"b": 0}, title="b"))]
    while i < len(a) and j < len(b):
        take_a = a[i] <= b[j]
        out.append(a[i] if take_a else b[j])
        if take_a:
            i += 1
        else:
            j += 1
        steps.append(step(f"take {out[-1]}", "technique", f"{out[-1]} from list {'a' if take_a else 'b'}", "Append it and advance that list.",
                          L(a, ptr={"a": i if i < len(a) else None}, title="a"), L(b, ptr={"b": j if j < len(b) else None}, title="b"),
                          L(out, tones={len(out) - 1: "found"}, title="merged")))
    out += a[i:] + b[j:]
    steps.append(step("Rest", "solution", "Attach what's left", "The remaining tail is already sorted.", L(out, title="merged")))
    steps.append(step("k lists", "insight", "Merging k lists",
                      "Put the k heads in a min-heap: O(N log k). Or merge in pairs, which costs the same and needs no heap.",
                      L([1, 2], title="list 1"), L([3, 9], title="list 2"), L([0, 5], title="list 3")))
    lesson(
        MOD, "merging",
        title="Merging and combining lists", level="intermediate",
        summary="Merge sorted lists, add numbers digit by digit and reorder in place.",
        goals=[("Merge with a dummy head", 1), ("Scale to k lists", len(steps) - 1)],
        steps=steps,
        template=("Merge two sorted lists", """
            class Node:
                def __init__(self, val, nxt=None): self.val, self.next = val, nxt

            def build(vals):
                head = None
                for v in reversed(vals):
                    head = Node(v, head)
                return head

            def merge(a, b):
                dummy = tail = Node(0)
                while a and b:
                    if a.val <= b.val:
                        tail.next, a = a, a.next
                    else:
                        tail.next, b = b, b.next
                    tail = tail.next
                tail.next = a or b
                return dummy.next

            n = merge(build([1, 4, 7]), build([2, 3, 8]))
            while n:
                print(n.val, end=" ")
                n = n.next
        """, """
            package main

            import "fmt"

            type Node struct {
            	Val  int
            	Next *Node
            }

            func build(v []int) (head *Node) {
            	for i := len(v) - 1; i >= 0; i-- {
            		head = &Node{v[i], head}
            	}
            	return
            }

            func merge(a, b *Node) *Node {
            	dummy := &Node{}
            	tail := dummy
            	for a != nil && b != nil {
            		if a.Val <= b.Val {
            			tail.Next, a = a, a.Next
            		} else {
            			tail.Next, b = b, b.Next
            		}
            		tail = tail.Next
            	}
            	if a == nil {
            		a = b
            	}
            	tail.Next = a
            	return dummy.Next
            }

            func main() {
            	for n := merge(build([]int{1, 4, 7}), build([]int{2, 3, 8})); n != nil; n = n.Next {
            		fmt.Print(n.Val, " ")
            	}
            }
        """, """
            public class Main {
                static class Node {
                    int val; Node next;
                    Node(int val, Node next) { this.val = val; this.next = next; }
                }
                static Node build(int... v) {
                    Node head = null;
                    for (int i = v.length - 1; i >= 0; i--) head = new Node(v[i], head);
                    return head;
                }
                static Node merge(Node a, Node b) {
                    Node dummy = new Node(0, null), tail = dummy;
                    while (a != null && b != null) {
                        if (a.val <= b.val) { tail.next = a; a = a.next; }
                        else { tail.next = b; b = b.next; }
                        tail = tail.next;
                    }
                    tail.next = a != null ? a : b;
                    return dummy.next;
                }
                public static void main(String[] args) {
                    for (Node n = merge(build(1, 4, 7), build(2, 3, 8)); n != null; n = n.next) System.out.print(n.val + " ");
                }
            }
        """),
        md="""
            ## Patterns

            - **Merge:** dummy head, take the smaller, attach the remainder.
            - **Add two numbers:** walk both lists with a carry until both are empty *and* the carry is zero.
            - **Reorder (first, last, second, …):** find the middle, reverse the second half, then weave the two halves. It composes the three list skills.

            ## Where this appears in systems

            Merging sorted runs is the heart of LSM-tree compaction, external sorting and merging search results from shards.
        """,
        qa=[("What is the cost of merging k lists with N total nodes?",
             "O(N log k) with a heap or pairwise merging; merging one by one into the result is O(Nk).", "intermediate")],
        points=["Dummy head and a tail pointer", "Don't forget the final carry or tail", "k-way merge: heap"],
        practice=["merge-two-sorted-lists", "add-two-numbers", "reorder-list"],
    )


def build():
    reversal(); fast_slow(); merging()
