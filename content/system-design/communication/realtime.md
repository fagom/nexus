## The problem: HTTP waits to be asked

Classic HTTP is request/response: the client asks, the server answers. But chat messages, live scores, collaborative cursors, ride positions and notifications happen on the **server's** schedule. The client needs to hear about them within a second or so, without hammering the server with "anything new?" requests.

There are four standard techniques, with very different costs.

## Short polling

The client asks every N seconds: `GET /messages?since=1712`. It's trivial to build and works through every proxy. But latency is up to N seconds, and most requests return nothing. With 1 million clients polling every 5 s, the server handles 200,000 requests a second, almost all of them empty. It's fine for dashboards that refresh every minute, and wasteful for chat.

## Long polling

The client sends the same request, but the server **holds it open** until there's news (or a timeout, e.g. 30 s), then responds; the client immediately asks again. Latency is near-instant and empty responses are rare. Each waiting client ties up a connection, and every message costs a full request/response cycle plus reconnection. It was the standard approach before WebSockets and is still a robust fallback.

## Server-Sent Events (SSE)

The client opens `GET /events` with `Accept: text/event-stream`, and the server keeps the response open, writing events as they occur:

```
event: message
id: 1713
data: {"chat": 42, "text": "hi"}
```

It's plain HTTP, one direction (server → client), with automatic reconnection and resumption through `Last-Event-ID`. That makes it ideal for feeds, notifications, progress updates and streaming LLM tokens. Client → server messages use ordinary requests.

## WebSockets

The client upgrades an HTTP connection into a **full-duplex message channel**. Either side can send at any time, with only a few bytes of framing per message. It's the right choice for chat, multiplayer games, collaborative editing and trading screens, where both directions are frequent and latency matters. You lose HTTP conveniences (caching, simple retries, some proxy compatibility), and you must handle reconnection, heartbeats and message ordering yourself.

| | Latency | Direction | Cost per idle client | Complexity |
|---|---|---|---|---|
| Short poll | up to the interval | client asks | high (requests) | low |
| Long poll | low | server → client | a held request | medium |
| SSE | low | server → client | one open stream | low |
| WebSocket | lowest | both | one open socket | higher |

## The real design problem: routing to connections

At scale, connections are spread across many **gateway** servers. When user B sends a message to user A, the chat service must find **which gateway holds A's connection**:

1. On connect, the gateway records `user A → gateway-17` in a fast **presence/session registry** (e.g. Redis with a TTL refreshed by heartbeats).
2. To deliver, the service looks up A's gateways (A may have a phone and a laptop) and forwards the message to each one through an internal pub/sub channel per gateway.
3. If A has no live connection, store the message and send a **push notification**. When A reconnects, the client **syncs** everything after the last id it saw.

An alternative is to have every gateway subscribe to topics (e.g. per chat room) in a pub/sub system and filter locally. This is simpler for broadcast-heavy cases like live sports scores.

## Worked example: capacity

- 10 million concurrently connected users.
- A tuned gateway holds ~100k–500k idle WebSockets (memory per connection, maybe 10–50 KB, is the limit, not CPU). At 200k per box, that's **50 gateways**, plus headroom for losing a zone, so ~75.
- Heartbeats every 30 s add 10M ÷ 30 ≈ 333k tiny frames a second across the fleet, which is fine but not free.
- **Deploys and failures cause reconnect storms**: if a gateway with 200k clients restarts, 200k clients reconnect at once. Add jittered client backoff, drain connections gradually during deploys, and rate-limit connection setup.

## Pitfalls

- **Load balancing long-lived connections**: L4 balancers pin connections, so new gateways get no load until clients reconnect. Rebalance by gently closing connections on busy gateways.
- **Ordering and gaps**: messages may arrive out of order across reconnects. Use per-conversation sequence numbers and let clients fetch gaps.
- **Auth expiry**: a socket outlives a 15-minute token. Re-authenticate on the socket or close it when the token expires.
- **Mobile background limits**: phones kill sockets when apps sleep. Rely on push notifications plus a sync on resume.

## What interviewers probe

- **Mid level:** pick the right technique and explain why polling is wasteful.
- **Senior:** connection registry and routing, offline delivery with sync, capacity of the gateway tier, and heartbeats.
- **Staff:** reconnect storms and deploy strategy, multi-region presence, end-to-end delivery guarantees, and the cost per connected user.
