## Real costs and memory

Constant extra space, but each node is a separate allocation and a likely cache miss, so lists are slower than arrays for traversal. Recursive reversal uses linear stack.

## Where it is used

Inside allocators, hash table chains and least-recently-used caches, where splicing in constant time matters.
