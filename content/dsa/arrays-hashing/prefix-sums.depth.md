## Real costs and memory

One pass to build, constant time per range query, one extra number per element. Sums can overflow 32-bit integers; floating-point prefix differences lose precision on long arrays. An update invalidates everything after it, so for changing data use a Fenwick or segment tree.

## Where it is used

Time-bucketed metrics, cumulative statistics in databases and summed-area tables in image processing.

## A worked example

Count subarrays whose sum is k:

```python
def subarray_sum(a, k):
    seen = {0: 1}
    running = count = 0
    for x in a:
        running += x
        count += seen.get(running - k, 0)
        seen[running] = seen.get(running, 0) + 1
    return count
```

A subarray sums to k exactly when two prefix sums differ by k. For `[1, 2, 3, -3, 3]` and k = 3, the prefixes are 1, 3, 6, 3, 6. Each time we ask how often `running - 3` has appeared. The empty prefix, `{0: 1}`, is what lets a subarray starting at index 0 be counted. The answer is 5.

This works with negative numbers, where a sliding window does not, because it makes no assumption that sums grow with length.

For many range queries on a fixed array, build `p` with `p[0] = 0` and `p[i+1] = p[i] + a[i]`; the sum of `a[l..r]` is `p[r+1] - p[l]`. Building costs O(n) and each query O(1). In two dimensions, a rectangle is the big corner minus two strips plus the overlap.

## Common mistakes

- Omitting the initial zero.
- Updating the map before counting, which counts empty subarrays when k is 0.
- Off-by-one between array indexes and prefix indexes; the extra leading element removes the special case.
- Overflow in fixed-width languages: use 64-bit sums.
- Rebuilding prefixes after every update.

## What interviewers probe

Say what the prefix represents and derive the identity rather than quoting it. Variations swap the stored quantity: the count of each remainder for subarrays divisible by k, the first index of each value for the longest subarray, or parity bitmasks for substrings with even letter counts. When values change between queries, a Fenwick tree or segment tree gives O(log n) for both update and query.

The reverse idea, a difference array, applies many range additions in O(1) each and then recovers the values with one prefix pass, useful for booking or capacity problems.

## Check yourself

**How would you find the longest subarray with equal zeros and ones?** Treat 0 as −1 and look for the earliest index with the same running sum.

**Does the technique work for products?** Only with care: zeros break division, so keep separate prefix and suffix products instead.

## Practice problems

1. **Range sum query.** Build the prefix array once; each query is one subtraction.
2. **Pivot index.** Walk once with a running left sum; the right sum is `total - left - a[i]`.
3. **Subarray sum equals k.** Count earlier prefixes equal to `running - k`.
4. **Subarray sums divisible by k.** Count remainders: two equal remainders bound a divisible subarray. In Python `%` is already non-negative for a positive k.
5. **Longest subarray with equal zeros and ones.** Treat 0 as −1 and remember the first index of each running sum.
6. **Product of array except self.** A prefix product pass and a suffix product pass, with no division.
7. **Range sum in a matrix.** `S[r2][c2] - S[r1-1][c2] - S[r2][c1-1] + S[r1-1][c1-1]`, with a padding row and column of zeroes.

The choice of what to store in the map follows from the question: a count when you need how many, the first index when you need the longest, the last index when you need the shortest.

Trace a short example with a negative number and confirm the initial entry `{0: 1}` or `{0: -1}` is doing its job. Test k equal to zero, which is where counting after updating goes wrong. If updates are mixed with queries, say that prefix sums would cost O(n) per update and suggest a Fenwick tree.
