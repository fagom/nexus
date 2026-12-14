## 1
For `[1, 3, -1, -3, 5, 3, 6]` with a window of 3, recomputing each maximum costs O(n·k). The deque holds indices whose values decrease from front to back. Anything smaller than a newer value can never be a maximum again, because the newer one is larger and stays in the window longer.

## 2
The deque is empty, so index 0 is added. No answer is produced until the window holds three elements, which happens at index 2. In Python use `collections.deque`: removing from the front of a list with `pop(0)` shifts every remaining element and costs O(n) each time.

## 3
3 arrives and is larger than 1, so index 0 is removed from the back. The 1 is older and smaller, so there is no future window where it wins. Then index 1 is appended. This back-end cleanup is what keeps the deque sorted without ever sorting it.

## 4
-1 is smaller than 3, so it is kept: once 3 slides out it could become the maximum. The window `[1, 3, -1]` is now full, and the front of the deque, value 3, is the answer. Reading the maximum is O(1) because it is always at the front.

## 5
-3 also joins the back. Before reading the front, check that it has not expired: if the front index is `i - k` or less, pop it from the left. Index 1 is still inside the window `[3, -1, -3]`, so the maximum remains 3.

## 6
5 is bigger than everything waiting, so -3, -1 and 3 are all removed and only index 4 remains. One step did three removals, but each index can be removed only once in the whole run, so the average cost per element stays constant.

## 7
3 is smaller than 5 and is appended behind it. The maximum is still 5. The deque now says: 5 is the current winner, and 3 is next in line when 5 leaves. It never needs to hold elements that have no chance of ever winning.

## 8
6 removes 3 and 5 from the back and becomes the new front, so the last window has maximum 6. The output is `[3, 3, 5, 5, 6]`. Total time is O(n) and memory O(k). A max-heap also works but costs O(n log n) and needs lazy deletion.
