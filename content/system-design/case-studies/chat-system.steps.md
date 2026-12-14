## 1
Assume 50 million daily users sending 40 messages: about 23,000 a second on average. Clarify group size, history, read receipts and media before designing. These decide the design: ordering is needed only within a conversation, which lets you shard by conversation ID.

## 2
A WebSocket stays open so the server can push. A gateway holds perhaps hundreds of thousands of mostly idle connections, so it keeps little state and is scaled by connection count, not requests.

## 3
The order matters: store, then acknowledge. If the sender gets the tick before the write and the server dies, the message is lost. A client-generated ID lets a retry be recognised and not duplicated.

## 4
The registry, for example in Redis, maps user and device to gateway, with a short expiry refreshed by heartbeats. A stale entry only means the push fails, and the device catches up later.

## 5
The push carries little, often just “new message”. It is not guaranteed to arrive, so the source of truth remains the stored log and each device's last sequence number.

## 6
A group of 50 writes 50 delivery records, which is cheap. A channel of 200,000 would do 200,000 writes per message, so store once and let readers pull, pushing only a lightweight hint to those online.

## 7
Sequence numbers per conversation make gaps visible: receiving 4,815 after 4,812 tells the device two are missing. One simple query fixes lost pushes, reconnects and a new phone alike.

## 8
If all reconnect in the same second, login and the registry are flooded and the next gateway fails too. Spread retries randomly over tens of seconds and drain gateways slowly during deploys.
