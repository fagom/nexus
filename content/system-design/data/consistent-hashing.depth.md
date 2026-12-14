## Decisions and trade-offs

- **Number of virtual nodes:** more spreads load evenly and enlarges the ring metadata.
- **Ring, rendezvous or fixed slots:** rendezvous hashing is simple for small sets; a fixed number of slots assigned to nodes makes movement explicit and easy to control.
- **Who holds the ring:** clients route directly and must agree; a proxy centralises it and adds a hop.

## How it fails

Clients with different views of membership send one key to two places. A node that flaps causes repeated movement and cold caches. Hashing spreads keys, not traffic, so one popular key still overloads its owner. When a node dies without virtual nodes, its whole load lands on one neighbour, which may then fail too.

## In production

Version the membership and change it deliberately, adding or removing one node at a time and watching the load. Replicate or split hot keys. Plan for the miss storm when keys move, especially in front of a database. Test the hash function is the same across languages and releases, since changing it remaps everything.
