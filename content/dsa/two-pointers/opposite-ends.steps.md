## 1
Checking all pairs of this six-element array means 15 sums; for a million elements it is about 500 billion. Because the values are sorted, one sum tells you which direction to go: too big and you need a smaller number, too small and you need a larger one. That turns the search into at most n − 1 comparisons.

## 2
1 is the smallest value available, yet 1 + 11 already exceeds 10. Any other partner for 11 is at least as large as 1, so every pair containing 11 is too big. Discarding it removes five candidate pairs with one comparison. This argument, not the pointer movement itself, is the proof that the algorithm cannot miss an answer.

## 3
8 is now the largest value left, and 1 + 8 is only 9. Any other partner for 1 is smaller than 8, so 1 can never reach 10. Move `l` right. Note the symmetry with the previous step: a sum above the target rules out the right value, a sum below rules out the left one.

## 4
3 + 8 is 11. Because 3 is the smallest value still in play, 8 has no partner that brings the total down to 10, so it goes. The values outside the two pointers are all proven useless. If you keep that invariant in mind, the loop condition `l < r` follows naturally: an element cannot pair with itself.

## 5
3 + 6 is 9, one short. 3 cannot do better, because 6 is the largest partner left, so `l` advances. Four moves so far have each eliminated one value. If the pointers ever meet, you can report with certainty that no pair exists, without any extra checks or a hash set.

## 6
4 + 6 = 10, so return the two positions. The whole search is O(n) time and O(1) memory; a hash map would also be O(n) time but needs O(n) memory, and is the better choice when the input is not sorted and you must keep original indices. Sorting first costs O(n log n).
