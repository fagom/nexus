## 1
All three walks visit every node once and use memory proportional to the height. On this tree with root 4, the recursive code is identical apart from where the line “record the node” sits: before the two recursive calls, between them, or after them. Choose by asking when you have the information you need.

## 2
Pre-order records a node as soon as it arrives: 4, then 2, then 1. It has gone as far left as possible before touching 3. Because parents come before children, replaying this list into a new tree rebuilds the structure from the top down, which is why serialisation uses it.

## 3
After the left side, the walk returns through 2 to 3, then crosses to 6, 5 and 7. The result is 4, 2, 1, 3, 6, 5, 7. An iterative version uses a stack: pop a node, record it, then push the right child before the left so the left is handled first.

## 4
In-order records a node only after its whole left subtree, so it starts at 1, then 2, then 3. On a search tree this produces sorted output, which is the key to finding the k-th smallest or checking validity. Notice that the root 4 has not been recorded yet.

## 5
With the left side done, 4 is recorded, followed by 5, 6 and 7: the sequence 1 to 7 in order. Iteratively, you push the whole left spine, pop one node, record it, then repeat from its right child. That version is worth knowing, since it can pause midway.

## 6
Post-order records children before their parent: 1, 3, then 2. By the time you handle a node, the answers from both subtrees are ready. Deleting a tree, evaluating an expression tree and computing subtree sizes all need this order, because the parent depends on what is below.

## 7
The right subtree finishes as 5, 7, 6, and the root comes last, giving 1, 3, 2, 5, 7, 6, 4. Python's recursion limit of about 1,000 frames matters for a skewed tree with many nodes, so mention an explicit stack when the height is not guaranteed to be small.
