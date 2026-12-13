## Questions to ask first

What is the largest group, must history sync across devices, is end-to-end encryption required, and which delivery and read indicators are expected?

## 1. Requirements

**Functional**

- One-to-one and group chats (groups up to 500 members).
- Send and receive text messages in real time; media via attachments.
- Delivery states: sent, delivered, read.
- Online/last-seen presence.
- Offline users receive messages when they reconnect (and get a push notification).
- Message history synced across a user's devices (phone, laptop).

**Non-functional**

- 100M daily active users; message delivery to online recipients < 500 ms p99.
- **No lost messages**, and messages appear in a consistent order within a conversation.
- High availability; graceful handling of flaky mobile connections.

## 2. Estimates

- Messages: 100M DAU × 50 messages/day = 5B/day ≈ **58k messages/s** (peak ~150k/s).
- Deliveries: average 3 recipients per message (mostly 1:1, some groups) → ~175k deliveries/s average.
- Concurrent connections: ~25% of DAU online at peak → **25M WebSocket connections**; at ~200k per gateway server → ~125 gateways plus headroom.
- Storage: 5B × ~300 bytes (with metadata) ≈ 1.5 TB/day → ~550 TB/year before replication; media separately in object storage.

## 3. API and protocol

- WebSocket (or MQTT-style) persistent connection per device for real-time traffic: `send(conversation_id, client_msg_id, body)`, server → client `message`, `ack`, `receipt`, `presence` events.
- REST for history and setup: `GET /v1/conversations/{id}/messages?before=<seq>&limit=50`, create group, add members, upload media (pre-signed URLs).

## 4. Data model

- `messages`: partition key **conversation_id**, clustering key **seq** (per-conversation sequence number), plus sender_id, client_msg_id, body, created_at. A wide-column store (Cassandra/ScyllaDB/HBase-style) fits: high write throughput, efficient range reads of recent messages per conversation.
- `conversations` and `members`: group metadata and membership (relational or KV).
- `inbox / sync state` per user device: last seq read and delivered per conversation.
- Very large or very active groups could create hot partitions; bucket by time (conversation_id + month) if needed.

## 5. High-level design

1. **Gateways** hold client connections. On connect, a gateway authenticates the device and registers `device → gateway` in a **session registry** (Redis with TTL refreshed by heartbeats).
2. **Send**: client sends a message with a `client_msg_id` (for idempotent retries) to its gateway → **chat service**, which assigns the next `seq` for the conversation, persists the message, and acks the sender ("sent").
3. **Fan-out**: the chat service looks up conversation members and their online devices in the registry, and routes the message to the right gateways (via a per-gateway pub/sub channel). Gateways push to devices; devices ack → "delivered" receipts flow back to the sender.
4. **Offline**: members with no online device get a push notification (APNs/FCM via the notification service). On reconnect, the client **syncs**: "give me everything after seq N for each conversation".

## 6. Deep dive: ordering and exactly-once display

- **Per-conversation sequence numbers** define order. Generate them in the chat service by routing each conversation to an owner partition (consistent hashing on conversation_id) that increments a counter, or use a conditional write on a `last_seq` row. Global order across conversations isn't needed.
- **Idempotency**: the client retries a send after a timeout with the same `client_msg_id`; the server dedupes (unique constraint on conversation_id + client_msg_id), so a message is never stored twice.
- **Gaps**: clients detect missing seq numbers and fetch them; reconnects always resume from the last seq they've seen.

## 7. Deep dive: groups and receipts

- Group fan-out: for a 500-member group, one message → up to 500 deliveries. Fan-out on write to online members' gateways is fine at this size; for very large channels (10k+ members, broadcast-style), switch to pull on open plus notifications.
- Receipts multiply traffic (each recipient sends delivered and read). Batch them ("read up to seq 812") rather than per message, and for groups show aggregated read counts.

## 8. Presence

Presence is high-volume and low-value per event. Track online status via heartbeats in the registry; publish presence changes only to users who currently have the relevant conversation open or the contact visible, and debounce flapping connections. Last-seen can be eventually consistent.

## 9. Failures

- **Gateway crash**: clients reconnect (with jittered backoff) to another gateway and sync from their last seq; nothing is lost because messages were persisted before delivery.
- **Deploys**: drain connections gradually to avoid reconnect storms.
- **Storage region outage**: messages are replicated across zones synchronously (quorum writes) — a message is acked only once durable.
- **Push providers down**: queue notifications and retry; messages still arrive on next app open via sync.

## 10. Security and staff-level concerns

- **End-to-end encryption** (Signal-protocol style) changes the design: the server stores and routes ciphertext only; multi-device needs per-device keys; search and moderation must happen on the client. A staff-level answer raises this early, because it reshapes storage, features and abuse handling.
- Abuse: rate limits per sender, spam detection on metadata, reporting flows.
- Retention and deletion policies, legal holds, data residency for some markets.
- Cost: connection-holding gateways and storage dominate; tiered storage for old messages.

## In production

Discord has described storing trillions of messages partitioned by channel and a time bucket, using time-sortable ids, with a service layer that coalesces identical reads and routes by channel to protect the database from hot channels, later migrating from Cassandra to ScyllaDB. See [How Discord stores trillions of messages](https://discord.com/blog/how-discord-stores-trillions-of-messages).

## Worked capacity

500M daily users sending 40 messages is 20B a day: about 230,000 per second, more at peak. At 300 bytes each with replication of 3, that is about 18 TB of new data a day, so tiering and retention matter. With 100M concurrent connections and 500,000 per gateway, you need about 200 gateways plus headroom.

## Deep dive: offline sync

Each conversation has a sequence number. A device remembers the last one it processed; on reconnect it asks for everything after it. This one mechanism covers missed pushes, gateway crashes and new devices, and makes delivery **at least once** with client-side deduplication by message id.

## Deep dive: reconnect storms

When a gateway dies, half a million clients reconnect at once. Add random backoff, keep spare capacity, and make session resume cheap so reconnecting does not reload every conversation.

## Deep dive: end-to-end encryption

If required, the server stores ciphertext and cannot search, moderate by content or generate previews. Keys are per device, and groups need a key distribution scheme with rotation when members leave. State the trade-off before choosing.

## Rollout and cost

Ship protocol changes so old and new clients interoperate for months: version the frame format. Drain gateways gradually during deploys. Cost is dominated by connections, storage and media; media goes to object storage with a link in the message.

## Debugging a missing or duplicated message

Give every message a client-generated id and record its journey: received by the gateway, stored with its sequence number, fanned out, delivered to each device, acknowledged. "I never got it" then has an answer: it was never accepted, accepted and waiting because the device is offline, delivered and not acknowledged, or filtered by a block. Duplicates usually come from a client retrying after a lost acknowledgement; the server deduplicates on the client id and returns the original sequence number. Ordering complaints come from relying on device clocks, so order by the server's per-conversation sequence.

Watch delivery delay at the tail, the backlog of undelivered messages, and reconnection rates per gateway. A spike in reconnects often precedes everything else.

## End-to-end encryption changes the design

If messages are encrypted between devices, the server cannot search them, moderate their content or rebuild history for a new device. Key distribution, device verification and group membership changes become part of the protocol, and abuse handling relies on user reports that include the decrypted content. Ask whether it is required early, because it removes several features candidates casually propose.

## The two-minute answer

"Clients hold a connection to a gateway; a chat service stores each message with a per-conversation sequence, then delivers to online devices and queues push for offline ones. Client ids deduplicate retries, acknowledgements track delivery and read state, and sync by sequence number repairs gaps."

## Follow-up questions

**Why not order by timestamp?** Clocks differ; a per-conversation sequence gives one agreed order.

**Huge groups?** Do not fan out receipts; members pull, and only unread counts are pushed.

## What interviewers look for

- **Mid level:** WebSockets, a message store, online vs offline delivery.
- **Senior:** session registry and routing across gateways, per-conversation ordering with sequence numbers, idempotent sends, sync on reconnect, receipts and group fan-out, quantified capacity.
- **Staff:** E2EE implications, reconnect storms and deploy strategy, presence cost control, multi-region and residency, abuse and retention policies.
