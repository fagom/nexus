## 1
The tree holds 4, 8 and 12 near the top, with 2, 6, 10 and 14 as leaves. The rule covers entire subtrees: every value left of 8 is below 8, including grandchildren. That is what makes the tree searchable, because one comparison at the root tells you which half can possibly hold your value.

## 2
To find 10, start at the root, 8. Since 10 is larger, it can only be in the right subtree, so the three nodes on the left are never examined. This is binary search drawn as a structure, with the advantage that inserting a new value does not require shifting any array elements.

## 3
At 12, the target 10 is smaller, so go left. After two comparisons, only one candidate remains. The loop is short: while the node exists, return it if equal, else move left or right. Writing it iteratively uses O(1) memory, while the recursive form uses a stack frame per level.

## 4
The node holds 10, found after three comparisons among seven values. The cost is the height of the tree: about log₂ n, so 20 steps for a million balanced nodes. If you reach an empty child instead, the value is absent, and that empty spot is exactly where it should be inserted.

## 5
A common wrong check compares each node with its two children only, which accepts a tree where a deep value breaks an ancestor's rule. Carry a lower and upper bound down the recursion and test each node against both. Start with minus and plus infinity, and decide how duplicates are treated.

## 6
Visiting left, node, right yields 2, 4, 6, 8, 10, 12, 14. This gives a second way to validate the tree, checking that each value exceeds the previous one, and finds the k-th smallest in O(height + k) with an explicit stack that stops as soon as k values have been seen.

## 7
Insert 1, 2, 3, 4 in that order and each node becomes a right child: a linked list with O(n) search. Self-balancing trees rotate nodes to keep the height near log n. You rarely implement one, but you should know they exist, and when an ordered map beats a hash map.
