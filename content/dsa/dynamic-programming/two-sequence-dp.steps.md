## 1
The allowed edits are insert, delete and replace. Turning `horse` into `ros` takes three. The table has one extra row and column for empty prefixes: converting i letters into nothing takes i deletions, and building j letters from nothing takes j insertions. Every other cell depends on three neighbours.

## 2
This cell converts `h` into `ros`. The letters `h` and `s` differ, so we pay one edit on top of the cheapest neighbour: diagonal (replace) is 2, above (delete) is 3 and left (insert) is 2. The result is 3. Each neighbour is a smaller, already solved problem.

## 3
Converting `ho` into `ro`: the last letters are both `o`, so nothing needs doing for them and the cost is that of `h` into `r`, which is 1. Matching letters copy the diagonal. Adding 1 here is a frequent bug that inflates every later cell.

## 4
`ho` into `ros`: `o` and `s` differ. The left cell, `ho` into `ro`, costs 1, and one insert of `s` completes it, giving 2. Reading the three directions as three concrete edits is the easiest way to remember the recurrence in an interview.

## 5
`hor` into `r`: both end in `r`, so copy the cost of turning `ho` into the empty string, which is 2 deletions. The algorithm does not commit to an alignment here; it simply records the best cost for this pair of prefixes.

## 6
`hor` into `ros` costs 2. `r` and `s` differ, and the best predecessor is the diagonal, `ho` into `ro`, with cost 1: replace `r` by `s`. There is often more than one optimal path, and any of them is a correct answer.

## 7
`hors` into `ros` ends in matching `s`, so we copy `hor` into `ro`, which is 2. To list the actual edits, walk back from the last cell, choosing the neighbour that produced each value, and reverse the list you collect.

## 8
`horse` into `ros`: the final `e` differs from `s`. Deleting it after solving `hors` into `ros` costs 2 + 1 = 3. That is the cheapest of the three options, and it is the bottom-right cell, the answer to the whole problem.

## 9
Three edits: replace `h` with `r`, delete the second `r`, delete `e`. Time and memory are O(m × n). Keeping only the previous row reduces memory to O(n), at the price of losing the path. Longest common subsequence uses the same table with a different rule.
