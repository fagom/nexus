## 1
The intervals are [1,3], [2,6], [8,10], [9,12] and [15,18]. Comparing all pairs is O(n²), and merging can create new overlaps. Sorted by start, each interval can only overlap the block you are currently building, so one pass of O(n) follows the O(n log n) sort.

## 2
The first interval, [1,3], starts the result. From now on the only thing to remember is the end of the last block. Sorting by the start guarantees that nothing later can begin before it, so earlier blocks are final.

## 3
[2,6] starts at 2, before the current end of 3, so they overlap and the block becomes [1,6]. Take `max(end, new_end)`, not simply the new end: an interval nested inside, such as [2,3], must not shrink the block.

## 4
[8,10] starts after 6, leaving a gap, so it opens a new block. Decide what touching means: with `start <= end` the intervals [1,3] and [3,5] merge, which is right for closed ranges but not for half-open meeting times.

## 5
[9,12] begins before 10 and extends the block to [8,12]. Note that the block is updated in place. In Python, keep the result as a list of lists so that `result[-1][1]` can be changed; tuples would need replacing.

## 6
[15,18] starts a third block, and the output is [1,6], [8,12], [15,18]. The same sorted sweep answers related questions: the free gaps between meetings, the total covered length, or how to insert a new interval into an already merged list.

## 7
To attend as many non-overlapping meetings as possible, sort by end time and take each meeting that starts after the last chosen one ends. Finishing earliest leaves the most room for the rest. Sorting by start or by length gives wrong answers on easy counter-examples.
