## Real costs and memory

`n!` grows faster than exponential: ten items give millions. Generate lazily so results need not all be held.

## Where it is used

Exhaustive testing of operation orders in concurrent code and very small scheduling problems. Larger ones need heuristics or solvers.

## A worked example

```python
def permutations(nums):
    nums = sorted(nums)
    out, path, used = [], [], [False] * len(nums)
    def go():
        if len(path) == len(nums):
            out.append(path[:]); return
        for i, x in enumerate(nums):
            if used[i] or (i and x == nums[i - 1] and not used[i - 1]):
                continue
            used[i] = True; path.append(x)
            go()
            path.pop(); used[i] = False
    go()
    return out
```

For `[1,1,2]` the output is `[1,1,2]`, `[1,2,1]`, `[2,1,1]`, three rather than six. The extra condition says: among equal values, take them only from left to right.

The swapping form uses no extra set:

```python
def go(k):
    if k == len(a):
        out.append(a[:]); return
    for i in range(k, len(a)):
        a[k], a[i] = a[i], a[k]
        go(k + 1)
        a[k], a[i] = a[i], a[k]
```

Position k receives each remaining element in turn.

## Growth in numbers

| n | n! |
|---|---|
| 5 | 120 |
| 10 | 3.6 million |
| 15 | 1.3 trillion |

Enumeration stops being practical around 10 or 11. A route-planning problem with 15 stops needs dynamic programming over subsets, about 15² × 2¹⁵, or 7 million steps.

## Common mistakes

- Recording the list without copying.
- Forgetting to reset `used`.
- Testing `x in path`, which is linear and wrong with duplicate values.
- Forgetting to swap back.
- Sorting omitted before the duplicate check.

## What interviewers probe

State O(n × n!) and why: n! results, each of length n. Explain the difference from combinations, where order is ignored. The common follow-up is the next permutation in lexicographic order, in place: find the last index where the value rises, swap it with the next larger value to its right, then reverse the tail. The k-th permutation can be computed directly by dividing k by factorials, without generating the earlier ones.

## Check yourself

**Why does the loop start at 0 here but not for subsets?** Order matters, so any unused element may come next.

**What is the memory use besides the output?** O(n) for the path, the flags and the stack.

**How would you generate them lazily?** Make the function a generator and `yield` each copy.

## Practice problems

1. **Permutations of distinct numbers,** with a used array and then by swapping.
2. **Permutations with duplicates.** Sort and take equal values left to right.
3. **Next permutation** in place.
4. **K-th permutation** using factorials.
5. **Letter case permutation.** Two choices per letter, one per digit: this is really a subset problem.
6. **Beautiful arrangement.** Place numbers in positions only when divisibility holds, filling from the last position to prune sooner.
7. **Travelling through all stops** at least cost. Try permutations for up to eight, then subset dynamic programming beyond.

Problem 5 is a useful check that you can tell the patterns apart: order does not change there, only each character's form.

Check counts against `math.factorial`, and for duplicates against the set of `itertools.permutations`. Test one element, two equal elements and an empty list, which has exactly one permutation.

State O(n × n!) and give a concrete feel for it: ten items mean 3.6 million orderings, twelve mean 479 million. That is often the sentence that steers the discussion towards a better algorithm.

## Before you move on

Draw the tree for three items and mark the used flags at each node. There are sixteen nodes counting the root, and six leaves. Then repeat for `[1, 1, 2]` and show which branches the duplicate rule removes: the second 1 is never taken while the first is still unused.

This picture answers the usual follow-ups about order, cost and duplicates without any extra memorising.

## In one minute

Every unused element may come next. Mark it, recurse, unmark it. Record a copy when the path is full. With duplicates, sort and only use an equal value after its earlier twin is in use. The cost is n times n factorial, so this is for small inputs only, and larger ones need dynamic programming over subsets.
