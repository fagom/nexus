---
title: "Design: a rate limiter for a million requests"
level: advanced
minutes: 15
summary: You know the methods. Now it's about the real thing, in front of every request, across many servers and continents, and with hardly any time.
outcomes:
  - Decide where the limiter sits and what it knows
  - Reduce a million questions a second to a few thousand
  - Define what happens if it fails or makes mistakes
key_points:
  - The limiter is in the path of every request. A few milliseconds are all it gets.
  - Exactly and globally isn't affordable. Nearly exactly and locally is enough.
  - Tokens in advance make the central counter small and calm.
  - Rules are data. They have to be changeable in seconds, and first tried out in silence.
references:
  - {kind: article, title: How we built rate limiting capable of scaling to millions of domains, url: "https://blog.cloudflare.com/counting-things-a-lot-of-different-things/", source: Cloudflare, minutes: 15, why: "The real design at this scale, with the calculation of the error."}
  - {kind: article, title: Scaling your API with rate limiters, url: "https://stripe.com/blog/rate-limiters", source: Stripe, minutes: 10, why: "Four limiters one after another, with four different tasks."}
  - {kind: docs, title: RateLimit header fields for HTTP, url: "https://www.ietf.org/archive/id/draft-ietf-httpapi-ratelimit-headers-10.html", source: IETF draft, minutes: 12, why: "How an API should tell callers what's left. Still a draft, but a good guide."}
interview:
  - q: How do you limit a customer to 1,000 a second worldwide, with five regions?
    level: advanced
    a: I wouldn't ask one central counter for every request, because that would cost up to 200 ms each time. Each region gets a share, 200 to begin with, and decides alone. Every few seconds the shares are adjusted to the actual use, so if Asia's asleep, Europe gets more. For a short time the total may be a few percent over or under. For fairness that's enough. If a limit must never be exceeded, because money is behind it, a single region has to be responsible for the customer.
  - q: A single customer sends 300,000 requests a second. What happens in your limiter?
    level: advanced
    a: If each one went to the same counter, that counter's machine would be overwhelmed, a classic hot key. With tokens in advance, each server notices after a few milliseconds that its stock is gone and that there's no more. It remembers "blocked until" and refuses without asking anybody. So the central counter sees only a few requests a second. For very large floods, I push the block further forward, to the CDN or the network, so that they don't even reach my servers.
---
In the lesson on rate limiting, you got to know the methods. Token bucket, windows, counters in Redis. All right.

Now somebody says: *"A million requests per second. In front of our entire API. And it mustn't be noticeable."*

And suddenly nearly every obvious solution is wrong.

## The job

Clarify first:

- **Who** is limited? By API key, with different rates depending on the contract.
- **How much time do we have?** The API answers in 40 ms. The limiter may take 1 to 2 of those.
- **How exact?** If a customer gets 1,030 instead of 1,000, nobody minds. If they get 500, they ring up.
- **If it fails?** The API goes on.

The last two answers are the most valuable, because they permit **inaccuracy**. All the rest depends on that.

:::quiz
questions:
  - q: "A million requests a second, each asks Redis once. One Redis node manages around 100,000 simple operations a second. What follows?"
    options: ["One node is enough", "Redis can't count", "At least ten nodes, better twenty, only for counting, and one round trip more on every request", "Use a database"]
    answer: 3
    why: "Feasible, but expensive and fragile. The better question is: do we have to ask every time at all?"
:::

## Not asking every time

You don't go to the bank for every coffee. You withdraw 50 euros, and pay from your pocket. When it's empty, you go again.

:::slides
title: Pocket money for servers
nodes:
  c: client 0,1.5 Customer
  a: gateway 4.4,0 Gateway 1
  b: gateway 4.4,3 Gateway 2
  r: cache 10.4,1.5 Central account
frames:
  - title: "Withdraw"
    text: "Gateway 1 sees customer 7 for the first time and fetches 50 tokens in one go. The central account goes down by 50."
    links: ["c ~> a", "a ~> r: 50 for customer 7"]
  - title: "Pay out of your pocket"
    text: The next 49 requests are decided in the gateway's memory. No network, a few microseconds.
    links: ["c ~> a: 49 ×"]
  - title: "Account empty"
    text: "Both gateways ask again and get \"nothing left, come back in 0.4 seconds\". Each remembers that."
    links: ["a -> r", "r -> a: 0, in 0.4 s", "b -> r", "r -> b: 0"]
  - title: "The flood"
    text: The customer keeps sending. The gateways refuse from memory without asking anybody. The central account is as calm as before.
    links: ["c ~> a: 429", "c ~> b: 429"]
:::

A million questions have become around twenty thousand, with 50 tokens at a time. **And the more somebody floods, the less it costs.** That's the property you're looking for in a protective device.

The price is a little inaccuracy. If gateway 1 has 50 tokens and gets no more requests from customer 7, they're unused there while gateway 2 is refusing. So choose the portion depending on the limit, for example 1 to 5% of it, and let unused ones expire quickly.

:::compare
title: Where should it be?
tabs:
  - label: At the edge
    text: |
      In the CDN or in front of the load balancer.

      **Stops floods early.** But it only knows addresses and keys, and not what a request costs.
  - label: In the API gateway
    text: |
      After checking the key, before the services.

      **The best place for contract limits.** It knows the customer and all requests pass through here.
  - label: In the service
    text: |
      Right in front of the expensive thing.

      **Protects a bottleneck**, for instance at most 20 reports at a time, whoever they're from.
:::

You don't have to choose. Large APIs have all three, each with a different task.

## Several regions

The customer calls from Europe, the USA and Asia. A common account would mean an ocean crossing. So here too it's pocket money, only on a larger scale: each region gets a share and decides alone. Every few seconds, a calm process looks at who's using how much, and redistributes.

:::note
kind: insight
title: Exactly, quickly, worldwide
text: "You can't have all three. For fairness you give up exactness. If something **must** never be exceeded, such as a prepaid credit, you give up speed or distribution: then one region is responsible for this customer. It's the same choice as in the lesson on CAP."
:::

## Rules are data

Marketing signs a new contract. Someone's being attacked. A customer needs ten times the limit for an hour. If a new version has to be released for each of these, the limiter is worthless.

:::order
prompt: "How do you introduce a new rule safely?"
items:
  - Write it as data, reviewed like code
  - "Let it run in silence: only count who would have been hit"
  - Look at the hits and talk to those affected
  - Switch it on for 1% of traffic
  - Switch it on for everybody
  - "Watch, with a way back within seconds"
why: "Limiters have caused plenty of outages themselves, usually through one mistyped rule that hit everybody. So distribute rules in steps too."
:::

## The bad day

:::cards
title: What if …?
items:
  - {front: "… the central account doesn't answer?", back: "Short timeout, 5 ms. After that, each gateway goes on with a rough local limit, for example the customer's share divided by the number of gateways. Not exact, but protected."}
  - {front: "… the rules can't be loaded?", back: "The last known ones go on. If there are none at all, a generous default limit."}
  - {front: "… a counter is lost after a restart?", back: "It starts full. Someone gets a little too much for a few seconds. Bearable, so there's no need to store counters safely at all."}
  - {front: "… 10,000 customers are blocked at the same time?", back: "They all come back at the same second. Add a random share to `Retry-After`."}
:::

:::sort
prompt: How do you decide if the limiter is down?
buckets: [Let through, Block]
items:
  - {text: "Contract limit of a paying customer", into: Let through, why: "They mustn't suffer from our problem."}
  - {text: "Attempts to guess a six-digit code", into: Block, why: "Without a limit, it's guessed in minutes."}
  - {text: "Sending text messages that cost 7 cents each", into: Block, why: "There are gangs that make money from exactly this."}
  - {text: "Reading a public price list", into: Let through, why: "The worst case is a little load."}
:::

:::think
prompt: |
  A customer complains: "We've got a limit of 100 per second, send exactly 90 evenly, and still get refused now and then." You're using 40 gateways and portions of 5 tokens. What's going on?
answer: |
  Do the sums. 40 gateways, each with a portion of 5 in its pocket, are 200 tokens. The customer gets only 100 a second. So the tokens are spread over many pockets. Gateway 12 still has three, gateway 31 has none and gets nothing from the account, because everything's been withdrawn. On balance there's enough, but in the wrong place.

  The portion is too large for a **small** limit across **many** gateways. For this customer, portions of 1 would be right, that is, asking every time. With 90 requests a second that costs nothing. Large portions are only needed by large customers. So make the size depend on the limit, and hand back unused tokens after a short time.

  An alternative is to see to it that a customer always lands at the same few gateways, using consistent hashing on the API key. Then there are only two or three pockets.

  And a third thing is worth checking: is "evenly" true? Perhaps the customer's program sends 90 requests in the first tenth of a second and is then silent. In that case it needs a larger bucket and not a higher rate. The measured values will tell you, so log for a refusal how full the bucket was.
:::
