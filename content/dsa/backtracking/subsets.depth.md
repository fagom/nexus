## Real costs and memory

There are `2ⁿ` subsets, so twenty items give a million and forty are out of reach. Copy the current choice when recording it, or every result is the same list.

## Where it is used

Feature combinations in tests and small optimisation problems. In production, bound the input and time.

## A worked example

All subsets, then all combinations that reach a target:

```python
def subsets(nums):
    out, path = [], []
    def go(start):
        out.append(path[:])
        for i in range(start, len(nums)):
            path.append(nums[i])
            go(i + 1)
            path.pop()
    go(0)
    return out
```

For `[1,2,3]` the order is `[]`, `[1]`, `[1,2]`, `[1,2,3]`, `[1,3]`, `[2]`, `[2,3]`, `[3]`.

```python
def combination_sum(nums, target):
    nums.sort()
    out, path = [], []
    def go(start, left):
        if left == 0:
            out.append(path[:]); return
        for i in range(start, len(nums)):
            if nums[i] > left:
                break
            path.append(nums[i])
            go(i, left - nums[i])      # i, not i + 1: reuse allowed
            path.pop()
    go(0, target)
    return out
```

Sorting lets the loop stop at the first number that is too large, which prunes everything after it.

## The switches

| Requirement | Change |
|---|---|
| Each element once | recurse with `i + 1` |
| Reuse allowed | recurse with `i` |
| Duplicates in input | sort, skip `nums[i] == nums[i-1]` when `i > start` |
| Size exactly k | record when the path has length k |

## Common mistakes

- Appending `path` instead of a copy.
- Omitting the pop.
- Starting the loop at 0, which produces permutations.
- Writing the duplicate condition as `i > 0`, which loses valid results.
- Pruning with `break` on unsorted input.

## What interviewers probe

Draw the decision tree and say what a node means. Give the cost as O(n × 2ⁿ), and note that pruning improves practice and not the worst case. Offer the bitmask version for plain subsets. If the question only asks how many subsets reach a target, stop and use dynamic programming, which is polynomial in n and the target where enumeration is exponential.

## Check yourself

**Why does `start` prevent repeated sets?** Every chosen element has a larger index than the previous one, so each set has one possible order.

**How many results for four distinct numbers?** 16, including the empty set.

**How would you return only the first solution?** Make the function return true on success and stop the loops as soon as it does.

## Practice problems

1. **Subsets.**
2. **Subsets with duplicates.**
3. **Combinations of k from n.** Stop early when the remaining numbers cannot fill the path.
4. **Combination sum,** with reuse.
5. **Combination sum II,** each value once, duplicates in input.
6. **Palindrome partitioning.** Choose where the next piece ends and recurse only if it is a palindrome.
7. **Letter combinations of a phone number.** One level per digit, one branch per letter.

Write the signature first and say what `path` and `start` mean. Then fill in three parts: when to record, which choices are available and when to stop early.

Compare outputs with `itertools.combinations` on small inputs, which verifies both the count and the absence of duplicates. The number of subsets of n distinct items must be exactly 2ⁿ.

Test an empty input, which has one subset, a target that nothing reaches and all-identical values. State that the output itself is exponential in size, so the interesting part of the analysis is how much extra work pruning removes.

## Before you move on

Draw the decision tree for three items and label each node with its path and its `start` value. Count the nodes: eight, one per subset. Then draw the same tree for input `[1, 2, 2]` and cross out the branch that the duplicate rule skips.

You should be left with six distinct subsets: empty, 1, 12, 122, 2 and 22. If your code gives eight, the skip condition is missing; if it gives fewer than six, it is comparing against the wrong index.

Finally, say how you would count subsets without building them.

## In one minute

Record the path on entering each call, then try each later element in turn, popping after the recursive call. The start index prevents reordered repeats, and skipping equal siblings handles duplicate input. There are two to the n subsets, so time is n times that.
