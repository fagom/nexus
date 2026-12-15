## 1
From `[2, 3, 1, 1, 4, 0, 1]`, you start at index 0 and may jump up to that cell's value. Exploring every sequence of jumps is exponential. Notice that if index 4 is reachable, so is everything before it, so one number, the farthest reach, summarises all the choices.

## 2
At index 0 the value is 2, so the farthest reach is 0 + 2 = 2. Indices 1 and 2 are now reachable. We walk the array left to right and only ever look at cells within that limit, updating it as we go.

## 3
Index 1 is within reach, and from it we can get to 1 + 3 = 4. The limit becomes 4. There is no need to decide whether to actually stop at index 1; we only record what becomes possible.

## 4
From index 2 the reach is 2 + 1 = 3, which does not improve on 4. `farthest = max(farthest, i + a[i])` covers both cases in one line. The order of processing matters only in that cell i must be known to be reachable.

## 5
Index 3 reaches 4 as well. If the limit ever stayed equal to the current index with a zero there, we would be stuck: the next i would exceed `farthest`, and the function returns false. That single check is the failure condition.

## 6
From index 4 the reach is 8, past the last index, 6, so the answer is yes. The pass is O(n) with O(1) memory. The follow-up, fewest jumps, uses the same reach idea but counts each time the current jump's range is used up.

## 7
A greedy choice is safe only with an argument, usually that it never leaves you worse off than any alternative. Coin change with coins 1, 3 and 4 shows greedy failing. In an interview, state the argument or a counter-example before choosing greedy over dynamic programming.
