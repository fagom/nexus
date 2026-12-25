---
title: Designing an API
level: intermediate
minutes: 15
summary: REST, gRPC or GraphQL is the smaller question. The larger one is whether callers can still rely on it in three years.
outcomes:
  - Choose a style by who's calling
  - Page through lists without gaps or duplicates
  - Make writing calls safe to repeat, and change an API without breaking anyone
key_points:
  - REST for outside, gRPC between your own services, GraphQL if many different screens need different data.
  - "Page with a bookmark (\"after this one\") and not with a page number."
  - Every call that changes something needs a key with which it can be repeated safely.
  - You may add things at any time. Removing or renaming them breaks somebody.
references:
  - {kind: docs, title: API improvement proposals, url: "https://google.aip.dev/", source: Google, minutes: 30, why: "Google's rules for its own APIs, each with a reason. A good place to look things up."}
  - {kind: article, title: Evolving API pagination at Slack, url: "https://slack.engineering/evolving-api-pagination-at-slack/", source: Slack, minutes: 12, why: "Why a large company moved from page numbers to cursors."}
  - {kind: article, title: Designing robust and predictable APIs with idempotency, url: "https://stripe.com/blog/idempotency", source: Stripe, minutes: 10, why: "The article that made idempotency keys popular."}
interview:
  - q: REST or gRPC?
    level: intermediate
    a: It depends on who's calling. For external developers and browsers I take REST with JSON, because everybody can use it, it can be cached, and problems can be seen with simple tools. Between my own services, I take gRPC. The contract is fixed in one file, clients are generated from it, the messages are small, and streaming and deadlines are built in. Many systems have both, with a gateway in between.
  - q: How would you page through a list of 100 million entries?
    level: intermediate
    a: With a cursor. The answer contains, besides the entries, an opaque token holding the sort value and the ID of the last one. The next query asks for everything after it, which goes straight to the right place through the index. With offset, the database would have to count off all the entries before it, so page 100,000 would be slow. And if something is inserted in the meantime, entries would be shown twice or skipped.
---
You're building a plug and a socket. You can design the inside of the wall as you like and rebuild it as often as you want. But as soon as somebody has plugged something in, **the socket has to stay as it is**.

An API is a socket. The code behind it will be rewritten three times. The call that somebody in another company built in two years ago has to go on working.

So the choice of style is less important than it seems. We'll do it first anyway, because it's quick.

## Three styles

:::compare
title: Who's calling?
tabs:
  - label: REST
    text: |
      Things have addresses, and you do something with them: `GET /orders/42`, `POST /orders`.

      **For** the public, browsers, partners. Everybody can use it, and reading can be cached.

      **Weakness:** a screen often needs five calls, or gets far more than it wants.
  - label: gRPC
    text: |
      You call a function on another computer: `GetOrder(id)`. The contract is in a file, and the code for both sides is generated from it.

      **For** your own services among themselves. Small, fast, with streaming.

      **Weakness:** can't be used directly from a browser, and unreadable without tools.
  - label: GraphQL
    text: |
      The caller writes down exactly which fields they want, across several things.

      **For** many different apps and screens on the same data.

      **Weakness:** each query is different. Caching, limits and protection against expensive queries become your problem.
:::

:::sort
prompt: What would you choose first?
buckets: [REST, gRPC, GraphQL]
items:
  - {text: "Partner companies are to fetch orders", into: REST, why: "Works from any language, without explanations."}
  - {text: "40 internal services in Go, Java and Python", into: gRPC, why: "One contract, and matching code for every language."}
  - {text: "Phone, watch, TV and web show the same data quite differently", into: GraphQL, why: "Each screen gets exactly what it needs, in one go."}
  - {text: "A webhook that a customer is to receive", into: REST, why: "A simple POST with JSON. The customer decides on their technology."}
:::

## Lists: a bookmark instead of a page number

Nearly every API has lists. The obvious way is `?page=3`, and it has two flaws.

:::slides
title: Why page numbers lie
nodes:
  c: client 0,1.5 App
  s: server 5.2,1.5 API
  d: db 10.6,1.5 Messages
frames:
  - title: "Page 1"
    text: "\"Give me the newest 20.\" Messages 100 to 81 arrive. So far, so good."
    links: ["c ~> s: page 1", "s -> d: 100 to 81"]
  - title: "Three new ones arrive"
    text: While Mia is reading, somebody writes. Everything shifts by three.
    links: ["s -> d: 103 is the newest"]
  - title: "Page 2 repeats itself"
    text: "\"Skip 20, give me 20\" now returns 83 to 64. Mia sees 83, 82 and 81 for the second time."
    links: ["c ~> s: page 2", "s -> d: 83 to 64"]
    hot: [d]
  - title: "With a bookmark"
    text: "\"20 after number 81.\" No matter what was added at the top, 80 to 61 arrive. And the index leads straight there, even in the depths of the list."
    links: ["c ~> s: after 81", "s ~> d: 80 to 61"]
:::

The bookmark is called a **cursor**. Return it as an opaque string and not as `81`. Then nobody builds anything on its content, and you can change it some day.

## Allow repetition

Mia presses "Pay". The connection drops. Was the payment made or not? **The app can't know.** The request may have got lost on the way there, or the answer on the way back.

If it repeats, Mia may pay twice. If it doesn't, perhaps not at all.

The solution is a small number that the app makes up **before** the first attempt, the **idempotency key**. It's sent with every attempt.

:::order
prompt: "What does the server do with `Idempotency-Key: 7f3a`?"
items:
  - It looks to see whether it already knows the key
  - If not, it notes the key as "in progress"
  - It carries out the payment
  - It saves the answer together with the key
  - If the key comes again, it returns the saved answer
why: "The second attempt gets exactly the same answer as the first, without another payment. Noting it must be safe against two simultaneous attempts, for example through a uniqueness rule in the database."
:::

:::quiz
questions:
  - q: "Who creates the idempotency key?"
    options: ["The server, with the first answer", "The database", "The load balancer", "The caller, before the first attempt"]
    answer: 4
    why: "If it came with the answer, it would be missing precisely when the answer gets lost."
  - q: "Which call is harmless to repeat, even without a key?"
    options: ["\"Set the address to 5 Park Lane\"", "\"Transfer 10 euros\"", "\"Create an order\"", "\"Send an email\""]
    answer: 1
    why: "Setting something to a fixed value has the same result however often you do it. Such calls are idempotent by nature, and it's worth designing them that way."
:::

## Change without breaking

:::cards
title: Will this break somebody?
items:
  - {front: "You add a new field to the answer.", back: "**No**, provided the callers ignore unknown fields. Write that in the documentation from the start."}
  - {front: "You rename `name` to `full_name`.", back: "**Yes.** Return both for a while, announce the end, and watch who's still using the old one."}
  - {front: "A field that was always filled can now be empty.", back: "**Yes.** Somewhere there's code that has never expected this."}
  - {front: "A new status \"partly delivered\" is added.", back: "**Probably.** Many programs have a list of the known values and do something strange with an unknown one."}
  - {front: "The order in a list changes, although it was never promised.", back: "**Yes, for someone.** With enough users, everything that can be observed will be relied upon, documented or not. It's known as Hyrum's law."}
:::

So start small. What you haven't published, nobody can depend on. Only when a break can't be avoided do you need a second version beside the first, and then you'll be operating both for years.

## Good manners

Some small things distinguish a pleasant API from an annoying one:

- **Errors with content.** Not just `400`, but which field, why, and a fixed code that a program can recognise.
- **The right number.** `4xx` means "your mistake, don't repeat it". `5xx` means "mine, try again later". Those who mix them up break every retry.
- **Limits stated openly.** How many calls are allowed, and how many are left?
- **Long work in the background.** Whatever takes more than a few seconds returns a number at once and lets the caller ask how it's getting on.

:::note
kind: insight
title: The new callers
text: "More and more APIs are used by AI agents. They read your description literally and can't ring anybody up. Clear names, honest error messages and safe repetition, that is, the same things that help people, help them even more."
:::

:::video
youtube_id: 4vLxWqE94l4
title: "Top 6 Most Popular API Architecture Styles"
channel: ByteByteGo
minutes: 4
why: "Shows webhooks, WebSockets and SOAP as well, each with its typical field of use."
:::

:::think
prompt: |
  Your mobile app shows an order page. It calls /orders/42, then /customers/7, then /products for each of 12 items. On a mobile connection that takes 4 seconds. Suggest three ways of solving it, and say which you'd take first.
answer: |
  **Embed it.** `/orders/42?include=customer,products` returns everything at once. It's quick to build and stays REST. With every further screen, though, the options grow.

  **A server for this app.** A small service in front collects the data from the others and returns exactly what the order page needs. It's called *backend for frontend*. It fits if the web and the app need very different things, and costs a further service.

  **GraphQL.** The app describes what it needs. It pays off with many screens that keep changing. For one slow page it's too much.

  I'd start with embedding, because it can be done today and the 14 calls become one. A pitfall lies inside in all three cases: if the server fetches 12 products with 12 separate queries, the problem has only moved. It has to fetch them in one query.
:::
