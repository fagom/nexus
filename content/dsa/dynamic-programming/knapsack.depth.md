## Real costs and memory

`O(items × capacity)` depends on the numeric size of the capacity, so large values make it impractical. Scaling units down gives an approximation.

## Where it is used

Packing jobs onto machines, budget allocation and choosing what to cache. Production schedulers use heuristics because inputs change constantly.

## A worked example

Each item used at most once, weight limit W, maximise value:

```python
def knapsack(items, W):              # items: (weight, value)
    dp = [0] * (W + 1)
    for weight, value in items:
        for c in range(W, weight - 1, -1):
            dp[c] = max(dp[c], dp[c - weight] + value)
    return dp[W]
```

With items (2,3), (3,4), (4,5) and W = 5, the best is 7, taking the first two. After each item, `dp[c]` is the best value within capacity c using the items so far.

The downward loop matters. When computing `dp[c]`, the entry `dp[c - weight]` must still describe the situation without the current item. Going upward would read a value that already includes it, which allows unlimited copies. That is exactly what you want for coin change:

```python
for coin in coins:
    for a in range(coin, amount + 1):
        ways[a] += ways[a - coin]
```

## Loop order when counting

Coins outside counts combinations: each coin is considered once, so 1+3 and 3+1 are one way. Amount outside counts sequences, where order matters. Both compile and both look plausible, so test on a tiny case.

## The family

- Can a subset reach a target sum? Boolean table.
- Split an array into two equal halves: subset sum to half the total.
- Minimum coins: minimum instead of sum.
- Assign signs to reach a target: count subsets with a transformed target.

## Common mistakes

- Upward iteration in the 0/1 case.
- Initialising a minimum table with 0 instead of infinity.
- Initialising `ways[0]` to 0 instead of 1.
- Negative weights, which this table cannot index.

## What interviewers probe

The cost is O(n × W) time and O(W) space. Point out that this is pseudo-polynomial: W is a number, not the size of the input, so a limit of a billion makes the table impossible although the input is tiny. Then suggest alternatives: index by value instead of weight when values are small, or split the items in two halves and meet in the middle for about 40 items.

To list the chosen items, keep the two-dimensional table, or a record of decisions per item, and walk backwards.

## Check yourself

**Why does greedy by value per weight fail?** A high-ratio item can leave capacity that nothing fits, while two slightly worse items would fill it.

**How do you detect that an amount is impossible?** The entry is still infinity at the end.

## Practice problems

1. **Coin change.** Fewest coins; return −1 if the amount stays unreachable.
2. **Coin change II.** Count combinations, coins in the outer loop.
3. **Combination sum IV.** Count sequences, amount in the outer loop. Compare with problem 2 on coins 1 and 2 and amount 3: two combinations, three sequences.
4. **Partition equal subset sum.** Impossible if the total is odd; otherwise subset sum to half.
5. **Target sum.** Counting subsets that total `(sum + target) / 2`.
6. **Last stone weight II.** Split into two groups as evenly as possible.
7. **Ones and zeroes.** Two capacities, both iterated downwards.
8. **Perfect squares.** Coins are the squares.

Before coding, classify the problem: each item once or many times; maximum, minimum, count or yes/no; order relevant or not. Those three answers fix the loop direction, the initial values and the combining operation.

Test a target of zero, which has one way and needs zero coins, an item larger than the capacity and duplicate items. Fill a table of five columns by hand once; it makes the downward loop obvious. State the pseudo-polynomial cost and say what limit on the target makes it practical.

## Before you move on

Fill the table for coins 1 and 2 and amount 4, once for fewest coins and once for the number of combinations. Seeing 2 in one and 3 in the other shows how the same loops answer different questions depending only on the combining step.
