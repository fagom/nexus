## 1
The array `[1, 3, 2, 7, 4]` is the tree read level by level, so no pointers are needed. The parent of index i is `(i - 1) // 2`. A heap is only partly ordered: 3 sits before 2 and that is fine. It gives the minimum instantly while keeping updates cheap, unlike a sorted list.

## 2
Start with an empty heap and insert 5. It becomes the root and there is no parent to compare with. New items always go in the next free array slot, which keeps the tree complete, filled left to right. That shape guarantees the height stays near log₂ n whatever the values.

## 3
3 is appended at index 1, a child of 5. The heap rule is now broken in exactly one place, between the new item and its parent. Sifting up repairs that one path to the root; no other part of the tree can have been affected, so nothing else needs checking.

## 4
3 is smaller than its parent 5, so they swap and 3 is the root. In Python this is `heapq.heappush`, which works on a plain list. `heapq` provides only a min-heap; for a max-heap push the negated values, and negate again when you pop.

## 5
8 is appended at index 2. Its parent is 3, which is smaller, so it stays put after one comparison. Many inserts cost very little like this; the O(log n) bound is the worst case, when the new item is the smallest and climbs all the way to the top.

## 6
1 goes to index 3, a child of 5 at index 1. It is smaller than everything, so it will climb two levels. The array is `[3, 5, 8, 1]` at this moment. The root still says 3, so the heap is invalid until the sift finishes, which is why the operation must be completed atomically.

## 7
Swap 1 with its parent 5, giving `[3, 1, 8, 5]`. Only ancestors of the new item are compared. The sibling subtree holding 8 is untouched and still valid, because 1 is smaller than the old parent there too. Each swap moves the item up one level.

## 8
1 swaps with 3 and reaches the root: `[1, 3, 8, 5]`. The minimum is now readable in O(1) at index 0. If you have all the values up front, `heapify` builds a heap in O(n), faster than n separate pushes at O(n log n), a favourite follow-up question.

## 9
Removing index 0 would leave a hole, so the last element, 5, is moved to the top: `[5, 3, 8]`. It is then swapped with its smaller child, 3, giving `[3, 5, 8]`. Pop costs O(log n). Heaps cannot search efficiently; to cancel an item, mark it and skip it later.
