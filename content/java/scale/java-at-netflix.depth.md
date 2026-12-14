## Going deeper

Federation moves aggregation from handwritten endpoints into a gateway that plans which services to call. Each service resolves its own types, and a naive resolver that fetches one item per parent recreates the N+1 problem across the network, which data loaders solve by batching. Schema changes need checks against live client queries, because the gateway makes every service's schema a shared contract.

## Harder questions, answered

**When is this architecture not worth it?** With a few services and one client, a plain API or a small backend-for-frontend is simpler to run and debug.

**What would you measure before adopting virtual threads?** Latency and throughput under realistic load, carrier pinning and downstream saturation, on a canary.

## A worked example

```graphql
query {
  show(id: "s1") {
    title
    artwork(width: 300) { url }
    episodes(first: 3) { title }
  }
}
```

A catalogue team might own `Show.title`, an artwork team `artwork` and another `episodes`. The gateway plans the calls, sends each part to its owner and assembles one response. Resolving `artwork` for 50 shows one by one would be the N+1 problem again, so services batch the lookups, usually with a data loader.

## Common mistakes

- Copying the architecture without the number of teams that justifies it.
- A schema that mirrors database tables instead of what clients need.
- No limits on query depth or cost, so one request can do unbounded work.
- Forgetting that partial failure is now normal: some fields arrive and others report errors.
- Treating performance as the gateway's job when one slow service delays the whole query.

## What interviewers probe

Case studies test judgement, not recall. Explain the problem first: many clients with different needs and many teams owning data. Then the trade: flexibility and independent releases against harder caching, since most queries arrive as POST requests to one URL, harder monitoring per field and a central schema that needs governance. Compare with a backend for each client type, which is simpler with a few clients. Say when you would not use GraphQL: a small service with one client is usually better served by plain REST.

For Java specifically, note what such organisations have written about moving to newer releases for better collectors, and about virtual threads requiring care. Check current engineering posts before quoting numbers in an interview.

## Check yourself

**How would you evolve a federated schema safely?** Add fields, deprecate before removing, check proposed changes against real client queries in the build, and remove only when usage is zero.

**What would you monitor?** Latency and errors per resolver and per owning service, query cost, and which clients still use deprecated fields.

## Practice

Sketch a small federated design for a bookshop: which service owns books, which owns reviews, which owns stock, and what one page's query looks like. Mark where the calls run in parallel and where one must wait for another. Then decide what the page shows if reviews are down.

Argue the opposite design too, a single backend for the web client, and list what would have to be true for you to switch. Being able to make both cases, with the number of teams and clients as the deciding facts, is what a case study question is looking for.
