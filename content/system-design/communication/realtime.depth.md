## Decisions and trade-offs

- **Polling** is simple, cacheable and wasteful; **server-sent events** give a one-way stream over plain HTTP; **WebSockets** are two-way and need their own handling of reconnects and auth.
- **Connection servers separate from logic**, so deploys of business code do not drop every socket.
- **Delivery guarantee:** push is a hint; keep a sequence number so a client can fetch what it missed.

## How it fails

A restart disconnects everyone, and they reconnect at once and overwhelm authentication. Proxies close idle connections. A slow client's outgoing buffer grows until the server runs out of memory. A message is published while the client is between connections and is simply lost.

## In production

Send heartbeats, reconnect with backoff and jitter, and resume from the last received id. Cap buffered bytes per connection and drop or resync slow clients. Drain gradually during deploys. Track open connections, messages per second and delivery delay. Authorise each subscription, not only the handshake, and re-check when permissions change.
