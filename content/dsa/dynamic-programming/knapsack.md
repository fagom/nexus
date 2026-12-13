## Family

| Variant | Items | Inner loop |
|---|---|---|
| 0/1 knapsack | each once | capacity **downward** |
| unbounded (coin change) | reusable | capacity upward |
| count combinations | reusable | coins outer |
| count sequences | reusable | amount outer |

## Complexity

O(items × capacity). That is **pseudo-polynomial**: it grows with the numeric value of the capacity, not its number of digits.

## Recognising it

"Pick a subset that reaches / fits / maximises under a limit": partition into equal halves, target sum, last stone weight II.
