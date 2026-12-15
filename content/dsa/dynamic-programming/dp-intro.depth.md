## Real costs and memory

Time is states times work per state. Often only the previous row or two are needed, cutting memory greatly, though then the choices can no longer be reconstructed. Memoisation computes only reachable states and uses stack; tabulation avoids recursion.

## Where it is used

Diff tools, query optimisers, sequence alignment and resource allocation.

## A worked example

The same problem, three ways. Climbing n steps, taking one or two at a time.

```python
from functools import lru_cache

@lru_cache(None)
def ways(n):                      # top-down
    return 1 if n <= 1 else ways(n - 1) + ways(n - 2)

def ways(n):                      # bottom-up
    dp = [1] * (n + 1)
    for i in range(2, n + 1):
        dp[i] = dp[i - 1] + dp[i - 2]
    return dp[n]

def ways(n):                      # two variables
    a = b = 1
    for _ in range(n - 1):
        a, b = b, a + b
    return b
```

For n = 4 the values are 1, 1, 2, 3, 5. Without the cache the recursion recomputes the same values exponentially often; with it each is computed once.

## The method

1. **State:** what does `dp[i]` mean, in one sentence?
2. **Transition:** what was the last decision, and which smaller states does it leave?
3. **Base cases:** the states with no decision left.
4. **Order:** compute dependencies first.
5. **Answer:** which entry, or which maximum over entries.

For house robber, `best[i]` is the most from the first i houses, the last decision is whether to take house i, and the transition is `max(best[i-1], best[i-2] + a[i])`.

Two properties make this work. Subproblems overlap, so storing answers saves work. And an optimal solution is built from optimal solutions to the smaller parts.

## Common mistakes

- A state that omits something the decision depends on, such as whether a cooldown applies.
- Base cases that are off by one.
- Filling the table in an order that reads entries not yet computed.
- A recursive solution that exceeds the recursion limit for large n.
- Jumping to code before stating the state.

## What interviewers probe

Start with the plain recursion, point out the repeats, add memoisation, then turn it into a table and reduce the space. That progression shows understanding. Give the cost as number of states times work per state. To recover the choices and not only the value, store which option won at each state and walk backwards.

Know the difference from greedy, which commits to one choice, and from divide and conquer, whose subproblems do not repeat.

## Check yourself

**What is the state for stock trading with one share at a time?** The day and whether you hold a share.

**When is top-down better?** When only a small part of the state space is reachable, or the order of dependencies is awkward to write.

## Practice problems

1. **Climbing stairs.** The sum of the two previous counts.
2. **Min cost climbing stairs.** The cheaper of the two previous totals plus this step's cost.
3. **House robber** and **house robber on a circle,** which is two linear runs, one without the first house and one without the last.
4. **Maximum subarray.** `cur = max(x, cur + x)`: either extend the previous run or start here.
5. **Decode ways.** One digit if it is not zero, two if they form 10 to 26.
6. **Word break.** `ok[i]` is true if some earlier true position is followed by a dictionary word.
7. **Unique paths.** Each cell adds the one above and the one to the left.
8. **Buy and sell with cooldown.** States for holding, just sold and free.

Solve each by writing the state sentence first. If the recurrence will not come, the state is usually missing something: whether the previous item was taken, how many moves remain or which side is current.

Test n equal to 0 and 1, and an input with no valid answer, such as a decoding that begins with zero. Then compare your table with a brute-force recursion on small inputs; disagreement points straight to the wrong base case or order. Finish by asking whether only the last few states are needed.

## Before you move on

Pick one problem above and write its state sentence, transition and base cases before any code.

## In one minute

Name the state, write how it follows from smaller ones, set the base cases, fill in order and then shrink the memory.
