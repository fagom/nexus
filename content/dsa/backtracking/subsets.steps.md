## 1
For `[1, 2, 3]` each element is either in or out, so there are 2³ = 8 subsets. Backtracking enumerates them by building one path and reusing it: append an element, recurse on the elements after it, then pop. Only one list is ever mutated, which keeps extra memory at O(n).

## 2
The empty set is a valid subset and is recorded before choosing anything. In this form, every call records its path on entry, so no base case is needed beyond the loop running out. Recording only at full depth is the alternative “take or skip” version.

## 3
We choose 1 and recurse with `start` set to the next index. The start index is what stops `[2, 1]` appearing after `[1, 2]`: an element can only be followed by elements to its right, so each selection is generated in exactly one order.

## 4
Adding 2 gives `[1, 2]`. The recursion mirrors the loop: the deeper call considers only indices from 2 onwards. For combinations of a fixed size k, you would record when the path reaches length k and stop early if too few elements remain.

## 5
`[1, 2, 3]` is the deepest path. There is nothing after 3, so the loop body never runs and the call returns. Store a copy of the path; storing the list itself leaves you with eight references to one list that ends up empty.

## 6
Popping 3 and then 2 returns to `[1]`, and the loop moves on to 3. The pop undoes exactly the last append. That symmetry is what guarantees the path at any moment corresponds to the position in the decision tree.

## 7
All subsets containing 1 are done: four of them, half of the total, as you would expect. The top-level loop now takes 2 first, so 1 can never appear in this branch or any later one.

## 8
`[2, 3]` follows. If the input held duplicates, sort it and, inside the loop, skip `nums[i]` when it equals `nums[i-1]` and `i > start`. The condition allows a repeated value deeper in the path, but not as a second sibling choice.

## 9
`[3]` is the last subset. A bitmask gives the same result iteratively: count from 0 to 7 and read the bits as in or out. It is neat for n up to about 20 and is the basis of subset dynamic programming.

## 10
Eight subsets, each copied in up to n steps, gives O(n · 2ⁿ) time. No algorithm can do better, because the answer itself is that big. When only the count or the best subset is needed, look for dynamic programming instead of enumeration.
