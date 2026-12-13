from lib import A, G, M, lesson, step

MOD = "tries-bits"


def tries():
    words = ["car", "cat", "cart", "dog"]
    nodes, edges, ends = {"•": (0, 1.5)}, [], set()
    lay = {"c": (1.3, 0.5), "ca": (2.6, 0.5), "car": (3.9, 0), "cat": (3.9, 1.2), "cart": (5.2, 0),
           "d": (1.3, 2.5), "do": (2.6, 2.5), "dog": (3.9, 2.5)}

    def view(path=()):
        labelled = G(nodes, edges, directed=True, tones={**{n: "found" for n in ends}, **{n: "active" for n in path}})
        for n in labelled["nodes"]:
            labelled["nodes"][n]["label"] = n if n == "•" else n[-1]
        return labelled

    steps = [step("Root", "setup", "A tree of prefixes",
                  "Each edge is a letter. Words sharing a prefix share the path. Green nodes mark the end of a word.", view())]
    for w in words:
        path = []
        for i in range(1, len(w) + 1):
            p, parent = w[:i], w[:i - 1] or "•"
            if p not in nodes:
                nodes[p] = lay[p]
                edges.append((parent, p))
            path.append(p)
        ends.add(w)
        steps.append(step(f"insert {w}", "technique", f"Insert '{w}'", "Walk letter by letter, creating only the missing nodes.", view(path)))
    steps.append(step("Prefix", "solution", "startsWith('ca') costs O(2)",
                      "Lookup time depends on the query length, not on how many words are stored. That is what autocomplete relies on.", view(["c", "ca"])))
    lesson(
        MOD, "tries",
        title="Tries", level="intermediate",
        summary="Prefix trees for autocomplete, dictionary search and word puzzles.",
        goals=[("Implement insert and search", 1), ("Compare with a hash set", len(steps) - 1)],
        steps=steps,
        template=("A prefix tree", """
            class Trie:
                def __init__(self):
                    self.root = {}

                def insert(self, w):
                    n = self.root
                    for c in w:
                        n = n.setdefault(c, {})
                    n["$"] = True

                def complete(self, prefix):
                    n = self.root
                    for c in prefix:
                        if c not in n:
                            return []
                        n = n[c]
                    out = []
                    def walk(node, s):
                        if "$" in node:
                            out.append(s)
                        for c in sorted(k for k in node if k != "$"):
                            walk(node[c], s + c)
                    walk(n, prefix)
                    return out

            t = Trie()
            for w in ["car", "cat", "cart", "dog"]:
                t.insert(w)
            print(t.complete("ca"))
        """, """
            package main

            import "fmt"

            type Node struct {
            	kids [26]*Node
            	end  bool
            }

            func (n *Node) insert(w string) {
            	for _, c := range w {
            		if n.kids[c-'a'] == nil {
            			n.kids[c-'a'] = &Node{}
            		}
            		n = n.kids[c-'a']
            	}
            	n.end = true
            }

            func (n *Node) walk(s string, out *[]string) {
            	if n.end {
            		*out = append(*out, s)
            	}
            	for i, k := range n.kids {
            		if k != nil {
            			k.walk(s+string(rune('a'+i)), out)
            		}
            	}
            }

            func main() {
            	root := &Node{}
            	for _, w := range []string{"car", "cat", "cart", "dog"} {
            		root.insert(w)
            	}
            	var out []string
            	root.kids['c'-'a'].kids[0].walk("ca", &out)
            	fmt.Println(out)
            }
        """, """
            import java.util.*;

            public class Main {
                static class Node {
                    TreeMap<Character, Node> kids = new TreeMap<>();
                    boolean end;
                }
                static void walk(Node n, String s, List<String> out) {
                    if (n.end) out.add(s);
                    n.kids.forEach((c, k) -> walk(k, s + c, out));
                }
                public static void main(String[] args) {
                    Node root = new Node();
                    for (String w : new String[]{"car", "cat", "cart", "dog"}) {
                        Node n = root;
                        for (char c : w.toCharArray()) n = n.kids.computeIfAbsent(c, x -> new Node());
                        n.end = true;
                    }
                    List<String> out = new ArrayList<>();
                    walk(root.kids.get('c').kids.get('a'), "ca", out);
                    System.out.println(out);
                }
            }
        """),
        md="""
            ## Costs

            Insert, search and prefix check are O(L) for a word of length L. Memory can be large: up to one node per character. Arrays of 26 children are fast but wasteful; maps are smaller.

            ## Versus a hash set

            A hash set answers "is this word present?" just as fast, but cannot answer "which words start with…?" without scanning everything.

            ## Where it appears

            Autocomplete (often with the top suggestions cached at each node), spell checking, IP longest-prefix routing (a binary trie), and pruning a grid word search for many words at once.
        """,
        qa=[("How do you return the top 5 completions quickly?",
             "Store the top 5 at every node and update them on insert, trading memory for O(L) queries.", "advanced")],
        points=["Shared prefixes share nodes", "Cost depends on word length", "Cache results per node for ranking"],
        practice=["implement-trie", "longest-common-prefix", "add-search-words"],
    )


def bits():
    a = [4, 1, 2, 1, 2]
    x, steps = 0, [step("Basics", "setup", "Numbers are bits",
                        "`&` and, `|` or, `^` xor, `<<` shift. Bit i of x is `(x >> i) & 1`.",
                        A([0, 1, 0, 1], title="5 = 0101"), A([0, 1, 1, 0], title="6 = 0110"), A([0, 0, 1, 1], title="5 ^ 6 = 0011"))]
    for i, v in enumerate(a):
        x ^= v
        steps.append(step(f"xor {v}", "technique", f"running = {x}", "Equal values cancel, and order doesn't matter.",
                          A(a, ptr={"i": i}, tones={i: "active"}), M({"running xor": x, "bits": format(x, "04b")}, title="state")))
    steps.append(step("Tricks", "insight", "Three identities worth knowing",
                      "`x & (x−1)` clears the lowest set bit. `x & −x` isolates it. A set of up to 64 items fits in one integer.",
                      M({"x = 12": "1100", "x & (x-1)": "1000", "x & -x": "0100"}, title="examples")))
    lesson(
        MOD, "bit-manipulation",
        title="Bit manipulation", level="intermediate",
        summary="XOR cancellation, masks as sets, and the handful of tricks that come up.",
        goals=[("Use XOR to find the unpaired value", 1), ("Represent subsets as masks", len(steps) - 1)],
        steps=steps,
        template=("Bit tricks", """
            from functools import reduce
            from operator import xor

            print(reduce(xor, [4, 1, 2, 1, 2]))
            print([bin(i).count("1") for i in range(8)])
            items = "abc"
            for mask in range(1 << len(items)):
                print([c for i, c in enumerate(items) if mask >> i & 1], end=" ")
        """, """
            package main

            import (
            	"fmt"
            	"math/bits"
            )

            func main() {
            	x := 0
            	for _, v := range []int{4, 1, 2, 1, 2} {
            		x ^= v
            	}
            	fmt.Println(x)
            	for i := 0; i < 8; i++ {
            		fmt.Print(bits.OnesCount(uint(i)), " ")
            	}
            }
        """, """
            public class Main {
                public static void main(String[] args) {
                    int x = 0;
                    for (int v : new int[]{4, 1, 2, 1, 2}) x ^= v;
                    System.out.println(x);
                    for (int i = 0; i < 8; i++) System.out.print(Integer.bitCount(i) + " ");
                }
            }
        """),
        md="""
            ## XOR

            `a ^ a = 0`, `a ^ 0 = a`, and it commutes. So XOR of a list leaves the value that appears an odd number of times. XOR of `0..n` with an array missing one number gives the missing one.

            ## Masks

            Bit i says whether item i is chosen. Looping `0 .. 2ⁿ−1` enumerates subsets, and DP over masks solves small assignment and travelling problems.

            ## Language notes

            Python integers are unbounded, so mask to 32 bits to imitate overflow. Java has `>>>` for unsigned shift. In systems, the same ideas appear as feature flags, permission bits and Bloom filters.
        """,
        qa=[("Two numbers appear once and all others twice. Find both.",
             "XOR everything to get a^b, pick any set bit of it, and XOR the two groups split by that bit separately.", "advanced")],
        points=["XOR cancels pairs", "x & (x−1) drops a bit", "Masks encode subsets"],
        practice=["single-number", "counting-bits", "missing-number"],
    )


def build():
    tries(); bits()
