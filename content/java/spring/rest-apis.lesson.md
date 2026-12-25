---
title: The hospital reception
level: intermediate
minutes: 10
summary: "What do you want, and about whom? \"See the file of patient 7.\" A web interface is this reception. How to choose paths, status codes and answers so that others can work with them for years."
outcomes:
  - Design resources and methods
  - Return the right status code
  - Build pagination that holds
  - Change an interface without breaking it
key_points:
  - The path names the thing, the method the action.
  - The status code is read by machines. 200 with an error in it is a lie.
  - GET, PUT, DELETE may be repeated. POST needs a key for that.
  - Lists always with an upper limit.
  - Never give out entities.
references:
  - {kind: docs, title: "Building a RESTful Web Service", url: "https://spring.io/guides/gs/rest-service", source: Spring, minutes: 15, why: "The first working example, to join in with."}
  - {kind: docs, title: "Spring Web MVC", url: "https://docs.spring.io/spring-framework/reference/web/webmvc.html", source: Spring, minutes: 30, why: "The reference on controllers, parameters and answers."}
  - {kind: docs, title: "Idempotent requests", url: "https://docs.stripe.com/api/idempotent_requests", source: Stripe, minutes: 5, why: "How a much-used interface makes POST repeatable."}
interview:
  - q: What does idempotent mean, and which methods are?
    level: intermediate
    a: "Doing it several times has the same effect as once. GET, PUT and DELETE are, by definition of HTTP. POST isn't, two POSTs create two orders. This matters because of timeouts, the client doesn't know if it worked and wants to try again. So for POST I accept an idempotency key in the header, save it with the result and return the same answer on repetition."
  - q: Offset or cursor for pagination?
    level: intermediate
    a: "Offset is simple and allows jumping to page 7, but the database has to read and skip everything before it, and if something's added in between, entries appear twice or are missing. A cursor says 'after this one', uses the index, and is stable. For long or fast-changing lists I take the cursor, for small admin tables offset is enough."
---
At the reception of a hospital they ask two things: **What do you want to do?** (see, create, change, delete) And **with whom?** (patient 7). Then they send you to the right desk.

HTTP asks the same: the **method** says what, the **path** says with what.

:::cards
title: The five methods
items:
  - {front: "`GET /patients/7`", back: "See. Never changes anything."}
  - {front: "`POST /patients`", back: "Create a new one. The server assigns the number."}
  - {front: "`PUT /patients/7`", back: "Replace completely."}
  - {front: "`PATCH /patients/7`", back: "Change individual things."}
  - {front: "`DELETE /patients/7`", back: "Delete."}
:::

So no verbs in the path: not `/getPatient?id=7` and not `/patients/7/delete`.

```text
@RestController
@RequestMapping("/orders")
class OrderController {
    private final OrderService orders;
    OrderController(OrderService orders) { this.orders = orders; }

    @GetMapping("/{id}")
    OrderResponse one(@PathVariable String id) {
        return orders.find(id).map(OrderResponse::from)
            .orElseThrow(() -> new OrderNotFound(id));          // becomes 404
    }

    @PostMapping
    ResponseEntity<OrderResponse> create(@Valid @RequestBody NewOrder body) {
        var o = orders.place(body);
        return ResponseEntity.created(URI.create("/orders/" + o.id())).body(OrderResponse.from(o));   // 201
    }
}
```

The controller is **thin**: translate the request, call the service, translate the answer. Rules belong in the service.

:::slides
title: The way of a request
nodes:
  c: client 0,1.4 App
  d: gateway 3.8,1.4 Spring MVC | JSON → record
  k: worker 7.6,1.4 Controller
  s: service 11.4,1.4 Service | rules
frames:
  - title: "In"
    text: "Spring finds the method by verb and path, makes a record out of the JSON, and checks it."
    links: ["c ~> d: POST /orders", "d ~> k: NewOrder"]
    hot: [d]
  - title: "Do it"
    text: "The controller asks the service. That one knows nothing about HTTP."
    links: ["c -> d", "d -> k", "k ~> s: place(…)"]
    hot: [s]
  - title: "Out"
    text: "An answer record, a status code, a header saying where the new one lives."
    links: ["s ~> k", "k ~> d", "d ~> c: 201 Created"]
    hot: [c]
:::

## The number says it to the machine

If all goes well: 200, or 201 with a `Location` header when something new was created. And if not?

:::sort
prompt: Which code?
buckets: ["400", "401 or 403", "404", "409", "503"]
items:
  - {text: "Quantity is -1", into: "400", why: "Your mistake. Sending the same again won't help."}
  - {text: "Not logged in", into: "401 or 403", why: "401: who are you? 403: I know you, but you may not."}
  - {text: "There's no order 99", into: "404", why: "Also for somebody else's order: don't reveal that it exists."}
  - {text: "Seat 7A has just gone", into: "409", why: "Conflict with the current state."}
  - {text: "Too much going on right now", into: "503", why: "Later, please. Best with `Retry-After`."}
:::

The worst thing: `200 OK` with `{"error": "failed"}`. Monitoring is green, caches store the error, and the client's retry doesn't start, because everything went "well".

:::quiz
questions:
  - q: "The app sends `POST /orders`, gets a timeout, and sends it again. What's the danger?"
    options: ["None", "Two orders. The first may have arrived, only the answer got lost", "Error 404", "A slow answer"]
    answer: 2
    why: "Let the app send an `Idempotency-Key`: if it's known, the server returns the old answer. A whole lesson of its own follows on this."
  - q: "`GET /orders` returns all orders. What happens in two years?"
    options: ["Nothing", "It wants to send 4 million rows and tears the service down with it", "It gets faster", "404"]
    answer: 2
    why: "Every list gets an upper limit from the first day, for example 50, at most 200. Adding one later breaks clients that rely on getting everything."
:::

## Leafing through

:::compare
title: Two ways
tabs:
  - label: Offset
    text: |
      `?page=5000&size=20` → `LIMIT 20 OFFSET 100000`

      The database reads 100,020 rows and throws away 100,000. And if a new order's added while leafing, everything shifts, and you see one twice.

      Fine for small tables.
  - label: Cursor
    text: |
      `?after=o_7731&size=20` → `WHERE id < 7731 ORDER BY id DESC LIMIT 20`

      With an index equally fast on every page, and nothing shifts. But there's no "jump to page 250". Does anyone need that?
:::

In Spring Data, `Slice` or `Window` is enough for most cases. `Page` counts all rows in addition each time, which with large tables is more expensive than the page itself.

## A promise to strangers

As soon as somebody uses your interface, it's a contract. Adding is allowed, renaming and removing aren't. If it can't be avoided: a new version (`/v2/orders`), run both for a while, and measure who's still using the old one.

:::note
kind: tip
title: Write it down for machines
text: "With springdoc or by hand, an **OpenAPI** file is created: all paths, fields, codes. From it others can generate clients, and in the build you can check automatically whether a change breaks the contract."
:::

:::order
prompt: "A new endpoint"
items:
  - "Who's calling it, and what do they want to achieve?"
  - "The path and method"
  - "Example of a request and an answer as JSON"
  - "Which errors are there, with which code?"
  - "What if it's called twice?"
  - "Only now the code"
why: "Show the example to those who are going to use it. Changing a JSON example takes a minute, changing a contract takes months."
:::

:::video
youtube_id: gPnd-hzM_6A
title: "Spring Boot | REST API Request Validation & Exception Handling Realtime Example | JavaTechie"
channel: Java Techie
minutes: 38
why: "Builds a complete interface, including the subject of the next lesson."
:::

:::think
prompt: |
  "Cancel an order." Somebody suggests `DELETE /orders/7`, somebody `PATCH /orders/7 {"status": "CANCELLED"}`, somebody `POST /orders/7/cancellation`. What are the arguments, and what would you take?
answer: |
  - **DELETE** says "gone". But a cancelled order isn't gone: it's still in the customer's list, in accounting, and perhaps there's a refund. A `GET` afterwards should show it as cancelled and not return 404. Doesn't fit.
  - **PATCH on the status** sounds simple, but opens a door: may the client then also send `"status": "PAID"`? You'd have to check which transitions are allowed, and the client has to know your status names. And where does the reason for the cancellation go?
  - **POST …/cancellation**: a cancellation is a **thing of its own**. It has a reason, a time, perhaps a fee. `{"reason": "ordered twice"}`. The answer: 201, or 409 "already shipped". You could later ask `GET …/cancellation`.

  I'd take the third. And for repetition: if it's already cancelled, a second cancellation returns the same answer rather than an error, since the wish has been fulfilled.

  The rule behind it: when an action has rules of its own, make a **noun** out of it. Payment, refund, cancellation, approval. If it's really only a changed field (a phone number), PATCH is right.
:::
