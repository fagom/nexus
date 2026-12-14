## 1
With a 90% hit rate the database had been seeing one request in ten. A sudden reshuffle can send it many times its usual load.

## 2
Think of positions from 0 to 2³² − 1 wrapping around. Finding a key's node is a binary search in the sorted list of node positions.

## 3
Going from three nodes to four moves about a quarter of keys, all to the new node. Old nodes never exchange keys with each other.

## 4
A bigger machine can simply be given more points. The cost is a larger lookup table, which is small in practice.

## 5
A million reads a second for one product still reach one node. Watch per-node request rates, not only key counts. For that key, keep a copy in each app server for a few seconds, or write it under several suffixed keys and read one at random.
