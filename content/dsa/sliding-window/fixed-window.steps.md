## 1
For `[2, 1, 5, 1, 3, 2]` and k = 3 there are four windows. Summing each from scratch costs k additions per window, O(n·k) in total: for a million elements and k = 10,000 that is ten billion operations. Neighbouring windows share k − 1 elements, so compute the first sum, 8, once and then only adjust it.

## 2
Sliding right, 1 enters and 2 leaves: 8 + 1 − 2 = 7. That is one addition and one subtraction whatever the value of k. In code, `total += a[i] - a[i - k]` handles both in a single line. The best stays 8, so record the new sum only when it beats the best.

## 3
3 enters and 1 leaves, giving 9, which replaces 8 as the best. The classic off-by-one is removing the wrong element: when index i enters, index i − k leaves. If you also need the position of the best window, store the start index i − k + 1 at the moment you update the maximum.

## 4
2 enters and 5 leaves: 9 + 2 − 5 = 6. The answer is 9. The whole pass is O(n) time and O(1) memory. The pattern works whenever the window summary can be updated as items enter and leave: sums, counts and frequency tables can; a maximum cannot, and needs a monotonic deque instead.
