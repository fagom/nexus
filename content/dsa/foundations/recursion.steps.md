## 1
Recursion needs two parts: a base case that answers directly, and a step that reduces the problem and uses the answer. To sum `[4, 7, 2]`, take 4 and ask for the sum of the rest. You do not trace the whole chain in your head; you check one step, assuming the smaller call is right.

## 2
`sum(0)` calls `sum(1)`, which calls `sum(2)`. None can finish until the one below returns, so three frames are held, each remembering its own `i`. Memory grows with depth. Python stops at about 1,000 frames with a `RecursionError`, so deep inputs need a loop.

## 3
`sum(3)` sees that i is past the end and returns 0 immediately. Every recursive path must reach a base case, and each call must move towards it. A step that passes the same arguments again recurses until the stack is exhausted, the usual cause of that error.

## 4
`sum(2)` adds its 2 to the returned 0, `sum(1)` adds 7 and `sum(0)` adds 4, giving 13. The work after the recursive call happens in reverse order of the calls. Post-order tree problems use exactly this phase to combine the answers of children.

## 5
Naive `fib(40)` makes over 300 million calls, because the same subproblems are solved again and again. Adding `@functools.lru_cache` brings it down to 41 distinct calls. Spot overlapping subproblems and you are looking at dynamic programming; if the subproblems are disjoint, as in merge sort, a cache does not help.
