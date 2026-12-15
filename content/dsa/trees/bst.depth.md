## Real costs and memory

Operations are `O(height)`: logarithmic only when balanced. Standard libraries use self-balancing trees. On disk, wide B-trees replace binary ones because each node read is expensive.

## Where it is used

Ordered maps, range queries and database indexes. A hash map is faster when order is not needed.

## A worked example

Validating a binary search tree needs bounds, not just parent checks:

```python
def valid(node, low=float("-inf"), high=float("inf")):
    if not node:
        return True
    if not low < node.val < high:
        return False
    return (valid(node.left, low, node.val) and
            valid(node.right, node.val, high))
```

A tree with root 5, right child 8 and, under 8, a left child 3 passes every parent-child comparison and is still wrong: 3 sits in the right subtree of 5. The bounds carry that constraint down.

Search follows one path: go left if the target is smaller, right if larger. The lowest common ancestor of two values is the first node where they part ways. In-order traversal gives sorted output, so the k-th smallest is the k-th node visited.

Deleting a node with two children replaces its value with its in-order successor, the leftmost node of the right subtree, and then removes that node, which has at most one child.

## Common mistakes

- Checking only immediate children.
- Ignoring how duplicates are meant to be placed.
- Assuming operations are O(log n); inserting sorted data makes a chain.
- Losing the returned subtree root after a recursive insert or delete.

## What interviewers probe

The key sentence is that costs depend on height. Balanced trees, red-black or AVL, keep it logarithmic by rotating on insert and delete. You are unlikely to implement one, but say why they exist and name where they are used, such as Java's `TreeMap`. Databases prefer B-trees, with many keys per node, to reduce disk reads.

Compare with a hash map: the hash map is faster for exact lookup; the tree adds order, range queries, predecessor and successor. In Python there is no built-in balanced tree, so `bisect` on a sorted list is the usual substitute, with O(n) insertion.

## Check yourself

**How would you list all values between 10 and 20?** An in-order walk that skips a left subtree when the node is already at or below 10 and a right subtree when at or above 20, costing the height plus the number of results.

**Why is the successor safe to remove?** Being leftmost, it has no left child.

## Practice problems

1. **Search and insert.** Follow one path; insert at the first empty child.
2. **Validate a tree.** Pass down bounds, or check that in-order values strictly increase.
3. **K-th smallest.** Iterative in-order and stop at k.
4. **Lowest common ancestor.** Go left if both values are smaller, right if both are larger, otherwise stop.
5. **Sorted array to balanced tree.** Take the middle as the root and recurse on the halves.
6. **Delete a node.** Handle no child, one child, then two using the successor.
7. **BST iterator** with O(h) memory: keep the stack of the left spine and push another spine after returning a node with a right child.
8. **Recover a tree with two swapped nodes.** Find the places where in-order order breaks.

Always ask how duplicates are treated, since it changes the validation condition from strict to not strict.

Trace a deletion of the root with two children, which exercises every branch. Then state the cost as O(h), and say what h is in the worst case. If the interviewer asks for guaranteed logarithmic time, describe rotations in words: they change the shape while keeping in-order order, which is why the search property survives.

## Before you move on

Say where the next value would be inserted in a tree you have drawn, and what happens to the height if values keep arriving in increasing order. Then explain how a self-balancing tree avoids that: after each change it checks heights or colours along the path back to the root and rotates where one side has grown too deep, which costs only a constant number of pointer changes per level.

## In one minute

Smaller keys go left, larger go right, and in-order traversal is sorted. Every operation costs the height, so balance matters.

Ordered keys also give predecessor, successor and range queries, which a hash map cannot.
