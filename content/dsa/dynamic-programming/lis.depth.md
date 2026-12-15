## Real costs and memory

The patience-sorting method is `O(n log n)` with linear memory. Its helper array is not itself an actual subsequence; keep parent links to rebuild one.

## Where it is used

Diff algorithms that anchor on unique lines, and measuring how ordered a sequence is.

## A worked example

```python
from bisect import bisect_left

def lis_length(a):
    tails = []
    for x in a:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return len(tails)
```

For `[4, 10, 4, 3, 8, 9]` the list goes `[4]`, `[4, 10]`, `[4, 10]`, `[3, 10]`, `[3, 8]`, `[3, 8, 9]`, length 3, for example 3, 8, 9.

`tails[i]` is the smallest value that can end an increasing subsequence of length i + 1. The list is always increasing, which is why binary search applies.

The quadratic version is worth knowing because it extends more easily:

```python
dp = [1] * len(a)
for i in range(len(a)):
    for j in range(i):
        if a[j] < a[i]:
            dp[i] = max(dp[i], dp[j] + 1)
return max(dp)
```

## Recovering the sequence

Store, for each element, the index of the element before it in the best run ending there, and remember which index currently ends each length. Then walk back from the end of the longest. The `tails` list on its own is not a valid subsequence.

## More disguises

Fitting envelopes inside one another: sort by width ascending and, for equal widths, height descending, then take the longest increasing run of heights. The descending tie-break stops two envelopes of the same width being nested. The minimum number of decreasing piles needed to cover a sequence equals the length of its longest increasing run, as in patience sorting.

## Common mistakes

- Returning `tails` as the answer sequence.
- `bisect_right` for strictly increasing runs, which allows equal values.
- Returning `dp[-1]` instead of the maximum.
- Confusing subsequence, which may skip elements, with subarray.

## What interviewers probe

Usually you present O(n²), then improve to O(n log n). Explain why replacing a tail is safe: it keeps the same length with a smaller ending, which can only help later. An empty input should give 0. A harder variant asks how many longest sequences exist; keep a count beside each `dp` value and add counts when lengths tie.

In practice the idea appears in diff tools, which find long common runs of unique lines by reducing to this problem.

## Check yourself

**How do you find the longest non-decreasing run?** Use `bisect_right`.

**What is the minimum number of deletions to make an array sorted?** Its length minus the longest non-decreasing subsequence.

## Practice problems

1. **Longest increasing subsequence.** Both the quadratic and the binary search forms.
2. **Number of longest increasing subsequences.** Keep a length and a count at each index.
3. **Longest continuous increasing subarray.** A single running counter; note how different it is.
4. **Russian doll envelopes.** Sort by width ascending and height descending, then run on heights.
5. **Maximum length of a pair chain.** Greedy by end value is enough.
6. **Longest string chain.** Process words by length; for each, delete one letter at a time and look up the shorter word.
7. **Minimum removals to make a mountain.** Lengths ending and starting at each index, requiring both above one.

Problem 6 shows the same recurrence over a different “smaller than” relation. Whenever items can be ordered and chains are built by a pairwise condition, this shape applies.

Test a strictly decreasing array, all equal values and a single element. For the reconstruction, verify that the returned sequence really is increasing and really appears in order in the input. State O(n log n) for the length, and explain that reconstruction adds an array of predecessors, not extra time.

## Before you move on

Run the tails list by hand on `[5, 1, 6, 2, 3]` and write it after every element: `[5]`, `[1]`, `[1, 6]`, `[1, 2]`, `[1, 2, 3]`. Notice that 6 was replaced without reducing the length already achieved, and that this replacement is what allowed 3 to extend the run later.

If you can narrate that, you can defend the method against the usual challenge that the list is not a real subsequence.

## In one minute

Keep, for every length, the smallest possible last value. Each element either replaces the first value not below it or extends the list.
