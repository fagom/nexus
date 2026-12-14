## Real costs and memory

Cost is the number of steps times the cost of the check. The check must be monotonic; noisy measurements, such as load tests, need repetition before trusting a step.

## Where it is used

Capacity planning (the smallest fleet meeting a latency goal), choosing batch sizes and scheduling limits.

## A worked example

Smallest ship capacity that carries packages, in order, within D days:

```python
def min_capacity(weights, days):
    def fits(cap):
        used, load = 1, 0
        for w in weights:
            if load + w > cap:
                used, load = used + 1, 0
            load += w
        return used <= days

    lo, hi = max(weights), sum(weights)
    while lo < hi:
        mid = (lo + hi) // 2
        if fits(mid): hi = mid
        else: lo = mid + 1
    return lo
```

For weights 1 to 10 and five days, the range is 10 to 55. Each check is one pass, and about six checks find the answer, 15. We never search the array; we search the space of possible answers.

Three conditions make it valid: you can bound the answer, you can test a candidate quickly, and the test is monotonic. If capacity 15 works, every larger capacity works.

## Common mistakes

- A lower bound that cannot even hold the largest item, so the check is wrong.
- An upper bound that is too small.
- A test that is not monotonic, where halving the range is meaningless.
- For the largest feasible value, using `mid = (lo + hi) // 2` with `lo = mid`, which never ends; round up instead.
- Comparing floats for equality; iterate a fixed number of times.

## What interviewers probe

Recognising the pattern is most of the mark: phrases such as “minimise the maximum”, “maximise the minimum” or “smallest rate that finishes in time”. Say the monotonic property out loud before writing code. Then give the cost, the cost of one check times the logarithm of the range, here O(n log S) where S is the total weight.

Related problems are eating bananas within h hours, splitting an array into k parts with the smallest largest sum, and placing routers with the greatest minimum distance. In engineering the same idea finds the highest load a system handles within a latency target: load test at a midpoint and halve.

## Check yourself

**Why is greedy correct inside the check?** Filling each day as far as possible never uses more days than any other split of the same ordered items.

**What if the order of packages were free?** It becomes bin packing, which is hard, and the simple check no longer holds.

## Practice problems

1. **Koko eating bananas.** Smallest speed that finishes within h hours; the check sums `ceil(pile / speed)`.
2. **Capacity to ship within D days.** The worked example.
3. **Split array into k parts, minimising the largest sum.** The same check as shipping.
4. **Minimum days to make m bouquets.** The candidate is a day; count runs of bloomed flowers.
5. **Aggressive cows,** placing k items to maximise the smallest gap. Largest feasible value, so round the midpoint up.
6. **K-th smallest in a sorted matrix.** Search the value range and count entries not larger than the candidate with a staircase walk.

Write the check function first and test it on two candidates, one clearly too small and one clearly large enough. If both behave, the search around it is routine. Then decide the bounds: the lower one is often the largest single item or 1, and the upper one the sum or the maximum.

Explain monotonicity in the words of the problem: “a faster speed never takes more hours”. Test k equal to 1 and k equal to the number of items, where the answer should be the total and the largest item. Finally give the cost as the check's cost times log of the range, and note that the range, not the array length, sits inside the logarithm.

## Before you move on

State the three ingredients for your problem in order: the range of answers, the yes or no question you ask about one candidate, and why a yes stays a yes as the candidate grows. If the third sentence is hard to say, test the check on a few values and look for a case where it flips back.
