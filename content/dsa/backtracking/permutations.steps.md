## 1
Three items have 3! = 6 orderings. Unlike subsets, position matters, so 2 may come before 1. That is why the loop starts from the beginning at every depth and skips items already used. A boolean array or a set records which are taken, and both are updated on the way down and back.

## 2
The path is empty and all three elements are available. The root of the decision tree has three children, the next level two each, then one: 3 × 2 × 1 leaves. Picturing this tree is the easiest way to work out the running time of any backtracking solution.

## 3
We take 1 first and mark it used. The recursive call sees the same function with a longer path and fewer choices. The base case is `len(path) == len(nums)`, checked at the top of the call, before the loop that adds more elements.

## 4
Then 2. The loop again walks over all three elements but skips 1, which is in use. That scan makes each node O(n). Swapping elements in place is an alternative that needs no used set, though it produces the permutations in a less obvious order.

## 5
Only 3 is left, and adding it completes a permutation. Append `path[:]`, a copy. Appending `path` itself stores one list six times, which is empty at the end. This is the single most common mistake in backtracking answers, so say why you copy.

## 6
We popped 3 and 2 and unmarked them, then took 3 after 1. The pop and the unmark mirror the append and the mark exactly. Writing them as a pair, before filling in the recursive call between them, is a reliable habit.

## 7
`[1, 3, 2]` is complete. Both orderings starting with 1 are done, so the search backs up to the root. The output size alone is n × n!, about 36 million numbers for n = 10, which is why constraints in such problems are tiny.

## 8
With 1 released, the root tries 2. Nothing carries over from the first branch because every change was reversed. If the input had duplicate values, you would sort it first and skip an element equal to its unused predecessor, to avoid repeating orderings.

## 9
After 2, the element 1 is available again, although it sits earlier in the array. This is the difference from combinations, where a `start` index forbids looking back so that each selection is generated only once regardless of order.

## 10
`[2, 1, 3]` is the third result. Python has `itertools.permutations`, which you may mention, but interviewers usually want to see the choose, explore, undo pattern because it extends to problems with constraints the library cannot express, such as pruning partial paths.

## 11
The path is now 2, 3. Only 1 remains. The recursion depth never exceeds n, so the extra memory, apart from the output, is O(n). Time is O(n × n!) because copying each finished permutation takes n steps.

## 12
`[2, 3, 1]` is recorded, and the branch starting with 3 follows in the same way, giving six in total. If you only need the next permutation in order, there is an O(n) in-place method that avoids generating the others, a common follow-up.
