## 1
Always writable means choosing availability over strict consistency during failures, so concurrent versions must be handled. State that trade first; a store needing strong consistency would be designed differently. A shopping cart suits this: a rare merged duplicate is better than refusing to add an item.

## 2
Hashing the key places it on a ring; walk clockwise to the next three distinct machines. Choosing different zones means one data centre failure leaves two copies. With write and read quorums of two, a read normally meets at least one copy holding the latest write.

## 3
With N = 3, W = 2 and R = 2, any read contacts at least one node that saw the latest write. W = 1 is faster and can lose or hide data; W = 3 fails when any replica is down.

## 4
To stay writable, another node stores the write with a note of whom it was for, and delivers it when that replica returns. During this window a quorum read may not see it, so the overlap guarantee weakens.

## 5
A write is appended to a log and put in memory, both fast. Full memory tables are written as sorted files. A read may check several files, and a Bloom filter skips those that cannot hold the key.

## 6
Two clients updating one cart during a partition produce two versions that neither supersedes. The application merges them, or the store keeps the later timestamp and silently drops one.

## 7
A delete writes a marker with its time. It must outlive the longest time a replica may be offline, say ten days, and replicas offline longer are rebuilt, not rejoined.

## 8
With many virtual nodes per machine, the newcomer takes a little from everyone, so no single peer is overloaded. Throttling keeps streaming from starving live requests, at the cost of a slower join.
