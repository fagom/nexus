## Real costs and memory

Memory grows with the number of distinct keys, not items. A fixed alphabet allows a small array that is much faster than a map. Exact counting of billions of distinct values does not fit; approximate structures such as Count-Min sketches and HyperLogLog trade accuracy for tiny memory.

## Where it is used

Top queries, error grouping, rate limiting and analytics. Normalise keys first, or one value splits into several.

## A worked example

Group words that are anagrams of each other:

```python
from collections import defaultdict

def group(words):
    groups = defaultdict(list)
    for w in words:
        groups["".join(sorted(w))].append(w)
    return list(groups.values())
```

`eat`, `tea` and `ate` all become the key `aet`; `tan` and `nat` become `ant`. The design decision is the key: a function that gives equal results for exactly the items that belong together. Sorting costs O(k log k) per word. A tuple of 26 letter counts costs O(k), which is better for long words.

For the k most frequent values, count first and then choose:

```python
def top_k(a, k):
    buckets = [[] for _ in range(len(a) + 1)]
    for x, c in Counter(a).items():
        buckets[c].append(x)
    out = []
    for c in range(len(a), 0, -1):
        out += buckets[c]
    return out[:k]
```

Counts can never exceed n, so they can be used as array indexes, giving O(n) without sorting.

## Common mistakes

- A key that loses information, such as the sum of character codes, which puts unrelated words together.
- Joining counts without separators, so 1 then 11 looks like 11 then 1.
- Sorting all distinct values when only k are wanted.
- Ignoring ties: decide what order equal frequencies come in.
- Forgetting case and whitespace when the data is real text.

## What interviewers probe

Expect to compare three ways to get the top k: sort the counts, O(m log m) for m distinct values; a heap of size k, O(m log k); or buckets, O(n). Name which you would use and why. For a stream too large to count exactly, a count-min sketch with a small heap gives approximate heavy hitters in fixed memory. Across machines, partition by key so that each key's full count lives in one place, then merge the local winners.

This is also the shape of a SQL `group by` with a count and a limit, which is worth saying when the data is in a database.

## Check yourself

**Why can you not just merge each machine's top k from a random split?** A value that is moderately common everywhere may be in no local list while being the true global winner. Partitioning by key avoids this.

## Practice problems

1. **Valid anagram.** Equal counters.
2. **Ransom note.** Each needed letter must be available often enough: compare counts.
3. **Group anagrams.** Choose the key, then append.
4. **Top k frequent elements.** Count, then bucket by count.
5. **Sort characters by frequency.** Count, order the keys by count and repeat each.
6. **Group shifted strings.** The key is the tuple of differences between neighbouring letters, taken modulo 26, so `abc` and `bcd` share a key.
7. **Find duplicate files.** Key by size first, then by a hash of the contents, which avoids reading files whose size is unique.

That last one shows a useful technique: group by a cheap key and refine only inside groups that have more than one member.

Practise saying what makes two items belong together, then turn that into a canonical form: sorted letters, a count tuple, a normalised path, lower-cased text with spaces removed. Two different items must never produce the same key, and two equivalent items always must.

Test items that differ only in order, only in case and only in repetition. For top-k, test ties at the boundary and k equal to the number of distinct values. State the cost in terms of both n items and their length k, since sorting each word adds a factor of k log k that is easy to leave out.
