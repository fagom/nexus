## 1
After every new number you must report the middle value. A sorted list makes insertion O(n) because elements shift. The median only needs the boundary between the halves, so keep the lower half in a max-heap and the upper half in a min-heap. Their sizes may differ by at most one.

## 2
5 is pushed into the lower half. To keep every lower value below every upper one, the lower half's largest is then moved across, and because the upper half is now bigger, it is moved back. The median is 5. That three-step routine works for every insertion without special cases.

## 3
15 passes through the lower half and ends in the upper half. The sizes are equal, so the median is the average of the two roots, (5 + 15) / 2 = 10. In Python the lower heap stores negated values, so its root is `-low[0]`, a detail that is easy to forget.

## 4
1 joins the lower half, which now holds 5 and 1 against 15. The lower half has one extra, so its root, 5, is the median. Each insertion does at most three heap operations, all O(log n), and reading the median looks only at the two roots.

## 5
3 enters the lower half, whose largest value, 5, moves up. Now the halves are {3, 1} and {5, 15}. The median is (3 + 5) / 2 = 4. The invariant is visible: everything on the left is at most 3 and everything on the right at least 5.

## 6
8 goes through and leaves 5 as the largest of the lower half, {5, 3, 1}, against {8, 15}, so the median is 5. For a sliding window you must also remove old values, usually by marking them and discarding them when they surface at a root.
