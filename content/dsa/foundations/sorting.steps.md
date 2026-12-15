## 1
Merge sort splits `[5, 2, 8, 1]` into `[5, 2]` and `[8, 1]`, then into single items. Splitting does no comparisons; all the work happens on the way back. It is the standard example of divide and conquer: solve two halves independently, then combine the results.

## 2
Merging `[2, 5]` and `[1, 8]` takes 1, then 2, then 5, then 8, comparing only the two front items each time. It is linear in the total length. When values are equal, take from the left half first, which keeps their original order.

## 3
For a million items there are about 20 levels of a million steps each. The guarantee holds for any input order. Stability matters when you sort by one field after another: Python's built-in sort is stable and adapts to partly sorted data, so use it in real code.

## 4
Quicksort does its work before recursing, placing the pivot in its final position. It needs only O(log n) stack on average. Always picking the first element as pivot turns already sorted input into the worst case. Partitioning alone, as quickselect, finds the k-th smallest in average O(n).

## 5
For ages from 0 to 120, keep 121 counters and write the values out in order. No elements are compared, so the n log n lower bound does not apply. It fails when the range k is huge; then radix sort, which counts digit by digit, is the alternative.
