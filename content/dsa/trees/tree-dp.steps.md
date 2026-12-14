## 1
The root 5 has two subtrees of different shapes. Ask what each child must tell its parent so the parent can compute its own answer. For height that is one number. Writing that sentence first, “this function returns the height of the subtree”, makes the code almost write itself.

## 2
Node 7 is a leaf: both missing children count as height 0, so its height is 1 + max(0, 0) = 1. The base case `if node is None: return 0` handles all leaves and gaps without special tests, which keeps the recursive function to about three lines.

## 3
Leaf 2 also returns 1. The recursion visits children before their parent, so this is a post-order walk. Each node is processed once and does constant work after its children answer, which gives O(n) time, with O(h) call stack for a tree of height h.

## 4
Node 11 receives 1 from each child and returns 2. It does not care what is inside those subtrees, only the number they report. That is the habit to build: trust the recursive call to be correct for the smaller tree, and write only the step that combines.

## 5
Node 4 has 11 on the left and nothing on the right, so it returns 1 + max(2, 0) = 3. A one-sided node is normal. Height is measured along the longer side, while minimum depth must not treat a missing child as a path of length zero, a frequent bug.

## 6
On the right side of the root, 13 is a leaf and returns 1. The two halves of the tree are solved independently and could even be computed in parallel. Nothing computed on the left is needed here, so no memo table is required: no subtree is ever visited twice.

## 7
The other 4 is also a leaf with height 1. Equal values in different places are different subproblems, since the answer depends on the node's position and shape, not its value. If you ever do cache results, key them by the node itself rather than its value.

## 8
Node 8 takes 1 from each child and returns 2. Comparing the two children's answers at each node is also how you test balance: return -1 as soon as the heights differ by more than 1, so one pass does the job instead of recomputing heights repeatedly.

## 9
The root returns 1 + max(3, 2) = 4, the height of the whole tree in nodes. Say whether you count nodes or edges, because problems differ and it shifts every answer by one. The same skeleton solves size, sum and path problems by changing the combine line.

## 10
The longest path through a node uses both sides, `left + right`, but its parent can only extend one of them. So return `1 + max(left, right)` and keep the diameter in an outer variable. Maximum path sum follows the same split, with negative branches clipped to zero.
