## Real costs and memory

One visit per node with the combined values returned upwards. Deep trees need an iterative post-order.

## Where it is used

Aggregating sizes in file systems, rolling up costs in hierarchies and query planning.

## A worked example

The longest path between any two nodes, the diameter:

```python
def diameter(root):
    best = 0
    def height(node):
        nonlocal best
        if not node:
            return 0
        left, right = height(node.left), height(node.right)
        best = max(best, left + right)      # path bending here
        return 1 + max(left, right)         # what the parent can use
    height(root)
    return best
```

The function returns one thing and records another. A parent can extend only one branch upwards, but the best path may use both and stop at this node. Separating those two is the heart of tree dynamic programming.

The maximum path sum is the same shape, except a negative branch is dropped with `max(0, gain)`. House robber on a tree returns a pair from each node, the best with and without robbing it, so the parent can choose.

## Common mistakes

- Returning the bent path to the parent, which builds a shape that is not a path.
- Calling `height` again inside another traversal, turning O(n) into O(n²).
- Initialising the best sum to 0 when all values may be negative.
- Confusing edges with nodes when counting length.
- Using a global variable that is not reset between calls.

## What interviewers probe

Start by saying what each node needs from its children, then what it returns to its parent. That sentence is the solution. The cost is O(n) time and O(h) stack. For very deep trees, rewrite as an iterative post-order with a dictionary of results, since Python's recursion limit is about 1,000.

A harder version asks for an answer at every node, such as the sum of distances to all others. That takes two passes: one bottom-up to gather subtree sizes and sums, one top-down that adjusts the parent's answer when moving to a child. This is called rerooting.

## Check yourself

**Why is no memo table needed?** Subtrees do not overlap, so each is solved exactly once by the recursion itself.

**How would you check that a tree is balanced in one pass?** Return the height, or −1 as soon as any subtree is unbalanced, and propagate it upwards.

## Practice problems

1. **Height and balance check.** Return −1 for an unbalanced subtree.
2. **Diameter.** Record left plus right; return one plus the larger.
3. **Maximum path sum.** Drop negative gains and start the best at negative infinity.
4. **House robber on a tree.** Return a pair: best with this node, best without it.
5. **Longest path with equal values.** Extend a branch only when the child's value matches.
6. **Binary tree cameras.** Three states per node: needs cover, has a camera, is covered. Decide greedily from the leaves up.
7. **Count paths with a given sum,** starting anywhere. Carry a map of prefix sums down the path and remove the entry on the way back.
8. **Sum of distances to every node.** Two passes with rerooting.

For each, write one line: “the function returns … and updates …”. If the return value is not something a parent can use to build its own answer, the design needs another value.

Test all negative values, a single node and a straight chain. Then walk a three-node tree by hand and check the returned value and the recorded best separately. Confusing the two is the most common error, and a tree with a root and two positive children exposes it immediately, because the best uses both while the return uses one.

## Before you move on

Take any of the problems above and state the answer for a single node, then for a node with two leaf children. Those two cases almost always determine the recurrence, including how missing children and negative values should be handled, before you have written any code at all.

It is also a quick test to offer an interviewer while you explain.

## In one minute

Ask each child for what the parent needs, record the best answer on the way, and return only what can be extended.

State that sentence before coding.
