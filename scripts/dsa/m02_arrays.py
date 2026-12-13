from lib import A, M, lesson, step

MOD = "arrays-hashing"


def hash_maps():
    nums, target = [3, 8, 11, 5, 7], 12
    steps = [step("Problem", "problem", f"Find two numbers that add to {target}",
                  "Checking every pair is O(n²). At index i, the only number that helps is `target − nums[i]`. A hash map answers *have I seen it?* in O(1).",
                  A(nums), M({}, title="seen: value → index"))]
    seen = {}
    for i, x in enumerate(nums):
        need = target - x
        if need in seen:
            steps.append(step("Found", "solution", f"{need} is in the map",
                              f"We need {target} − {x} = **{need}**, seen at index {seen[need]}. Return `[{seen[need]}, {i}]` after one pass.",
                              A(nums, ptr={"i": i}, tones={i: "found", seen[need]: "found"}),
                              M(seen, tones={need: "found"}, title="seen: value → index")))
            break
        shown = dict(seen)
        seen[x] = i
        steps.append(step(f"i = {i}", "technique", f"{need} not seen yet",
                          f"Look up {target} − {x} = {need}. Missing, so record `{x} → {i}` and move on.",
                          A(nums, ptr={"i": i}, tones={i: "active"}), M(seen, tones={x: "active"}, title="seen: value → index")))
    lesson(
        MOD, "hash-maps",
        title="Hash maps and sets", level="beginner",
        summary="Trade memory for time: constant-time lookups turn many double loops into one pass.",
        goals=[("Use a map to remember what you have seen", 1), ("Explain how hashing and collisions work", len(steps) - 1)],
        steps=steps,
        template=("Two-sum in one pass", """
            def two_sum(nums, target):
                seen = {}
                for i, x in enumerate(nums):
                    if target - x in seen:
                        return [seen[target - x], i]
                    seen[x] = i

            print(two_sum([3, 8, 11, 5, 7], 12))
        """, """
            package main

            import "fmt"

            func twoSum(nums []int, target int) []int {
            	seen := map[int]int{}
            	for i, x := range nums {
            		if j, ok := seen[target-x]; ok {
            			return []int{j, i}
            		}
            		seen[x] = i
            	}
            	return nil
            }

            func main() {
            	fmt.Println(twoSum([]int{3, 8, 11, 5, 7}, 12))
            }
        """, """
            import java.util.*;

            public class Main {
                static int[] twoSum(int[] nums, int target) {
                    Map<Integer, Integer> seen = new HashMap<>();
                    for (int i = 0; i < nums.length; i++) {
                        Integer j = seen.get(target - nums[i]);
                        if (j != null) return new int[]{j, i};
                        seen.put(nums[i], i);
                    }
                    return new int[0];
                }
                public static void main(String[] args) {
                    System.out.println(Arrays.toString(twoSum(new int[]{3, 8, 11, 5, 7}, 12)));
                }
            }
        """),
        md="""
            ## How a hash table works

            A hash function turns a key into a bucket number. Keys that land in the same bucket **collide**, and are chained or probed to the next free slot. When the table gets too full it resizes and rehashes. Lookups, inserts and deletes are O(1) on average and O(n) in the worst case.

            ## What to store

            | Question | Store |
            |---|---|
            | Have I seen x? | a set |
            | Where did I see x? | x → index |
            | How often? | x → count |
            | Which items share a property? | property → list |

            ## Pitfalls

            - **Check before you insert** when an element must not pair with itself.
            - Keys must be immutable: use a tuple, not a list, in Python; override both `equals` and `hashCode` in Java.
            - Go's map iteration order is random on purpose; never depend on it.
            - Go maps are not safe for concurrent writes; Java needs `ConcurrentHashMap`.
        """,
        qa=[("Why is the worst case O(n), and how do libraries defend against it?",
             "All keys can collide in one bucket. Randomised seeds prevent attackers from predicting that, and Java turns long chains into balanced trees.", "intermediate"),
            ("When would you use a sorted structure instead?",
             "When you need ordering: range queries, the next larger key, or iteration in order.", "intermediate")],
        points=["Average O(1), worst O(n)", "Decide what key and value mean before coding", "Check, then insert"],
        practice=["two-sum", "contains-duplicate", "longest-consecutive-sequence"],
    )


def prefix_sums():
    nums, k = [3, 4, -2, 5, 2], 7
    pre = [0]
    for x in nums:
        pre.append(pre[-1] + x)
    steps = [
        step("Problem", "problem", "Many range sums",
             "Summing `nums[l..r]` each time costs O(n) per query.",
             A(nums, window=(1, 3), tones={1: "active", 2: "active", 3: "active"})),
        step("Prefix", "technique", "Precompute running totals",
             "`pre[i]` is the sum of the first i elements. Then `sum(l..r) = pre[r+1] − pre[l]`: O(1) per query.",
             A(nums, title="nums"), A(pre, title="prefix", tones={4: "found", 1: "found"}),
             tip="Make the prefix array one longer, with a leading 0. It removes every edge case."),
    ]
    count, seen, running = 0, {0: 1}, 0
    steps.append(step("Count", "setup", f"How many subarrays sum to {k}?",
                      "A subarray ending here sums to k when an earlier prefix equals `running − k`. Keep a count of prefixes seen.",
                      A(nums), M(seen, title="prefix → times seen")))
    for i, x in enumerate(nums):
        running += x
        hit = seen.get(running - k, 0)
        count += hit
        seen[running] = seen.get(running, 0) + 1
        steps.append(step(f"i = {i}", "solution" if hit else "technique",
                          f"running = {running}, look for {running - k}",
                          f"Seen {hit} time(s), so the total is **{count}**. Then record {running}.",
                          A(nums, ptr={"i": i}, tones={i: "found" if hit else "active"}),
                          M(seen, tones={running - k: "found"} if hit else {running: "active"}, title="prefix → times seen")))
    lesson(
        MOD, "prefix-sums",
        title="Prefix sums", level="intermediate",
        summary="Precompute running totals to answer range questions in O(1) and count subarrays in one pass.",
        goals=[("Answer range sums in constant time", 1), ("Count subarrays with a given sum, including negatives", 3)],
        steps=steps,
        template=("Count subarrays with sum k", """
            def subarray_sum(nums, k):
                seen, running, count = {0: 1}, 0, 0
                for x in nums:
                    running += x
                    count += seen.get(running - k, 0)
                    seen[running] = seen.get(running, 0) + 1
                return count

            print(subarray_sum([3, 4, -2, 5, 2], 7))
        """, """
            package main

            import "fmt"

            func subarraySum(nums []int, k int) int {
            	seen := map[int]int{0: 1}
            	running, count := 0, 0
            	for _, x := range nums {
            		running += x
            		count += seen[running-k]
            		seen[running]++
            	}
            	return count
            }

            func main() {
            	fmt.Println(subarraySum([]int{3, 4, -2, 5, 2}, 7))
            }
        """, """
            import java.util.*;

            public class Main {
                static int subarraySum(int[] nums, int k) {
                    Map<Integer, Integer> seen = new HashMap<>();
                    seen.put(0, 1);
                    int running = 0, count = 0;
                    for (int x : nums) {
                        running += x;
                        count += seen.getOrDefault(running - k, 0);
                        seen.merge(running, 1, Integer::sum);
                    }
                    return count;
                }
                public static void main(String[] args) {
                    System.out.println(subarraySum(new int[]{3, 4, -2, 5, 2}, 7));
                }
            }
        """),
        md="""
            ## The idea

            `pre[0] = 0` and `pre[i+1] = pre[i] + nums[i]`. Any contiguous sum is a difference of two prefixes. The same works for any operation with an inverse: XOR, counts of a character, or products without zeros.

            ## Why not a sliding window?

            A window relies on the sum growing when it gets longer and shrinking when it gets shorter. **Negative numbers break that.** Prefix sums with a hash map don't care about signs.

            ## Variations

            - **2-D prefix sums:** `S[r][c]` covers the rectangle from the origin; any rectangle is four lookups.
            - **Difference arrays:** to add v to a whole range many times, add v at l and subtract it at r+1, then take one prefix pass.
            - **Divisible by k:** store prefix remainders instead of prefixes.
            - **Updates between queries:** a Fenwick tree or segment tree gives O(log n) for both.
        """,
        qa=[("Why start the map with {0: 1}?",
             "It represents the empty prefix, so subarrays that begin at index 0 are counted.", "intermediate"),
            ("The array changes between queries. Now what?",
             "Prefix arrays need O(n) per update. A Fenwick or segment tree makes updates and queries O(log n).", "advanced")],
        points=["sum(l..r) = pre[r+1] − pre[l]", "Seed the map with the empty prefix", "Works with negative numbers"],
        practice=["subarray-sum-equals-k", "range-sum-query", "product-except-self"],
    )


def grouping():
    words = ["eat", "tea", "tan", "ate", "nat", "bat"]
    groups = {}
    steps = [step("Problem", "problem", "Group anagrams together",
                  "Comparing every word with every other is slow. Instead give each word a **signature** that all its anagrams share.",
                  A(words, index=False), M({}, title="signature → words"))]
    for i, w in enumerate(words[:5]):
        key = "".join(sorted(w))
        groups.setdefault(key, []).append(w)
        steps.append(step(w, "technique", f"{w} → {key}",
                          f"Sorting the letters of `{w}` gives `{key}`. Append it to that group.",
                          A(words, index=False, ptr={"w": i}, tones={i: "active"}),
                          M(groups, tones={key: "active"}, title="signature → words")))
    steps.append(step("Count keys", "tradeoff", "Sorted string or letter counts?",
                      "Sorting each word costs O(L log L). A tuple of 26 counts costs O(L), at the price of a bigger key.",
                      M({"e": 1, "a": 1, "t": 1}, title="counts for 'eat'"),
                      M({"ant": ["tan", "nat"], "aet": ["eat", "tea", "ate"], "abt": ["bat"]}, title="result")))
    lesson(
        MOD, "frequency-grouping",
        title="Counting and grouping", level="beginner",
        summary="Frequency tables and canonical keys solve anagram, top-k and duplicate questions.",
        goals=[("Build a canonical key for equivalent items", 1), ("Pick between a map, an array of counts and bucket sort", len(steps) - 1)],
        steps=steps,
        template=("Group anagrams", """
            from collections import defaultdict, Counter

            def group(words):
                g = defaultdict(list)
                for w in words:
                    g["".join(sorted(w))].append(w)
                return list(g.values())

            print(group(["eat", "tea", "tan", "ate", "nat", "bat"]))
            print(Counter("mississippi").most_common(2))
        """, """
            package main

            import "fmt"

            func group(words []string) map[[26]int][]string {
            	g := map[[26]int][]string{}
            	for _, w := range words {
            		var key [26]int
            		for _, c := range w {
            			key[c-'a']++
            		}
            		g[key] = append(g[key], w)
            	}
            	return g
            }

            func main() {
            	for _, v := range group([]string{"eat", "tea", "tan", "ate", "nat", "bat"}) {
            		fmt.Println(v)
            	}
            }
        """, """
            import java.util.*;

            public class Main {
                public static void main(String[] args) {
                    Map<String, List<String>> g = new LinkedHashMap<>();
                    for (String w : new String[]{"eat", "tea", "tan", "ate", "nat", "bat"}) {
                        char[] c = w.toCharArray();
                        Arrays.sort(c);
                        g.computeIfAbsent(new String(c), k -> new ArrayList<>()).add(w);
                    }
                    System.out.println(g.values());
                }
            }
        """),
        md="""
            ## Canonical keys

            Two items belong together when some function of them is equal. For anagrams it is the sorted letters or the letter counts. For shifted strings it is the gaps between letters. For points on a line it is the reduced slope. Finding the key is the whole problem.

            ## Counting

            When the alphabet is small and known, use an array of size 26 or 256: it is faster than a map and compares cheaply.

            ## Top k by frequency

            1. Count with a map: O(n).
            2. Then either sort by count (O(m log m)), keep a heap of size k (O(m log k)), or use **bucket sort** (O(n)): index buckets by frequency, which is at most n, and read from the highest.

            ## Staff-level extension

            With a stream too large to count exactly, use a Count-Min Sketch or Space-Saving to find approximate heavy hitters in fixed memory.
        """,
        qa=[("Why is bucket sort O(n) for top-k frequent?",
             "A frequency can't exceed n, so there are at most n+1 buckets and filling and scanning them is linear.", "intermediate")],
        points=["Design the key so equivalents collide", "Small alphabets: use arrays", "Frequencies are bounded by n"],
        practice=["valid-anagram", "group-anagrams", "top-k-frequent"],
    )


def build():
    hash_maps(); prefix_sums(); grouping()
