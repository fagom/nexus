## 1
The tree is 4 with children 2 and 6, and leaves 1, 3, 5, 7. Depth-first recursion would dive to 1 before ever seeing 6. A queue serves nodes in the order they were discovered, so all of depth d is handled before depth d + 1. It starts holding just the root.

## 2
The queue has one node, so this level has size 1. Take 4 out and add its children 2 and 6 to the back. Reading the size before the inner loop matters: the queue grows while you process, and without that count you cannot tell where one level ends and the next begins.

## 3
Two nodes are waiting, so exactly two are removed: 2 and then 6. Their children 1, 3, 5 and 7 queue up behind them in left-to-right order. Use `deque.popleft()`; popping from the front of a plain list is O(n) and makes the whole traversal quadratic.

## 4
The last level removes four leaves and adds nothing, so the queue empties and the loop ends. Every node enters and leaves once: O(n) time. Memory is the widest level, which can be around half of all nodes in a full tree, while depth-first memory follows the height.

## 5
For the right-side view keep the last node of each level; for minimum depth return at the first leaf; for zigzag reverse every second list. Recognise the family from words like “level”, “row”, “nearest” or “fewest steps”, and reach for a queue rather than recursion.
