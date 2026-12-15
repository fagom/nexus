## Real costs and memory

Constant time on average, with real overhead: hashing the key, jumping to a distant memory location and resolving collisions. Tables keep spare capacity, so memory is several times the raw data. Resizing causes a pause. Order is not something to rely on, and predictable hashes invite collision attacks, which is why many runtimes randomise them.

## Where it is used

Caches, indexes, deduplication, joins and counting. Bound any map keyed by user input.

## A worked example

Two-sum on unsorted input, returning indexes:

```python
def two_sum(a, target):
    seen = {}
    for i, x in enumerate(a):
        if target - x in seen:
            return seen[target - x], i
        seen[x] = i
```

For `[2, 7, 11, 15]` and target 9, we store 2, then find that 9 − 7 = 2 is already there. Checking before inserting stops an element pairing with itself, so `[3, 3]` with target 6 works.

The general move is to replace “search the rest of the array for something” with “look up what I have already seen”. Ask what you wish you knew at each step, make that the key, and store what you need as the value: an index for positions, a count for frequencies, a list for grouping.

Under the surface the key is hashed to a slot. Collisions are resolved by probing or chaining, and the table grows when it gets crowded, so insert and lookup are O(1) on average and O(n) in the worst case.

## Common mistakes

- Using a list where a set is meant, so `in` scans every element.
- Changing a dictionary while looping over it, which raises an error in Python.
- Using a mutable list as a key. Use a tuple.
- Relying on floating-point keys that differ in the last bit.
- Reading a missing key without a default.

## What interviewers probe

Know the trade: time falls from O(n²) to O(n), memory rises to O(n). When memory matters and the input can be reordered, sorting with two pointers is the alternative. Expect “how does a hash map work” and answer with hashing, buckets, load factor and resizing, then why keys must not change. For huge data sets, mention partitioning keys across machines by hash, or an approximate structure such as a Bloom filter when a small rate of false positives is acceptable.

Think about ordering too. A hash map does not give keys in sorted order; if you need the nearest key, you need a tree or a sorted list with binary search.

## Check yourself

**Why are hostile inputs a concern?** Keys chosen to collide turn O(1) into O(n). Runtimes defend with randomised string hashing.

**Longest consecutive run in an unsorted array, in O(n)?** Put values in a set and only start counting at x when x − 1 is absent, so each value is walked once.

## Practice problems

1. **Contains duplicate.** A set; stop at the first repeat.
2. **Two sum.** Value to index, looking up the complement before inserting.
3. **First unique character.** One pass to count, a second to find the first with a count of one.
4. **Isomorphic strings.** Two maps, one in each direction, so that two letters cannot map to the same one.
5. **Longest consecutive sequence.** Start counting only at numbers with no predecessor in the set.
6. **LRU cache.** A hash map for lookup plus a doubly linked list for recency; in Python, `OrderedDict` with `move_to_end` and `popitem(last=False)` does the same.

For each, say what the key is, what the value is, and what question the map answers in O(1). That sentence is usually the whole solution.

When asked to reduce memory, consider what the input allows. Values in a small known range can use an array or a bitmap instead of a hash table. A sorted input can use two pointers. If the array may be modified and holds numbers from 1 to n, each value can mark its own position by negating the element there.

Test empty input, all identical values, negative numbers and a target that needs the same value twice. Those four catch most errors in lookup-based solutions.
