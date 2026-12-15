## 1
With coins 1, 3 and 4 and target 6, greedy takes 4 first and ends with three coins. The fewest is two. So we need `dp[a]`, the minimum coins for amount a, built from 0 upwards. `dp[0] = 0`, and every other entry starts at infinity, meaning not yet reachable.

## 2
Amount 1 can only end with the coin 1, leaving amount 0, which needs zero coins. So `dp[1] = 1`. The recurrence is `dp[a] = min(dp[a - c] + 1)` over coins not larger than a. Every solution has some last coin, so trying each one misses nothing.

## 3
Amount 2 is again only reachable with a final 1, giving `dp[1] + 1 = 2`. The coins 3 and 4 are too big and are skipped. Because smaller amounts are already final, each entry is computed once and never revisited.

## 4
Amount 3 has two options: a final 1 gives `dp[2] + 1 = 3`, while a final 3 gives `dp[0] + 1 = 1`. The minimum is 1. This is where the table starts to beat greedy thinking: every option is compared, not just the biggest coin.

## 5
For 4 the options are 2, 2 and 1: the coin 4 alone wins. If the amount could not be formed at all, the entry would remain infinite and you would return -1. Using `amount + 1` as infinity avoids floating-point values in the table.

## 6
For 5, the options through coins 1, 3 and 4 cost 2, 3 and 2. So `dp[5] = 2`, for example 4 + 1. To report the coins and not only the count, store which coin gave the minimum and follow those choices back to zero.

## 7
For 6, the coin 3 leaves amount 3, which needs one coin, so the total is 2: 3 + 3. That is the right answer. The work is amount × number of coins, here 18 checks, and memory is one array of length amount + 1.

## 8
This problem asks for a minimum, so loop order does not matter. When counting ways, it does. And in 0/1 knapsack, iterating capacity downward ensures an item is not reused within the same pass. Mixing these up gives plausible but wrong numbers.
