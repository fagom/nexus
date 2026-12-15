## 1
Fairness means strict rules: a better price goes first, and among equal prices the earlier order. Every participant must be able to verify it. These rules also make the outcome reproducible from the list of orders.

## 2
A sorted set of price levels, each a queue in arrival order. A new buy matches against the lowest sell levels until filled, and any remainder waits.

## 3
Risk checks must be in memory to add only microseconds. A rejected order never reaches the book. Balances are reserved when the order is accepted, so two orders cannot spend the same money.

## 4
Sequencing turns concurrent inputs into one list. Writing it to disk and replicas means the engine's state can be rebuilt exactly. Everything after this point is deterministic. That property is what makes replay and audit possible.

## 5
A single thread avoids locks and gives consistent timing. Scale by giving different symbols to different engines, not by adding threads to one.

## 6
Market data goes by multicast with sequence numbers, so everyone receives at nearly the same time and can detect gaps. Private confirmations go separately to the owner of each order.

## 7
A deterministic engine fed the same sequence reaches the same state, so failover needs no state transfer. Only one instance publishes output, so clients never see duplicates. Failover promotes a replica and tells clients the last sequence number.

## 8
A bad input crashes every replica alike. Replaying a day of real orders against the new version catches differences first. Keep a kill switch to halt trading if results look wrong.
