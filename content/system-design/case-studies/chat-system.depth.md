## Decisions and trade-offs

- **Ordering:** a sequence per conversation is cheap and sufficient; a global order is not needed.
- **Delivery:** persist before acknowledging, then push; the client fetches gaps by sequence number.
- **Large groups:** fan-out on read, and no per-member receipts beyond a size limit.
- **End-to-end encryption** protects content and removes server search and moderation.

## How it fails

A connection server dies and its users reconnect together. A client retries a send and the message appears twice unless it carries a client-generated id. Presence updates, multiplied by every contact, can exceed message traffic. A message is stored but the push is lost, and the recipient learns of it only when something else wakes the app.
