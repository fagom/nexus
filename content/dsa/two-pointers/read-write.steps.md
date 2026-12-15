## 1
Both pointers start at index 1, because the first element is always unique and already in place. The invariant is that everything before `write` is the finished, duplicate-free result. `read` scans every element exactly once, so the pass is O(n), and no second array means O(1) extra memory, which is what “in place” asks for.

## 2
`nums[1]` is 1, the same as the last value kept at `nums[write - 1]`. Since the array is sorted, all copies of a value are adjacent, so comparing with that one element is enough to detect a duplicate. Nothing is written. `write` stays at 1, marking a slot that will be overwritten by the next new value.

## 3
`nums[2]` is 2, different from the last kept value 1. Copy it into `nums[write]`, which is index 1, then advance `write` to 2. The order matters: write first, then increment. The old value at index 1 was a duplicate, so overwriting it loses nothing we still need.

## 4
This 2 equals the value we just kept at `nums[write - 1]`, so it is skipped. Compare against the last **written** value, not the previous element read. Both work for plain deduplication, but the written value stays correct in variants, such as allowing each number twice, where you compare with `nums[write - 2]` instead.

## 5
Another 2, another skip. The gap between `read` and `write` is now growing, and its size equals the number of duplicates seen so far. Because `write` never overtakes `read`, a copy can never destroy an element that has not been examined yet. That is why this is safe on a single array.

## 6
3 differs from 2, so it goes to index 2 and `write` becomes 3. The front of the array now reads 1, 2, 3. The same two-pointer shape solves a family of problems: remove all zeros, move evens first, filter by any condition. Only the test that decides whether to keep an element changes.

## 7
4 is new, so it is written at index 3 and `write` advances to 4. Only the slots before `write` carry meaning. The later slots still hold old values, which is fine: the caller is told the new length and reads nothing beyond it. Clearing them would be wasted work unless the problem asks.

## 8
The last element repeats 4 and is skipped, and `read` reaches the end. The loop performed one comparison per element and at most one write per element. When writes are expensive, you can also skip the copy while `read == write`, which happens before the first duplicate appears.

## 9
Return `write`, which is 4: the first four slots hold 1, 2, 3, 4. In Python you would not delete the tail inside the loop, because removing from the middle of a list shifts everything after it and turns O(n) into O(n²). Test the empty array separately, since starting at index 1 assumes at least one element.
