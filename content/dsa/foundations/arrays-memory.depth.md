## Real costs and memory

Appending is constant on average, but a resize copies everything and briefly needs both buffers, so reserve capacity when the size is known. Inserting at the front moves every element. Contiguous values are very cache friendly; an array of references to scattered objects is not. Row-by-row traversal of a matrix can be several times faster than column-by-column.

## Where it is used

Buffers, database pages, columnar storage and tensors. Ring buffers give a fixed-memory queue in logging and networking.
