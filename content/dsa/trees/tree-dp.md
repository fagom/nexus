## The method

1. What does a call on a subtree **return** to its parent?
2. How is it built from the two children's returns?
3. Does the final answer need a value that bends through a node (both children)? Record it on the side.

## Max path sum

Return `node + max(0, left, right)` (a path the parent can extend). Record `node + max(0,left) + max(0,right)` (a path that turns here).

## Cost

Visit each node once: O(n). Computing heights separately at every node would be O(n²), so return everything you need in one pass.
