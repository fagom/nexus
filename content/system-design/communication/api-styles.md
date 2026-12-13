## What problem these solve

Whenever one program asks another for something and waits for the answer, you need an agreed **request/response contract**: how to name things, encode data, report errors and evolve over time. REST, gRPC and GraphQL are three popular contracts. None is universally better; each fits a different kind of caller.

## REST: resources over HTTP

REST models the system as **resources** identified by URLs and manipulated with HTTP methods:

| Action | Request | Typical response |
|---|---|---|
| list orders | `GET /v1/orders?customer=81&limit=20` | `200` + page of orders |
| create order | `POST /v1/orders` + JSON body | `201` + `Location: /v1/orders/9f2` |
| read one | `GET /v1/orders/9f2` | `200` or `404` |
| partial update | `PATCH /v1/orders/9f2` | `200` |
| cancel | `POST /v1/orders/9f2/cancel` | `202` |

Its strengths come from HTTP itself. Every language and tool speaks it, `GET` responses can be cached by browsers and CDNs, status codes carry meaning, and it's easy to debug with `curl`. Its weaknesses: JSON is verbose, there is no built-in schema (OpenAPI fills that gap), and clients often need several round trips or get far more fields than they need.

**Design habits that interviewers notice:**

- **Pagination with cursors**, not offsets. `?after=<opaque cursor>&limit=50` stays fast and stable as rows are inserted; `OFFSET 100000` scans and skips 100k rows.
- **Idempotent writes.** Retries are inevitable. Clients send `Idempotency-Key: <uuid>` on `POST`; the server stores the key with the result, and a repeated key returns the stored result instead of creating a second order.
- **Versioning.** Add fields freely, and never change or remove the meaning of existing ones. Breaking changes go into `/v2` or a new media type, with a deprecation period.
- **Errors** carry a machine-readable code as well as a message: `{"error": {"code": "card_declined", "message": "..."}}`.

## gRPC: typed RPC over HTTP/2

gRPC defines services and messages in **Protocol Buffers** and generates client and server code:

```proto
service Orders {
  rpc GetOrder(GetOrderRequest) returns (Order);
  rpc WatchOrders(WatchRequest) returns (stream OrderEvent);
}
```

Messages are compact binary (often 3–10× smaller than JSON and much cheaper to parse). Calls run over long-lived HTTP/2 connections with multiplexing, deadlines propagate across hops, and **streaming** is first-class: client streams, server streams or both. Schemas give you compile-time type safety and well-defined rules for evolving them: add fields with new tag numbers, and never reuse old ones.

The costs: browsers can't call gRPC directly (you need gRPC-Web or a gateway), the payloads aren't human-readable, and HTTP caching doesn't apply. It is the usual choice **between internal services**, especially high-volume or polyglot ones.

## GraphQL: client-shaped queries

GraphQL exposes a typed **graph schema**. The client asks for exactly the fields it wants, across related objects, in one request:

```graphql
query { order(id: "9f2") { total status customer { name } items { sku qty } } }
```

That removes over-fetching, and the several round trips a mobile screen would need, which is why it's popular as a **backend-for-frontend** layer aggregating many services. The server resolves each field, possibly by calling other services.

The traps:

- **N+1 resolvers.** Fetching 50 orders and then each customer separately makes 51 calls. Batch them with a data loader.
- **Cost control.** A client can write an enormous nested query. Limit depth and complexity, and allow-list persisted queries in production.
- **Caching.** Everything is a `POST` to one URL, so HTTP caches don't help. Caching moves into the client and resolvers.
- **Authorisation per field**, not just per endpoint.

## Worked example: choosing for a food-delivery app

- **Public partner API** (restaurants integrating their POS systems): **REST + OpenAPI**. It's the broadest compatibility, easy to document and cacheable, with idempotency keys on order acceptance.
- **Mobile app**: a **GraphQL BFF**. The order screen needs restaurant, menu, courier position and promotions; one query replaces five REST calls over a slow mobile link.
- **Internal services** (dispatch ↔ pricing ↔ courier location, ~50k calls/s): **gRPC**. Binary encoding saves CPU and bandwidth, deadlines propagate, and the courier location feed is a server stream.

## Trade-offs at a glance

| | REST | gRPC | GraphQL |
|---|---|---|---|
| Best for | public APIs, simple CRUD | service-to-service, streaming | UI aggregation, many clients |
| Payload | JSON (text) | Protobuf (binary) | JSON (text) |
| Contract | OpenAPI (optional) | `.proto` (required) | schema (required) |
| HTTP caching | yes | no | mostly no |
| Browser support | native | via proxy | native |

## What interviewers probe

- **Mid level:** design clean resource URLs, status codes, pagination and error formats.
- **Senior:** idempotency for retries, versioning strategy, picking gRPC internally and REST externally, with reasons.
- **Staff:** API governance across many teams (style guides, linting, review), backward-compatibility policy, deadlines and retry budgets across call chains, and where a GraphQL gateway helps or becomes a bottleneck owned by no one.
