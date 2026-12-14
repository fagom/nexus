## Real costs and memory

Visiting every node is linear; memory is the height, which is the number of nodes if the tree is a chain. Pointer-based trees scatter in memory.

## Where it is used

Compilers and syntax trees, rendering document trees, serialisation and deleting directory structures, where post-order matters.

## A worked example

For the tree with root 4, children 2 and 6, and leaves 1, 3, 5, 7:

- **Pre-order** (node, left, right): 4 2 1 3 6 5 7
- **In-order** (left, node, right): 1 2 3 4 5 6 7
- **Post-order** (left, right, node): 1 3 2 5 7 6 4

```python
def inorder(root):
    stack, node = [], root
    while stack or node:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        yield node.val
        node = node.right
```

The loop form does with an explicit stack what recursion does with the call stack: go as far left as possible, visit, then turn right. It can pause after any value, which makes it a natural iterator.

Choose the order by what a node needs. To copy or serialise a tree, handle the node before its children. To read a search tree in sorted order, go in-order. To compute a height or delete a tree, finish the children first.

## Common mistakes

- Forgetting the empty-tree base case.
- Treating a missing child and a leaf as the same.
- Building lists by concatenation at each level, which makes it O(n²).
- Assuming the tree is balanced when estimating stack depth.
- Trying to rebuild a tree from one traversal alone.

## What interviewers probe

State the cost: O(n) time and O(h) memory, where h is the height, log n when balanced and n for a chain. Know which pairs of traversals determine a tree: in-order with pre-order or post-order, given distinct values; pre-order alone is enough if the missing children are written as markers. That is how you serialise a tree.

A common follow-up is Morris traversal, which walks in-order with O(1) extra memory by temporarily linking predecessors back to their successors. Mention it, and that it mutates the tree while running, so it is unsafe with concurrent readers.

## Check yourself

**Which traversal does a file-size calculation need?** Post-order: a folder's size depends on the sizes of everything inside.

**How do you get post-order iteratively without tracking visits?** Do node, right, left with a stack and reverse the result.

## Practice problems

1. **Maximum depth.** Post-order: one plus the larger of the children's depths.
2. **Same tree and symmetric tree.** Walk two nodes together; for symmetry compare left with right.
3. **Invert a tree.** Swap children in any order.
4. **Path sum.** Pre-order, subtracting as you go, and succeed only at a leaf.
5. **All root-to-leaf paths.** Backtracking: append, recurse, pop.
6. **Serialise and deserialise.** Pre-order with a marker for each missing child, read back with an iterator.
7. **Build a tree from pre-order and in-order.** The first pre-order value is the root; its position in the in-order list splits the subtrees. Use a map of value to index to stay O(n).

For each, say which information flows down, as arguments, and which flows up, as return values. Depth limits and path sums flow down; heights and sizes flow up. Problems that need both are where bugs appear.

Test an empty tree, a single node, a tree that is a straight line and one with duplicate values. The straight line is also the case where recursion depth equals n, so mention the iterative form if the input can be large.

## Before you move on

Take a small tree and write all three orders without code, by circling it once: note a node the first time you pass it for pre-order, the second for in-order and the last for post-order. Being able to do this quickly lets you check any traversal function by eye.

Then explain which one you would use to print an expression tree with brackets, to evaluate it, and to copy it: in-order, post-order and pre-order.

## In one minute

The three depth-first orders differ only in when the node is handled: before its children, between them or after them. Pick by what the node needs to know. The cost is linear in the nodes, with memory equal to the height, and an explicit stack avoids recursion limits.
