## 1
The array is `[3, 8, 11, 5, 7]` with target 12. For each number there is exactly one value that completes it, so the question becomes a lookup rather than a search. A dictionary lookup is O(1) on average, which turns an O(n²) pair scan into a single O(n) pass at the cost of O(n) memory.

## 2
The map is empty, so 9 cannot be there. Store the value as the key and its index as the value, because the lookup is by number and the answer needs positions. Check before inserting: otherwise a target of 6 would let the single 3 pair with itself and return the same index twice.

## 3
8 needs a 4, which has not appeared. Record `8 → 1`. Looking only backwards is enough: if 4 appears later, it will look up 8 and find it then. Every pair is therefore considered exactly once, when its second element arrives, without any nested loop.

## 4
11 needs a 1. Not there, so remember 11. If you only had to know whether a pair exists, a set would do; we need a map because we must report indices. If values can repeat, a later index simply overwrites the earlier one, which is still a correct partner.

## 5
5 needs a 7, which we have not reached yet. Store `5 → 3`. The map holds everything left of the current position, which is the invariant worth stating. Worst-case lookups can degrade with many hash collisions, but interviews and normal code treat dictionary operations as constant time.

## 6
7 needs a 5, and the map says index 3, so the answer is `[3, 4]`, found on the fifth element without finishing any second pass. For a sorted array you could use two pointers instead and need no extra memory. Say which you would choose and why; that comparison is usually the follow-up.
