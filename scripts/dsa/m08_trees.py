from collections import deque

from lib import A, Q, S, T, lesson, step

MOD = "trees"

TREE = [4, 2, 6, 1, 3, 5, 7]


def traversals():
    order_in, order_pre, order_post = [1, 2, 3, 4, 5, 6, 7], [4, 2, 1, 3, 6, 5, 7], [1, 3, 2, 5, 7, 6, 4]
    steps = [step("Tree", "setup", "Three depth-first orders",
                  "They differ only in **when** you handle the node relative to its children.", T(TREE))]
    for name, order, rule in (("Pre-order", order_pre, "node, left, right: copy or serialise a tree"),
                              ("In-order", order_in, "left, node, right: a binary search tree comes out sorted"),
                              ("Post-order", order_post, "left, right, node: compute from children first")):
        for k in (3, 7):
            steps.append(step(f"{name} {k}", "technique", f"{name}: {rule.split(':')[0]}",
                              rule.split(": ")[1].capitalize() + ".",
                              T(TREE, tones={TREE.index(v): ("active" if v == order[k - 1] else "found") for v in order[:k]}),
                              A(order[:k], title="visit order")))
    lesson(
        MOD, "traversals",
        title="Binary tree traversals", level="beginner",
        summary="Pre-order, in-order and post-order, recursively and with your own stack.",
        goals=[("Write all three recursively", 1), ("Do in-order iteratively", 3)],
        steps=steps,
        template=("In-order, recursive and iterative", """
            class Node:
                def __init__(self, v, l=None, r=None): self.val, self.left, self.right = v, l, r

            root = Node(4, Node(2, Node(1), Node(3)), Node(6, Node(5), Node(7)))

            def inorder(n):
                return inorder(n.left) + [n.val] + inorder(n.right) if n else []

            def iterative(n):
                out, st = [], []
                while n or st:
                    while n:
                        st.append(n)
                        n = n.left
                    n = st.pop()
                    out.append(n.val)
                    n = n.right
                return out

            print(inorder(root))
            print(iterative(root))
        """, """
            package main

            import "fmt"

            type Node struct {
            	Val         int
            	Left, Right *Node
            }

            func inorder(n *Node, out *[]int) {
            	if n == nil {
            		return
            	}
            	inorder(n.Left, out)
            	*out = append(*out, n.Val)
            	inorder(n.Right, out)
            }

            func iterative(n *Node) (out []int) {
            	var st []*Node
            	for n != nil || len(st) > 0 {
            		for ; n != nil; n = n.Left {
            			st = append(st, n)
            		}
            		n, st = st[len(st)-1], st[:len(st)-1]
            		out = append(out, n.Val)
            		n = n.Right
            	}
            	return
            }

            func leaf(v int) *Node { return &Node{Val: v} }

            func main() {
            	root := &Node{4, &Node{2, leaf(1), leaf(3)}, &Node{6, leaf(5), leaf(7)}}
            	var out []int
            	inorder(root, &out)
            	fmt.Println(out)
            	fmt.Println(iterative(root))
            }
        """, """
            import java.util.*;

            public class Main {
                record Node(int val, Node left, Node right) {}

                static void inorder(Node n, List<Integer> out) {
                    if (n == null) return;
                    inorder(n.left(), out);
                    out.add(n.val());
                    inorder(n.right(), out);
                }
                static List<Integer> iterative(Node n) {
                    List<Integer> out = new ArrayList<>();
                    Deque<Node> st = new ArrayDeque<>();
                    while (n != null || !st.isEmpty()) {
                        for (; n != null; n = n.left()) st.push(n);
                        n = st.pop();
                        out.add(n.val());
                        n = n.right();
                    }
                    return out;
                }
                static Node leaf(int v) { return new Node(v, null, null); }

                public static void main(String[] args) {
                    Node root = new Node(4, new Node(2, leaf(1), leaf(3)), new Node(6, leaf(5), leaf(7)));
                    List<Integer> out = new ArrayList<>();
                    inorder(root, out);
                    System.out.println(out);
                    System.out.println(iterative(root));
                }
            }
        """),
        md="""
            ## Recursive skeleton

            ```
            def walk(node):
                if not node: return
                # pre-order work
                walk(node.left)
                # in-order work
                walk(node.right)
                # post-order work
            ```

            ## Choosing an order

            - Parents pass information **down** (depth, bounds, path): pre-order with arguments.
            - Parents combine information **from below** (height, size, sum): post-order with return values.
            - Sorted output from a BST: in-order.

            ## Cost

            O(n) time. O(h) stack, where h is the height: O(log n) if balanced, O(n) if the tree is a chain.
        """,
        qa=[("Which traversal reconstructs a tree, together with in-order?",
             "Pre-order or post-order. The first (or last) element is the root, and in-order splits left from right.", "intermediate")],
        points=["Same walk, different moment of work", "In-order on a BST is sorted", "Stack depth equals height"],
        practice=["invert-binary-tree", "max-depth-binary-tree", "build-tree-preorder-inorder"],
    )


def bfs():
    q, levels, steps = deque([0]), [], [step("Levels", "setup", "Visit level by level",
                                             "Breadth-first search uses a **queue**: take from the front, add children at the back.",
                                             T(TREE), Q([4]))]
    done = []
    while q:
        level = []
        for _ in range(len(q)):
            i = q.popleft()
            level.append(TREE[i])
            done.append(i)
            q.extend(c for c in (2 * i + 1, 2 * i + 2) if c < len(TREE))
        levels.append(level)
        steps.append(step(f"level {len(levels)}", "technique", f"Level {len(levels)}: {level}",
                          "Read the queue length first: exactly that many nodes belong to this level.",
                          T(TREE, tones={j: ("active" if TREE[j] in level else "done") for j in done}),
                          Q([TREE[j] for j in q]), A([str(l) for l in levels], title="levels", index=False)))
    steps.append(step("Uses", "insight", "Right-side view, minimum depth, zigzag",
                      "Each is this loop with a different thing recorded per level. BFS also stops early at the **nearest** leaf.",
                      T(TREE, tones={0: "found", 2: "found", 6: "found"})))
    lesson(
        MOD, "level-order",
        title="Level-order traversal", level="beginner",
        summary="Breadth-first search on trees with a queue, processing one level per round.",
        goals=[("Group nodes by level", 1), ("Know when BFS beats DFS", len(steps) - 1)],
        steps=steps,
        template=("Level order", """
            from collections import deque

            tree = {4: (2, 6), 2: (1, 3), 6: (5, 7)}

            def levels(root):
                q, out = deque([root]), []
                while q:
                    level = []
                    for _ in range(len(q)):
                        n = q.popleft()
                        level.append(n)
                        q.extend(tree.get(n, ()))
                    out.append(level)
                return out

            print(levels(4))
        """, """
            package main

            import "fmt"

            func levels(tree map[int][]int, root int) (out [][]int) {
            	q := []int{root}
            	for len(q) > 0 {
            		n := len(q)
            		out = append(out, append([]int{}, q...))
            		for _, v := range q[:n] {
            			q = append(q, tree[v]...)
            		}
            		q = q[n:]
            	}
            	return
            }

            func main() {
            	fmt.Println(levels(map[int][]int{4: {2, 6}, 2: {1, 3}, 6: {5, 7}}, 4))
            }
        """, """
            import java.util.*;

            public class Main {
                public static void main(String[] args) {
                    Map<Integer, List<Integer>> tree = Map.of(4, List.of(2, 6), 2, List.of(1, 3), 6, List.of(5, 7));
                    Deque<Integer> q = new ArrayDeque<>(List.of(4));
                    List<List<Integer>> out = new ArrayList<>();
                    while (!q.isEmpty()) {
                        List<Integer> level = new ArrayList<>();
                        for (int n = q.size(); n > 0; n--) {
                            int v = q.poll();
                            level.add(v);
                            q.addAll(tree.getOrDefault(v, List.of()));
                        }
                        out.add(level);
                    }
                    System.out.println(out);
                }
            }
        """),
        md="""
            ## Level loop

            Record `size = len(queue)` before the inner loop, then pop exactly that many. Their children form the next level.

            ## BFS or DFS?

            | Need | Use |
            |---|---|
            | nearest, shallowest, per level | BFS |
            | whole-path or subtree results | DFS |
            | low memory on a wide tree | DFS |
            | low memory on a deep tree | BFS |

            BFS memory is the widest level, which is about n/2 at the bottom of a full tree.
        """,
        qa=[("How do you connect each node to its right neighbour in O(1) space?",
             "Walk the current level using the links already built, and wire up the next level as you go.", "advanced")],
        points=["Queue for BFS", "Snapshot the level size", "First hit is the shallowest"],
        practice=["level-order-traversal", "right-side-view", "max-depth-binary-tree"],
    )


def bst():
    t = [8, 4, 12, 2, 6, 10, 14]
    steps = [step("Invariant", "setup", "Binary search tree",
                  "Everything in the left subtree is smaller than the node; everything on the right is larger. That holds for **whole subtrees**, not just children.", T(t))]
    i, x = 0, 10
    path = []
    while i < len(t):
        path.append(i)
        found = t[i] == x
        steps.append(step(f"at {t[i]}", "solution" if found else "technique",
                          f"Looking for {x}: {'found' if found else ('go right' if x > t[i] else 'go left')}",
                          "Each comparison discards a subtree: O(height).",
                          T(t, tones={**{p: "done" for p in path}, i: "found" if found else "active"})))
        if found:
            break
        i = 2 * i + (2 if x > t[i] else 1)
    steps += [
        step("Validate", "technique", "Checking a BST needs bounds",
             "Pass an allowed range down: the left child of 8 gets (−∞, 8), its right child (4, 8), and so on.",
             T(t, notes={0: "(-∞,∞)", 1: "(-∞,8)", 2: "(8,∞)", 3: "(-∞,4)", 4: "(4,8)", 5: "(8,12)", 6: "(12,∞)"}),
             warn="Comparing only with the parent accepts invalid trees."),
        step("In-order", "insight", "In-order gives sorted values",
             "So the k-th smallest is the k-th node visited in order.", T(t, tones={3: "found", 1: "found", 4: "found"}), A([2, 4, 6], title="first three")),
        step("Balance", "tradeoff", "Why balance matters",
             "Inserting sorted data makes a chain and O(n) operations. Red-black and AVL trees rebalance. Java's `TreeMap` is one; Python and Go have no built-in.",
             T([1, None, 2, None, 3, None, 4])),
    ]
    lesson(
        MOD, "bst",
        title="Binary search trees", level="intermediate",
        summary="Ordered lookups in O(height), validation by bounds, and why balance matters.",
        goals=[("Search and validate a BST", 1), ("Use in-order for ordered queries", len(steps) - 2)],
        steps=steps,
        template=("Validate with bounds", """
            class Node:
                def __init__(self, v, l=None, r=None): self.val, self.left, self.right = v, l, r

            def valid(n, lo=float("-inf"), hi=float("inf")):
                if not n:
                    return True
                return lo < n.val < hi and valid(n.left, lo, n.val) and valid(n.right, n.val, hi)

            print(valid(Node(8, Node(4), Node(12))))
            print(valid(Node(8, Node(4, None, Node(9)), Node(12))))
        """, """
            package main

            import (
            	"fmt"
            	"math"
            )

            type Node struct {
            	Val         int
            	Left, Right *Node
            }

            func valid(n *Node, lo, hi int) bool {
            	if n == nil {
            		return true
            	}
            	return lo < n.Val && n.Val < hi && valid(n.Left, lo, n.Val) && valid(n.Right, n.Val, hi)
            }

            func main() {
            	good := &Node{8, &Node{Val: 4}, &Node{Val: 12}}
            	bad := &Node{8, &Node{4, nil, &Node{Val: 9}}, &Node{Val: 12}}
            	fmt.Println(valid(good, math.MinInt, math.MaxInt))
            	fmt.Println(valid(bad, math.MinInt, math.MaxInt))
            }
        """, """
            public class Main {
                record Node(int val, Node left, Node right) {}

                static boolean valid(Node n, long lo, long hi) {
                    if (n == null) return true;
                    return lo < n.val() && n.val() < hi && valid(n.left(), lo, n.val()) && valid(n.right(), n.val(), hi);
                }

                public static void main(String[] args) {
                    Node good = new Node(8, new Node(4, null, null), new Node(12, null, null));
                    Node bad = new Node(8, new Node(4, null, new Node(9, null, null)), new Node(12, null, null));
                    System.out.println(valid(good, Long.MIN_VALUE, Long.MAX_VALUE));
                    System.out.println(valid(bad, Long.MIN_VALUE, Long.MAX_VALUE));
                }
            }
        """),
        md="""
            ## Operations

            Search, insert and delete follow one root-to-node path: O(h). Deleting a node with two children swaps in its in-order successor.

            ## Lowest common ancestor

            Start at the root. If both values are smaller, go left; if both are larger, go right; otherwise you are standing on the answer.

            ## In databases

            Indexes use **B-trees**: the same ordering idea, with hundreds of keys per node so that a lookup needs only a few disk reads.
        """,
        qa=[("Why do databases use B-trees rather than binary trees?",
             "Each node fills a disk page with many keys, so the tree is very shallow and needs few reads.", "intermediate")],
        points=["Ordering applies to whole subtrees", "Validate with a range", "Unbalanced BSTs degrade to lists"],
        practice=["validate-bst", "kth-smallest-bst", "lowest-common-ancestor-bst"],
    )


def tree_dp():
    t = [5, 4, 8, 11, None, 13, 4, 7, 2]
    # heights computed bottom-up, by level-order index
    order = [(7, 1), (8, 1), (3, 2), (1, 3), (5, 1), (6, 1), (2, 2), (0, 4)]
    notes, steps = {}, [step("Question", "problem", "Answers that depend on subtrees",
                             "Height, size, diameter and path sums are all built **from the children up**.", T(t))]
    for i, h in order:
        notes[i] = f"h={h}"
        steps.append(step(f"node {t[i]}", "technique", f"height({t[i]}) = {h}",
                          "1 + the taller child (0 for a missing child).", T(t, tones={i: "active"}, notes=dict(notes))))
    steps.append(step("Two values", "insight", "Return one thing, record another",
                      "For the diameter, each call **returns** its height to the parent and **updates** a global best with `left + right`.",
                      T(t, tones={7: "found", 3: "found", 1: "found", 0: "found", 2: "found", 6: "found"}, notes=notes),
                      interview="Say what the function returns and what it records. It is the whole idea."))
    lesson(
        MOD, "tree-dp",
        title="Recursion on trees", level="advanced",
        summary="Combine children's results, and separate what you return from what you record.",
        goals=[("Define the return value of a subtree", 1), ("Solve diameter and max path sum", len(steps) - 1)],
        steps=steps,
        template=("Diameter of a tree", """
            class Node:
                def __init__(self, v, l=None, r=None): self.val, self.left, self.right = v, l, r

            def diameter(root):
                best = 0
                def height(n):
                    nonlocal best
                    if not n:
                        return 0
                    l, r = height(n.left), height(n.right)
                    best = max(best, l + r)
                    return 1 + max(l, r)
                height(root)
                return best

            print(diameter(Node(1, Node(2, Node(4), Node(5)), Node(3))))
        """, """
            package main

            import "fmt"

            type Node struct {
            	Val         int
            	Left, Right *Node
            }

            func diameter(root *Node) int {
            	best := 0
            	var height func(*Node) int
            	height = func(n *Node) int {
            		if n == nil {
            			return 0
            		}
            		l, r := height(n.Left), height(n.Right)
            		best = max(best, l+r)
            		return 1 + max(l, r)
            	}
            	height(root)
            	return best
            }

            func main() {
            	root := &Node{1, &Node{2, &Node{Val: 4}, &Node{Val: 5}}, &Node{Val: 3}}
            	fmt.Println(diameter(root))
            }
        """, """
            public class Main {
                record Node(int val, Node left, Node right) {}

                static int best = 0;

                static int height(Node n) {
                    if (n == null) return 0;
                    int l = height(n.left()), r = height(n.right());
                    best = Math.max(best, l + r);
                    return 1 + Math.max(l, r);
                }

                public static void main(String[] args) {
                    height(new Node(1, new Node(2, new Node(4, null, null), new Node(5, null, null)), new Node(3, null, null)));
                    System.out.println(best);
                }
            }
        """),
        md="""
            ## The method

            1. What does a call on a subtree **return** to its parent?
            2. How is it built from the two children's returns?
            3. Does the final answer need a value that bends through a node (both children)? Record it on the side.

            ## Max path sum

            Return `node + max(0, left, right)` (a path the parent can extend). Record `node + max(0,left) + max(0,right)` (a path that turns here).

            ## Cost

            Visit each node once: O(n). Computing heights separately at every node would be O(n²), so return everything you need in one pass.
        """,
        qa=[("How would you check that a tree is height-balanced in O(n)?",
             "Return the height, or a sentinel such as -1 once any subtree is unbalanced.", "intermediate")],
        points=["Post-order: children first", "Return what the parent can extend", "Record what ends here"],
        practice=["diameter-binary-tree", "max-path-sum", "same-tree"],
    )


def build():
    traversals(); bfs(); bst(); tree_dp()
