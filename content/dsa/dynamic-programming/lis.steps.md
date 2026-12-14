## 1
In `[10, 9, 2, 5, 3, 7, 101, 18]` the elements of a subsequence need not be adjacent. The simple DP is O(n²). The faster idea keeps, for each length, the smallest value that can end such a run. Those values are always sorted, so binary search finds where a new one goes.

## 2
The first element, 10, starts a run of length 1, so `tails = [10]`. There is nothing to compare with. The rule from here: find the first tail that is at least x; replace it, or if none exists, append x and the best length grows by one.

## 3
9 is smaller than 10, so it replaces it. Any sequence that could extend a run ending in 10 can also extend one ending in 9, and more besides. Replacing never loses an option and never changes the length.

## 4
2 replaces 9 for the same reason. We still only have a run of length 1, but it now has the best possible ending. In Python, `bisect_left(tails, x)` finds the position. Use it for strictly increasing runs, and `bisect_right` if equal values may repeat.

## 5
5 is larger than every tail, so it is appended: `[2, 5]`, meaning there is an increasing run of length 2 ending in 5. Appending is the only event that changes the answer, so the length of `tails` is always the longest found so far.

## 6
3 replaces 5, giving `[2, 3]`. A run of length 2 ending in 3 is easier to extend than one ending in 5: the next element only has to beat 3. Keeping tails minimal is the greedy choice that makes the method work.

## 7
7 beats 3 and is appended: `[2, 3, 7]`. Each element costs one binary search, so the whole algorithm is O(n log n). For 100,000 elements that is under two million steps, against five billion for the quadratic table.

## 8
101 is appended, and the length is 4. A large value like this may block further growth, but it will be replaced as soon as something smaller, yet still above 7, arrives. The structure repairs itself without looking back.

## 9
18 replaces 101, leaving `[2, 3, 7, 18]`. The length is unchanged, but a later 19 could now extend the run, which it could not have done after 101. This is exactly why we always keep the smallest tail for each length.

## 10
The answer is 4. Here `tails` happens to be a real subsequence, but in general it mixes values from different runs. To output one, store for each element the index of its predecessor and walk back from the last appended item.
