## Real costs and memory

Fixing one element and scanning the rest is `O(n²)` for three, which is fine for thousands and not for millions. Duplicate handling is where bugs hide, and sums can overflow.

## Where it is used

Mostly an interview form of a general idea: reduce a search over combinations by sorting and discarding. Real matching at scale uses indexes or hashing.

## A worked example

All distinct triples summing to zero:

```python
def three_sum(a):
    a.sort()
    out = []
    for k, x in enumerate(a):
        if x > 0:
            break                       # the rest are larger
        if k and x == a[k - 1]:
            continue                    # same first value
        i, j = k + 1, len(a) - 1
        while i < j:
            s = x + a[i] + a[j]
            if s < 0: i += 1
            elif s > 0: j -= 1
            else:
                out.append([x, a[i], a[j]])
                i += 1; j -= 1
                while i < j and a[i] == a[i - 1]:
                    i += 1
    return out
```

For `[-1, 0, 1, 2, -1, -4]`, sorting gives `[-4, -1, -1, 0, 1, 2]`. With -4 first, no pair reaches 4. With -1 first, we find (-1, -1, 2) and (-1, 0, 1). The second -1 is skipped as a first value, so neither triple appears twice.

## Common mistakes

- Collecting duplicates and removing them with a set afterwards. It works but shows you missed the point of sorting.
- Skipping duplicates of the first value by comparing with the next element, which loses triples such as (-1, -1, 2).
- Forgetting to move both pointers after a match, which loops for ever.
- Letting the inner pointer start at 0 and reuse earlier elements.

## What interviewers probe

The ladder is two-sum, then three-sum, then k-sum. Explain the general step: fix one value and solve (k − 1)-sum on the rest, ending at the two-pointer scan, giving O(n^(k−1)). Early exits, such as stopping when the smallest possible sum already exceeds the target, help a lot in practice without changing the bound.

Variants include three-sum closest, where you keep the best difference, and counting triples below a target, where one match of the sum at `(i, j)` counts `j - i` triples at once. For four numbers from separate arrays, a hash map of pair sums gives O(n²), a different trade of memory for time.

## Check yourself

**Why is O(n²) considered good for three-sum?** There are about n³/6 triples, and no substantially faster general method is known. For n = 3,000 that is 4.5 million steps against 4.5 billion.

## Practice problems

1. **Three-sum.** The base case. Write it until the duplicate skipping is automatic, both for the fixed value and for the left pointer after a match.
2. **Three-sum closest.** No skipping is needed for correctness. Track the sum with the smallest distance to the target, and return at once on an exact hit.
3. **Valid triangle count.** After sorting, fix the longest side and move two pointers over the shorter ones. When `a[i] + a[j] > a[k]`, every left index from `i` to `j - 1` also works, so add `j - i` in one step.
4. **Four-sum.** Two nested loops around the two-pointer scan, O(n³). Skip duplicates at all three levels, and prune when the four smallest remaining values already exceed the target.
5. **Four arrays summing to zero.** Store every sum of the first two in a map and look up the negation for the last two, O(n²) time and space.

A general recursive form helps in an interview: `ksum(start, k, target)` loops over the first value, skips repeats, and recurses with k − 1 until k equals 2, where the pointer scan runs. Check the early exits there too: if `a[start] * k > target` or `a[-1] * k < target`, no answer exists in this range.

Test with many equal values, such as five zeroes, which should yield exactly one triple. That single case catches most duplicate-handling mistakes. Also try all positive input, which should return nothing quickly.

## Before you move on

Explain aloud why sorting is what makes duplicate removal cheap: equal values sit next to each other, so “have I used this value at this position” becomes a comparison with one neighbour instead of a lookup in a set of results.
