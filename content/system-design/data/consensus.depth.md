## Decisions and trade-offs

- **Cluster size:** three tolerates one failure, five tolerates two; more nodes make every write slower.
- **Use an existing system** (etcd, ZooKeeper, a database that implements it) rather than writing your own.
- **What goes through consensus:** metadata and coordination, not bulk data.

## How it fails

Losing a majority stops all writes. A slow disk on the leader delays heartbeats and triggers repeated elections. Spreading nodes across distant regions makes every commit pay the round trip. A client that was leader pauses, loses the lease without knowing and acts on it anyway.

## In production

Place members in separate failure zones, give them fast disks and monitor leader changes, commit latency and lag. Upgrade and replace members one at a time. Back up the state and know how to recover from permanent loss of quorum. Use fencing tokens whenever leadership grants access to something outside the cluster.
