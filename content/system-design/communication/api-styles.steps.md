## 1
### What an API style even is

Two programs on different machines want to work together. One has order data and the other wants it. They need to agree on some boring things:

- How do I say **what I want**?
- What **shape** does the answer come back in?
- How do I learn that it **failed**, and why?
- What happens when **one side changes** and the other has not?

A set of answers to those questions is an API style. REST, GraphQL and gRPC are three popular sets of answers. They are easier to tell apart once you have seen who is calling, so we start there.

### Our company

A food delivery company. It has three internal services: **orders**, **pricing** and **courier location**. And it has two very different kinds of caller.

**Caller 1: a restaurant chain's point-of-sale system.** It was written by another company's developers. They integrated with you eighteen months ago, the person who did it has left and they release software twice a year. They want to fetch orders and mark them as ready.

What they need from an API:

- It must **not change under them.** If you rename a field on Tuesday, 400 restaurants stop receiving orders on Tuesday, and you cannot deploy the fix, because the code is theirs.
- It must be **obvious.** A developer should be able to try it with `curl` in five minutes.
- Speed is secondary. 300 ms is fine.

**Caller 2: your own mobile app.** Your team writes it and ships it every week. Its main screen shows an order with its items, the price breakdown and a moving dot for the courier.

What it needs:

- **Few round trips.** It is on a phone on a train, where each trip can cost 150 ms.
- **Only the fields it uses.** Data is slow and battery is finite.
- **To change often.** Designers move things every sprint.

**And there is a third caller that people forget: your own services, calling each other.** Orders calls pricing thousands of times a second. Both sides are yours, both are in the same data centre and the trip is half a millisecond. They want small messages, speed and a compiler that tells them when they have got a field wrong.

### Put the needs side by side

| | Partner | Mobile app | Internal services |
|---|---|---|---|
| Who controls the client? | **Not us** | Us, but old versions linger | Us |
| Network | Internet | **Slow, mobile** | Fast, local |
| Cost of a breaking change | **Very high** | Medium | Low |
| Calls per second | Low | Medium | **High** |
| What matters most | Stability | Round trips and payload | Efficiency and type safety |

No single row of answers suits all three columns. That is the real content of this lesson: **you choose a style per boundary**, according to who is on the other side. "REST or GraphQL or gRPC?" asked about a whole company is the wrong question.

### Synchronous, all of them

One thing the three have in common: the caller sends a request and **waits for a reply.** That is called synchronous communication. When the caller does not need to wait, such as "send the receipt email", you usually want a queue, which is the next lesson.

### Reading the diagram

Two callers on the left, a partner POS and a mobile app. Three services on the right. Nothing connects them yet. We are going to draw each connection differently, and by the last step every arrow will have a reason.

### What an interviewer will push on

*"Which API style would you use?"* Resist naming one immediately. Ask or state who the clients are and whether you control them. "For third parties, REST, because I can't upgrade them. Between our services, gRPC, because I control both ends" is a much better opening than a preference.

> **New words**
> - **API:** application programming interface. The contract by which one program uses another.
> - **Client / server:** the program making the request / the program answering it.
> - **Payload:** the data carried in a request or response.
> - **Breaking change:** a change to an API that makes existing clients stop working.
> - **Synchronous:** the caller waits for the response before continuing.

### Check yourself

**1. Why is renaming a response field much more dangerous for a partner API than for an internal one?**
You cannot change or deploy the partner's code. Every client that reads the old name breaks, and stays broken until they release a fix.

**2. Two services in the same data centre call each other 20,000 times a second. Which matters more here: human-readable messages or compact ones?**
Compact and fast ones. At that volume, serialisation cost and size add up, and nobody is reading the messages by hand.

## 2
### REST, from the idea up

For the partner, we want the most boring, most widely understood thing that exists. That is REST over HTTP, and its central idea fits in a sentence: **everything is a thing with a URL, and you act on it with the standard HTTP verbs.**

The things are called resources. An order is a resource:

| I want to | Request |
|---|---|
| See order 42 | `GET /v1/orders/42` |
| List today's orders | `GET /v1/orders?date=2026-12-17` |
| Create an order | `POST /v1/orders` |
| Mark order 42 ready | `PATCH /v1/orders/42` |
| Cancel it | `POST /v1/orders/42/cancellation` |

A developer who has never seen your company could guess most of that table. **That guessability is the product.**

### A full exchange

```http
GET /v1/orders/42 HTTP/1.1
Authorization: Bearer pk_live_...

HTTP/1.1 200 OK
Content-Type: application/json

{
  "id": "42",
  "status": "preparing",
  "total": { "amount": 64900, "currency": "INR" },
  "created_at": "2026-12-17T19:04:11Z"
}
```

Small details in there are deliberate. The id is a string, so it can change format later. Money is an integer in paise with a currency, since floating point and money do not mix. The time is UTC in a standard format.

### You get a lot for free

Because it is ordinary HTTP:

- **Status codes** already mean things: 404 no such order, 401 who are you, 403 not yours to see, 409 it was already cancelled, 429 slow down.
- **Caching** already works. A `GET` can carry `Cache-Control` and be served by a CDN.
- **Verbs carry safety.** `GET` changes nothing, so anything may retry it. `PUT` and `DELETE` are idempotent. `POST` is neither.
- **Every tool speaks it**: curl, browsers, proxies, logs.

### The retry problem

That last verb causes a real incident. The POS creates an order:

1. `POST /v1/orders`
2. Your server creates order 43
3. **The response is lost** on the way back
4. The POS sees a timeout and, sensibly, retries
5. Your server creates **order 44.** The kitchen cooks two dinners

The client could not know whether step 2 happened. The fix is for the client to generate an id for the *attempt* and send it with every retry:

```http
POST /v1/orders
Idempotency-Key: 7d1f0c2e-9a41-4b7e-8c15-3f2a
```

The server stores the key with the response. When it sees the same key again, **it returns the original response and creates nothing.** Payment APIs work this way, and proposing it unprompted is a very good sign in an interview.

### Lists need pagination

`GET /v1/orders` on a two-year-old restaurant would return 400,000 orders. Return a page and a **cursor**:

```json
{
  "data": [ ...20 orders... ],
  "next_cursor": "eyJjcmVhdGVkIjoiMjAyNi0x..."
}
```

The client sends the cursor back to get the next page. It encodes "where we got to", so page 5,000 costs the same as page 1 and new orders arriving do not shift the pages. Offset pagination, `?page=5000`, has neither property.

### Living with it for years

The partner will not upgrade, so the contract has to evolve without breaking:

| Change | Safe? |
|---|---|
| Add a new optional field to a response | Yes |
| Add a new endpoint | Yes |
| Rename or remove a field | **No** |
| Change `amount` from paise to rupees | **No, and silently catastrophic** |
| Add a new value to `status` | **Often no.** Their code may crash on a value it has never seen |

When you must break it, publish `/v2`, run both and give partners a long, dated migration window.

### Where REST is awkward

Two places, and they motivate the next two steps:

- **A screen that needs many resources** needs many requests.
- **A screen that needs three fields** gets all forty, because the server decided the shape.

For a partner integration, neither hurts much. For our mobile app, both do.

### Reading the diagram

The partner now talks to a public REST API, labelled "REST + JSON", and the API talks to the orders service behind it in something else. That public box is a promise you will keep for years, so it is worth keeping small.

### What an interviewer will push on

*"How do you make `POST /payments` safe to retry?"* Walk through it: client-generated idempotency key, the server records the key and the result atomically with the work, a repeat returns the stored result and keys expire after a day or so. Mention the race where two retries arrive at once, which a unique constraint on the key handles.

> **New words**
> - **REST:** an API style built on resources identified by URLs and manipulated with HTTP methods.
> - **Resource:** a thing the API exposes, such as an order.
> - **Idempotency key:** a client-generated id that lets the server recognise a retry of the same operation.
> - **Cursor:** an opaque token marking a position in a list, used to fetch the next page.

### Check yourself

**1. A client's `GET` times out. Can it safely retry? What about its `POST /orders`?**
The GET yes, it changes nothing. The POST only with an idempotency key, since the first attempt may have succeeded.

**2. You add `"status": "delayed"` as a new possible value. Why might a partner break?**
Their code may handle only the values that existed when they wrote it, and fail on an unknown one. Document from the start that clients must tolerate new values.

## 3
### Watch the mobile app load one screen

Priya ordered dinner and opens the app to see where it is. The screen shows the dishes, the bill and the courier on a map. We have a clean REST API. Follow what the app must do.

1. `GET /orders/42`. It needs this first, to learn the courier's id. **Wait 150 ms.**
2. `GET /pricing/quotes/9981` for the bill breakdown. **Wait 150 ms.**
3. `GET /couriers/307` for the courier's name and photo. **Wait 150 ms.**
4. `GET /couriers/307/location` for the dot on the map. **Wait 150 ms.**
5. `GET /restaurants/55` for the restaurant's name and logo. **Wait 150 ms.**

### Add it up

Some of those can run in parallel, but 2 to 5 all depend on ids that came back in 1, and in practice apps end up with chains like this. **Even done well it is two or three rounds. Done naively it is five: 750 ms of waiting**, on a good connection, before any rendering.

The servers spent perhaps 10 ms on each. **Over 90% of the time was the network between the phone and the data centre.**

This is called a **chatty** interface: many small exchanges to accomplish one thing. It is harmless when the two sides are half a millisecond apart and painful when they are 150 ms apart.

### The second problem: the wrong amount of data

Look at what response 3 contains:

```json
{
  "id": "307",
  "name": "Arjun",
  "photo_url": "...",
  "vehicle": { ... },
  "documents": [ ... ],
  "shift_history": [ ... ],
  "ratings": { ... }
}
```

12 KB. The screen uses **two fields**, the name and the photo, about 100 bytes. This is **over-fetching**. Its mirror image, **under-fetching**, is step 1 above: the order response did not include the courier's name, so another request was needed.

Both come from the same cause. **In REST, the server decides the shape of each response, and it decides once for all callers.** The website, the app, the partner and the admin tool all get the same `courier` object.

### "Add an endpoint for the screen"

The obvious fix: `GET /order-tracking-screen/42`, which returns exactly what that screen needs. One round trip.

And it genuinely works. Then the Android home widget wants a smaller version. Then the order history screen wants a different one. Then a redesign moves the restaurant's rating onto the tracking screen, and **a backend engineer must change and deploy an endpoint so that a designer can move a label.** A year later there are sixty endpoints named after screens, some used only by app versions from March.

### What we would really like

State the wish precisely, because it describes the next step almost exactly:

> Let the client say, in **one request**, **which fields it wants from which things**, and have something close to the data go and collect them.

The "close to the data" part matters. The five calls are unavoidable work. The question is **where they happen.** Five calls over a 150 ms mobile link cost 750 ms. The same five calls from a server inside the data centre, in parallel, cost about 10 ms.

### This is a general move

It is worth noticing the principle, because you will use it far beyond APIs: **when a sequence of dependent calls crosses a slow link, move the sequence to the other side of the link.** It is the same reasoning as a stored procedure, a batch endpoint or a backend-for-frontend.

### Reading the diagram

The mobile app on the left still has to reach orders, pricing and courier location on the right. In your head, draw five arrows from the phone across the internet and write 150 ms on each. The next step replaces them with one.

### What an interviewer will push on

*"The app's home screen takes 2.5 seconds on 4G and 300 ms on office wifi. The backend p99 is 80 ms. Where do you look?"* The gap between those numbers points at round trips. Count the sequential requests the screen makes and their dependencies, then collapse them with an aggregating layer, and check payload sizes.

> **New words**
> - **Chatty:** needing many request-response exchanges to complete one task.
> - **Over-fetching:** receiving more data than the client uses.
> - **Under-fetching:** receiving too little, so that further requests are needed.
> - **Round trip:** one request travelling to the server and its response travelling back.

### Check yourself

**1. A screen makes 4 requests one after another over a link with 200 ms round trips. What is the minimum wait?**
800 ms, before server time or rendering.

**2. The same 4 calls are made by a server in the data centre at 1 ms per round trip, with one 200 ms request from the phone to that server. Now what?**
About 204 ms.

## 4
### GraphQL: the client writes down what it wants

We put one new server between the app and our services, and give it an unusual API. It has **one endpoint**, and the request body describes the shape of the answer the client would like.

Here is the whole tracking screen:

```graphql
query {
  order(id: "42") {
    status
    items { name quantity }
    total { amount currency }
    restaurant { name logoUrl }
    courier {
      name
      photoUrl
      location { lat lng }
    }
  }
}
```

Read it aloud: *for order 42, give me its status, the names and quantities of its items, the total, the restaurant's name and logo and the courier's name, photo and location.*

And the response has **the same shape as the question**:

```json
{
  "data": {
    "order": {
      "status": "on_the_way",
      "courier": {
        "name": "Arjun",
        "location": { "lat": 18.52, "lng": 73.85 }
      }
    }
  }
}
```

(Trimmed here.) One round trip from the phone. No 12 KB courier object: just the fields that were named. And when the designer wants the restaurant's rating on this screen, the app adds the word `rating` to the query. **No backend deploy.**

### How it answers

There is a schema listing every type and field, and for each field a small function, a **resolver**, that knows how to fetch it:

- `order` → ask the orders service
- `order.total` → ask the pricing service
- `order.courier.location` → ask the courier location service

The server walks the query, calls the resolvers, in parallel where it can, and assembles the result. So the five calls still happen. **They happen inside the data centre, where each costs about a millisecond.**

### A name for where we put it

A server whose job is to serve one frontend's needs by composing backend services is called a **backend for frontend**, or BFF. A BFF does not have to use GraphQL, but the two go together naturally.

### What it costs

GraphQL moves power to the client, and each problem it has is a consequence of that.

**The N+1 problem.** A query for 20 orders with each one's courier name looks harmless. Naive resolvers make 1 call for the orders and then **20 separate calls** for the couriers. The standard fix is a *dataloader*, which collects the ids requested in the same moment and fetches them in one batch:

```
without:  getCourier(1), getCourier(2), ... 20 calls
with:     getCouriers([1, 2, ..., 20])       1 call
```

**Expensive queries.** The client chooses the query, so a client can write this:

```graphql
{ orders { courier { orders { courier { orders {
  items { name } } } } } } }
```

A few lines that could touch millions of rows. You need depth limits, cost limits and timeouts, and for your own apps you can allow only queries registered at build time.

**Caching is harder.** Everything is a `POST` to `/graphql`, so a CDN cannot cache by URL out of the box.

**Errors are less obvious.** A response can be `200 OK` with half the data and an `errors` array. Dashboards that count 5xx responses will report that all is well.

**Authorisation is per field.** `courier.phoneNumber` may be visible to support and not to customers. With one endpoint, there is no route-level check to lean on.

### When to choose it

| Good fit | Poor fit |
|---|---|
| Several clients needing different shapes of the same data | One client with three screens |
| Screens that combine many services | Simple CRUD |
| A frontend team that iterates quickly | A public API for unknown partners |
| Mobile clients on slow networks | File upload and download |

### Reading the diagram

The mobile app has one arrow, "one query", into the GraphQL BFF, and the BFF fans out to orders, pricing and courier location. The fan-out has not disappeared. It has moved to the right of the slow link. And note that the partner is untouched, still on REST.

### What an interviewer will push on

*"You added GraphQL and database load tripled. Why?"* N+1 is the first suspect: list queries whose nested fields each trigger their own lookup. Confirm it in traces, one request with hundreds of similar spans, and fix it with batching in dataloaders. Then add query cost limits.

> **New words**
> - **GraphQL:** a query language for APIs in which the client specifies the fields it wants.
> - **Resolver:** the server function that fetches the value of one field.
> - **BFF:** backend for frontend. A server tailored to the needs of a particular client app.
> - **N+1 problem:** one query for a list followed by one more query per item in it.
> - **Dataloader:** a helper that batches many individual lookups into one.

### Check yourself

**1. GraphQL reduced the app's five requests to one. Did it reduce the number of calls to backend services?**
Not by itself. It moved them into the data centre, where they are cheap. Batching can then reduce them.

**2. Why is monitoring HTTP 5xx rate insufficient for a GraphQL API?**
A query can partly fail and still return 200, with the failure reported in the `errors` field.

## 5
### The last boundary: our services talking to each other

Orders calls pricing 20,000 times a second. We control both ends, they sit half a millisecond apart and no human will ever read these messages. REST with JSON would work. But look at what we would be paying for.

### What JSON costs at this volume

```json
{"order_id": 42, "subtotal_paise": 58900,
 "delivery_paise": 4000, "tax_paise": 2000}
```

About 90 bytes, of which **most are field names**, sent again 20,000 times a second. Each side spends CPU turning numbers into text and text back into numbers. And nothing stops the orders team from sending `"subtotal_piase"`, which fails at runtime, in production, as a zero.

### gRPC: write the contract first

With gRPC you declare the messages and the calls in a small file, in a language called **Protocol Buffers**:

```protobuf
service Pricing {
  rpc Quote(QuoteRequest) returns (QuoteReply);
}

message QuoteRequest {
  int64  order_id = 1;
  string coupon   = 2;
}

message QuoteReply {
  int64 subtotal_paise = 1;
  int64 delivery_paise = 2;
  int64 tax_paise      = 3;
}
```

Then a tool generates code for both sides, in whatever languages they use. Calling another service looks like calling a function:

```python
reply = pricing.Quote(
    QuoteRequest(order_id=42), timeout=0.2)
print(reply.tax_paise)
```

Misspell `tax_paise` and **your editor tells you**, before the code runs.

### What it buys

- **Small messages.** Those numbers after the field names, `= 1`, `= 2`, are what is sent on the wire. Names never travel. The message above is perhaps 15 bytes.
- **Fast encoding**, since it is binary.
- **One long-lived connection** carrying many calls at once, because it runs on HTTP/2.
- **Deadlines are built in.** That `timeout=0.2` travels with the call. If orders has given up after 200 ms, pricing knows and can stop working on it.
- **Streaming.** A call can return a stream of messages: ideal for "send me this courier's position every second".

### How it evolves safely

The field numbers are the contract, which gives simple rules:

| Change | Safe? |
|---|---|
| Add `int64 surge_paise = 4` | Yes. Old code ignores it |
| Rename `tax_paise` to `gst_paise`, same number | Yes on the wire |
| Delete a field | Yes, **if you reserve its number** |
| Reuse number 3 for something else | **No.** Old clients will read the new value as tax |

This matters because services are deployed independently. For a while, new orders talks to old pricing, and the other way round.

### What it costs

- **Browsers cannot call it directly.** You need gRPC-Web and a proxy. This is the main reason it rarely faces the public.
- **You cannot read it in a log or poke it with curl** without extra tools.
- **A build step** and shared `.proto` files to manage.
- **Load balancing needs thought.** Because connections are long-lived, a balancer that works per connection will pin all of a client's calls to one server. You need one that balances per request.

### The three, side by side

| | REST | GraphQL | gRPC |
|---|---|---|---|
| Shape decided by | Server | **Client** | Contract file |
| Format | JSON text | JSON text | Binary |
| Easy to try by hand | **Very** | Fairly | No |
| HTTP caching | **Yes** | Hard | No |
| Type safety | If you add OpenAPI | Yes | **Yes** |
| Streaming | Awkward | Subscriptions | **Built in** |
| Best at | **Public APIs** | **App-facing** | **Service to service** |

### The finished picture

Read the diagram one boundary at a time:

- Partner → us: **REST**, because we cannot upgrade them
- Mobile app → us: **GraphQL**, because round trips are expensive and screens change weekly
- Service → service: **gRPC**, because we own both ends and volume is high

One company, three styles, each chosen for a reason that fits in a clause.

### How to say it in an interview

> "Public API in REST with versioned paths, cursor pagination and idempotency keys on writes, since partners upgrade slowly and retry. The mobile client talks to a BFF, GraphQL if we have several clients with different needs, so a screen costs one round trip. Internal calls are gRPC with deadlines. If we were five engineers, I'd use REST for all of it and revisit later."

The last sentence matters. Running three styles is a real cost, and saying when you would **not** do it is part of the answer.

### What an interviewer will push on

*"You moved to gRPC and one backend instance gets 80% of the traffic."* Long-lived HTTP/2 connections behind a connection-level load balancer. Each client opened one connection, which landed on one instance, and all its calls follow. Use an L7 balancer that understands HTTP/2 or client-side load balancing.

> **New words**
> - **gRPC:** a framework for remote procedure calls over HTTP/2, using Protocol Buffers.
> - **Protocol Buffers (protobuf):** a schema language and compact binary format for structured messages.
> - **RPC:** remote procedure call. Calling a function that runs on another machine.
> - **Deadline:** the time by which the caller needs an answer, propagated with the request.

### Check yourself

**1. Why can you rename a protobuf field safely but not reuse its number?**
Only the number is sent on the wire. A rename is invisible to other services. A reused number makes old code interpret new data as the old field.

**2. A two-person startup is building a web app with one backend. Which style?**
REST with JSON. The problems GraphQL and gRPC solve are not problems they have yet.

**3. Which style for live courier positions between two internal services?**
gRPC with a server stream.
