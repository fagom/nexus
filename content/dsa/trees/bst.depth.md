## Real costs and memory

Operations are `O(height)`: logarithmic only when balanced. Standard libraries use self-balancing trees. On disk, wide B-trees replace binary ones because each node read is expensive.

## Where it is used

Ordered maps, range queries and database indexes. A hash map is faster when order is not needed.
