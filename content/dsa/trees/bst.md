## Operations

Search, insert and delete follow one root-to-node path: O(h). Deleting a node with two children swaps in its in-order successor.

## Lowest common ancestor

Start at the root. If both values are smaller, go left; if both are larger, go right; otherwise you are standing on the answer.

## In databases

Indexes use **B-trees**: the same ordering idea, with hundreds of keys per node so that a lookup needs only a few disk reads.
