## 1
Houses hold `[2, 7, 9, 3, 1]` and you cannot rob adjacent ones. Taking the largest first, 9, happens to work here but fails on inputs like `[2, 3, 2]`. Define the state in one sentence, find how it depends on smaller states, set the starting values, then choose the order.

## 2
With one house the best is to take it: 2. There is no previous pair to add, so “two back” counts as 0. Getting these first values right is half the work; many wrong solutions are correct recurrences with wrong starting cases or an off-by-one in them.

## 3
For two houses you pick the larger: skip the second and keep 2, or take it and get 0 + 7. The answer is 7. You do not decide whether house 0 was robbed; the state already holds the best result under either choice.

## 4
At the 9, skipping keeps 7, while taking gives `best[0] + 9 = 11`. So 11 wins. Every possible selection either uses this house or does not, which is why taking the maximum of those two cases covers all of them without enumeration.

## 5
At the 3, skip keeps 11 and take gives 7 + 3 = 10. So the answer stays 11. A DP table often holds flat stretches like this. To recover which houses were chosen, record at each index which of the two options produced the maximum.

## 6
At the 1, take gives 11 + 1 = 12, which beats 11. The result is 12, from houses 2, 9 and 1. Five steps replaced 2⁵ = 32 subsets; for 100 houses it is 100 steps against more than 10³⁰.

## 7
Since `best[i]` uses only the two entries before it, two variables are enough: `prev2, prev = prev, max(prev, prev2 + x)`. Time is O(n) and space O(1). Keep the full table while explaining, then offer the compression as an improvement.
